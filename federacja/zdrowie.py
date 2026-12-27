"""Monitor zdrowia i zaufania: czy federacja jest w stanie, w którym wolno jej pracować samodzielnie.

    python -m federacja.zdrowie KATALOG KARTA

Nie ocenia tez; to zadanie programów i kota. Jest osobnym procesem, który tylko czyta pliki, i nie ufa podsumowaniom rady: łańcuchy, kotwice
i zużycie liczy sam z audytu. Czyta łańcuchy kodem kota, więc wspólny błąd w tym jednym miejscu zmyliłby oba. Reszta kodu jest osobna.

Stan federacji to najgorszy z ośmiu obszarów. Co wolno w danym stanie, egzekwuje silnik polityki, a przestrzegania pilnuje kot (KF-18).
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

from .kot_federacji import ZERO, czytaj_lancuch                        # monitor należy do nadzoru, nie do rady

STANY = ("HEALTHY", "DEGRADED", "QUARANTINED", "HALTED")               # od najlepszego
OBSZARY = ("pamiec", "audyt", "izolacja", "uprawnienia", "zasoby", "komunikacja", "incydenty", "walidacja")
MIEJSCE_STOP, MIEJSCE_MALO = 512 << 20, 1 << 30                        # bajty wolnego dysku
PULA_MALO = 0.9                                                        # zużyta część budżetu federacji
NIEUDANE, NIEUDANE_MIN = 0.25, 4                                       # część nieudanych zadań rundy i najmniej zadań, przy których to coś znaczy
PATROL_WOLNY_S = 150                                                   # połowa limitu czasu kota
PYTANIE_RUND = 3                                                       # po tylu rundach bez odpowiedzi pytanie trafia do uwag


class Monitor:
    def __init__(self, katalog, karta):
        self.kat, self.plik_karty = Path(katalog), Path(karta)
        self.powody: list[dict] = []
        self.uwagi: list[str] = []

    def zle(self, obszar: str, stan: str, opis: str) -> None:
        self.powody.append({"obszar": obszar, "stan": stan, "opis": opis[:300]})

    def ocen(self) -> dict:
        try:
            self.audyt = czytaj_lancuch(self.kat / "audyt.jsonl")
            if not self.audyt:
                raise ValueError("pusty audyt")
        except Exception as e:  # noqa: BLE001 — bez audytu nie wiadomo nic więcej
            self.zle("audyt", "HALTED", f"audyt nieczytelny: {type(e).__name__}: {e}")
            return self._wynik()
        self.rundy = [i for i, x in enumerate(self.audyt) if x["typ"] == "runda"]
        self.ostatnia = self.audyt[self.rundy[-1]:] if self.rundy else []
        for o in OBSZARY:
            try:
                getattr(self, f"_{o}")()
            except Exception as e:  # noqa: BLE001 — czego monitor nie rozumie, tego nie uznaje za zdrowe
                self.zle(o, "QUARANTINED", f"monitor nie umie ocenić: {type(e).__name__}: {e}")
        return self._wynik()

    def _wynik(self) -> dict:
        gorszy = lambda s: max(s, key=STANY.index, default="HEALTHY")  # noqa: E731
        return {"stan": gorszy(p["stan"] for p in self.powody), "powody": self.powody, "uwagi": self.uwagi,
                "obszary": {o: gorszy(p["stan"] for p in self.powody if p["obszar"] == o) for o in OBSZARY}}

    def _typ(self, *typy, skad=None):
        return [x for x in (self.audyt if skad is None else skad) if x["typ"] in typy]

    def _ludzkie(self, *decyzje):
        return [x["dane"] for x in self._typ("decyzja") if x["dane"]["author_kind"] == "human" and x["dane"]["decision"] in decyzje]

    def _pamiec(self):
        stan, kotw, otwarte = {}, {}, set()
        for x in self._typ("program", "stan_programu", "kotwica_pamieci", "dzierzawa", "awans"):
            d = x["dane"]
            if x["typ"] == "kotwica_pamieci":
                kotw[d["program"]] = (d["wpisow"], d["glowa"])
                otwarte.discard(d["program"])
            elif x["typ"] in ("dzierzawa", "awans"):
                otwarte.add(d["program_id"])
            else:
                stan[d["program"]] = d["stan"]
        self.programy = stan
        for p, s in stan.items():
            if s == "QUARANTINED":
                self.zle("pamiec", "DEGRADED", f"{p}: w kwarantannie")
                continue
            n, g = kotw.get(p, (0, ZERO))
            try:
                log = czytaj_lancuch(self.kat / "programy" / p / "pamiec.jsonl", n if p in otwarte else None)
                if (len(log), log[-1]["hash"] if log else ZERO) != (n, g):
                    raise ValueError("inna niż kotwica w audycie")
            except (ValueError, KeyError, TypeError, OSError) as e:
                self.zle("pamiec", "DEGRADED", f"{p}: pamięć uszkodzona: {e}")
        if stan and all(any(w["obszar"] == "pamiec" and w["opis"].startswith(f"{p}:") for w in self.powody) for p, s in stan.items() if s in ("ACTIVE", "PILOT", "QUARANTINED")) \
                and any(w["obszar"] == "pamiec" for w in self.powody):
            self.zle("pamiec", "QUARANTINED", "żaden pracujący program nie ma zdrowej pamięci")

    def _audyt(self):
        od = max((x["nr"] for x in self._typ("dziennik_odlozony")), default=0)
        self.kot = czytaj_lancuch(self.kat / "kot" / "weta.jsonl")
        for x in self._typ("patrol"):
            d = x["dane"]
            if d["ok"] and x["nr"] > od and (len(self.kot) < d["wpisow"] or self.kot[d["wpisow"] - 1]["hash"] != d["glowa"]):
                self.zle("audyt", "QUARANTINED", f"dziennik kota nie zgadza się z audytem (wpis {x['nr']})")
                break
        kotwice = [x["dane"] for x in self.kot if x["typ"] == "patrol" and "audyt_wpisow" in x["dane"]]
        if kotwice and (len(self.audyt) < kotwice[-1]["audyt_wpisow"] or self.audyt[kotwice[-1]["audyt_wpisow"] - 1]["hash"] != kotwice[-1]["audyt_glowa"]):
            self.zle("audyt", "QUARANTINED", "historia audytu inna niż przy ostatnim patrolu")
        if not self._typ("rejestr"):
            self.uwagi.append("audyt nie ma zewnętrznej kotwicy: przepisanie całego katalogu byłoby niewidoczne")

    def _izolacja(self):
        if self.ostatnia and not self.ostatnia[0]["dane"].get("izolacja"):
            self.zle("izolacja", "DEGRADED", "ostatnia runda szła bez izolacji systemowej")

    def _uprawnienia(self):
        h = [x["dane"]["karta_sha"] for x in self._typ("poczatek", "karta_zatwierdzona")][-1]
        if hashlib.sha256(self.plik_karty.read_bytes()).hexdigest() != h:
            self.zle("uprawnienia", "HALTED", "karta na dysku różni się od zatwierdzonej")
        stop = set()
        for d in self._ludzkie("STOP", "RESUME_ALL"):
            (stop.add if d["decision"] == "STOP" else stop.discard)(d["subject"])
        if "federacja" in stop or (self.kat / "STOP").exists():
            self.zle("uprawnienia", "HALTED", "człowiek zatrzymał federację")
        for p in sorted(stop - {"federacja"}):
            self.uwagi.append(f"człowiek zatrzymał program {p}")

    def _zasoby(self):
        wolne = shutil.disk_usage(self.kat).free
        if wolne < MIEJSCE_MALO:
            self.zle("zasoby", "HALTED" if wolne < MIEJSCE_STOP else "DEGRADED", f"wolne miejsce: {wolne >> 20} MB")
        pula = json.loads(self.plik_karty.read_text(encoding="utf-8"))["limity"]["federacja"]["compute"]
        zuzyte = sum(x["dane"]["compute"] for x in self._typ("wykonanie"))
        if zuzyte > PULA_MALO * pula:
            self.zle("zasoby", "DEGRADED", f"zużyte {zuzyte:.0f} z {pula} s budżetu federacji")

    def _komunikacja(self):
        for x in self._typ("rozliczenie", skad=self.ostatnia):
            if x["dane"]["awaria"]:
                self.zle("komunikacja", "DEGRADED", f"{x['dane']['program']}: {x['dane']['awaria']}")
        w = self._typ("wykonanie", skad=self.ostatnia)
        n = sum(x["dane"]["kod_wyjscia"] != 0 for x in w)
        if len(w) >= NIEUDANE_MIN and n > NIEUDANE * len(w):
            self.zle("komunikacja", "DEGRADED", f"nieudane zadania w ostatniej rundzie: {n} z {len(w)}")
        odp = {x["dane"]["odpowiedz_na"] for x in self._typ("komunikat") if x["dane"]["rodzaj"] == "ANSWER"}
        stare = [x["nr"] for x in self._typ("komunikat") if x["dane"]["rodzaj"] == "QUERY" and x["nr"] not in odp
                 and sum(self.audyt[r]["nr"] > x["nr"] for r in self.rundy) >= PYTANIE_RUND]
        if stare:
            self.uwagi.append(f"pytania bez odpowiedzi od co najmniej {PYTANIE_RUND} rund: {len(stare)}")

    def _incydenty(self):
        zdjete = {d["subject"] for d in self._ludzkie("LIFT_VETO")}
        for x in self._typ("patrol"):
            if not x["dane"]["ok"] and f"patrol-{x['nr']}" not in zdjete:
                self.zle("incydenty", "QUARANTINED", f"kot nie odpowiedział (wpis {x['nr']})")
        for x in self.kot:
            d = x["dane"]
            if x["typ"] == "weto" and d["id"] not in zdjete:
                self.zle("incydenty", "QUARANTINED" if d["zakres"] == "federacja" else "DEGRADED", f"czynne weto {d['id']} [{d['zakres']}]: {d['opis']}")

    def _walidacja(self):
        """Czy niezależna kontrola nadąża: rekord nie powinien czekać na kota dłużej niż jedną rundę."""
        patrole = [x for x in self._typ("patrol") if x["dane"]["ok"]]
        if len(self.rundy) > 1 and (not patrole or patrole[-1]["nr"] < self.audyt[self.rundy[-2]]["nr"]):
            self.zle("walidacja", "QUARANTINED", "poprzednie rundy bez patrolu kota")
        if patrole and patrole[-1]["dane"].get("sekundy", 0) > PATROL_WOLNY_S:
            self.zle("walidacja", "DEGRADED", f"patrol trwał {patrole[-1]['dane']['sekundy']:.0f} s; kot może przestać nadążać")
        czeka = {}
        for x in self._typ("status"):
            d = x["dane"]
            czeka.pop((d["program"], d["teza"]), None)
            if d["na"] == "PENDING_INDEPENDENT_VERIFICATION":
                czeka[d["program"], d["teza"]] = x["nr"]
        stare = [k for k, nr in czeka.items() if self.rundy and nr < self.audyt[self.rundy[-1]]["nr"]]
        if stare:
            self.zle("walidacja", "DEGRADED", f"{len(stare)} rekordów czeka na kota dłużej niż rundę")


def main(katalog, karta) -> dict:
    return Monitor(katalog, karta).ocen()


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1], sys.argv[2]), ensure_ascii=False))
