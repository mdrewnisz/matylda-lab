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

Test poza zakresem (wybór Michała 29.11, wariant 2): artefakt tezy z rzędu 3 deklaruje w `scope` drugi zakres, U4S
(rząd 4 domknięty na izomorfizm; to PRÓBKA magm rzędu 4, nie wszystkie). Benchmark sprawdza oba zakresy; teza jest
OBALONA, gdy kontrprzykład jest w którymkolwiek, PUSTO_SPELNIONA tylko wtedy, gdy A jest puste w obu. Literały a·b=c
czyta się na nośniku {0,…,n−1}: w rzędzie 4 to to samo zdanie o etykietowanych elementach, a nie jego obraz izomorficzny.
"""
from __future__ import annotations

import hashlib
import json
import re
from functools import lru_cache
from pathlib import Path

import numpy as np

from .pamiec import Weryfikator
from .swiat import _tablice as _tablice_swiata, zbuduj_swiat as _zbuduj_swiat

STRZALKA = " ⇒ "
OBALONA = "OBALONA"
NIEOBALONA = "NIEOBALONA_W_ZAKRESIE"
PUSTO = "PUSTO_SPELNIONA"
WERDYKTY = (OBALONA, NIEOBALONA, PUSTO)
_KOD = ("praxis_benchmark.py", "pamiec.py", "swiat.py", "uniwersum4.py", "uniwersum4t.py", "uniwersum4s.py", "uniwersum4l.py", "uniwersum_grupy.py", "prawa_losowe.py")
POZA_ZAKRESEM = {3: "4S"}        # test poza zakresem dla H BEZ łączności (decyzja Michała 29.11); z łącznością: niżej
POZA_ZAKRESEM_LACZNA = {3: ("4L", "G5", "G6")}  # H z łącznością: pełny rząd 4 (29.11) + wszystkie grupy rzędu 5 i 6 (29.11)
_GRUPY = ("G5", "G6")


def _tablice(rzad):
    if rzad == "4L":
        from .uniwersum4l import wczytaj
        return wczytaj()
    if rzad in _GRUPY:
        from .uniwersum_grupy import rzad_z_nazwy, wczytaj as wg
        return wg(rzad_z_nazwy(rzad))
    return _tablice_swiata(rzad)


class _SwiatDodatkowy:
    """Świat w uniwersum użytym tylko jako zakres poza zakresem (4L, G5, G6): same `world` i `concepts`."""
    def __init__(self, prawo, rzad, slownik):
        if rzad == "4L":
            from .uniwersum4l import swiat
            self.world, self.concepts = swiat(prawo, slownik)
        else:
            from .uniwersum_grupy import rzad_z_nazwy, swiat
            self.world, self.concepts = swiat(prawo, rzad_z_nazwy(rzad), slownik)


TYLKO_POZA = ("4L",) + _GRUPY


def zbuduj_swiat(prawo, rzad, slownik):
    return _SwiatDodatkowy(prawo, rzad, slownik) if rzad in TYLKO_POZA else _zbuduj_swiat(prawo, rzad, slownik)


def _krotka(x):
    return () if x is None else tuple(x) if isinstance(x, (tuple, list)) else (x,)


def poza_domyslne(prawo: str, rzad) -> tuple:
    """Zakresy poza zakresem dla tezy (krotka, może być pusta): dla H z łącznością pełny rząd 4 i wszystkie grupy
    rzędu 5 i 6, w pozostałych przypadkach POZA_ZAKRESEM."""
    if "łączna" in prawo.split(" ∧ ") and rzad in POZA_ZAKRESEM_LACZNA:
        return _krotka(POZA_ZAKRESEM_LACZNA[rzad])
    return _krotka(POZA_ZAKRESEM.get(rzad))
_ZNACZNIK_POZA = re.compile(r"\[test poza zakresem: rząd=(?P<rzad>\w+)\]")
_POZA = (r";poza=(?P<p_rzad>\w+):(?P<p_werdykt>[A-ZĘ_]+):(?P<p_zakres>\d+):(?P<p_cex>-?\d+):"
         r"uniwersum=sha256:(?P<p_uniwersum>[0-9a-f]{64}):swiat=sha256:(?P<p_swiat>[0-9a-f]{64})")
_MASZYNOWA = re.compile(r"^rdzen:werdykt=(?P<werdykt>[A-ZĘ_]+);zakres=(?P<zakres>\d+);rzad=(?P<rzad>\w+);"
                        r"uniwersum=sha256:(?P<uniwersum>[0-9a-f]{64});swiat=sha256:(?P<swiat>[0-9a-f]{64});"
                        r"kontrprzyklad=(?P<cex>-?\d+)(?P<pozy>(?:" + re.sub(r"\(\?P<\w+>", "(?:", _POZA) + r")*)$")
_POZA_RE = re.compile(_POZA)


@lru_cache(maxsize=None)
def hash_uniwersum(rzad) -> str:
    return hashlib.sha256(np.ascontiguousarray(_tablice(rzad)).tobytes()).hexdigest()


@lru_cache(maxsize=None)
def hash_kodu() -> str:
    h = hashlib.sha256()
    for nazwa in _KOD:
        h.update((Path(__file__).parent / nazwa).read_bytes())
    return h.hexdigest()


_ZNACZNIK_SWIATA = re.compile(r"\[świat rdzenia: H=(?P<prawo>[^;]+); rząd=(?P<rzad>[^;]+); słownik=(?P<slownik>[^\]]+)\]")


def swiat_z_zakresu(scope: str):
    """(prawo, rząd) z znacznika świata w `scope` artefaktu albo None."""
    m = _ZNACZNIK_SWIATA.search(scope)
    return None if m is None else (m["prawo"], int(m["rzad"]) if m["rzad"].isdigit() else m["rzad"])


def znacznik_swiata(prawo: str, rzad, slownik: str) -> str:
    return f"[świat rdzenia: H={prawo}; rząd={rzad}; słownik={slownik}]"


def _zakres_opis(rzad, n: int) -> str:
    if rzad in _GRUPY:
        return (f"WSZYSTKIE etykietowane GRUPY rzędu {rzad[1:]} spełniające H (|W_H| = {n}); tylko grupy, "
                f"NIE wszystkie magmy ani półgrupy rzędu {rzad[1:]}")
    if rzad == 3:
        return f"wszystkie magmy rzędu 3 spełniające H (|W_H| = {n})"
    if rzad == "3T":
        return (f"magmy rzędu 3 spełniające H BEZ magm praw wykluczonych (uniwersum4t.WYKLUCZONE) (|W_H| = {n}); "
                f"NIE wszystkie magmy rzędu 3")
    if rzad == "4T":
        return (f"próbka uniwersum treningowego rzędu 4 spełniająca H, bez magm praw wykluczonych (|W_H| = {n}); "
                f"NIE wszystkie magmy rzędu 4")
    if rzad == "4L":
        return (f"WSZYSTKIE łączne magmy rzędu 4 spełniające H (|W_H| = {n}; uniwersum 3492 półgrup, OEIS A023814); "
                f"sprawdzenie wyczerpujące w rzędzie 4")
    if rzad == "4S":
        return (f"próbka U4S (U4 domknięte na 24 przeetykietowania) spełniająca H (|W_H| = {n}); "
                f"NIE wszystkie magmy rzędu 4: może nie zawierać żadnego modelu danej przesłanki (wtedy test jest pusty)")
    return f"próbka zamrożonego uniwersum rzędu 4 spełniająca H (|W_H| = {n}); NIE wszystkie magmy rzędu 4"


@lru_cache(maxsize=None)
def hash_swiata(prawo: str, rzad, slownik: str) -> str:
    """Hash tablic magm należących do W_H (rozróżnia 3 od 3T i różne H przy tym samym uniwersum)."""
    sw = zbuduj_swiat(prawo, rzad, slownik)
    return hashlib.sha256(np.ascontiguousarray(_tablice(rzad)[sw.world]).tobytes()).hexdigest()


_DOMYSLNIE = object()


def _poza_dla(prawo, rzad, poza) -> tuple:
    return poza_domyslne(prawo, rzad) if poza is _DOMYSLNIE else _krotka(poza)


def _opis_dodatkowego(poza) -> str:
    if poza == "4L":
        return ("Zakres 4L to WSZYSTKIE magmy rzędu 4 spełniające H (sprawdzenie wyczerpujące w rzędzie 4); "
                "brak kontrprzykładu nie jest dowodem dla rzędów ≥ 5.")
    if poza in _GRUPY:
        return (f"Zakres {poza} to tylko grupy rzędu {poza[1:]} (wszystkie etykietowane); obalenie jest ostateczne, "
                f"brak kontrprzykładu nic nie mówi o niegrupach.")
    return f"Zakres {poza} jest próbką; brak kontrprzykładu w nim nie jest dowodem dla tego rzędu."


def artefakt_z_seeda(wpis: dict, prawo: str, rzad=3, slownik: str = "literaly", poza=_DOMYSLNIE):
    """Propozycja `HypothesisArtifact` dla seeda z `prototyp` (wpis z polami a, b, genealogia, werdykt_weryfikatora).
    `poza` (domyślnie poza_domyslne(prawo, rzad), None = bez testu poza zakresem) dopisuje do zakresu drugie uniwersum.
    Nie zapisuje niczego; przejście SEED → WORKING należy do protokołu Praxis i człowieka."""
    from matylda_praxis.domain.models import HypothesisArtifact
    sw = zbuduj_swiat(prawo, rzad, slownik)
    g = wpis.get("genealogia", {})
    if rzad in TYLKO_POZA:
        raise ValueError(f"Rząd {rzad} służy tylko jako zakres poza zakresem (test tez z rzędu 3), nie jako świat seedów")
    poza = _poza_dla(prawo, rzad, poza)
    scope = f"{znacznik_swiata(prawo, rzad, slownik)} {_zakres_opis(rzad, len(sw.world))}"
    zal = ("Weryfikacja jest wyczerpująca tylko w zakresie W_H; brak kontrprzykładu nie jest dowodem ogólnym.",)
    falsyf = "Istnieje magma w W_H, która spełnia A i nie spełnia B."
    if poza:
        for pz in poza:
            sp = zbuduj_swiat(prawo, pz, slownik)
            scope += f" [test poza zakresem: rząd={pz}] oraz {_zakres_opis(pz, len(sp.world))}"
        zal += ("Literały a·b=c czytane na nośniku {0,…,n−1}: w dodatkowych zakresach to to samo zdanie o etykietach, "
                "nie obraz izomorficzny tezy.",) + tuple(_opis_dodatkowego(pz) for pz in poza)
        falsyf = (f"Istnieje magma w W_H (rząd {rzad}) albo w W_H któregoś z zakresów {', '.join(map(str, poza))}, "
                  f"która spełnia A i nie spełnia B.")
    return HypothesisArtifact(
        claim=f"{wpis['a']}{STRZALKA}{wpis['b']}",
        scope=scope,
        assumptions=zal,
        evidence_for=(f"Seed z przebudzenia rdzenia: źródło={g.get('zrodlo')}, cykl={g.get('cykl')}, wsparcie={g.get('wsparcie')}; "
                      f"stan pamięci czuwania: {wpis.get('werdykt_weryfikatora')}.",),
        evidence_against=(),
        falsification_condition=falsyf,
        next_test=("Benchmark: weryfikator rdzenia (matylda_rdzen.praxis_benchmark), 1 wywołanie na każdy zakres W_H."),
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
    zn_poza = [int(z) if z.isdigit() else z for z in _ZNACZNIK_POZA.findall(artifact.scope)]
    if len(set(zn_poza)) != len(zn_poza):
        raise ValueError("Artefakt deklaruje ten sam zakres poza zakresem więcej niż raz")
    return a, b, tuple(zn_poza)


def werdykt_rdzenia(prawo: str, rzad, slownik: str, a: str, b: str) -> dict:
    sw = zbuduj_swiat(prawo, rzad, slownik)
    if rzad in TYLKO_POZA:                             # uniwersa dodatkowe: bezpośrednie sprawdzenie A ∧ ¬B w W_H
        if a not in sw.concepts or b not in sw.concepts:
            raise ValueError(f"Nieznane pojęcie w świecie: {a!r} lub {b!r}")
        n = len(sw.world)
        A, B = sw.concepts[a][sw.world], sw.concepts[b][sw.world]
        if not A.any():
            return {"werdykt": PUSTO, "zakres": n, "kontrprzyklad": -1}
        zle = np.nonzero(A & ~B)[0]
        return {"werdykt": OBALONA if len(zle) else NIEOBALONA, "zakres": n,
                "kontrprzyklad": int(sw.world[zle[0]]) if len(zle) else -1}
    if a not in sw.concepts or b not in sw.concepts:
        raise ValueError(f"Nieznane pojęcie w świecie: {a!r} lub {b!r}")
    n = len(sw.world)
    if not sw.concepts[a][sw.world].any():
        return {"werdykt": PUSTO, "zakres": n, "kontrprzyklad": -1}
    cex = Weryfikator(sw, cex_cap=1).sprawdz(a, b)
    return {"werdykt": OBALONA if cex else NIEOBALONA, "zakres": n, "kontrprzyklad": cex[0] if cex else -1}


def _opis(w: dict, rzad) -> str:
    if w["werdykt"] == OBALONA:
        m = w["kontrprzyklad"]
        tab = _tablice(rzad)[m].tolist()
        return (f"OBALONA. Kontrprzykład: magma #{m} uniwersum rzędu {rzad} z tablicą działania {json.dumps(tab)} "
                f"spełnia H i A, nie spełnia B. Obalenie jest ostateczne (1 magma wystarcza).")
    if w["werdykt"] == NIEOBALONA:
        return (f"NIEOBALONA_W_ZAKRESIE. Brak kontrprzykładu w zakresie: {_zakres_opis(rzad, w['zakres'])}. "
                f"To nie jest dowód A ⇒ B poza tym zakresem ani dla magm innych rzędów.")
    return (f"PUSTO_SPELNIONA. Żadna magma w W_H nie spełnia A (rząd {rzad}, |W_H| = {w['zakres']}); "
            f"implikacja jest pusta i nie niesie wiedzy.")


def werdykt_laczny(czesci: list[str]) -> str:
    """Werdykt tezy o zakresie złożonym: OBALONA, gdy obalona w którymkolwiek zakresie; PUSTO tylko gdy A puste wszędzie."""
    if OBALONA in czesci:
        return OBALONA
    return PUSTO if all(c == PUSTO for c in czesci) else NIEOBALONA


def kontrakt(prawo: str, rzad, slownik: str, a: str, b: str, wpis: dict | None = None, poza=None) -> dict:
    """Słownik zgodny z `CallableBenchmarkProvider` (baseline, sources, existing_solution_search, result).
    `poza`: zakresy poza zakresem zadeklarowane w artefakcie (krotka, np. ("4L", "G5", "G6")); pusta/None = tylko W_H."""
    sw = zbuduj_swiat(prawo, rzad, slownik)
    w = werdykt_rdzenia(prawo, rzad, slownik, a, b)
    k = len(sw.names)
    p_los = len(sw.E) / (k * (k - 1))
    uh = hash_uniwersum(rzad)
    maszynowa = (f"rdzen:werdykt={w['werdykt']};zakres={w['zakres']};rzad={rzad};uniwersum=sha256:{uh};"
                 f"swiat=sha256:{hash_swiata(prawo, rzad, slownik)};"
                 f"kontrprzyklad={w['kontrprzyklad']}")
    opis = f"WERDYKT w W_H (rząd {rzad}): {_opis(w, rzad)}"
    zrodla = [f"weryfikator: matylda_rdzen.pamiec.Weryfikator (kod sha256:{hash_kodu()})",
              f"świat: H={prawo}; rząd={rzad}; słownik={slownik}; |W_H|={w['zakres']}; W_H sha256:{hash_swiata(prawo, rzad, slownik)}",
              f"uniwersum: sha256:{uh}"]
    poza = _krotka(poza)
    if poza:
        czesci, opisy = [w["werdykt"]], []
        for pz in poza:
            wp = werdykt_rdzenia(prawo, pz, slownik, a, b)
            hp, sp = hash_uniwersum(pz), hash_swiata(prawo, pz, slownik)
            maszynowa += (f";poza={pz}:{wp['werdykt']}:{wp['zakres']}:{wp['kontrprzyklad']}:"
                          f"uniwersum=sha256:{hp}:swiat=sha256:{sp}")
            czesci.append(wp["werdykt"])
            opisy.append(f"Test poza zakresem, W_H (rząd {pz}): {_opis(wp, pz)}")
            zrodla += [f"świat poza zakresem: H={prawo}; rząd={pz}; |W_H|={wp['zakres']}; W_H sha256:{sp}",
                       f"uniwersum poza zakresem ({pz}): sha256:{hp}"]
        opis = "\n".join([f"WERDYKT ŁĄCZNY: {werdykt_laczny(czesci)}.", opis] + opisy)
    wpis = wpis or {}
    stan = wpis.get("werdykt_weryfikatora")
    return {
        "baseline": (f"Linia bazowa = losowa kandydatura w tym świecie: odsetek implikacji nieobalonych w zakresie W_H wśród "
                     f"{k}·{k - 1} par pojęć, p_los = {p_los:.3f} (prior dla pojedynczej tezy, nie porównanie intuicji). "
                     f"Porównania intuicji przy równym budżecie nie dotyczą pojedynczej tezy: raporty rdzenia (rdzen/wyniki)."),
        "sources": zrodla,
        "existing_solution_search": (f"Pamięć czuwania rdzenia przed benchmarkiem: {stan or 'brak danych'} "
                                     f"(WYNIKA_Z_WIEDZY = przechodnio ze skontrowanych krawędzi rzędu {rzad}, każda tylko w zakresie). "
                                     f"Literatury nie przeszukiwano: świat syntetyczny, weryfikacja wyczerpująca w W_H."),
        "result": f"{opis}\n{maszynowa}",
    }


def _rz(x: str):
    return int(x) if x.isdigit() else x


def odczytaj_werdykt(result: str) -> dict:
    """Odwrotność ostatniej linii `result`. Rzuca ValueError, jeśli linii brak (np. ktoś dopisał/obciął wynik).
    `werdykt` to werdykt ŁĄCZNY po wszystkich zadeklarowanych zakresach; `werdykt_w_zakresie` dotyczy tylko W_H rzędu
    `rzad`; `poza` to lista części testu poza zakresem (pusta, gdy artefakt ich nie deklaruje). `kontrprzyklad` wskazuje magmę w uniwersum `kontrprzyklad_rzad`."""
    linia = result.strip().splitlines()[-1]
    m = _MASZYNOWA.match(linia)
    if not m or m["werdykt"] not in WERDYKTY:
        raise ValueError("Brak maszynowej linii werdyktu rdzenia")
    pozy = [{"werdykt": p["p_werdykt"], "zakres": int(p["p_zakres"]), "rzad": _rz(p["p_rzad"]),
             "uniwersum": p["p_uniwersum"], "swiat": p["p_swiat"], "kontrprzyklad": int(p["p_cex"])}
            for p in _POZA_RE.finditer(m["pozy"])]
    if len({str(p["rzad"]) for p in pozy}) != len(pozy):
        raise ValueError("Niespójna linia werdyktu: ten sam zakres poza zakresem więcej niż raz")
    for wer, cex in [(m["werdykt"], int(m["cex"]))] + [(p["werdykt"], p["kontrprzyklad"]) for p in pozy]:
        if wer not in WERDYKTY:
            raise ValueError("Brak maszynowej linii werdyktu rdzenia")
        if (wer == OBALONA) != (cex >= 0):
            raise ValueError("Niespójna linia werdyktu: OBALONA wymaga kontrprzykładu i tylko ona go ma")
    out = {"werdykt": werdykt_laczny([m["werdykt"]] + [p["werdykt"] for p in pozy]) if pozy else m["werdykt"],
           "werdykt_w_zakresie": m["werdykt"], "zakres": int(m["zakres"]), "rzad": _rz(m["rzad"]),
           "uniwersum": m["uniwersum"], "swiat": m["swiat"], "kontrprzyklad": int(m["cex"]),
           "kontrprzyklad_w_zakresie": int(m["cex"]), "kontrprzyklad_rzad": _rz(m["rzad"]) if int(m["cex"]) >= 0 else None,
           "poza": pozy}
    if m["werdykt"] != OBALONA:
        pierwsza = next((p for p in pozy if p["werdykt"] == OBALONA), None)
        if pierwsza:
            out["kontrprzyklad"], out["kontrprzyklad_rzad"] = pierwsza["kontrprzyklad"], pierwsza["rzad"]
    return out


def poza_zadeklarowane(scope: str) -> tuple:
    """Zakresy poza zakresem zadeklarowane znacznikami `[test poza zakresem: rząd=…]` w scope artefaktu."""
    return tuple(_rz(z) for z in _ZNACZNIK_POZA.findall(scope))


def odczytaj_werdykt_artefaktu(result: str, scope: str) -> dict:
    """`odczytaj_werdykt` + sprawdzenie, że linia maszynowa niesie DOKŁADNIE zakresy zadeklarowane w artefakcie.
    Linia obcięta na granicy segmentu `;poza=…` jest składniowo poprawna, ale gubi zakres (i może zmienić werdykt
    łączny); tu jest odrzucana (recenzja 29.11)."""
    w = odczytaj_werdykt(result)
    if sorted(map(str, poza_zadeklarowane(scope))) != sorted(str(p["rzad"]) for p in w["poza"]):
        raise ValueError("Linia werdyktu nie zgadza się z zakresami poza zakresem zadeklarowanymi w artefakcie")
    return w


def dostawca(prawo: str, rzad=3, slownik: str = "literaly", wpisy: list[dict] | None = None):
    """`CallableBenchmarkProvider` związany z jednym światem. `wpisy` (z `prototyp`) dają kontekst pamięci czuwania.
    Test poza zakresem wykonuje się tylko wtedy, gdy ARTEFAKT go deklaruje (znacznik w `scope`): benchmark sprawdza to,
    co teza deklaruje, i nic więcej."""
    from matylda_praxis.adapters.benchmark import CallableBenchmarkProvider
    po_tezie = {f"{w['a']}{STRZALKA}{w['b']}": w for w in (wpisy or [])}

    def run(request):
        a, b, poza = _rozbierz(request.artifact, prawo, rzad, slownik)
        return kontrakt(prawo, rzad, slownik, a, b, po_tezie.get(f"{a}{STRZALKA}{b}"), poza=poza)

    return CallableBenchmarkProvider(run)
