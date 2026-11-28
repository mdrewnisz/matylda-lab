"""Weryfikator rdzenia jako `BenchmarkProvider` Praxis (ADR 0005 w Matylda-praxis, propozycja; Masterplan D-06).

Cienki adapter po stronie rdzenia (ADR 0001 Praxis: integracje są adapterami, pakiet `matylda_praxis` się nie zmienia).
Granice (ADR 0007, propozycja): rdzeń zapisuje do Praxis tylko seedy. Ten moduł NIE przesuwa rekordów w cyklu życia;
`artefakt_z_seeda` daje tylko propozycję artefaktu, którą człowiek (operator Praxis) może przyjąć przy przejściu do WORKING.

Werdykt (słownik rdzenia, bez wzmacniania):
  OBALONA               – jest magma w W_H spełniająca A i nie B (kontrprzykład podany w wyniku);
  NIEOBALONA_W_ZAKRESIE – brak kontrprzykładu wśród |W_H| magm świata; to NIE jest dowód A ⇒ B poza tym zakresem
                          (rząd 3: wszystkie magmy rzędu 3 z prawem H; rząd 4: tylko próbka U4);
  PUSTO_SPELNIONA       – żadna magma w W_H nie spełnia A (implikacja pusta, nic nie mówi).
Benchmark to 1 wywołanie weryfikatora po zakończeniu przebiegu rdzenia; nie wchodzi do budżetów eksperymentów.

Ostatnia linia pola `result` jest maszynowa (`rdzen:werdykt=...;...`) i `odczytaj_werdykt` odtwarza z niej werdykt bez strat.
"""
from __future__ import annotations

import hashlib
import json
import re
from functools import lru_cache
from pathlib import Path

import numpy as np

from .pamiec import Weryfikator
from .swiat import _tablice, zbuduj_swiat

STRZALKA = " ⇒ "
OBALONA = "OBALONA"
NIEOBALONA = "NIEOBALONA_W_ZAKRESIE"
PUSTO = "PUSTO_SPELNIONA"
WERDYKTY = (OBALONA, NIEOBALONA, PUSTO)
_KOD = ("praxis_benchmark.py", "pamiec.py", "swiat.py", "uniwersum4.py", "uniwersum4t.py", "prawa_losowe.py")
_MASZYNOWA = re.compile(r"^rdzen:werdykt=(?P<werdykt>[A-ZĘ_]+);zakres=(?P<zakres>\d+);rzad=(?P<rzad>\w+);"
                        r"uniwersum=sha256:(?P<uniwersum>[0-9a-f]{64});swiat=sha256:(?P<swiat>[0-9a-f]{64});"
                        r"kontrprzyklad=(?P<cex>-?\d+)$")


@lru_cache(maxsize=None)
def hash_uniwersum(rzad) -> str:
    return hashlib.sha256(np.ascontiguousarray(_tablice(rzad)).tobytes()).hexdigest()


@lru_cache(maxsize=None)
def hash_kodu() -> str:
    h = hashlib.sha256()
    for nazwa in _KOD:
        h.update((Path(__file__).parent / nazwa).read_bytes())
    return h.hexdigest()


def znacznik_swiata(prawo: str, rzad, slownik: str) -> str:
    return f"[świat rdzenia: H={prawo}; rząd={rzad}; słownik={slownik}]"


def _zakres_opis(rzad, n: int) -> str:
    if rzad == 3:
        return f"wszystkie magmy rzędu 3 spełniające H (|W_H| = {n})"
    if rzad == "3T":
        return (f"magmy rzędu 3 spełniające H BEZ magm praw wykluczonych (uniwersum4t.WYKLUCZONE) (|W_H| = {n}); "
                f"NIE wszystkie magmy rzędu 3")
    if rzad == "4T":
        return (f"próbka uniwersum treningowego rzędu 4 spełniająca H, bez magm praw wykluczonych (|W_H| = {n}); "
                f"NIE wszystkie magmy rzędu 4")
    return f"próbka zamrożonego uniwersum rzędu 4 spełniająca H (|W_H| = {n}); NIE wszystkie magmy rzędu 4"


@lru_cache(maxsize=None)
def hash_swiata(prawo: str, rzad, slownik: str) -> str:
    """Hash tablic magm należących do W_H (rozróżnia 3 od 3T i różne H przy tym samym uniwersum)."""
    sw = zbuduj_swiat(prawo, rzad, slownik)
    return hashlib.sha256(np.ascontiguousarray(_tablice(rzad)[sw.world]).tobytes()).hexdigest()


def artefakt_z_seeda(wpis: dict, prawo: str, rzad=3, slownik: str = "literaly"):
    """Propozycja `HypothesisArtifact` dla seeda z `prototyp` (wpis z polami a, b, genealogia, werdykt_weryfikatora).
    Nie zapisuje niczego; przejście SEED → WORKING należy do protokołu Praxis i człowieka."""
    from matylda_praxis.domain.models import HypothesisArtifact
    sw = zbuduj_swiat(prawo, rzad, slownik)
    g = wpis.get("genealogia", {})
    return HypothesisArtifact(
        claim=f"{wpis['a']}{STRZALKA}{wpis['b']}",
        scope=f"{znacznik_swiata(prawo, rzad, slownik)} {_zakres_opis(rzad, len(sw.world))}",
        assumptions=("Weryfikacja jest wyczerpująca tylko w zakresie W_H; brak kontrprzykładu nie jest dowodem ogólnym.",),
        evidence_for=(f"Seed z przebudzenia rdzenia: źródło={g.get('zrodlo')}, cykl={g.get('cykl')}, wsparcie={g.get('wsparcie')}; "
                      f"stan pamięci czuwania: {wpis.get('werdykt_weryfikatora')}.",),
        evidence_against=(),
        falsification_condition="Istnieje magma w W_H, która spełnia A i nie spełnia B.",
        next_test="Benchmark: weryfikator rdzenia (matylda_rdzen.praxis_benchmark), 1 wywołanie na W_H.",
        exploration_cost="5 min",
    )


def _rozbierz(artifact, prawo, rzad, slownik):
    zn = znacznik_swiata(prawo, rzad, slownik)
    if zn not in artifact.scope:
        raise ValueError(f"Artefakt nie należy do świata tego dostawcy (brak znacznika {zn} w scope)")
    if artifact.claim.count(STRZALKA) != 1:
        raise ValueError("Twierdzenie musi mieć postać 'A ⇒ B'")
    a, b = (x.strip() for x in artifact.claim.split(STRZALKA))
    if a == b:
        raise ValueError("Teza A ⇒ A jest trywialna; benchmark odmawia")
    return a, b


def werdykt_rdzenia(prawo: str, rzad, slownik: str, a: str, b: str) -> dict:
    sw = zbuduj_swiat(prawo, rzad, slownik)
    if a not in sw.concepts or b not in sw.concepts:
        raise ValueError(f"Nieznane pojęcie w świecie: {a!r} lub {b!r}")
    n = len(sw.world)
    if not sw.concepts[a][sw.world].any():
        return {"werdykt": PUSTO, "zakres": n, "kontrprzyklad": -1}
    cex = Weryfikator(sw, cex_cap=1).sprawdz(a, b)
    return {"werdykt": OBALONA if cex else NIEOBALONA, "zakres": n, "kontrprzyklad": cex[0] if cex else -1}


def kontrakt(prawo: str, rzad, slownik: str, a: str, b: str, wpis: dict | None = None) -> dict:
    """Słownik zgodny z `CallableBenchmarkProvider` (baseline, sources, existing_solution_search, result)."""
    sw = zbuduj_swiat(prawo, rzad, slownik)
    w = werdykt_rdzenia(prawo, rzad, slownik, a, b)
    k = len(sw.names)
    p_los = len(sw.E) / (k * (k - 1))
    uh = hash_uniwersum(rzad)
    if w["werdykt"] == OBALONA:
        m = w["kontrprzyklad"]
        tab = _tablice(rzad)[m].tolist()
        opis = (f"WERDYKT: OBALONA. Kontrprzykład: magma #{m} z tablicą działania {json.dumps(tab)} spełnia H i A, nie spełnia B. "
                f"Obalenie jest ostateczne (1 magma wystarcza).")
    elif w["werdykt"] == NIEOBALONA:
        opis = (f"WERDYKT: NIEOBALONA_W_ZAKRESIE. Brak kontrprzykładu w zakresie: {_zakres_opis(rzad, w['zakres'])}. "
                f"To nie jest dowód A ⇒ B poza tym zakresem ani dla magm innych rzędów.")
    else:
        opis = (f"WERDYKT: PUSTO_SPELNIONA. Żadna magma w W_H nie spełnia A (|W_H| = {w['zakres']}); "
                f"implikacja jest pusta i nie niesie wiedzy.")
    maszynowa = (f"rdzen:werdykt={w['werdykt']};zakres={w['zakres']};rzad={rzad};uniwersum=sha256:{uh};"
                 f"swiat=sha256:{hash_swiata(prawo, rzad, slownik)};"
                 f"kontrprzyklad={w['kontrprzyklad']}")
    wpis = wpis or {}
    stan = wpis.get("werdykt_weryfikatora")
    return {
        "baseline": (f"Linia bazowa = losowa kandydatura w tym świecie: odsetek implikacji nieobalonych w zakresie W_H wśród "
                     f"{k}·{k - 1} par pojęć, p_los = {p_los:.3f} (prior dla pojedynczej tezy, nie porównanie intuicji). "
                     f"Porównania intuicji przy równym budżecie nie dotyczą pojedynczej tezy: raporty rdzenia (rdzen/wyniki)."),
        "sources": [f"weryfikator: matylda_rdzen.pamiec.Weryfikator (kod sha256:{hash_kodu()})",
                    f"świat: H={prawo}; rząd={rzad}; słownik={slownik}; |W_H|={w['zakres']}; W_H sha256:{hash_swiata(prawo, rzad, slownik)}",
                    f"uniwersum: sha256:{uh}"],
        "existing_solution_search": (f"Pamięć czuwania rdzenia przed benchmarkiem: {stan or 'brak danych'} "
                                     f"(WYNIKA_Z_WIEDZY = przechodnio ze skontrowanych krawędzi, każda tylko w zakresie). "
                                     f"Literatury nie przeszukiwano: świat syntetyczny, weryfikacja wyczerpująca w W_H."),
        "result": f"{opis}\n{maszynowa}",
    }


def odczytaj_werdykt(result: str) -> dict:
    """Odwrotność ostatniej linii `result`. Rzuca ValueError, jeśli linii brak (np. ktoś dopisał/obciął wynik)."""
    linia = result.strip().splitlines()[-1]
    m = _MASZYNOWA.match(linia)
    if not m or m["werdykt"] not in WERDYKTY:
        raise ValueError("Brak maszynowej linii werdyktu rdzenia")
    if (m["werdykt"] == OBALONA) != (int(m["cex"]) >= 0):
        raise ValueError("Niespójna linia werdyktu: OBALONA wymaga kontrprzykładu i tylko ona go ma")
    rz = m["rzad"]
    return {"werdykt": m["werdykt"], "zakres": int(m["zakres"]), "rzad": int(rz) if rz.isdigit() else rz,
            "uniwersum": m["uniwersum"], "swiat": m["swiat"], "kontrprzyklad": int(m["cex"])}


def dostawca(prawo: str, rzad=3, slownik: str = "literaly", wpisy: list[dict] | None = None):
    """`CallableBenchmarkProvider` związany z jednym światem. `wpisy` (z `prototyp`) dają kontekst pamięci czuwania."""
    from matylda_praxis.adapters.benchmark import CallableBenchmarkProvider
    po_tezie = {f"{w['a']}{STRZALKA}{w['b']}": w for w in (wpisy or [])}

    def run(request):
        a, b = _rozbierz(request.artifact, prawo, rzad, slownik)
        return kontrakt(prawo, rzad, slownik, a, b, po_tezie.get(f"{a}{STRZALKA}{b}"))

    return CallableBenchmarkProvider(run)
