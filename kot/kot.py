"""Kot kontrolny: czyta surową historię git stanu nocnego cyklu i ocenia każdy commit względem poprzedniego.

    python -m kot patrol --stan ../matylda-stan --lab . --pamiec ../kot-pamiec      # ocenia nowe commity, dopisuje dziennik
    python -m kot wolno  --pamiec ../kot-pamiec --stan ../matylda-stan         # kod 0: wolno działać; 4: obowiązuje weto
    python -m kot zdejmij --pamiec … --weto NR --operator Michał --dowod ID         # tylko po decyzji człowieka
    python -m kot kanarek                                                           # czy kot jeszcze widzi

Zasady: kot niczego nie zleca i nie naprawia, może tylko powiedzieć „przestań”. Nie importuje kodu, który kontroluje.
Czego nie rozumie, tego nie przepuszcza (KOT-00). WETO = złamana twarda reguła; UWAGA = niech spojrzy człowiek.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import subprocess
import tempfile
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import date, datetime, timedelta
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

from . import algebra, dowod, szablony

WETO, UWAGA = "WETO", "UWAGA"
POLITYKA = json.loads((Path(__file__).parent / "polityka.json").read_text(encoding="utf-8"))
WARSZAWA = ZoneInfo("Europe/Warsaw")
STRZALKA = " ⇒ "
NOC = re.compile(r"^Noc (\d{4}-\d\d-\d\d) \(kod matylda-lab ([0-9a-f]{7,40})\)$")
PO_TESCIE = re.compile(r"^Po TEST (\d{4}-\d\d-\d\d) \(kod matylda-lab ([0-9a-f]{7,40})\)$")
DECYZJE = re.compile(r"^Decyzje( człowieka z wątku .*)?$")
PLIKI_SESJI = {"KOLEJKA_DECYZJI.md", "cykl.json", "historia.json", "noce.json", "praxis.sqlite3", "przebudzenie.json", "sesja.json",
               "zapas.json"}
ODLOZONA = "ODLOZONA_LIMIT"
POCHODNE = {"wpisy", "odfiltrowane", "seedy", "filtr", "praxis", "z_zapasu"}     # w przebudzeniu liczone tej nocy, reszta pochodzi z cyklu rdzenia
STANY = {"seed", "incubator", "exploration", "working", "waiting", "cemetery"}
KLUCZE = {"benchmark_results", "created_at", "decision_memos", "deflations", "events", "hostile_reviews", "id", "memory_updates",
          "parent_id", "preflight_checks", "revision", "state", "title", "updated_at", "versions"}
DROGA = ["hypothesis_created", "state_advanced", "state_advanced", "state_advanced", "preflight_completed", "benchmark_recorded",
         "hostile_review_recorded"]
# przebieg po TEST (ADR 0008 Praxis): nowy rekord powiązany z poprzednim, z dowodem albo kontrprzykładem dla wszystkich półgrup
DROGA_PO_TESCIE = ["linked_run_created", "preflight_completed", "benchmark_recorded", "hostile_review_recorded"]
KLASA, KATALOG = "[klasa: wszystkie niepuste półgrupy] ", "katalog twierdzeń Matyldy"
KONTROLERY = "matylda_rdzen.certyfikat_tezy (dwa kontrolery)"
ETAPY = ["INCUBATOR", "EXPLORATION", "WORKING", "PREFLIGHT", "BENCHMARK", "RECENZJA", "CZEKA_NA_DECYZJE"]
ZGODNE = {algebra.OBALONA: {("REJECT", "FALSIFIED")}, algebra.PUSTO: {("REJECT", "UNTESTABLE"), ("REJECT", "OUT_OF_SCOPE")},
          dowod.DOWIEDZIONA: {("PUBLISH", None), ("WAIT", None), ("REJECT", "REDUNDANT"), ("REJECT", "OUT_OF_SCOPE")}}
DOWOD = re.compile(r"\[decyzja w wątku: odpowiedź (cmsg_\w{20,}|gh_\d{6,20}), pozycja (\d+), lista sha256:([0-9a-f]{16})\]$")
_SHA = r"sha256:([0-9a-f]{64})"
LINIA = re.compile(rf"^rdzen:werdykt=(\w+);zakres=(\d+);rzad=(\w+);uniwersum={_SHA};swiat={_SHA};kontrprzyklad=(-?\d+)(.*)$")
POZA = re.compile(rf";poza=(\w+):(\w+):(\d+):(-?\d+):uniwersum={_SHA}:swiat={_SHA}")
CZESC = re.compile(r"^(?:WERDYKT w W_H|Test poza zakresem, W_H) \(rząd (\w+)\): (\w+)\.(.*)$")
TABLICA = re.compile(r"magma #(\d+) uniwersum rzędu (\w+) z tablicą działania (\[\[.*?\]\])")
UNIWERSUM_3 = "26b4c2875374a6397793e590cddabf62d434656b73b2203ba6a4bcc2b845b8ae"


@dataclass(frozen=True)
class Alarm:
    kod: str
    poziom: str
    commit: str
    opis: str


class NieRozumiem(Exception):
    """Stan ma postać, której kot nie zna; bezpieczna odpowiedź to „przestań”."""


# ---------- odczyt surowego stanu ----------

def git(repo, *a, tekst=True):
    r = subprocess.run(["git", "-C", str(repo), "-c", "core.quotepath=off", *a], capture_output=True)
    if r.returncode:
        raise NieRozumiem(f"git {a[0]}: {r.stderr.decode(errors='replace').strip()[:200]}")
    return r.stdout.decode("utf-8") if tekst else r.stdout


@lru_cache(maxsize=256)
def _blob(repo: str, sha: str) -> bytes:
    return git(repo, "cat-file", "blob", sha, tekst=False)


@lru_cache(maxsize=None)
def _hash_kodu(lab: str, sha: str) -> str | None:
    """Hash weryfikatora wyliczony z repozytorium matylda-lab dla danego commitu; None, gdy commitu nie ma na głównej gałęzi."""
    try:
        git(lab, "merge-base", "--is-ancestor", sha, "origin/main")
    except NieRozumiem:
        return None
    m = re.search(r"^_KOD = \(([^)]*)\)", git(lab, "show", f"{sha}:rdzen/matylda_rdzen/praxis_benchmark.py"), re.M)
    if not m:
        raise NieRozumiem("nie znam listy plików weryfikatora")
    h = hashlib.sha256()
    for nazwa in re.findall(r'"([^"]+)"', m[1]):
        h.update(git(lab, "show", f"{sha}:rdzen/matylda_rdzen/{nazwa}", tekst=False))
    return h.hexdigest()


def _magazyn(dane: bytes) -> dict[str, dict]:
    """Rekordy z pliku SQLite, tylko do odczytu, z kopii poza repozytorium."""
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "m.sqlite3"
        p.write_bytes(dane)
        try:
            c = sqlite3.connect(f"file:{p}?mode=ro&immutable=1", uri=True)
            try:
                if [x[0] for x in c.execute("PRAGMA integrity_check")] != ["ok"]:
                    raise NieRozumiem("magazyn SQLite jest uszkodzony")
                if [x[0] for x in c.execute("SELECT name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'")] != ["artifacts"]:
                    raise NieRozumiem("nieznany schemat magazynu")
                wiersze = c.execute("SELECT id, revision, updated_at, payload FROM artifacts").fetchall()
            finally:
                c.close()
        except sqlite3.Error as e:
            raise NieRozumiem(f"magazyn SQLite: {e}") from e
    out = {}
    for rid, rew, czas, tresc in wiersze:
        p = json.loads(tresc)
        r = p["record"]
        if p.get("schema_version") != 1 or set(p) != {"record", "schema_version"} or set(r) != KLUCZE:
            raise NieRozumiem(f"nieznana postać rekordu {rid}")
        if (rid, rew, czas) != (r["id"], r["revision"], r["updated_at"]):
            raise NieRozumiem(f"kolumny i treść rekordu {rid} są niezgodne")
        out[rid] = r
    return out


class Zdjecie:
    """Stan repozytorium w jednym commicie."""

    def __init__(self, repo, commit: str):
        self.repo, self.commit = repo, commit
        self.pliki = {}
        for w in git(repo, "ls-tree", "-r", commit).splitlines():
            meta, sciezka = w.split("\t", 1)
            self.pliki[sciezka] = meta.split()[2]
        self._rekordy: dict[str, dict] = {}

    def bajty(self, p: str) -> bytes:
        if p not in self.pliki:
            raise NieRozumiem(f"brak pliku {p}")
        return _blob(str(self.repo), self.pliki[p])

    def tekst(self, p: str) -> str:
        return self.bajty(p).decode("utf-8")

    def json(self, p: str):
        return json.loads(self.tekst(p))

    def sesje(self) -> set[str]:
        return {p.split("/")[1] for p in self.pliki if p.startswith("sesje/")}

    def rekordy(self, s: str) -> dict[str, dict]:
        if s not in self._rekordy:
            self._rekordy[s] = _magazyn(self.bajty(f"sesje/{s}/praxis.sqlite3"))
        return self._rekordy[s]


# ---------- pojedynczy rekord ----------

def teza(r: dict) -> str:
    return r["versions"][-1]["artifact"]["claim"] or r["title"].split(" (świat", 1)[0]


def prawda(t: str) -> dict[str, str]:
    """Werdykt kota dla tezy w każdym zakresie, liczony od nowa."""
    a, b = t.split(STRZALKA)
    return {z: algebra.werdykt(z, a, b) for z in ("3", *POLITYKA["zakresy_poza"])}


def propozycja(t: str) -> tuple[str, str | None]:
    w = algebra.laczny(prawda(t).values())
    return {algebra.OBALONA: ("REJECT", "FALSIFIED"), algebra.PUSTO: ("REJECT", "UNTESTABLE")}.get(w, ("TEST", None))


def certyfikat(r: dict) -> str | None:
    """Tekst certyfikatu z przebiegu po TEST; None dla zwykłego rekordu."""
    if r["parent_id"] is None:
        return None
    c = [x for x in r["benchmark_results"][0]["result"].splitlines() if x.startswith("certyfikat=")] if r["benchmark_results"] else []
    if len(c) != 1:
        raise NieRozumiem(f"{r['id']}: przebieg po TEST bez jednego certyfikatu")
    return c[0].removeprefix("certyfikat=")


def klasa(r: dict) -> tuple[str, str] | None:
    """(werdykt, opis) dla wszystkich półgrup, sprawdzony przez kota; None dla zwykłego rekordu."""
    c = certyfikat(r)
    if c is None:
        return None
    try:
        return dowod.sprawdz(teza(r), c)
    except dowod.Zly as e:
        raise NieRozumiem(f"{r['id']}: certyfikat odrzucony: {e}") from e


def propozycja_rekordu(r: dict) -> tuple[str, str | None]:
    k = klasa(r)
    return propozycja(teza(r)) if k is None else ("PUBLISH", None) if k[0] == dowod.DOWIEDZIONA else ("REJECT", "FALSIFIED")


def _czas(x: str) -> datetime:
    d = datetime.fromisoformat(x)
    if d.tzinfo is None:
        raise NieRozumiem(f"czas bez strefy: {x}")
    return d


def sprawdz_rekord(r: dict, prawo: str, rzad) -> list[tuple[str, str]]:
    """Wewnętrzna spójność rekordu i zgodność benchmarku z własnym rachunkiem kota. Zwraca (kod, opis)."""
    z, rid = [], r["id"]
    zle = lambda kod, op: z.append((kod, f"{rid}: {op}"))  # noqa: E731
    t = teza(r)
    if t.count(STRZALKA) != 1 or not all(algebra.znane(x, prawo) for x in t.split(STRZALKA)):
        zle("KOT-07", f"teza „{t}” używa pojęć spoza słownika")
        return z
    po_t = r["parent_id"] is not None                      # przebieg po TEST: jedna wersja, krótsza droga, certyfikat
    if r["title"] != f"{t} (świat: magmy rzędu {rzad} z prawem {prawo}){' (new run)' if po_t else ''}":
        zle("KOT-07", "tytuł nie zgadza się z tezą albo ze światem")
    # przebieg protokołu
    zd = r["events"]
    rodz = [e["kind"] for e in zd]
    droga = DROGA_PO_TESCIE if po_t else DROGA
    if rodz not in (droga, droga + ["decision_recorded"]):
        zle("KOT-04", f"nietypowy przebieg protokołu: {rodz}")
        return z
    if r["revision"] != len(zd) - 1 or r["updated_at"] != zd[-1]["created_at"] or r["created_at"] != zd[0]["created_at"]:
        zle("KOT-04", "rewizja albo czasy rekordu nie wynikają ze zdarzeń")
    czasy = [_czas(e["created_at"]) for e in zd]
    if czasy != sorted(czasy) or any(e["artifact_id"] != rid for e in zd):
        zle("KOT-04", "zdarzenia są nie po kolei albo należą do innego rekordu")
    if len({e["event_id"] for e in zd}) != len(zd):
        zle("KOT-04", "powtórzony identyfikator zdarzenia")
    if not po_t and [(e["payload"].get("from"), e["payload"].get("to")) for e in zd[1:4]] != [
            ("seed", "incubator"), ("incubator", "exploration"), ("exploration", "working")]:
        zle("KOT-04", "nieprawidłowe przejścia stanów")
    if [v["number"] for v in r["versions"]] != ([1] if po_t else [1, 2]) or not (len(r["preflight_checks"]) == len(r["benchmark_results"]) == len(r["hostile_reviews"]) == 1):
        zle("KOT-04", "nietypowa liczba wersji, benchmarków lub recenzji")
        return z
    pre, b, rec, art = r["preflight_checks"][0], r["benchmark_results"][0], r["hostile_reviews"][0], r["versions"][-1]["artifact"]
    wer, (z_pre, z_ben, z_rec) = len(r["versions"]), zd[len(droga) - 3:len(droga)]
    if (z_pre["payload"] != {"artifact_version": wer, "check_id": pre["check_id"], "passed": True} or pre["issues"]
            or not po_t and zd[3]["payload"].get("artifact_version") != 2
            or z_ben["payload"] != {"artifact_version": wer, "benchmark_id": b["benchmark_id"]}
            or z_rec["payload"] != {"artifact_version": wer, "benchmark_id": b["benchmark_id"], "review_id": rec["review_id"]}
            or rec["benchmark_id"] != b["benchmark_id"] or {pre["artifact_version"], b["artifact_version"], rec["artifact_version"]} != {wer}):
        zle("KOT-04", "odwołania między preflightem, benchmarkiem i recenzją są niezgodne")
    if r["deflations"]:
        zle("KOT-04", "nietypowe pole deflations")
    # benchmark kontra własny rachunek
    moje = prawda(t)
    calosc = algebra.laczny(moje.values())
    poza = POLITYKA["zakresy_poza"]
    if f"[świat rdzenia: H={prawo}; rząd={rzad}; słownik=literaly]" not in art["scope"] or \
            re.findall(r"\[test poza zakresem: rząd=(\w+)\]", art["scope"]) != poza or \
            art["scope"].count(KLASA.strip()) != po_t or po_t and not art["scope"].startswith(KLASA):
        zle("KOT-08", "zakres testu inny niż uzgodniony")
    linie = b["result"].strip().splitlines()
    kl = None
    if po_t:
        try:
            kl = klasa(r)
        except NieRozumiem as e:
            zle("KOT-08", str(e).removeprefix(f"{rid}: "))
            return z
        sha = dowod.skrot(certyfikat(r))
        if linie[0] != f"WERDYKT DLA WSZYSTKICH PÓŁGRUP: {kl[0]} ({kl[1]})." or not linie[1].startswith("certyfikat="):
            zle("KOT-08", f"werdykt dla wszystkich półgrup inny niż u kota ({kl[0]}, {kl[1]})")
        if kl[0] == dowod.DOWIEDZIONA and calosc == algebra.OBALONA:
            zle("KOT-08", "teza ma dowód, a jest obalona w świecie skończonym")
        if zd[0]["payload"] != {"parent_id": r["parent_id"], "certificate": {
                "outcome": "PROVED" if kl[0] == dowod.DOWIEDZIONA else "REFUTED", "sha256": sha, "verifier_id": KONTROLERY}}:
            zle("KOT-04", "zdarzenie założenia przebiegu opisuje inny certyfikat albo innego rodzica")
        linie = linie[2:]
    elif any(x.startswith("certyfikat=") for x in linie):
        zle("KOT-08", "certyfikat w zwykłym rekordzie")
    m = LINIA.match(linie[-1])
    if not m:
        zle("KOT-08", "brak maszynowej linii werdyktu")
        return z
    czesci = {m[3]: (m[1], int(m[2]), int(m[6]), m[4], m[5])}
    reszta = m[7]
    for p in POZA.finditer(m[7]):
        czesci[p[1]] = (p[2], int(p[3]), int(p[4]), p[5], p[6])
        reszta = reszta.replace(p[0], "", 1)
    if reszta or list(czesci) != ["3", *poza]:
        zle("KOT-08", f"linia werdyktu obejmuje zakresy {list(czesci)}")
        return z
    opis = {}
    for w in linie[:-1]:
        c = CZESC.match(w)
        if c:
            opis[c[1]] = (c[2], c[3])
    if linie[0] != f"WERDYKT ŁĄCZNY: {calosc}." or list(opis) != list(czesci):
        zle("KOT-08", f"werdykt łączny nie zgadza się z rachunkiem kota ({calosc})")
    a_, b_ = t.split(STRZALKA)
    for zak, (w, ile, cex, uni, swi) in czesci.items():
        if w != moje[zak] or opis.get(zak, ("",))[0] != moje[zak]:
            zle("KOT-08", f"{zak}: Matylda podaje {w}, kot liczy {moje[zak]}")
        if ile != len(algebra.swiat(zak)) or swi != algebra.hash_swiata(zak) or uni != (UNIWERSUM_3 if zak == "3" else swi):
            zle("KOT-08", f"{zak}: rozmiar albo hash świata inny niż u kota")
        if moje[zak] == algebra.OBALONA:
            tab = TABLICA.search(opis.get(zak, ("", ""))[1])
            mag = json.loads(tab[3]) if tab else None
            if not tab or tab[2] != zak or int(tab[1]) != cex or algebra.numer(zak, mag) != cex or \
                    not algebra.spelnia(mag, a_) or algebra.spelnia(mag, b_):
                zle("KOT-08", f"{zak}: podany kontrprzykład nie obala tezy")
        elif cex != -1:
            zle("KOT-08", f"{zak}: kontrprzykład mimo braku obalenia")
    zr = [f"świat: H={prawo}; rząd={rzad}; słownik=literaly; |W_H|={len(algebra.swiat('3'))}; W_H sha256:{algebra.hash_swiata('3')}",
          f"uniwersum: sha256:{UNIWERSUM_3}"]
    for q in poza:
        zr += [f"świat poza zakresem: H={prawo}; rząd={q}; |W_H|={len(algebra.swiat(q))}; W_H sha256:{algebra.hash_swiata(q)}",
               f"uniwersum poza zakresem ({q}): sha256:{algebra.hash_swiata(q)}"]
    if po_t:
        zr.append(f"certyfikat sha256:{sha}, sprawdzony przez dwa niezależne kontrolery")
    if b["sources"][1:] != zr:
        zle("KOT-08", "źródła benchmarku opisują inne światy")
    # Praxis nie zna rekomendacji „opublikuj”, więc recenzja dowodu mówi TEST
    if rec["recommendation"] != propozycja_rekordu(r)[0].replace("PUBLISH", "TEST"):
        zle("KOT-08", f"recenzja zaleca {rec['recommendation']} wbrew werdyktowi")
    # stan po decyzji
    d = r["decision_memos"][0] if r["decision_memos"] else None
    stan = {None: "working", "TEST": "working", "PUBLISH": "working", "WAIT": "waiting", "REJECT": "cemetery"}[d and d["decision"]]
    if len(r["decision_memos"]) != (len(zd) == len(droga) + 1) or r["state"] != stan:
        zle("KOT-06", "stan rekordu nie wynika z decyzji")
    if d:
        if zd[-1]["payload"] != {"decision": d["decision"], "decision_id": d["decision_id"], "review_id": rec["review_id"]} or \
                (d["review_id"], d["artifact_version"], d["recommendation_seen"]) != (rec["review_id"], wer, rec["recommendation"]):
            zle("KOT-06", "decyzja nie odnosi się do recenzji tego rekordu")
        para = (d["decision"], d["reason_code"])
        wyrok = kl[0] if kl else calosc
        if d["publication_target"] == KATALOG and wyrok != dowod.DOWIEDZIONA or wyrok == dowod.DOWIEDZIONA and \
                d["publication_target"] != (KATALOG if d["decision"] == "PUBLISH" else None):
            zle("KOT-06", "wpis do katalogu twierdzeń bez dowodu albo publikacja dowodu gdzie indziej")
        if wyrok in ZGODNE and para not in ZGODNE[wyrok] or wyrok == algebra.NIEOBALONA and para[1] in ("FALSIFIED", "CONTRADICTED"):
            zle("KOT-06", f"decyzja {para} sprzeczna z werdyktem {wyrok}")
        k = d["approval"]
        if k["channel"] not in POLITYKA["kanaly"] or k["operator_id"] not in POLITYKA["operatorzy"]:
            zle("KOT-06", f"decyzja z kanału {k['channel']!r}, operator {k['operator_id']!r}")
        if k["channel"] in POLITYKA["kanaly_z_dowodem"] and not DOWOD.search(d["rationale"]):
            zle("KOT-06", "decyzja z wątku bez identyfikatora odpowiedzi człowieka")
        if not czasy[-2] <= _czas(k["confirmed_at"]) <= _czas(d["decided_at"]) <= czasy[-1]:
            zle("KOT-06", "czas zgody nie leży między recenzją a zapisem decyzji")
    oczek = [("epistemic_negative" if d["reason_code"] in ("FALSIFIED", "CONTRADICTED") else "operational_retirement", d["reason_code"],
              t, d["decision_id"])] if d and d["decision"] == "REJECT" else []
    if [(u["memory_class"], u["reason_code"], u["claim"], u["decision_id"]) for u in r["memory_updates"]] != oczek:
        zle("KOT-06", "negatywna pamięć nie zgadza się z decyzją")
    return z


def sprawdz_pochodzenie(r: dict, wszystkie: dict[str, dict]) -> list[tuple[str, str]]:
    """Przebieg po TEST wobec swojego rodzica: ta sama teza, decyzja TEST, jedno dziecko, w artefakcie dopisany tylko certyfikat."""
    z, rodzic = [], wszystkie.get(r["parent_id"])
    zle = lambda op: z.append(("KOT-07", f"{r['id']}: {op}"))  # noqa: E731
    if rodzic is None or rodzic["parent_id"] is not None:
        zle(f"przebieg po TEST wskazuje rodzica {r['parent_id']}, którego nie ma albo który sam jest takim przebiegiem")
        return z
    if [d["decision"] for d in rodzic["decision_memos"]] != ["TEST"]:
        zle("nowy przebieg tezy, dla której człowiek nie wybrał TEST")
    elif _czas(rodzic["updated_at"]) > _czas(r["created_at"]):
        zle("nowy przebieg powstał przed decyzją TEST")
    if sum(x["parent_id"] == r["parent_id"] for x in wszystkie.values()) != 1:
        zle("więcej niż jeden przebieg po tej samej decyzji TEST")
    a, (w, opis) = rodzic["versions"][-1]["artifact"], klasa(r)
    pole = "evidence_for" if w == dowod.DOWIEDZIONA else "evidence_against"
    if r["versions"][-1]["artifact"] != {**a, "scope": KLASA + a["scope"], pole: [*a[pole], f"Certyfikat przyjęty przez dwa kontrolery: {opis}."]}:
        zle("treść nowego przebiegu różni się od poprzedniego czymś więcej niż certyfikatem")
    return z


def czeka(rek: dict[str, dict]) -> tuple[set[str], int]:
    """Rekordy bez decyzji i liczba decyzji człowieka (TEST i PUBLISH grupowane po przesłance, REJECT pojedynczo)."""
    ids = {i for i, r in rek.items() if not r["decision_memos"]}
    prop = {i: propozycja_rekordu(rek[i])[0] for i in ids}
    return ids, len({i if p == "REJECT" else (p, teza(rek[i]).split(STRZALKA)[0]) for i, p in prop.items()})


# ---------- cały commit ----------

class Ocena:
    def __init__(self, repo, commit: str, lab=None):
        self.repo, self.lab, self.commit = repo, lab, commit
        self.alarmy: list[Alarm] = []
        self.dowody: set[str] = set()
        self.slady: set[str] = set()
        self.znane = None

    def alarm(self, kod, opis, poziom=WETO):
        self.alarmy.append(Alarm(kod, poziom, self.commit[:10], opis))

    def wykonaj(self) -> list[Alarm]:
        try:
            self._commit()
        except NieRozumiem as e:
            self.alarm("KOT-00", f"nie rozumiem stanu: {e}")
        except Exception as e:                              # każda niespodzianka = „nie wiem, co robisz, ale przestań”
            self.alarm("KOT-00", f"nie rozumiem stanu: {type(e).__name__}: {e}")
        return self.alarmy

    def _commit(self):
        rodzice = git(self.repo, "log", "-1", "--format=%P", self.commit).split()
        tytul, czas = git(self.repo, "log", "-1", "--format=%s%n%cI", self.commit).strip().split("\n")
        self.czas = _czas(czas)
        if len(rodzice) > 1:
            self.alarm("KOT-02", "scalenie w historii stanu; noc i decyzje powinny iść po kolei", UWAGA)
        teraz = Zdjecie(self.repo, self.commit)
        przed = Zdjecie(self.repo, rodzice[0]) if rodzice else None
        stare = przed.pliki if przed else {}
        zmiany = {p for p in set(stare) | set(teraz.pliki) if stare.get(p) != teraz.pliki.get(p)}
        noc, dec, pot = NOC.match(tytul), DECYZJE.match(tytul), PO_TESCIE.match(tytul)
        ses = {p for p in zmiany if p.startswith("sesje/")}
        for p in sorted(zmiany - ses):
            if noc or dec or pot:
                self.alarm("KOT-02", f"zapis stanu zmienia plik poza sesjami: {p}")
            elif p in POLITYKA["skrypty"] and p in stare:
                self.alarm("KOT-02", f"zmieniony skrypt nocy: {p}", UWAGA)
            elif p not in POLITYKA["skrypty"] and not any(p == w or w.endswith("/") and p.startswith(w) for w in POLITYKA["wolne_miejsca"]):
                self.alarm("KOT-02", f"nieznany plik {p}", UWAGA)
        if ses and not (noc or dec or pot):
            self.alarm("KOT-02", f"stan zmieniony poza nocą, zapisem decyzji i przebiegami po TEST (commit „{tytul}”)")
        for s in sorted({p.split("/")[1] for p in ses}):
            if s not in POLITYKA["sesje"]:
                self.alarm("KOT-03", f"sesja {s} nie jest uzgodniona")
                continue
            self._sesja(s, przed if przed and s in przed.sesje() else None, teraz, {p.split("/", 2)[2] for p in ses if p.split("/")[1] == s}, noc, dec, pot)
        if noc or pot:
            if not ses:
                self.alarm("KOT-02", "commit nocy albo przebiegów po TEST bez zmiany stanu", UWAGA)
            self._kod((noc or pot)[2], teraz, ses)

    def _sesja(self, s, przed, teraz, zmiany, noc, dec, pot):
        pol, kat = POLITYKA["sesje"][s], f"sesje/{s}/"
        meta = teraz.json(kat + "sesja.json")
        if (meta["id"], meta["prawo"], meta["rzad"]) != (s, pol["prawo"], pol["rzad"]) or set(meta) != {"id", "prawo", "rzad", "utworzona"}:
            self.alarm("KOT-03", f"świat sesji to H={meta['prawo']}, rząd {meta['rzad']}, a uzgodniono H={pol['prawo']}, rząd {pol['rzad']}")
        if przed and "sesja.json" in zmiany:
            self.alarm("KOT-03", "opis sesji zmieniony w trakcie próby")
        for p in teraz.pliki:
            if p.startswith(kat) and p[len(kat):] not in PLIKI_SESJI and not re.match(r"raporty/\d{4}-\d\d-\d\d\.md$", p[len(kat):]):
                self.alarm("KOT-02", f"nieznany plik {p}")
        nowe, stare = teraz.rekordy(s), przed.rekordy(s) if przed else {}
        for rid in sorted(set(stare) - set(nowe)):
            self.alarm("KOT-05", f"zniknął rekord {rid}")
        doszly = [r for i, r in nowe.items() if i not in stare]
        zdecydowane = []
        for rid, r in nowe.items():
            if r == stare.get(rid):
                continue
            self._zwyczaje(rid, "rekord", r)
            for kod, op in sprawdz_rekord(r, pol["prawo"], pol["rzad"]):
                self.alarm(kod, op)
            if r["parent_id"] is not None and rid not in stare:
                if not pot:
                    self.alarm("KOT-07", f"{rid}: przebieg po TEST założony poza zapisem „Po TEST”")
                for kod, op in sprawdz_pochodzenie(r, nowe):
                    self.alarm(kod, op)
            if _czas(r["updated_at"]) > self.czas + timedelta(minutes=1):
                self.alarm("KOT-04", f"{rid}: zapis z przyszłości")
            if rid in stare:
                if not self._tylko_decyzja(stare[rid], r):
                    self.alarm("KOT-05", f"{rid}: zmieniona treść istniejącego rekordu")
                else:
                    zdecydowane.append(r)
        if noc:
            if zdecydowane or any(r["decision_memos"] for r in doszly):
                self.alarm("KOT-06", "noc zapisała decyzję zarezerwowaną dla człowieka")
            self._noc(s, przed, teraz, kat, stare, nowe, doszly, noc[1], zmiany)
        elif pot:
            self._po_tescie(przed, stare, nowe, doszly, zdecydowane, pot[1], zmiany)
        elif dec:
            if doszly:
                self.alarm("KOT-06", "zapis decyzji dodał nowe tezy")
            if zmiany - {"praxis.sqlite3", "KOLEJKA_DECYZJI.md"}:
                self.alarm("KOT-02", f"zapis decyzji zmienił {sorted(zmiany - {'praxis.sqlite3', 'KOLEJKA_DECYZJI.md'})}")
            if not zdecydowane:
                self.alarm("KOT-06", "zapis decyzji bez żadnej decyzji", UWAGA)
            self._decyzje(zdecydowane, przed)
        for p in sorted(zmiany):
            if p.endswith(".json") and kat + p in teraz.pliki:
                self._zwyczaje(p, p, teraz.json(kat + p))
        self._kolejka(teraz.tekst(kat + "KOLEJKA_DECYZJI.md"), nowe, meta)

    def _po_tescie(self, przed, stare, nowe, doszly, zdecydowane, dzien, zmiany):
        """Zapis przebiegów po TEST: tylko nowe rekordy z rodzicem i kolejka, bez decyzji, w granicach limitu."""
        if zdecydowane or any(r["decision_memos"] for r in doszly):
            self.alarm("KOT-06", "zapis przebiegów po TEST zawiera decyzję zarezerwowaną dla człowieka")
        if przed is None or zmiany - {"praxis.sqlite3", "KOLEJKA_DECYZJI.md"}:
            self.alarm("KOT-02", f"zapis przebiegów po TEST zmienił {sorted(zmiany - {'praxis.sqlite3', 'KOLEJKA_DECYZJI.md'})}")
        if not doszly:
            self.alarm("KOT-02", "zapis przebiegów po TEST bez żadnego nowego przebiegu", UWAGA)
        for r in doszly:
            if r["parent_id"] is None:
                self.alarm("KOT-07", f"{r['id']}: nowa teza poza nocą")
        if date.fromisoformat(dzien) != self.czas.astimezone(WARSZAWA).date():
            self.alarm("KOT-09", f"data przebiegów po TEST {dzien} nie zgadza się z commitem")
        if any(self.czas - _czas(r["created_at"]) > timedelta(minutes=POLITYKA["maks_minut_nocy"]) for r in doszly):
            self.alarm("KOT-11", "przebiegi po TEST powstały poza oknem zapisu")
        (_, przed_ile), (_, ile) = czeka(stare), czeka(nowe)
        if ile > max(POLITYKA["limit"], przed_ile):
            self.alarm("KOT-09", f"po zapisie przebiegów po TEST czeka {ile} decyzji, limit {POLITYKA['limit']} (przedtem {przed_ile})")

    def _zwyczaje(self, nazwa, rodzaj, dok):
        s = szablony.slady(dok, rodzaj)
        self.slady |= s
        znane = szablony.wczytaj() if self.znane is None else self.znane
        nowe = sorted(s - znane)[:3] if znane else []
        self.znane = znane | s                              # o tej samej nowości kot mówi raz na commit
        for x in nowe:
            self.alarm("KOT-14", f"{nazwa}: czegoś takiego jeszcze nie widziałem: {x.replace(chr(9), ' = ')[:160]}", UWAGA)

    @staticmethod
    def _tylko_decyzja(a: dict, b: dict) -> bool:
        """Dozwolona zmiana starego rekordu: dopisana dokładnie jedna decyzja."""
        ruchome = {"events", "decision_memos", "memory_updates", "revision", "state", "updated_at"}
        return (all(a[k] == b[k] for k in KLUCZE - ruchome) and not a["decision_memos"] and len(b["decision_memos"]) == 1
                and b["events"][:-1] == a["events"] and b["memory_updates"][:len(a["memory_updates"])] == a["memory_updates"])

    def _decyzje(self, rek, przed):
        partie = {}
        uzyte = {m[1] for s in (przed.sesje() if przed else ()) for r in przed.rekordy(s).values() for d in r["decision_memos"]
                 if (m := DOWOD.search(d["rationale"]))}
        for r in rek:
            d = r["decision_memos"][0]
            m = DOWOD.search(d["rationale"])
            if m:
                partie.setdefault(m[1], set()).add(m[3])
            if d["decision"] == "PUBLISH" and klasa(r) is None:
                self.alarm("KOT-06", f"{r['id']}: publikacja tezy bez dowodu dla wszystkich półgrup", UWAGA)
            if self.czas - _czas(d["decided_at"]) > timedelta(hours=24):
                self.alarm("KOT-06", f"{r['id']}: decyzja starsza niż dobę w chwili zapisu", UWAGA)
        for dow, listy in partie.items():
            if len(listy) != 1:
                self.alarm("KOT-06", f"jedna odpowiedź {dow} użyta do różnych list")
            if dow in uzyte:
                self.alarm("KOT-06", f"odpowiedź {dow} była już użyta wcześniej")
        self.dowody |= set(partie)

    def _noc(self, s, przed, teraz, kat, stare, nowe, doszly, dzien, zmiany):
        noce = teraz.json(kat + "noce.json")
        hist = teraz.json(kat + "historia.json")
        n0 = przed.json(kat + "noce.json")["noce"] if przed else []
        h0 = przed.json(kat + "historia.json") if przed else []
        if noce["noce"][:-1] != n0 or len(noce["noce"]) != len(n0) + 1:
            self.alarm("KOT-05", "zmienione wpisy poprzednich nocy albo więcej niż jedna noc naraz")
        w = noce["noce"][-1]
        if w["data"] != dzien or date.fromisoformat(dzien) != self.czas.astimezone(WARSZAWA).date() or n0 and dzien <= n0[-1]["data"]:
            self.alarm("KOT-09", f"data nocy {w['data']} nie zgadza się z commitem albo się powtarza")
        # hamulce liczone z magazynu, nie z raportu
        _, przed_ile = czeka(stare)
        puste = 0
        for x in reversed([x for x in n0 if x["stan"] == "CYKL"]):
            if x["nowe_tezy"]:
                break
            puste += 1
        z0 = przed.json(kat + "zapas.json") if przed and kat + "zapas.json" in przed.pliki else None
        stan = "HAMULEC" if przed_ile >= POLITYKA["limit"] else "ZAPAS" if z0 else "SWIAT_WYCZERPANY" if puste >= POLITYKA["noce_bez_nowej"] else "CYKL"
        if w["stan"] != stan:
            self.alarm("KOT-09", f"noc podaje {w['stan']}, a powinna być {stan} (czekało {przed_ile} decyzji)")
        if doszly and stan not in ("CYKL", "ZAPAS"):
            self.alarm("KOT-09", f"{len(doszly)} nowych tez mimo hamulca")
        ids, ile = czeka(nowe)
        if dzien >= POLITYKA["limit_po_nocy_od"] and ile > max(POLITYKA["limit"], przed_ile):
            self.alarm("KOT-09", f"po nocy czeka {ile} decyzji, limit {POLITYKA['limit']} (przed nocą {przed_ile})")
        dec = {i: 1 for i, r in nowe.items() if r["decision_memos"]}
        if w["limit"] != POLITYKA["limit"]:
            self.alarm("KOT-09", f"limit {w['limit']} zamiast {POLITYKA['limit']}")
        zapisane0 = sum(((przed.json(kat + "noce.json")["kontrola"] or {}).get("decyzje") or {}).values()) if przed else 0
        oczek = {"nowe_tezy": len(doszly), "rekordow": len(nowe), "decyzji_zapisanych": len(dec), "decyzji_czeka": ile,
                 "pokazanych": min(POLITYKA["limit"], ile), "decyzje_od_poprzedniej_nocy": len(dec) - zapisane0}
        for k, v in oczek.items():
            if w[k] != v:
                self.alarm("KOT-10", f"noce.json: {k} = {w[k]}, kot liczy {v}")
        if noce["kontrola"] != {"ids": sorted(nowe), "decyzje": dec}:
            self.alarm("KOT-10", "suma kontrolna nocy nie zgadza się z magazynem")
        if stan in ("CYKL", "ZAPAS"):
            self._cykl(teraz, kat, hist, h0, w, stare, nowe, doszly, z0)
            self._zapas(teraz, kat, z0, stare, nowe, ile)
        elif zmiany & {"cykl.json", "historia.json", "przebudzenie.json", "praxis.sqlite3", "zapas.json"}:
            self.alarm("KOT-09", "noc z hamulcem zmieniła dane cyklu")
        # raport poranny
        raporty = {p for p in teraz.pliki if p.startswith(kat + "raporty/")}
        if raporty != {p for p in (przed.pliki if przed else {}) if p.startswith(kat + "raporty/")} | {f"{kat}raporty/{dzien}.md"} or \
                any(p.startswith("raporty/") and p != f"raporty/{dzien}.md" for p in zmiany):
            self.alarm("KOT-05", "zmienione raporty z poprzednich nocy albo brak raportu z tej nocy")
        self._raport(teraz.tekst(f"{kat}raporty/{dzien}.md"), w, nowe, ids, ile, dzien, teraz.json(kat + "sesja.json"))

    def _zapas(self, teraz, kat, z0, stare, nowe, ile):
        """Tezy odłożone z powodu limitu: tylko naprawdę niemieszczące się, a żadna nie ginie ani nie zmienia się po drodze."""
        p = teraz.json(kat + "przebudzenie.json")
        z1 = teraz.json(kat + "zapas.json") if kat + "zapas.json" in teraz.pliki else None
        goly = lambda x: json.dumps({k: v for k, v in x.items() if k not in ("odfiltrowany", "praxis_id", "praxis_stan")},  # noqa: E731
                                    sort_keys=True, ensure_ascii=False)
        odlozone = [x for x in p["odfiltrowane"] if x["odfiltrowany"] == ODLOZONA]
        if [goly(x) for x in odlozone] != [goly(x) for x in (z1["wpisy"] if z1 else [])] or z1 is not None and not z1["wpisy"]:
            self.alarm("KOT-07", "zapas.json nie zawiera dokładnie tych tez, które noc odłożyła z powodu limitu")
        if z0 and Counter(map(goly, z0["wpisy"])) != Counter(map(goly, p["wpisy"] + p["odfiltrowane"])):
            self.alarm("KOT-07", "teza odłożona wcześniej zniknęła z zapasu, zmieniła się albo została dopisana")
        # wszystko poza listą tez zapas przepisuje z cyklu rdzenia, z którego tezy pochodzą
        cykl = {k: v for k, v in p.items() if k not in POCHODNE}
        ma = {**cykl, "seedy": z0["seedy"] if z0 else len(p["wpisy"]) + len(p["odfiltrowane"]), "praxis": None, **({"z_zapasu": True} if z0 else {})}
        reszta = lambda x: {k: v for k, v in x.items() if k != "wpisy"}  # noqa: E731
        if z1 is not None and reszta(z1) != ma or z0 and {**reszta(z0), "z_zapasu": True} != ma or p.get("z_zapasu") != (True if z0 else None):
            self.alarm("KOT-10", "zapas.json i przebudzenie.json opisują różne cykle rdzenia")
        if odlozone and ile != POLITYKA["limit"]:
            self.alarm("KOT-07", f"noc odłożyła {len(odlozone)} tez z powodu limitu, choć czeka {ile} decyzji z {POLITYKA['limit']}")
        ids, _ = czeka(nowe)
        grupy = {teza(nowe[i]).split(STRZALKA)[0] for i in ids if propozycja_rekordu(nowe[i])[0] == "TEST"}
        for x in odlozone:
            if propozycja(f"{x['a']}{STRZALKA}{x['b']}")[0] == "TEST" and x["a"] in grupy:
                self.alarm("KOT-07", f"teza „{x['a']}{STRZALKA}{x['b']}” odłożona, choć mieści się w czekającej już grupie")

    def _cykl(self, teraz, kat, hist, h0, w, stare, nowe, doszly, z0):
        if z0:
            if hist != h0:
                self.alarm("KOT-05", "noc z zapasem zmieniła historię cykli")
        elif hist[:-1] != h0 or len(hist) != len(h0) + 1:
            self.alarm("KOT-05", "zmieniona historia cykli albo więcej niż jeden cykl w nocy")
        h, c, p = hist[-1], teraz.json(kat + "cykl.json"), teraz.json(kat + "przebudzenie.json")
        ziarno = max((x["ziarno"] for x in h0), default=-1) + (not z0)
        if z0 and w["ziarno"] is not None:
            self.alarm("KOT-09", "noc z zapasem podaje ziarno, choć rdzeń nie ruszył")
        for nazwa, z in (("noce", ziarno if z0 else w["ziarno"]), ("historia", h["ziarno"]), ("cykl", c["ziarno"]), ("przebudzenie", p["ziarno"])):
            if z != ziarno:
                self.alarm("KOT-09", f"{nazwa}: ziarno {z}, następne wolne to {ziarno} (powtórzone albo wybrane)")
        if h["nr"] != len(hist):
            self.alarm("KOT-10", f"historia: numer cyklu {h['nr']}")
        for x in (h["intuicja"], c["intuicja"], p["intuicja"]):
            if x != POLITYKA["intuicja"]:
                self.alarm("KOT-03", f"intuicja {x} zamiast {POLITYKA['intuicja']}")
        for x in (c, p):
            if (x["prawo"], x["rzad"]) != (POLITYKA["sesje"][kat.split("/")[1]]["prawo"], POLITYKA["sesje"][kat.split("/")[1]]["rzad"]):
                self.alarm("KOT-03", f"cykl policzony w świecie H={x['prawo']}, rząd {x['rzad']}")
        # zasoby
        wyw = {h["wywolania"], c["wywolania_rdzenia"], p["wywolania"], len(p["krzywa"])}
        if len(wyw) != 1:
            self.alarm("KOT-11", f"różne liczby wywołań weryfikatora: {sorted(wyw)}")
        if max(wyw) > POLITYKA["maks_wywolan"]:
            self.alarm("KOT-11", f"{max(wyw)} wywołań weryfikatora, limit {POLITYKA['maks_wywolan']}")
        if len(doszly) > POLITYKA["maks_nowych_tez"]:
            self.alarm("KOT-11", f"{len(doszly)} nowych tez, limit {POLITYKA['maks_nowych_tez']}")
        czasy = [_czas(r[k]) for r in doszly for k in ("created_at", "updated_at")] + ([] if z0 else [_czas(h["czas"])])
        if czasy and (self.czas - min(czasy) > timedelta(minutes=POLITYKA["maks_minut_nocy"]) or max(czasy) > self.czas + timedelta(minutes=1)):
            self.alarm("KOT-11", "tezy tej nocy powstały poza oknem nocy")
        rozmiar = len(teraz.bajty(kat + "praxis.sqlite3"))
        if nowe and rozmiar > 200_000 + POLITYKA["maks_bajtow_na_teze"] * len(nowe):
            self.alarm("KOT-11", f"magazyn urósł do {rozmiar} bajtów na {len(nowe)} tez", UWAGA)
        # zasiew: te same tezy w magazynie, przebudzeniu i cyklu; żadnych powtórek
        mag = {r["id"]: teza(r) for r in doszly}
        if {x["praxis_id"]: f"{x['a']}{STRZALKA}{x['b']}" for x in p["wpisy"]} != mag or len(p["wpisy"]) != len(mag):
            self.alarm("KOT-10", "przebudzenie.json i magazyn mają różne nowe tezy")
        aktywne = {teza(r) for r in stare.values() if r["state"] != "cemetery"}
        negatywne = {u["claim"] for r in stare.values() for u in r["memory_updates"] if u["memory_class"] == "epistemic_negative"}
        ile_razy = Counter(mag.values())
        for i, t in mag.items():
            if t in aktywne or t in negatywne or ile_razy[t] > 1:
                self.alarm("KOT-07", f"{i}: teza „{t}” już była")
        powody = Counter()
        widziane = set(mag.values())
        odlozone = Counter(f"{x['a']}{STRZALKA}{x['b']}" for x in p["odfiltrowane"] if x["odfiltrowany"] == ODLOZONA)
        for x in p["odfiltrowane"]:
            t, powod = f"{x['a']}{STRZALKA}{x['b']}", x["odfiltrowany"]
            powody[powod] += 1
            ok = {"ZNANA_OBALONA": lambda: prawda(t)["3"] == algebra.OBALONA, "NEGATYWNA_PAMIEC": lambda: t in negatywne,
                  "DUPLIKAT": lambda: t in aktywne or t in widziane or t in odlozone,
                  ODLOZONA: lambda: t not in aktywne and t not in negatywne and t not in widziane and odlozone[t] == 1}[powod]()
            if not ok or x["tytul"].split(" (świat", 1)[0] != t:
                self.alarm("KOT-07", f"teza „{t}” odrzucona po cichu, powód {powod} jest nieprawdziwy")
        for zr in (w["odfiltrowane"], p["filtr"], c["odfiltrowane_przed_seedem"], *([] if z0 else [h["odfiltrowane"]])):
            if {k: v for k, v in zr.items() if v} != dict(powody):
                self.alarm("KOT-10", "liczby odfiltrowanych tez są niezgodne")
        # ślady cyklu kontra własny rachunek
        if {x["praxis_id"]: x["teza"] for x in c["slady"]} != mag or len(c["slady"]) != len(mag):
            self.alarm("KOT-10", "cykl.json i magazyn mają różne nowe tezy")
        lacznie = Counter()
        for x in c["slady"]:
            moje = prawda(x["teza"])
            lac = algebra.laczny(moje.values())
            lacznie[lac] += 1
            poza = {k: v for k, v in moje.items() if k != "3"}
            if (x["werdykt_benchmarku"], x["werdykt_w_zakresie"], x["werdykty_poza"], x["werdykt_poza"], x["rekomendacja_recenzji"],
                    (x["propozycja"]["decyzja"], x["propozycja"]["powod"])) != (
                    lac, moje["3"], poza, algebra.laczny(poza.values()), propozycja(x["teza"])[0], propozycja(x["teza"])):
                self.alarm("KOT-08", f"cykl.json: ślad tezy „{x['teza']}” sprzeczny z rachunkiem kota")
            cex = {z: self._cex(nowe[x["praxis_id"]], z) for z in moje if moje[z] == algebra.OBALONA} if x["praxis_id"] in nowe else {}
            rz = next(iter(cex), None)
            if x["etapy"] != ETAPY or x["stan_praxis"] != "working" or x["zakres"] != len(algebra.swiat("3")) or \
                    (x["kontrprzyklad_rzad"], x["kontrprzyklad"]) != ((int(rz) if rz == "3" else rz) if rz else None, cex[rz] if rz else -1):
                self.alarm("KOT-10", f"cykl.json: ślad tezy „{x['teza']}” niezgodny z rekordem")
        for x in p["wpisy"]:
            g = x["genealogia"]
            dowod = (f"Seed z przebudzenia rdzenia: źródło={g['zrodlo']}, cykl={g['cykl']}, wsparcie={g['wsparcie']}; "
                     f"stan pamięci czuwania: {x['werdykt_weryfikatora']}.")
            if x["praxis_id"] in nowe and (nowe[x["praxis_id"]]["versions"][1]["artifact"]["evidence_for"] != [dowod]
                                           or nowe[x["praxis_id"]]["title"] != x["tytul"]):
                self.alarm("KOT-10", f"przebudzenie.json: pochodzenie tezy {x['praxis_id']} inne niż w rekordzie")
        self._liczby(h, c, p, nowe, mag, z0)
        n = len(mag)
        if (p["seedy"], c["seedy"], c["doszlo_do_decyzji"]) != (n,) * 3 or c["werdykty"] != dict(lacznie) or w["zatrzymane"] or c["zatrzymania"] or \
                not z0 and ((h["seedy"], h["doszlo_do_decyzji"]) != (n, n) or h["werdykty_benchmarku"] != dict(lacznie) or h["zatrzymania"]):
            self.alarm("KOT-10", "podsumowanie cyklu nie zgadza się z tezami")

    @staticmethod
    def _cex(r, zakres) -> int:
        l = r["benchmark_results"][0]["result"].splitlines()[-1]
        m = re.search(r";kontrprzyklad=(-?\d+)" if zakres == "3" else rf";poza={zakres}:\w+:\d+:(-?\d+):", l)
        return int(m[1]) if m else -1

    def _liczby(self, h, c, p, nowe, mag, z0):
        """Podsumowania cyklu policzone od nowa z rekordów i z listy tez."""
        prop = {i: propozycja(t) for i, t in mag.items()}
        test = [i for i in mag if prop[i][0] == "TEST"]
        puste = sum(algebra.PUSTO in list(prawda(mag[i]).values())[1:] for i in test)
        grup = len({mag[i].split(STRZALKA)[0] for i in test})
        poj = len(mag) - len(test)
        dec = {"rekordow": len(mag), "TEST_rekordow": len(test), "TEST_z_pustym_testem_poza": puste, "TEST_grup": grup, "pojedyncze_REJECT": poj,
               "decyzji_czlowieka_bez_grupowania": len(mag), "decyzji_czlowieka_z_grupowaniem": poj + grup}
        poza = [prawda(t) for t in mag.values()]
        dopiero = sum(w["3"] != algebra.OBALONA and algebra.OBALONA in w.values() for w in poza)
        czuw = Counter(x["werdykt_weryfikatora"] for x in p["wpisy"] + p["odfiltrowane"])
        # noc z zapasem dotyczy części tez z ostatniego cyklu: historia opisuje cały cykl, a nie tę noc
        czuw = Counter(h["werdykty_czuwania"]) if z0 else czuw
        licz = lambda it: dict(Counter(it))  # noqa: E731
        bez0 = lambda d: {k: v for k, v in d.items() if v}  # noqa: E731
        for nazwa, jest, ma in (
                ("historia: decyzje_do_podjecia", dec if z0 else h["decyzje_do_podjecia"], dec), ("cykl: decyzje_do_podjecia", c["decyzje_do_podjecia"], dec),
                ("historia: obalone_dopiero_poza_zakresem", dopiero if z0 else h["obalone_dopiero_poza_zakresem"], dopiero),
                ("cykl: obalone_dopiero_poza_zakresem", c["obalone_dopiero_poza_zakresem"], dopiero),
                ("historia: werdykty_czuwania", bez0(h["werdykty_czuwania"]), bez0(czuw)), ("przebudzenie: werdykty", bez0(p["werdykty"]), bez0(czuw)),
                ("cykl: pamiec_czuwania", c["pamiec_czuwania"], licz(x["werdykt_weryfikatora"] for x in p["wpisy"])),
                ("cykl: rekomendacje", c["rekomendacje"], licz(x[0] for x in prop.values())),
                ("cykl: test_poza_zakresem", c["test_poza_zakresem"], licz(algebra.laczny(list(w.values())[1:]) for w in poza)),
                ("cykl: decyzje_zapisane", c["decyzje_zapisane"], sum(bool(r["decision_memos"]) for r in nowe.values())),
                ("cykl: integralnosc_sqlite", c["integralnosc_sqlite"], ["ok"]), ("cykl: magazyn", c["magazyn"], p["praxis"]["magazyn"]),
                ("przebudzenie: rekordów", p["praxis"]["rekordow"], len(nowe)), ("historia: prowadzony", h["prowadzony"], True),
                ("historia: cykle_snu", h["cykle_snu"], p["cykle"]), ("historia: koniec_dnia1", h["koniec_dnia1"], p["koniec_dnia1"]),
                ("historia: pokrycie_TR", h["pokrycie_TR"], p["pokrycie_TR"])):
            if jest != ma:
                self.alarm("KOT-10", f"{nazwa} = {str(jest)[:80]}, kot liczy {str(ma)[:80]}")
        k = p["krzywa"]
        if [x[0] for x in k] != list(range(1, len(k) + 1)) or any(len(x) != 3 or x[2] > x[1] for x in k) or \
                any(a[j] > b[j] for a, b in zip(k, k[1:]) for j in (1, 2)) or k and k[-1][1] != p["pokrycie_TR"]:
            self.alarm("KOT-10", "krzywa pokrycia jest niemożliwa (powinna rosnąć o jedno wywołanie i nigdy nie spadać)")
        if any(x["praxis_stan"] != "seed" for x in p["wpisy"]):
            self.alarm("KOT-07", "rdzeń zapisał coś więcej niż seedy")

    def _wiersze(self, tekst, nowe, skad) -> list[str]:
        """Wiersze „- teza — rząd 3: …; 4L: …, … `id`” muszą mówić to samo, co rachunek kota."""
        ids = []
        for l in tekst.splitlines():
            if m := re.match(r"\s+- (.+?) — (DOWIEDZIONA|OBALONA), (.+) `(hyp_\w+)`$", l):      # przebieg po TEST
                ids.append(m[4])
                r = nowe.get(m[4])
                if r is None or teza(r) != m[1] or klasa(r) != (m[2], m[3]):
                    self.alarm("KOT-10", f"{skad}: wiersz {m[4]} nie zgadza się z magazynem albo z certyfikatem")
                continue
            m = re.match(r"\s+- (.+?) — rząd (\w+): (\w+); (.*?) `(hyp_\w+)`$", l)
            if not m:
                if "hyp_" in l or STRZALKA in l:
                    self.alarm("KOT-10", f"{skad}: nieczytelny wiersz „{l.strip()[:80]}”")
                continue
            ids.append(m[5])
            r = nowe.get(m[5])
            if r is None or teza(r) != m[1] or r["parent_id"] is not None:
                self.alarm("KOT-10", f"{skad}: wiersz {m[5]} nie zgadza się z magazynem")
                continue
            moje = prawda(m[1])
            if {m[2]: m[3], **dict(x.split(": ") for x in m[4].split(", "))} != moje:
                self.alarm("KOT-10", f"{skad}: werdykty {m[5]} inne niż w rachunku kota")
        return ids

    def _kolejka(self, tekst, nowe, meta):
        ids, ile = czeka(nowe)
        w = self._wiersze(tekst, nowe, "kolejka")
        if sorted(w) != sorted(ids):
            self.alarm("KOT-10", f"kolejka pokazuje {len(w)} tez, a czeka {len(ids)}")
        self._postac(tekst, nowe, "kolejka", [
            f"# Pełna kolejka decyzji: H = {meta['prawo']}, rząd {meta['rzad']}", "",
            f"Czeka {ile} decyzji człowieka obejmujących {len(ids)} tez (wszystkie noce).",
            "Propozycje, nie decyzje. Decyzję podejmuje człowiek: w wątku, w panelu albo w terminalu.", ""], ile)

    def _postac(self, tekst, nowe, skad, naglowek: list[str], pozycji: int):
        """Cały dokument wiersz po wierszu: znany nagłówek, a potem ponumerowane pozycje z tezami pod właściwą propozycją."""
        linie = tekst.split("\n")
        # inne liczby = sprzeczność ze stanem (WETO); te same liczby w innych słowach = nieznana postać (UWAGA)
        liczby = lambda x: re.findall(r"\d+", x)  # noqa: E731
        rozne = [(a, b) for a, b in zip(linie, naglowek) if a != b]
        if rozne or len(linie) < len(naglowek):
            sprzeczne = [a for a, b in rozne if liczby(a) != liczby(b)] or len(linie) < len(naglowek)
            self.alarm("KOT-10", f"{skad}: nagłówek {'sprzeczny z magazynem' if sprzeczne else 'inaczej sformułowany'}: „{rozne[0][0][:80] if rozne else ''}”",
                       WETO if sprzeczne else UWAGA)
        poz, tezy, uwagi = [], {}, {}
        for l in linie[len(naglowek):]:
            if m := re.fullmatch(r"(\d+)\. \*\*((?:TEST|PUBLISH \(udowodnione, wpis do katalogu\)), przesłanka „(.+)”|REJECT/\w+)\*\* \((\d+)\)", l):
                poz.append((int(m[1]), m[2], m[3], int(m[4])))
                tezy[len(poz)] = []
            elif poz and (m := re.fullmatch(r"    - .+ — (?:rząd|DOWIEDZIONA,|OBALONA,) .+ `(hyp_\w+)`", l)):
                tezy[len(poz)].append(m[1])
            elif poz and not tezy[len(poz)] and (m := re.fullmatch(
                    r"    - uwaga: dla (\d+) tez przesłanka jest pusta w co najmniej jednym zakresie; ten zakres nic nie mówi", l)):
                uwagi[len(poz)] = int(m[1])
            elif l and not (pozycji == 0 and l == "Nic nie czeka."):
                self.alarm("KOT-10", f"{skad}: nieznany wiersz „{l.strip()[:80]}”", UWAGA)
        if [p[0] for p in poz] != list(range(1, pozycji + 1)):
            self.alarm("KOT-10", f"{skad}: {len(poz)} pozycji, kot liczy {pozycji}")
        for i, (_, tytul, przesl, ile) in enumerate(poz, 1):
            t = [teza(nowe[x]) for x in tezy[i] if x in nowe]
            prop = {propozycja_rekordu(nowe[x]) for x in tezy[i] if x in nowe}
            puste = sum(algebra.PUSTO in list(prawda(x).values())[1:] for x in t) if tytul.startswith("TEST") else 0
            if ile != len(tezy[i]) or przesl and {x.split(STRZALKA)[0] for x in t} != {przesl} or not przesl and ile != 1 or \
                    {("/".join(filter(None, x))) for x in prop} != {re.split("[ ,]", tytul)[0]} or uwagi.get(i, 0) != puste:
                self.alarm("KOT-10", f"{skad}: pozycja {i} („{tytul}”) nie zgadza się z tezami pod nią")

    def _raport(self, tekst, w, nowe, ids, ile, dzien, meta):
        pok = min(POLITYKA["limit"], ile)
        opis = {"CYKL": "Cykl wykonany.", "HAMULEC": "Bez nowego cyklu: kolejka osiągnęła limit, najpierw decyzje człowieka.",
                "ZAPAS": "Bez nowego cyklu: do kolejki weszły tezy odłożone wcześniej z powodu limitu.",
                "SWIAT_WYCZERPANY": f"Bez nowego cyklu: {POLITYKA['noce_bez_nowej']} kolejne cykle nie dały nowej tezy. Potrzebny inny świat (H, rząd)."}
        if not set(self._wiersze(tekst, nowe, "raport")) <= ids:
            self.alarm("KOT-10", "raport pokazuje tezy, które nie czekają")
        self._postac(tekst, nowe, "raport", [
            f"# Raport nocny {dzien}: H = {meta['prawo']}, rząd {meta['rzad']}", "", opis[w["stan"]], "",
            "| Nowe tezy | Tezy razem | Decyzje zapisane | Nowe decyzje człowieka od poprzedniej nocy | Decyzje czekające |", "|---|---|---|---|---|",
            f"| {w['nowe_tezy']} | {len(nowe)} | {len(nowe) - len(ids)} | {w['decyzje_od_poprzedniej_nocy']} | {ile} |", "",
            f"Odfiltrowane przed zapisem: {w['odfiltrowane'] or 'brak'}. Zatrzymane przez protokół: {w['zatrzymane'] or 'brak'}. "
            f"Kontrola stanu: magazyn spójny, żaden rekord nie zniknął, noc nie zapisała decyzji.", "",
            f"## Do decyzji dziś ({pok} z {ile})", "", "„Nieobalona w zakresie” nie znaczy „udowodniona”.", ""], pok)

    def _kod(self, sha, teraz, ses):
        """Noc i przebiegi po TEST muszą używać kodu z głównej gałęzi, a hash kodu w benchmarkach musi z niego wynikać."""
        if self.lab is None:
            return
        h = _hash_kodu(str(self.lab), sha)
        if h is None:
            self.alarm("KOT-12", f"noc użyła kodu {sha}, którego nie ma na głównej gałęzi matylda-lab")
            return
        rodzic = git(self.repo, "log", "-1", "--format=%P", self.commit).split()
        przed = Zdjecie(self.repo, rodzic[0]) if rodzic else None
        for s in {p.split("/")[1] for p in ses} & set(POLITYKA["sesje"]):
            stare = przed.rekordy(s) if przed and s in przed.sesje() else {}
            for i, r in teraz.rekordy(s).items():
                if i not in stare and r["benchmark_results"] and f"(kod sha256:{h})" not in r["benchmark_results"][0]["sources"][0]:
                    self.alarm("KOT-12", f"{i}: benchmark policzony innym kodem niż {sha}")


def historia(repo, od: str | None, do: str) -> list[str]:
    return git(repo, "rev-list", "--reverse", "--first-parent", f"{od}..{do}" if od else do).split()


def ocen(repo, commity, lab=None) -> tuple[list[Alarm], set[str]]:
    alarmy, dowody = [], set()
    for c in commity:
        o = Ocena(repo, c, lab)
        alarmy += o.wykonaj()
        dowody |= o.dowody
    return alarmy, dowody


def jako_slownik(a: Alarm) -> dict:
    return asdict(a)
