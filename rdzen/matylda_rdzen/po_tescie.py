"""Druga decyzja po TEST (ADR 0008 Praxis, decyzja Michała 28.12.2026: „Dowód otwiera drugą decyzję”).

    python -m matylda_rdzen.po_tescie --katalog …/sesje [--sesja proba] [--limit 10] [--sucho]

Dla każdej tezy z decyzją TEST szuka dowodu albo kontrprzykładu. Gdy oba kontrolery go przyjmą, zakłada w Praxis nowy przebieg powiązany
z poprzednim i prowadzi go najwyżej do recenzji. Decyzję (PUBLISH = wpis do katalogu twierdzeń, REJECT/FALSIFIED) podejmuje człowiek na
zwykłej liście. Tezy nierozstrzygnięte zostają na TEST i nie zajmują kolejki.

- Limit decyzji działa jak w nocy: grupa, która się nie mieści, czeka na następne uruchomienie.
- Ponowne uruchomienie jest bezpieczne: dokańcza przerwane przebiegi i nie zakłada drugich.
- `--sucho` tylko liczy i niczego nie zapisuje.
Noc tego nie uruchamia. Przed użyciem na prawdziwym stanie kot musi znać przebiegi z `parent_id` i PUBLISH.
"""
from __future__ import annotations

import argparse
import json
import sys

from .certyfikat_tezy import DOWIEDZIONA, KontrolerCertyfikatow, dopisz, sprawdz, werdykt_rekordu, znajdz
from .cykl_praxis import _BezZgody, negatywna_pamiec, przeslanka
from .gui.serwer import Panel, _json
from .nocny import LIMIT, _kolejka_md, _pozycje
from .praxis_benchmark import dostawca
from .s1 import SLOWNIK


class RecenzentCertyfikatu:
    """Deterministyczny recenzent przebiegu z certyfikatem. Praxis nie zna rekomendacji „opublikuj”, więc dla dowodu recenzja mówi TEST
    i wprost pisze, że nie znalazła zarzutu do prawdziwości; propozycję PUBLISH tworzy `propozycja_decyzji`."""

    def review(self, request):
        from matylda_praxis.domain.models import HostileReviewDraft
        from matylda_praxis.domain.types import ReviewRecommendation as R
        w = werdykt_rekordu(request.benchmark.result, request.artifact.scope, request.artifact.claim)
        wspolne = dict(existing_solution_search=request.benchmark.existing_solution_search,
                       hidden_assumptions=("Działanie jest łączne, a nośnik niepusty.", "Oba kontrolery i definicje pojęć są poprawne.",
                                           "Literał a·b=c dotyczy tylko półgrup, które zawierają te elementy."))
        if w["werdykt"] == DOWIEDZIONA:
            return HostileReviewDraft(
                strongest_objection="Dowód rozstrzyga prawdziwość, a nie nowość ani wagę: to może być znany, prosty fakt o półgrupach.",
                counterexample="brak; dowód wyklucza go dla każdej półgrupy",
                falsification_test="Wskazać krok certyfikatu, który nie jest jedną zamianą według prawa A.",
                minimum_evidence_required="Błąd w certyfikacie albo w obu kontrolerach.", recommendation=R.TEST, confidence=0.99, **wspolne)
        return HostileReviewDraft(
            strongest_objection=f"Teza jest obalona ({w['klasa']}).", counterexample=f"{w['klasa']}; tablica jest w wyniku benchmarku",
            falsification_test="Już wykonany: tablica spełnia łączność i A, a nie spełnia B.",
            minimum_evidence_required="Wykazanie, że tablica nie jest łączna, nie spełnia A albo spełnia B.",
            recommendation=R.REJECT, confidence=0.99, **wspolne)


def _dokoncz(repo, r, certyfikat: str, prawo: str, rzad) -> str | None:
    """Preflight → benchmark z certyfikatem → recenzja, od miejsca, w którym przebieg stanął. Zwraca powód zatrzymania albo None."""
    from matylda_praxis.adapters.benchmark import CallableBenchmarkProvider
    from matylda_praxis.protocol.lifecycle import run_preflight
    from matylda_praxis.protocol.service import PraxisService
    if not any(c.passed for c in r.preflight_checks):
        nowy, check = run_preflight(r, peers=repo.list(), negative_claims=negatywna_pamiec(repo))
        repo.save(nowy, expected_revision=r.revision)
        if not check.passed:
            return "PREFLIGHT " + ", ".join(f"{i.code}:{i.field}" for i in check.issues)
    zwykly = dostawca(prawo, rzad, SLOWNIK)

    def benchmark(request):
        d = zwykly.benchmark(request)
        return dopisz({k: getattr(d, k) for k in ("baseline", "sources", "existing_solution_search", "result")}, request.artifact.claim, certyfikat)
    svc = PraxisService(repo, CallableBenchmarkProvider(benchmark), RecenzentCertyfikatu(), _BezZgody())
    if not r.benchmark_results:
        svc.benchmark(r.id)
    if not r.hostile_reviews:
        svc.review(r.id)
    return None


def po_tescie(katalog, sesja: str = "proba", limit: int = LIMIT, sucho: bool = False) -> dict:
    from matylda_praxis.application import ReferenceApplication
    from matylda_praxis.domain.types import DecisionType
    if limit < 1:
        raise ValueError("limit musi być dodatni")
    panel = Panel(katalog)
    d = panel._sesja(sesja)
    meta = _json(d / "sesja.json")
    if meta["prawo"] != "łączna":
        raise ValueError("dowodnik zna tylko półgrupy (H = łączna)")
    repo = panel._repo(d)
    rekordy = repo.list()
    dzieci = {r.parent_id: r for r in rekordy if r.parent_id}
    app = ReferenceApplication(repo, KontrolerCertyfikatow())
    poz = _pozycje(panel.kolejka(sesja))
    otwarte = {p["tezy"][0]["przeslanka"] for p in poz if p["rodzaj"] == "udowodnione"}
    czeka = len(poz)
    w = {"po_TEST": 0, "nowe": [], "dokonczone": [], "zatrzymane": {}, "odlozone_limit": [], "nierozstrzygniete": [], "juz_zalozone": 0}
    for r in sorted(rekordy, key=lambda r: (przeslanka(r.artifact.claim), r.artifact.claim)):
        if r.disposition is not DecisionType.TEST:
            continue
        w["po_TEST"] += 1
        teza, dz = r.artifact.claim, dzieci.get(r.id)
        if dz is not None and (dz.decision_memos or dz.hostile_reviews):
            w["juz_zalozone"] += 1
            continue
        cert = znajdz(teza)
        wynik = sprawdz(teza, cert) if cert else None
        if wynik is None:
            w["nierozstrzygniete"].append(teza)
            continue
        grupa = przeslanka(teza) if wynik["werdykt"] == DOWIEDZIONA else None
        if grupa is None or grupa not in otwarte:          # nowa decyzja na liście człowieka
            if czeka >= limit:
                w["odlozone_limit"].append(teza)
                continue
            czeka += 1
            otwarte |= {grupa} - {None}
        if not sucho:
            if dz is None:
                nowy = app.resume(r.id, {"new_basis": f"Certyfikat przyjęty przez dwa kontrolery: {wynik['opis']}.", "certificate": cert})
            powod = _dokoncz(repo, dz or nowy, cert, meta["prawo"], meta["rzad"])
            if powod:
                w["zatrzymane"][teza] = powod
                continue
        w["nowe" if dz is None else "dokonczone"].append(f"{teza}: {wynik['werdykt']}")
    if not sucho:
        poz = _pozycje(panel.kolejka(sesja))
        czeka = len(poz)
        (d / "KOLEJKA_DECYZJI.md").write_text(_kolejka_md(meta, poz), encoding="utf-8")
    return {**w, "decyzji_czeka": czeka, "limit": limit, "sucho": sucho}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--katalog", required=True)
    ap.add_argument("--sesja", default="proba")
    ap.add_argument("--limit", type=int, default=LIMIT)
    ap.add_argument("--sucho", action="store_true", help="tylko policz, niczego nie zapisuj")
    a = ap.parse_args(argv)
    w = po_tescie(a.katalog, a.sesja, a.limit, a.sucho)
    print(json.dumps(w, ensure_ascii=False, indent=1))
    return 1 if w["zatrzymane"] else 0


if __name__ == "__main__":
    sys.exit(main())
