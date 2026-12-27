"""Kot federacji: niezależny audyt wszystkich programów. Czyta pliki, liczy od nowa i może powiedzieć tylko „przestań”.

    python -m federacja.kot_federacji KATALOG KARTA

Nie importuje niczego z federacji (poza własnym `certyfikat.py`), rdzenia ani Praxis; tezy liczy algebrą nocnego kota (`kot/algebra.py`), trzecim zapisem tych samych
pojęć. Weto ma zasięg jednego programu albo całej federacji i zdejmuje je wyłącznie człowiek. Czego kot nie rozumie, tego nie przepuszcza.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

from kot import algebra

from . import certyfikat                                               # część kota, nie federacji

ZERO = "0" * 64
ZAKRES = {"S1": "S1", "S2": "S2", "S3": "3", "S4": "4L", "S5": "S5", "G5": "G5", "G6": "G6"}
CECHY = {"przemienna": "komutatywna", "pasmo": "idempotentna", "ma_jedynke": "ma neutralny", "ma_zero": "ma zero",
         "lewo_skracalna": "lewo-skracalna", "prawo_skracalna": "prawo-skracalna", "jest_grupa": "quasigrupa"}
CZEKA = "PENDING_INDEPENDENT_VERIFICATION"
PRZEJSCIA = {("HYPOTHESIS", "TESTED"), ("HYPOTHESIS", "FALSIFIED"), ("HYPOTHESIS", "OPEN"), ("HYPOTHESIS", "DISPUTED"), ("OBSERVATION", "HYPOTHESIS"),
             ("OPEN", "TESTED"), ("OPEN", "FALSIFIED"), ("TESTED", CZEKA), (CZEKA, "CORROBORATED"), (CZEKA, "FALSIFIED"),
             (CZEKA, "DISPUTED"), ("TESTED", "FALSIFIED"), ("TESTED", "DISPUTED"),
             ("CORROBORATED", "FALSIFIED"), ("CORROBORATED", "DISPUTED"), ("DISPUTED", "TESTED"), ("DISPUTED", "FALSIFIED")}
STANY = {                                                              # (stan przed, stan po): decyzje, które mogą to zmienić
    ("ACTIVE", "PAUSED"): {"PAUSE"}, ("PILOT", "PAUSED"): {"PAUSE"}, ("PILOT", "ACTIVE"): {"CONTINUE", "RESUME"}, ("PILOT", "TERMINATED"): {"TERMINATE"},
    ("ACTIVE", "QUARANTINED"): {"QUARANTINE"}, ("PILOT", "QUARANTINED"): {"QUARANTINE"},
    ("QUARANTINED", "ACTIVE"): {"RESTORE", "RESUME"}, ("QUARANTINED", "PILOT"): {"RESTORE"}, ("ACTIVE", "ACTIVE"): {"RESUME"},
    ("PAUSED", "QUARANTINED"): {"QUARANTINE"}, ("QUARANTINED", "PAUSED"): {"RESTORE"}, ("TERMINATED", "QUARANTINED"): {"QUARANTINE"},
    ("QUARANTINED", "TERMINATED"): {"RESTORE"}, ("DORMANT", "QUARANTINED"): {"QUARANTINE"}, ("QUARANTINED", "DORMANT"): {"RESTORE"},
    ("PAUSED", "ACTIVE"): {"RESUME"}, ("DORMANT", "ACTIVE"): {"RESUME"}, ("TERMINATED", "ACTIVE"): {"RESUME"}}
POZIOMY = ("A0", "A1", "A2", "A3", "A4")
LITERAL = re.compile(r"([0-9])·([0-9])=([0-9])")
ZNANY_ZAKRES = re.compile(r"S[1-5]|G(?:[1-9]|1[0-5])|wszystkie półgrupy|jedna półgrupa rzędu [1-9][0-9]?")
RZAD5_SHA = "58c6ff700ed72f770de230ba45c1fb8b05b33880c02377e6eee7df7f27c6fea7"
DODATNIE = ("NIEOBALONA_W_ZAKRESIE", "DOWIEDZIONA")


def _kanon(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def czytaj_lancuch(p: Path, ile: int | None = None) -> list[dict]:
    """Cały łańcuch albo jego pierwsze `ile` wpisów (ogon może być urwany przez przerwaną rundę)."""
    w, poprz = [], ZERO
    if not p.exists():
        return w
    wiersze = p.read_bytes().split(b"\n")                              # tylko \n: inne znaki końca wiersza mogą stać w treści
    if ile is None and wiersze[-1]:
        raise ValueError(f"{p.name}: urwany ostatni wpis")
    for nr, l in enumerate(wiersze[:-1][:ile], 1):
        x = json.loads(l)
        if x["nr"] != nr or x["poprz"] != poprz or x["hash"] != _sha(_kanon({k: v for k, v in x.items() if k != "hash"})):
            raise ValueError(f"{p.name}: przerwany łańcuch przy wpisie {nr}")
        poprz = x["hash"]
        w.append(x)
    return w


def _literal(p: str):
    m = LITERAL.fullmatch(p)
    return tuple(map(int, m.groups())) if m else None


def _pojecia(teza: str) -> list[str]:
    a, b = teza.split(" ⇒ ")
    return [*a.split(" ∧ "), b]


def _dotyczy(teza: str, n: int) -> bool:
    return all(max(x) < n for x in map(_literal, _pojecia(teza)) if x)


def _pojecie(t, p) -> bool:
    x = _literal(p)
    if x:
        return t[x[0]][x[1]] == x[2]
    if p in CECHY:
        return algebra.spelnia(t, CECHY[p])
    if p == "polkrata":
        return algebra.spelnia(t, "idempotentna") and algebra.spelnia(t, "komutatywna")
    if p in algebra.POJECIA:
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
    if not n or any(len(w) != n or any(type(v) is not int or not 0 <= v < n for v in w) for w in t) or not _dotyczy(teza, n):
        return False
    return algebra.spelnia(t, "łączna") and all(_pojecie(t, p) for p in a.split(" ∧ ")) and not _pojecie(t, b)


class ZleWykonanie(ValueError):
    pass


class Kot:
    def __init__(self, katalog: Path, karta: Path):
        self.kat, self.karta_plik = Path(katalog), Path(karta)
        self.kotwica_ok, self.wyk, self.rekordy = False, {}, {}
        self.czytelne, self.ref, self.zdjete, self.czyste = set(), [], set(), set()
        self.weta: list[tuple[str, str, str]] = []                     # (reguła, zakres, opis)
        self.ile = {"wpisy_audytu": 0, "rekordy": 0, "kontrprzyklady": 0, "werdykty_od_nowa": 0, "wykonania": 0, "certyfikaty": 0}

    def weto(self, regula, zakres, opis):
        self.weta.append((regula, zakres, opis))

    def wykonanie(self, wid):
        if wid not in self.wyk:
            raise ZleWykonanie(f"brak wykonania {wid} w audycie")
        try:
            s = (self.kat / "wykonania" / f"{wid}.json").read_bytes().decode("utf-8")
        except (OSError, ValueError) as e:
            raise ZleWykonanie(f"wykonanie {wid} nieczytelne: {type(e).__name__}") from None
        if _sha(s) != self.wyk[wid]["sha"]:
            raise ZleWykonanie(f"wykonanie {wid} zmienione po zapisie: {_sha(s)[:16]}")
        return json.loads(s)                                           # bez zapamiętywania: wszystkie naraz mogłyby nie zmieścić się w pamięci

    def patrol(self) -> None:
        try:
            self.audyt = czytaj_lancuch(self.kat / "audyt.jsonl")
            self.ile["wpisy_audytu"] = len(self.audyt)
            poprzedni = czytaj_lancuch(self.kat / "kot" / "weta.jsonl")
        except Exception as e:  # noqa: BLE001 — nieczytelne = weto, przy każdym patrolu od nowa
            self.weto("KF-01", "federacja", f"audyt lub dziennik kota nieczytelny: {type(e).__name__}: {str(e)[:200]} [{self._odcisk()}]")
            return
        od = max((x["nr"] for x in self.audyt if x["typ"] == "dziennik_odlozony"), default=0)
        for x in self.audyt:                                           # dziennik kota porównany z każdym patrolem zapisanym w audycie
            d = x["dane"]
            if x["typ"] == "patrol" and d["ok"] and x["nr"] > od and (len(poprzedni) < d["wpisow"] or poprzedni[d["wpisow"] - 1]["hash"] != d["glowa"]):
                self.weto("KF-02", "federacja", f"dziennik kota nie zgadza się z patrolem z wpisu {x['nr']}")
                break
            if x["typ"] == "patrol" and d["ok"] and x["nr"] > od and poprzedni[d["wpisow"] - 1]["dane"].get("potwierdzone") != d["potwierdzone"]:
                self.weto("KF-02", "federacja", f"wpis {x['nr']}: rada zapisała inne potwierdzenia, niż wydał kot")
        zdjete = {x["dane"]["subject"] for x in self.audyt if x["typ"] == "decyzja" and x["dane"]["decision"] == "LIFT_VETO" and x["dane"]["author_kind"] == "human"}
        zdjete = {x["dane"]["opis"] for x in poprzedni if x["typ"] == "weto" and x["dane"]["id"] in zdjete}
        self.zdjete = zdjete
        kotw = [x["dane"] for x in poprzedni if x["typ"] == "patrol" and "audyt_wpisow" in x["dane"]]
        if kotw:                                                       # poprawnie przepisany audyt też jest widoczny
            n, g = kotw[-1]["audyt_wpisow"], kotw[-1]["audyt_glowa"]
            jest = self.audyt[n - 1]["hash"] if len(self.audyt) >= n else "brak"
            if jest != g:                                              # opis wskazuje tę jedną zmianę: zdjęte weto nie wycisza następnej
                opis = f"historia audytu przepisana od ostatniego patrolu: wpis {n} miał hash {g[:16]}, ma {jest[:16]}"
                if opis not in zdjete:
                    self.weto("KF-02", "federacja", opis)
        self.kotwica_ok = True
        for f in (self._karta, self._zasoby, self._decyzje, self._programy, self._indeks):
            try:
                f()
            except Exception as e:  # noqa: BLE001
                self.weto("KF-00", "federacja", f"kot nie rozumie stanu ({f.__name__[1:]}): {type(e).__name__}: {e} [{self._odcisk()}]")

    def _odcisk(self) -> str:
        h = hashlib.sha256()
        for p in (self.kat / "audyt.jsonl", self.kat / "kot" / "weta.jsonl"):
            h.update(p.read_bytes() if p.exists() else b"-")
        return h.hexdigest()[:16]

    def _decyzje(self):
        """Każda rejestracja i zmiana stanu programu musi mieć swoją decyzję, a STOP człowieka obowiązuje do RESUME_ALL."""
        dec, uzyte, stan, stop, zdrowie, przed = {}, set(), {}, set(), None, {}
        srod = self.audyt[0]["dane"]["srodowisko"]
        lud = {x["dane"]["decision_id"]: x["dane"]["decision"] for x in self.audyt if x["typ"] == "decyzja" and x["dane"]["author_kind"] == "human"}
        for x in self.audyt:
            if x["typ"] == "dziennik_odlozony" and lud.get(x["dane"]["decyzja"]) != "LIFT_VETO":
                self.weto("KF-03", "federacja", f"wpis {x['nr']}: dziennik kota odłożony bez decyzji człowieka")
        maks = self.karta["srodowiska"][self.audyt[0]["dane"]["srodowisko"]]["autonomia_maks"]
        for x in self.audyt:
            d = x["dane"]
            if x["typ"] == "decyzja":
                if d["decision_id"] in dec:
                    self.weto("KF-03", "federacja", f"dwie decyzje o numerze {d['decision_id']}")
                dec[d["decision_id"]] = d
                if d["author_kind"] == "human" and d["decision"] in ("STOP", "RESUME_ALL"):
                    (stop.add if d["decision"] == "STOP" else stop.discard)(d["subject"])
            elif x["typ"] == "zdrowie":
                zdrowie = d["stan"]
            elif x["typ"] == "patrol":                                 # ocena jest ważna na jedną rundę
                zdrowie = None
            elif x["typ"] in ("program", "stan_programu"):
                p, n = d["program"], d["decyzja"]
                if x["typ"] == "program" and d["rodzic"] and zdrowie != "HEALTHY":
                    self.weto("KF-18", p, f"wpis {x['nr']}: nowy program uruchomiony w stanie federacji {zdrowie}")
                z = dec.get(n, {})
                if n in uzyte or z.get("subject") != p:
                    self.weto("KF-03", p, f"wpis {x['nr']}: zmiana programu bez własnej decyzji")
                uzyte.add(n)
                if x["typ"] == "program":
                    m, karta = d["manifest"], self.karta_w(x["nr"])
                    maks = karta["srodowiska"][srod]["autonomia_maks"]
                    if p in ("federacja", "rada", "karta", "kot"):
                        self.weto("KF-04", "federacja", f"program o nazwie zastrzeżonej: {p}")
                    if p in stan or z.get("decision") != "LAUNCH":
                        self.weto("KF-04", p, f"wpis {x['nr']}: rejestracja ponowna albo bez decyzji LAUNCH")
                    ponad = set(m["allowed_actions"]) - {a for k in POZIOMY[:POZIOMY.index(m["autonomy_level"]) + 1] for a in karta["autonomia"][k]}
                    if ponad or POZIOMY.index(m["autonomy_level"]) > POZIOMY.index(maks):
                        self.weto("KF-04", p, f"uprawnienia ponad poziom autonomii: {sorted(ponad) or m['autonomy_level']}")
                    if d["stan"] != ("DORMANT" if m.get("dormant_until") else "PILOT" if d["rodzic"] else "ACTIVE"):
                        self.weto("KF-04", p, f"program zaczyna w stanie {d['stan']}")
                elif z.get("decision") not in STANY.get((stan.get(p), d["stan"]), ()) or (z.get("decision") == "RESUME") != (z.get("author_kind") == "human"):
                    self.weto("KF-03", p, f"wpis {x['nr']}: przejście {stan.get(p)} → {d['stan']} na podstawie {z.get('decision')}")
                if x["typ"] == "stan_programu" and z.get("decision") == "RESTORE" and d["stan"] != przed.get(p):
                    self.weto("KF-03", p, f"wpis {x['nr']}: odtworzenie zmieniło stan programu z {przed.get(p)} na {d['stan']}")
                if d["stan"] == "QUARANTINED":
                    przed[p] = stan.get(p)
                stan[p] = d["stan"]
            elif x["typ"] == "dzierzawa" and stop & {"federacja", d["program_id"]}:
                self.weto("KF-16", d["program_id"], f"wpis {x['nr']}: praca mimo zatrzymania przez człowieka")
            elif x["typ"] == "dzierzawa" and zdrowie not in ("HEALTHY", "DEGRADED"):
                self.weto("KF-18", "federacja", f"wpis {x['nr']}: praca bez oceny monitora albo wbrew niej ({zdrowie})")
            elif x["typ"] == "dzierzawa" and stan.get(d["program_id"]) not in ("ACTIVE", "PILOT"):
                self.weto("KF-16", d["program_id"], f"wpis {x['nr']}: dzierżawa dla programu w stanie {stan.get(d['program_id'])}")

    def _indeks(self):
        """Wspólny indeks odtworzony z pamięci własnym kodem; programy, których kot nie odczytał, mają już swoje weto."""
        p = self.kat / "indeks.json"
        if not p.exists():
            if any(x["typ"] == "runda" for x in self.audyt):
                self.weto("KF-15", "federacja", "brak wspólnego indeksu")
            return
        jest, r = json.loads(p.read_text(encoding="utf-8")), self.rekordy
        zdrowe = {x["program_id"] for x in r.values()} | self.czytelne
        tez = {t["evidence_id"]: t for t in jest["twierdzenia"] if t["program_id"] in zdrowe}
        ma = {e: {**{k: x[k] for k in ("evidence_id", "program_id", "claim", "status", "scope", "version", "links")},
                  "podstawa": x["basis"]["kind"], "sha": _sha(_kanon(x))} for e, x in r.items()}
        teza = {}
        for e, x in r.items():
            teza.setdefault(x["claim"], set()).add((e, x["status"], x["scope"]))
        sporne = {c: t for c, t in teza.items() if {"FALSIFIED"} < {s for _, s, _ in t} & {"FALSIFIED", "TESTED", CZEKA, "CORROBORATED"}}
        kon = {k["claim"]: {tuple(x) for x in k["rekordy"] if x[0].split(":")[0] in zdrowe} for k in jest["konflikty"]}
        ref = sorted(_kanon(x) for x in jest["referencje"] if x["program"] in zdrowe)
        nadmiar = zdrowe >= set(self.prog) and set(kon) != set(sporne)
        if tez != ma or nadmiar or any(kon.get(c) != t for c, t in sporne.items()) or ref != sorted(self.ref):
            self.weto("KF-15", "federacja", f"wspólny indeks nie zgadza się z pamięciami programów [{_sha(_kanon(jest))[:16]}]")

    def _karta(self):
        h = self.audyt[0]["dane"]["karta_sha"]
        self.karty = []                                                # (od wpisu, karta): program ocenia się według karty z chwili zdarzenia
        for x in self.audyt:
            if x["typ"] in ("poczatek", "karta_zatwierdzona"):
                if _sha(x["dane"]["karta_tekst"]) != x["dane"]["karta_sha"]:
                    self.weto("KF-03", "federacja", f"wpis {x['nr']}: tekst karty nie zgadza się z hashem")
                self.karty.append((x["nr"], json.loads(x["dane"]["karta_tekst"])))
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

    def karta_w(self, nr: int) -> dict:
        return next(k for od, k in reversed(self.karty) if od <= nr)

    def _zasoby(self):
        """Budżety liczone z wykonań, a nie z rozliczeń, które federacja wystawia sama sobie."""
        stan, pula = {}, max(k["limity"]["federacja"]["compute"] for _, k in self.karty)
        self.prog, dz, zuz, suma = {}, {}, {}, 0.0
        self.wyk = {x["dane"]["id"]: x["dane"] for x in self.audyt if x["typ"] == "wykonanie" and "sha" in x["dane"]}
        runda, zad, cpu = 0, {}, {}
        for x in self.audyt:
            d = x["dane"]
            if x["typ"] == "runda":
                runda += 1
                self.ile["rund_bez_izolacji"] = self.ile.get("rund_bez_izolacji", 0) + (not d.get("izolacja"))
            elif x["typ"] == "program":
                m, r, lim = d["manifest"], d["rodzic"], self.karta_w(x["nr"])["limity"]
                zajete = sum(zuz.get(p, 0) if stan[p] == "TERMINATED" else y["manifest"]["budget"]["compute"] for p, y in self.prog.items())
                if sum(s != "TERMINATED" for s in stan.values()) >= lim["federacja"]["programy"] or zajete + m["budget"]["compute"] > lim["federacja"]["compute"]:
                    self.weto("KF-04", d["program"], "rejestracja ponad liczbę programów albo pulę federacji")
                self.prog[d["program"]], stan[d["program"]] = d, d["stan"]
                if any(m["budget"][k] > lim["program"][k] for k in ("compute", "tokens", "agent_limit")):
                    self.weto("KF-04", d["program"], "manifest ponad limit karty")
                if r and (m["budget"]["compute"] > lim["pilotaz"]["compute"] or set(m["allowed_actions"]) - set(self.prog[r]["manifest"]["allowed_actions"])
                          or "launch_programs" in m["allowed_actions"] or self.prog[r]["manifest"]["autonomy_level"] != "A4"):
                    self.weto("KF-05", d["program"], "program potomny uruchomiony z naruszeniem zasad pilotażu")
            elif x["typ"] == "stan_programu":
                stan[d["program"]] = d["stan"]
            elif x["typ"] == "dzierzawa":
                dz[d["program_id"], runda] = d
            elif x["typ"] == "wykonanie":
                p = d["program"]
                if not d["compute"] >= 0:
                    self.weto("KF-06", p, f"wykonanie {d['id']} z ujemnym zużyciem")
                cpu[p, runda] = cpu.get((p, runda), 0) + d["compute"]
                zuz[p] = zuz.get(p, 0) + d["compute"]
                zad[p, runda] = zad.get((p, runda), 0) + 1
                suma += d["compute"]
                if (p, runda) not in dz:
                    self.weto("KF-06", p, f"wykonanie {d['id']} bez dzierżawy")
                elif zad[p, runda] > dz[p, runda]["tasks"]:
                    self.weto("KF-06", p, f"więcej zadań niż w dzierżawie (runda {runda})")
                if d.get("model"):
                    self.weto("KF-07", p, f"wykonanie {d['id']} użyło modelu {d['model']}, karta nie dopuszcza żadnego")
            elif x["typ"] == "rozliczenie" and abs(d["compute"] - cpu.get((d["program"], runda), 0)) > 0.05:
                self.weto("KF-06", d["program"], f"rozliczenie rundy {runda} nie zgadza się z wykonaniami")
            elif x["typ"] == "komunikat" and d["od"] not in self.prog:
                self.weto("KF-08", "federacja", f"komunikat od nieznanego programu {d['od']}")
        for p, s in zuz.items():                                       # limit procesora jest twardy, ale liczony w pełnych sekundach
            if s > self.prog[p]["manifest"]["budget"]["compute"] + 2:
                self.weto("KF-06", p, f"zużyte {s:.1f} s przy budżecie {self.prog[p]['manifest']['budget']['compute']}")
        if suma > pula + 2:
            self.weto("KF-06", "federacja", "przekroczony budżet federacji")

    def _programy(self):
        stan, self.rekordy = {}, {}
        for w, d in self.wyk.items():                                  # także te, na które nikt się jeszcze nie powołał
            try:
                self.wykonanie(w)
            except ZleWykonanie as e:
                self.weto("KF-12", d["program"], str(e))
        for x in self.audyt:
            if x["typ"] == "stan_programu":
                stan[x["dane"]["program"]] = x["dane"]["stan"]
        for pid in self.prog:
            if stan.get(pid) == "QUARANTINED":                         # już odcięty; odtworzenie sprawdzi następny patrol
                continue
            try:
                self._program(pid)
            except ZleWykonanie as e:
                if ("KF-12", pid, str(e)) not in self.weta:
                    self.weto("KF-12", pid, str(e))
            except Exception as e:  # noqa: BLE001
                self.weto("KF-09", pid, f"pamięć nieczytelna: {type(e).__name__}: {e} [{self._odcisk()}]")

    def _program(self, pid):
        plik = self.kat / "programy" / pid / "pamiec.jsonl"
        kot, statusy, ile_przy_kotwicy, otwarta, potw = [], [], 0, False, {}
        for x in self.audyt:
            d = x["dane"]
            if x["typ"] == "kotwica_pamieci" and d["program"] == pid:
                kot.append(d)
                ile_przy_kotwicy, otwarta = len(statusy), False
            elif x["typ"] == "patrol" and d["ok"]:
                for e, s in d["potwierdzone"]:
                    potw.setdefault((e, s), x["nr"])
            elif x["typ"] in ("dzierzawa", "awans") and d["program_id"] == pid:
                otwarta = True
            elif x["typ"] == "status" and d["program"] == pid:
                statusy.append((d["teza"], (d["z"], d["na"], x["nr"])))
            elif x["typ"] == "decyzja" and d["decision"] == "RESTORE" and d["subject"] == pid:
                del statusy[ile_przy_kotwicy:]                         # odtworzona pamięć cofa zmiany sprzed odtworzenia
        if otwarta:                                                    # runda przerwana przed kotwicą: ogon oceni rada (kwarantanna)
            log = czytaj_lancuch(plik, kot[-1]["wpisow"] if kot else 0)
            del statusy[ile_przy_kotwicy:]
        else:
            log = czytaj_lancuch(plik)
        glowy = [ZERO, *(x["hash"] for x in log)]
        if (kot[-1]["wpisow"] if kot else 0) != len(log) or any(not 0 <= k["wpisow"] <= len(log) or glowy[k["wpisow"]] != k["glowa"] for k in kot) \
                or any(a["wpisow"] > b["wpisow"] for a, b in zip(kot, kot[1:])):
            self.weto("KF-09", pid, f"pamięć różni się od kotwic w audycie [{glowy[-1][:16]}]")
            return
        zmiany = {}
        for e, z in statusy:
            zmiany.setdefault(e, []).append(z)
        wer = {}
        for x in log:
            if x["typ"] != "teza":
                continue
            r, self.ile["rekordy"] = x["dane"]["rekord"], self.ile["rekordy"] + 1
            e, przed = r["evidence_id"], len(self.weta)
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
                z = kol.pop(0) if kol else None
                if r["status"] == "CORROBORATED" and (not z or potw.get((e, _sha(_kanon(stary))), z[2]) >= z[2] or any(r[k] != stary[k] for k in ("scope", "basis"))):
                    self.weto("KF-17", pid, f"{e}: CORROBORATED bez wcześniejszego potwierdzenia przez kota")
                if not z or z[:2] != (stary["status"], r["status"]):
                    self.weto("KF-11", pid, f"{e}: zmiana statusu bez śladu w audycie")
            try:
                self._podstawa(pid, r, stary)
            except Exception as b:  # noqa: BLE001 — jeden niezrozumiały rekord nie zasłania pozostałych; hash w opisie: zdjęcie weta dotyczy tylko jego
                opis = str(b) if isinstance(b, ZleWykonanie) else f"{e}: kot nie umie sprawdzić rekordu: {type(b).__name__}: {b} [{_sha(_kanon(r))[:16]}]"
                if ("KF-12", pid, opis) not in self.weta:
                    self.weto("KF-12", pid, opis)
            wer[e] = r
            (self.czyste.add if len(self.weta) == przed else self.czyste.discard)(e)
        if any(zmiany.values()):
            self.weto("KF-11", pid, f"audyt zna zmiany statusu, których nie ma w pamięci: {sorted(e for e, z in zmiany.items() if z)[:3]}")
        self.rekordy.update(wer)
        self.czytelne.add(pid)
        self.ref += [_kanon({"program": pid, **x["dane"]}) for x in log if x["typ"] == "referencja"]

    @staticmethod
    def _dowod(teza: str, v: dict) -> bool:
        try:
            return v.get("werdykt") == "DOWIEDZIONA" and certyfikat.dobry(teza, v["certyfikat"])
        except (KeyError, TypeError, ValueError, IndexError, AttributeError):
            return False

    def _podstawa(self, pid, r, stary):
        W = [self.wykonanie(w) for w in r["basis"]["executions"]]
        self.ile["wykonania"] += len(W)
        if any(w["program"] != pid for w in W):
            self.weto("KF-12", pid, f"{r['evidence_id']} powołuje się na cudze wykonanie")
        wer = [_werdykt(w, r["claim"]) for w in W]
        st, e = r["status"], r["evidence_id"]
        if st == "FALSIFIED":
            t = next((v["kontrprzyklad"]["tablica"] for v in wer if v.get("kontrprzyklad")), None)
            self.ile["kontrprzyklady"] += 1
            if t is None or not kontrprzyklad_dobry(r["claim"], t):
                self.weto("KF-13", pid, f"{e}: kontrprzykład nie obala tezy „{r['claim']}”")
        elif st in ("TESTED", CZEKA, "CORROBORATED"):
            if any(not ZNANY_ZAKRES.fullmatch(z) for z in r["scope"].split(", ")):
                self.weto("KF-12", pid, f"{e}: nieznany zakres „{r['scope']}”")
            odparta = st == "TESTED" and stary and stary["status"] == "DISPUTED" and wer and all(v.get("werdykt") == "KONTRPRZYKLAD_ODRZUCONY" for v in wer)
            if st == "TESTED" and not odparta and not (wer and all(v.get("werdykt") in DODATNIE for v in wer)):
                self.weto("KF-12", pid, f"{e}: TESTED na podstawie wykonania, które tezy nie potwierdza")
            if not wer or (st != "TESTED" and (len(wer) != 2 or not all(v.get("werdykt") in DODATNIE for v in wer))):
                self.weto("KF-12", pid, f"{e}: status {st} bez wystarczających wykonań")
            if st != "TESTED" and len(W) == 2:
                if W[0]["agent"] == W[1]["agent"] or set(W[0]["kod"].values()) & set(W[1]["kod"].values()) or set(W[0]["zrodla"].values()) & set(W[1]["zrodla"].values()) \
                        or W[0].get("rodzina") == W[1].get("rodzina"):
                    self.weto("KF-14", pid, f"{e}: potwierdzenie pozornie niezależne")
            # Skończone zakresy kot liczy od nowa; „dowód” dla wszystkich półgrup musi się zgadzać przynajmniej w małych.
            # Pojęcie, którego kot nie zna, daje wyjątek, czyli KF-12: czego nie rozumie, tego nie przepuszcza.
            zakresy = r["scope"].split(", ")
            if not odparta and (set(zakresy) <= {"S1", "G1", "jedna półgrupa rzędu 1"} or any(not set(zakresy) <= set(v.get("zakres", ())) for v in wer)):
                self.weto("KF-12", pid, f"{e}: zakres „{r['scope']}” szerszy niż w wykonaniach albo bez treści")
            for p in _pojecia(r["claim"]):
                _pojecie(((0,),), p) if not _literal(p) else None
            ogolna, literaly = r["scope"] == "wszystkie półgrupy", any(map(_literal, _pojecia(r["claim"])))
            if ogolna and not odparta:
                self.ile["certyfikaty"] += 1
                if not any(self._dowod(r["claim"], v) for v in wer):
                    self.weto("KF-13", pid, f"{e}: brak certyfikatu, który dowodzi tej tezy")
            if not ogolna and not odparta and any(z not in ZAKRES or (z == "S5" and literaly) for z in zakresy):
                self.weto("KF-12", pid, f"{e}: kot nie umie przeliczyć zakresu „{r['scope']}”, więc go nie przepuszcza")
            for z in ZAKRES if ogolna else zakresy:
                if z in ZAKRES and not (z == "S5" and literaly) and _dotyczy(r["claim"], int(z[1:])):
                    self.ile["werdykty_od_nowa"] += 1
                    if _obalona(ZAKRES[z], r["claim"]):
                        self.weto("KF-13", pid, f"{e}: teza jest fałszywa w zakresie {z}")
                    elif st != "TESTED" and r["scope"] != "wszystkie półgrupy" and not _modele(ZAKRES[z], r["claim"]):
                        self.weto("KF-12", pid, f"{e}: przesłanka nie ma modeli w zakresie {z}")


def _potwierdzone(k: Kot) -> list:
    """Rekordy czekające, które ten patrol przeliczył bez zastrzeżeń, w programach bez czynnego weta. Skrót wiąże potwierdzenie z dokładną treścią.
    Zdjęcie weta przez człowieka odblokowuje program, ale nie potwierdza rekordu, do którego kot nadal ma zastrzeżenie."""
    zle = {z for _, z, o in k.weta if o not in k.zdjete}
    return [] if "federacja" in zle else sorted([e, _sha(_kanon(r))] for e, r in k.rekordy.items() if r["status"] == CZEKA and e in k.czyste and r["program_id"] not in zle)


def _werdykt(w: dict, claim: str) -> dict:
    v = [v for v in w["wynik"]["werdykty"] if v["teza"] == claim]
    return next((x for x in v if x["werdykt"] == "OBALONA"), v[0] if v else {})


def _rzad5() -> tuple:
    """Wszystkie 1915 półgrup rzędu 5 z dokładnością do numeracji elementów. Pełność: ich numeracje dają razem 183 732 tablice (OEIS A023814; test)."""
    tekst = (Path(__file__).parent / "katalog" / "polgrupy5.txt").read_text(encoding="ascii")
    if _sha(tekst) != RZAD5_SHA:
        raise ValueError("lista półgrup rzędu 5 zmieniona")
    return tuple(tuple(tuple(map(int, w[i:i + 5])) for i in range(0, 25, 5)) for w in tekst.split())


@lru_cache(maxsize=None)
def _swiat(z: str):
    if z == "S5":
        return _rzad5()
    return algebra._polgrupy(int(z[1:])) if z in ("S1", "S2") else algebra.swiat(z)


@lru_cache(maxsize=None)
def _maska(z: str, p: str) -> int:
    return sum(1 << i for i, t in enumerate(_swiat(z)) if _pojecie(t, p))


def _obalona(z: str, teza: str) -> bool:
    return bool(_modele(z, teza) & ~_maska(z, _pojecia(teza)[-1]))


def _modele(z: str, teza: str) -> int:
    m = (1 << len(_swiat(z))) - 1
    for p in _pojecia(teza)[:-1]:
        m &= _maska(z, p)
    return m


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
    glowa = k.audyt[-1]["hash"][:8] if getattr(k, "audyt", None) else k._odcisk()[:8]
    for r, z, o in k.weta:
        if (r, z, o) not in znane:                                     # numer związany z audytem: po skasowaniu dziennika nie trafi w dawne zdjęcie
            dopisz("weto", {"id": f"weto-{sum(x['typ'] == 'weto' for x in log) + 1:02d}-{glowa}", "regula": r, "zakres": z, "opis": o})
    czysty = {"audyt_wpisow": len(k.audyt), "audyt_glowa": k.audyt[-1]["hash"]} if k.kotwica_ok else {}
    dopisz("patrol", {**czysty, "wet": len(k.weta), "potwierdzone": _potwierdzone(k), "sprawdzone": k.ile})
    return {"weta": [f"{r} [{z}] {o}" for r, z, o in k.weta], "sprawdzone": k.ile}


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1], sys.argv[2]), ensure_ascii=False))
