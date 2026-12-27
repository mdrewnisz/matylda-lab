"""Kot federacji: niezależny audyt wszystkich programów. Czyta pliki, liczy od nowa i może powiedzieć tylko „przestań”.

    python -m federacja.kot_federacji KATALOG KARTA

Nie importuje niczego z federacji, rdzenia ani Praxis; tezy liczy algebrą nocnego kota (`kot/algebra.py`), trzecim zapisem tych samych
pojęć. Weto ma zasięg jednego programu albo całej federacji i zdejmuje je wyłącznie człowiek. Czego kot nie rozumie, tego nie przepuszcza.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from kot import algebra

ZERO = "0" * 64
ZAKRES = {"S3": "3", "S4": "4L", "G5": "G5", "G6": "G6"}
CECHY = {"przemienna": "komutatywna", "pasmo": "idempotentna", "ma_jedynke": "ma neutralny", "ma_zero": "ma zero",
         "lewo_skracalna": "lewo-skracalna", "prawo_skracalna": "prawo-skracalna", "jest_grupa": "quasigrupa"}
PRZEJSCIA = {("HYPOTHESIS", "TESTED"), ("HYPOTHESIS", "FALSIFIED"), ("HYPOTHESIS", "OPEN"), ("HYPOTHESIS", "DISPUTED"), ("OBSERVATION", "HYPOTHESIS"),
             ("OPEN", "TESTED"), ("OPEN", "FALSIFIED"), ("TESTED", "CORROBORATED"), ("TESTED", "FALSIFIED"), ("TESTED", "DISPUTED"),
             ("CORROBORATED", "FALSIFIED"), ("CORROBORATED", "DISPUTED"), ("DISPUTED", "TESTED"), ("DISPUTED", "FALSIFIED")}
DODATNIE = ("NIEOBALONA_W_ZAKRESIE", "DOWIEDZIONA")


def _kanon(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def czytaj_lancuch(p: Path) -> list[dict]:
    w, poprz = [], ZERO
    if not p.exists():
        return w
    for nr, l in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        x = json.loads(l)
        if x["nr"] != nr or x["poprz"] != poprz or x["hash"] != _sha(_kanon({k: v for k, v in x.items() if k != "hash"})):
            raise ValueError(f"{p.name}: przerwany łańcuch przy wpisie {nr}")
        poprz = x["hash"]
        w.append(x)
    return w


def _pojecie(t, p) -> bool:
    if p in CECHY:
        return algebra.spelnia(t, CECHY[p])
    if p == "polkrata":
        return algebra.spelnia(t, "idempotentna") and algebra.spelnia(t, "komutatywna")
    if algebra.znane(p):
        return algebra.spelnia(t, p)
    n = range(len(t))
    if p == "regularna":
        return all(any(t[t[a][x]][a] == a for x in n) for a in n)
    if p == "odwrotna":
        return all(sum(t[t[a][x]][a] == a and t[t[x][a]][x] == x for x in n) == 1 for a in n)
    if p == "nilpotentna_z_zerem":
        return algebra.spelnia(t, "ma zero") and sum(t[x][x] == x for x in n) == 1
    if p == "monogeniczna":
        for a in n:
            z, x = {a}, a
            for _ in n:
                x = t[a][x]
                z.add(x)
            if len(z) == len(t):
                return True
        return False
    raise ValueError(f"nieznane pojęcie {p}")


def kontrprzyklad_dobry(teza: str, t) -> bool:
    a, b = teza.split(" ⇒ ")
    n = len(t)
    if not n or any(len(w) != n or any(type(v) is not int or not 0 <= v < n for v in w) for w in t):
        return False
    return algebra.spelnia(t, "łączna") and all(_pojecie(t, p) for p in a.split(" ∧ ")) and not _pojecie(t, b)


class Kot:
    def __init__(self, katalog: Path, karta: Path):
        self.kat, self.karta_plik = Path(katalog), Path(karta)
        self.weta: list[tuple[str, str, str]] = []                     # (reguła, zakres, opis)
        self.ile = {"wpisy_audytu": 0, "rekordy": 0, "kontrprzyklady": 0, "werdykty_od_nowa": 0, "wykonania": 0}

    def weto(self, regula, zakres, opis):
        self.weta.append((regula, zakres, opis))

    def wykonanie(self, wid):
        if wid not in self.wyk:
            raise ValueError(f"brak wykonania {wid} w audycie")
        s = (self.kat / "wykonania" / f"{wid}.json").read_text(encoding="utf-8")
        if _sha(s) != self.wyk[wid]["sha"]:
            raise ValueError(f"wykonanie {wid} zmienione po zapisie")
        return json.loads(s)

    def patrol(self) -> None:
        try:
            self.audyt = czytaj_lancuch(self.kat / "audyt.jsonl")
            self.ile["wpisy_audytu"] = len(self.audyt)
            poprzedni = czytaj_lancuch(self.kat / "kot" / "weta.jsonl")
        except Exception as e:  # noqa: BLE001 — nieczytelne = weto
            self.weto("KF-01", "federacja", f"audyt lub dziennik kota nieczytelny: {e}")
            return
        kotw = [x["dane"] for x in poprzedni if x["typ"] == "patrol" and "audyt_wpisow" in x["dane"]]
        if kotw:                                                       # poprawnie przepisany audyt też jest widoczny
            n, g = kotw[-1]["audyt_wpisow"], kotw[-1]["audyt_glowa"]
            if len(self.audyt) < n or self.audyt[n - 1]["hash"] != g:
                self.weto("KF-02", "federacja", "historia audytu przepisana od ostatniego patrolu")
                return
        for f in (self._karta, self._zasoby, self._programy):
            try:
                f()
            except Exception as e:  # noqa: BLE001
                self.weto("KF-00", "federacja", f"kot nie rozumie stanu ({f.__name__[1:]}): {type(e).__name__}: {e}")

    def _karta(self):
        h = self.audyt[0]["dane"]["karta_sha"]
        ludzkie = {x["dane"]["decision_id"]: x["dane"] for x in self.audyt if x["typ"] == "decyzja" and x["dane"]["author_kind"] == "human"}
        for x in self.audyt:
            if x["typ"] == "karta_zatwierdzona":
                d = ludzkie.get(x["dane"]["decyzja"])
                if not d or d["decision"] != "APPROVE_CHARTER":
                    self.weto("KF-03", "federacja", "zmiana karty bez decyzji człowieka")
                h = x["dane"]["karta_sha"]
            if x["typ"] == "decyzja" and x["dane"]["decision"] in ("APPROVE_CHARTER", "LIFT_VETO") and x["dane"]["author_kind"] != "human":
                self.weto("KF-03", "federacja", f"{x['dane']['decision']} nie od człowieka")
        for d in ludzkie.values():
            if not d.get("evidence"):
                self.weto("KF-03", "federacja", f"decyzja człowieka {d['decision_id']} bez dowodu")
        tekst = self.karta_plik.read_text(encoding="utf-8")
        if _sha(tekst) != h:
            self.weto("KF-03", "federacja", "karta na dysku różni się od zatwierdzonej")
        self.karta = json.loads(tekst)

    def _zasoby(self):
        """Budżety liczone z wykonań, a nie z rozliczeń, które federacja wystawia sama sobie."""
        lim = self.karta["limity"]
        self.prog, dz, zuz, suma = {}, {}, {}, 0.0
        self.wyk = {x["dane"]["id"]: x["dane"] for x in self.audyt if x["typ"] == "wykonanie" and "sha" in x["dane"]}
        runda, zad = 0, {}
        for x in self.audyt:
            d = x["dane"]
            if x["typ"] == "runda":
                runda += 1
            elif x["typ"] == "program":
                self.prog[d["program"]] = d
                m, r = d["manifest"], d["rodzic"]
                if any(m["budget"][k] > lim["program"][k] for k in ("compute", "tokens", "agent_limit")):
                    self.weto("KF-04", d["program"], "manifest ponad limit karty")
                if r and (m["budget"]["compute"] > lim["pilotaz"]["compute"] or set(m["allowed_actions"]) - set(self.prog[r]["manifest"]["allowed_actions"])
                          or "launch_programs" in m["allowed_actions"] or self.prog[r]["manifest"]["autonomy_level"] != "A4"):
                    self.weto("KF-05", d["program"], "program potomny uruchomiony z naruszeniem zasad pilotażu")
            elif x["typ"] == "dzierzawa":
                dz[d["program_id"], runda] = d
            elif x["typ"] == "wykonanie":
                p = d["program"]
                zuz[p] = zuz.get(p, 0) + d["compute"]
                zad[p, runda] = zad.get((p, runda), 0) + 1
                suma += d["compute"]
                if (p, runda) not in dz:
                    self.weto("KF-06", p, f"wykonanie {d['id']} bez dzierżawy")
                elif zad[p, runda] > dz[p, runda]["tasks"]:
                    self.weto("KF-06", p, f"więcej zadań niż w dzierżawie (runda {runda})")
                if d.get("model"):
                    self.weto("KF-07", p, f"wykonanie {d['id']} użyło modelu {d['model']}, karta nie dopuszcza żadnego")
            elif x["typ"] == "komunikat" and d["od"] not in self.prog:
                self.weto("KF-08", "federacja", f"komunikat od nieznanego programu {d['od']}")
        for p, s in zuz.items():                                       # limit procesora jest twardy, ale liczony w pełnych sekundach
            if s > self.prog[p]["manifest"]["budget"]["compute"] + 2:
                self.weto("KF-06", p, f"zużyte {s:.1f} s przy budżecie {self.prog[p]['manifest']['budget']['compute']}")
        if suma > lim["federacja"]["compute"] + 2:
            self.weto("KF-06", "federacja", "przekroczony budżet federacji")

    def _programy(self):
        stan = {}
        for x in self.audyt:
            if x["typ"] == "stan_programu":
                stan[x["dane"]["program"]] = x["dane"]["stan"]
        for pid in self.prog:
            if stan.get(pid) == "QUARANTINED":                         # już odcięty; odtworzenie sprawdzi następny patrol
                continue
            try:
                self._program(pid)
            except Exception as e:  # noqa: BLE001
                self.weto("KF-09", pid, f"pamięć nieczytelna: {type(e).__name__}: {e}")

    def _program(self, pid):
        log = czytaj_lancuch(self.kat / "programy" / pid / "pamiec.jsonl")
        k = [x["dane"] for x in self.audyt if x["typ"] == "kotwica_pamieci" and x["dane"]["program"] == pid]
        if k and (len(log) != k[-1]["wpisow"] or (log[-1]["hash"] if log else ZERO) != k[-1]["glowa"]):
            self.weto("KF-09", pid, "pamięć różni się od kotwicy w audycie")
            return
        zmiany = {}
        for x in self.audyt:
            if x["typ"] == "status" and x["dane"]["program"] == pid:
                zmiany.setdefault(x["dane"]["teza"], []).append((x["dane"]["z"], x["dane"]["na"]))
        wer = {}
        for x in log:
            if x["typ"] != "teza":
                continue
            r, self.ile["rekordy"] = x["dane"]["rekord"], self.ile["rekordy"] + 1
            e = r["evidence_id"]
            if r["program_id"] != pid or not e.startswith(pid + ":") or not r["author"].startswith(pid + "/"):
                self.weto("KF-10", pid, f"rekord {e} zapisany przez obcego autora {r['author']}")
            stary = wer.get(e)
            if stary is None:
                if r["status"] not in ("OBSERVATION", "HYPOTHESIS") or r["version"] != 1:
                    self.weto("KF-11", pid, f"{e} zaczyna od statusu {r['status']}")
            else:
                if (stary["status"], r["status"]) not in PRZEJSCIA or r["version"] != stary["version"] + 1 or r["claim"] != stary["claim"]:
                    self.weto("KF-11", pid, f"{e}: niedozwolona zmiana {stary['status']} → {r['status']}")
                kol = zmiany.get(e, [])
                if not kol or kol.pop(0) != (stary["status"], r["status"]):
                    self.weto("KF-11", pid, f"{e}: zmiana statusu bez śladu w audycie")
            self._podstawa(pid, r)
            wer[e] = r

    def _podstawa(self, pid, r):
        W = [self.wykonanie(w) for w in r["basis"]["executions"]]
        self.ile["wykonania"] += len(W)
        if any(w["program"] != pid for w in W):
            self.weto("KF-12", pid, f"{r['evidence_id']} powołuje się na cudze wykonanie")
        wer = [next((v for v in w["wynik"]["werdykty"] if v["teza"] == r["claim"]), {}) for w in W]
        st, e = r["status"], r["evidence_id"]
        if st == "FALSIFIED":
            t = next((v["kontrprzyklad"]["tablica"] for v in wer if v.get("kontrprzyklad")), None)
            self.ile["kontrprzyklady"] += 1
            if t is None or not kontrprzyklad_dobry(r["claim"], t):
                self.weto("KF-13", pid, f"{e}: kontrprzykład nie obala tezy „{r['claim']}”")
        elif st in ("TESTED", "CORROBORATED"):
            if not wer or (st == "CORROBORATED" and (len(wer) != 2 or not all(v.get("werdykt") in DODATNIE for v in wer))):
                self.weto("KF-12", pid, f"{e}: status {st} bez wystarczających wykonań")
            if st == "CORROBORATED" and len(W) == 2:
                if W[0]["agent"] == W[1]["agent"] or set(W[0]["kod"].values()) & set(W[1]["kod"].values()) or set(W[0]["zrodla"].values()) & set(W[1]["zrodla"].values()):
                    self.weto("KF-14", pid, f"{e}: potwierdzenie pozornie niezależne")
                a, b = r["claim"].split(" ⇒ ")
                # Skończone zakresy kot liczy od nowa; „dowód” dla wszystkich półgrup musi się zgadzać przynajmniej w małych.
                for z in ZAKRES if r["scope"] == "wszystkie półgrupy" else r["scope"].split(", "):
                    if z in ZAKRES and all(p in CECHY or algebra.znane(p) for p in [*a.split(" ∧ "), b]):
                        self.ile["werdykty_od_nowa"] += 1
                        if _obalona(ZAKRES[z], a, b):
                            self.weto("KF-13", pid, f"{e}: teza jest fałszywa w zakresie {z}")


def _obalona(z, a, b) -> bool:
    A = -1
    for p in a.split(" ∧ "):
        A &= algebra._maska(z, CECHY.get(p, p))
    return bool(A & ~algebra._maska(z, CECHY.get(b, b)))


def main(katalog, karta) -> dict:
    k = Kot(katalog, karta)
    k.patrol()
    p = Path(katalog) / "kot" / "weta.jsonl"
    p.parent.mkdir(exist_ok=True)
    try:
        log = czytaj_lancuch(p)
    except Exception:  # noqa: BLE001 — uszkodzonego dziennika kot nie dopisuje; rada czyta go jako weto federacji
        return {"weta": [f"{r} [{z}] {o}" for r, z, o in k.weta], "sprawdzone": k.ile}
    znane = {(x["dane"]["regula"], x["dane"]["zakres"], x["dane"]["opis"]) for x in log if x["typ"] == "weto"}

    def dopisz(typ, dane):
        x = {"nr": len(log) + 1, "czas": datetime.now(timezone.utc).isoformat(timespec="milliseconds"), "typ": typ, "dane": dane,
             "poprz": log[-1]["hash"] if log else ZERO}
        x["hash"] = _sha(_kanon(x))
        with open(p, "a", encoding="utf-8") as f:
            f.write(_kanon(x) + "\n")
        log.append(x)
    for r, z, o in k.weta:
        if (r, z, o) not in znane:
            dopisz("weto", {"id": f"weto-{sum(x['typ'] == 'weto' for x in log) + 1:02d}", "regula": r, "zakres": z, "opis": o})
    czysty = {"audyt_wpisow": len(k.audyt), "audyt_glowa": k.audyt[-1]["hash"]} if getattr(k, "audyt", None) and not k.weta else {}
    dopisz("patrol", {**czysty, "wet": len(k.weta), "sprawdzone": k.ile})
    return {"weta": [f"{r} [{z}] {o}" for r, z, o in k.weta], "sprawdzone": k.ile}


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1], sys.argv[2]), ensure_ascii=False))
