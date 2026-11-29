"""Pełny cykl badacza: rdzeń (czuwanie → sen → przebudzenie) → protokół Praxis aż do decyzji człowieka.

    python -m matylda_rdzen.cykl_praxis zasiej  --prawo łączna --rzad 3 --ziarno 0 --wyj KATALOG   # RDZEŃ: tylko seedy
    python -m matylda_rdzen.cykl_praxis prowadz --wyj KATALOG --prawo łączna --rzad 3              # OPERATOR: osobna komenda
    python -m matylda_rdzen.cykl_praxis decyduj --magazyn KATALOG/praxis.sqlite3 --id hyp_... --decyzja REJECT \
        --powod FALSIFIED --uzasadnienie "..." --operator <kto>    # CZŁOWIEK: tylko z terminala, przepisuje decyzję

Podział ról (ADR 0007 Praxis, przyjęty 29.11: jedna droga zapisu, rdzeń zapisuje tylko seedy, decyzje podejmuje człowiek):
1. RDZEŃ (`zasiej`: `prototyp.prototyp` + `filtr_seedow`) zapisuje wyłącznie seedy (stan SEED). Filtr przed seedem
   (decyzja Michała 29.11) pomija tezy już obalone w czuwaniu, tezy z negatywnej pamięci Praxis i duplikaty tez czekających.
2. PROWADZĄCY (komenda `prowadz`, uruchamiana osobno przez operatora; rdzeń jej nie wywołuje; dozwolone dopiskiem do
   ADR 0007 z 29.11: automatycznie najwyżej do recenzji, decyzja zawsze człowieka) przesuwa rekord wyłącznie funkcjami protokołu
   (`protocol.lifecycle.advance` / `run_preflight` i `PraxisService.benchmark` / `.review`), zawsze z `expected_revision`:
   SEED → INCUBATOR → EXPLORATION → WORKING (artefakt = `praxis_benchmark.artefakt_z_seeda`) → preflight (duplikaty
   i negatywna pamięć Praxis) → benchmark (weryfikator rdzenia, ADR 0005) → recenzja.
3. RECENZENT: `RecenzentRdzenia` jest DETERMINISTYCZNY (reguły z werdyktu weryfikatora), a nie modelem; widzi tylko
   artefakt i benchmark (niezmiennik 4), stan pamięci czuwania czyta z pola `existing_solution_search` benchmarku. ADR 0006: test
   recenzenta-modelu (DARKROOM) odłożony. Nazwa „hostile review” to tu kontrakt portu, nie niezależny osąd.
4. DECYZJA: prowadzący zatrzymuje się przed `decide`. Zapisuje tylko PROPOZYCJĘ decyzji. Decyzję zapisuje wyłącznie
   `decyduj` z `CallbackHumanApproval`: pokazuje tezę, werdykt benchmarku i rekomendację recenzji, wymaga terminala
   (nie przyjmuje potoku) i przepisania słowa decyzji; decyzja sprzeczna z werdyktem (np. REJECT bez FALSIFIED dla tezy
   obalonej) jest odrzucana przed pytaniem. Bez potwierdzenia Praxis odmawia (ApprovalDenied).
Negatywna pamięć: twierdzenia z `MemoryUpdate` klasy EPISTEMIC_NEGATIVE (np. REJECT/FALSIFIED) blokują preflight
w kolejnych cyklach na tym samym magazynie, więc obalone przeczucia nie wracają do pracy.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .praxis_benchmark import NIEOBALONA, OBALONA, PUSTO, artefakt_z_seeda, dostawca, odczytaj_werdykt
from .prototyp import prototyp
from .s1 import SLOWNIK

ETAPY = ("SEED", "INCUBATOR", "EXPLORATION", "WORKING", "PREFLIGHT", "BENCHMARK", "RECENZJA", "CZEKA_NA_DECYZJE")


class RecenzentRdzenia:
    """Deterministyczny recenzent zgodny z portem `HostileReviewer`: czyta maszynową linię werdyktu z benchmarku.
    OBALONA → REJECT (kontrprzykład jest ostateczny); PUSTO_SPELNIONA → REJECT (implikacja pusta, nic nie mówi);
    NIEOBALONA_W_ZAKRESIE → TEST (teza przeżywa tylko w zakresie W_H; potrzebny test poza zakresem),
    chyba że pamięć czuwania mówi WYNIKA_Z_WIEDZY (przechodnio z już skontrowanych krawędzi) → REJECT jako redundantna."""

    def review(self, request):
        from matylda_praxis.domain.models import HostileReviewDraft
        from matylda_praxis.domain.types import ReviewRecommendation as R
        w = odczytaj_werdykt(request.benchmark.result)
        zakres = f"|W_H| = {w['zakres']} magm (rząd {w['rzad']}, świat sha256:{w['swiat'][:12]}…)"
        if w["werdykt"] == OBALONA:
            return HostileReviewDraft(
                strongest_objection=f"Teza jest obalona: magma #{w['kontrprzyklad']} z W_H spełnia A i nie spełnia B.",
                counterexample=f"magma #{w['kontrprzyklad']} (tablica w wyniku benchmarku)",
                hidden_assumptions=("Weryfikator i tablice uniwersum są poprawne (hash kodu i uniwersum w źródłach benchmarku).",),
                existing_solution_search=request.benchmark.existing_solution_search,
                falsification_test="Już wykonany: wyczerpujące sprawdzenie W_H dało kontrprzykład.",
                minimum_evidence_required="Wykazanie błędu weryfikatora albo błędnej tablicy kontrprzykładu.",
                recommendation=R.REJECT, confidence=0.99)
        if w["werdykt"] == PUSTO:
            return HostileReviewDraft(
                strongest_objection=f"Implikacja jest pusta: żadna magma w W_H nie spełnia A ({zakres}).",
                counterexample="brak (pusta implikacja nie ma kontrprzykładu, bo nie ma przypadków)",
                hidden_assumptions=("Pojęcie A jest w tym świecie niespełnialne; teza nie niesie wiedzy o B.",),
                existing_solution_search=request.benchmark.existing_solution_search,
                falsification_test="Nie istnieje w tym świecie: brak magm spełniających A.",
                minimum_evidence_required="Świat, w którym A jest spełnialne.",
                recommendation=R.REJECT, confidence=0.9)
        if stan_pamieci(request.benchmark.existing_solution_search) == "WYNIKA_Z_WIEDZY":
            return HostileReviewDraft(
                strongest_objection="Teza jest redundantna: wynika przechodnio z krawędzi już skontrowanych w pamięci czuwania.",
                counterexample=f"brak w zakresie W_H ({zakres})",
                hidden_assumptions=("Krawędzie, z których wynika, są same tylko nieobalone w zakresie, nie dowiedzione.",),
                existing_solution_search=request.benchmark.existing_solution_search,
                falsification_test="Obalenie którejkolwiek krawędzi łańcucha przywróciłoby tezę do pracy.",
                minimum_evidence_required="Wykazanie, że teza nie wynika z zapisanej wiedzy (błąd domknięcia przechodniego).",
                recommendation=R.REJECT, confidence=0.8)
        return HostileReviewDraft(
            strongest_objection=(f"Brak kontrprzykładu dotyczy tylko zakresu {zakres}; nie jest dowodem A ⇒ B "
                                 f"dla innych rzędów ani poza uniwersum."),
            counterexample="brak w zakresie W_H (sprawdzenie wyczerpujące)",
            hidden_assumptions=("Zakres W_H jest reprezentatywny dla interesującej klasy magm.",
                                "Teza nie wynika trywialnie z wiedzy już zapisanej (WYNIKA_Z_WIEDZY sprawdzane w pamięci czuwania)."),
            existing_solution_search=request.benchmark.existing_solution_search,
            falsification_test="Szukać magmy spełniającej H i A, a nie B, w innym rzędzie lub w pełnym uniwersum (np. rząd 4).",
            minimum_evidence_required="Dowód równościowy A ⇒ B z H albo wyczerpujący test w szerszym zakresie.",
            recommendation=R.TEST, confidence=0.6)


_PAMIEC = "Pamięć czuwania rdzenia przed benchmarkiem: "


def stan_pamieci(existing_solution_search: str) -> str | None:
    """Stan pamięci czuwania zapisany przez dostawcę benchmarku (praxis_benchmark.kontrakt) w polu existing_solution_search."""
    if not existing_solution_search.startswith(_PAMIEC):
        return None
    return existing_solution_search[len(_PAMIEC):].split(" ", 1)[0]


def negatywna_pamiec(repo) -> tuple[str, ...]:
    from matylda_praxis.domain.types import MemoryClass
    return tuple(m.claim for r in repo.list() for m in r.memory_updates if m.memory_class is MemoryClass.EPISTEMIC_NEGATIVE)


def propozycja_decyzji(werdykt: str, pamiec: str | None = None) -> dict:
    """Tylko propozycja dla człowieka; nie zapisuje niczego."""
    if werdykt == NIEOBALONA and pamiec == "WYNIKA_Z_WIEDZY":
        return {"decyzja": "REJECT", "powod": "REDUNDANT", "uzasadnienie": "Wynika przechodnio z wiedzy już zapisanej w pamięci czuwania."}
    if werdykt == OBALONA:
        return {"decyzja": "REJECT", "powod": "FALSIFIED", "uzasadnienie": "Weryfikator rdzenia podał kontrprzykład w W_H."}
    if werdykt == PUSTO:
        return {"decyzja": "REJECT", "powod": "UNTESTABLE", "uzasadnienie": "Implikacja pusta w W_H: A niespełnialne."}
    return {"decyzja": "TEST", "powod": None,
            "uzasadnienie": "Teza przeżyła wyczerpujące sprawdzenie W_H; kolejny test poza zakresem (inny rząd lub dowód)."}


def prowadz(repo, rekord_id: str, wpis: dict, prawo: str, rzad, slownik: str, wpisy: list[dict]) -> dict:
    """Prowadzi jeden seed przez protokół do stanu „czeka na decyzję człowieka” albo do pierwszej odmowy protokołu."""
    from matylda_praxis.domain.types import HypothesisState as S
    from matylda_praxis.protocol.errors import ProtocolViolation
    from matylda_praxis.protocol.lifecycle import EARLY_TRANSITIONS as EARLY, advance, run_preflight
    from matylda_praxis.protocol.service import PraxisService

    def zapisz(nowy, stary):
        repo.save(nowy, expected_revision=stary.revision)
        return nowy

    slad = {"praxis_id": rekord_id, "teza": f"{wpis['a']} ⇒ {wpis['b']}", "etapy": []}
    r = repo.get(rekord_id)
    if r.decision_memos:                                   # decyzja człowieka już zapisana: nic nie robić
        slad.update(etapy=["DECYZJA_ZAPISANA"], decyzja=r.decision_memos[-1].decision.value,
                    stan_praxis=r.effective_state.value)
        return slad
    wersja = lambda x: [i for i in x if i.artifact_version == r.current.number]  # noqa: E731
    try:                                                   # wznowienie od bieżącego etapu (ponowne `prowadz` jest bezpieczne)
        for cel, art in ((S.INCUBATOR, None), (S.EXPLORATION, None), (S.WORKING, True)):
            if r.state is not S.WORKING and EARLY.get(r.state) is cel:
                r = zapisz(advance(r, cel, artefakt_z_seeda(wpis, prawo, rzad, slownik) if art else None), r)
                slad["etapy"].append(cel.name)
        if not any(c.passed for c in wersja(r.preflight_checks)):
            nowy, check = run_preflight(r, peers=repo.list(), negative_claims=negatywna_pamiec(repo))
            r = zapisz(nowy, r)
            if not check.passed:
                slad.update(zatrzymanie="PREFLIGHT", problemy=[f"{i.code}:{i.field}" for i in check.issues])
                return slad
        slad["etapy"].append("PREFLIGHT")
        svc = PraxisService(repo, dostawca(prawo, rzad, slownik, wpisy), RecenzentRdzenia(), _BezZgody())
        if not wersja(r.benchmark_results):
            svc.benchmark(rekord_id)
        slad["etapy"].append("BENCHMARK")
        r = repo.get(rekord_id)
        if not wersja(r.hostile_reviews):
            svc.review(rekord_id)
        slad["etapy"].append("RECENZJA")
    except ProtocolViolation as e:
        slad.update(zatrzymanie="ODMOWA_PROTOKOLU", blad=str(e))
        return slad
    r = repo.get(rekord_id)
    bench, rec = wersja(r.benchmark_results)[-1], wersja(r.hostile_reviews)[-1]
    w = odczytaj_werdykt(bench.result)
    slad["etapy"].append("CZEKA_NA_DECYZJE")
    slad.update(werdykt_benchmarku=w["werdykt"], zakres=w["zakres"], kontrprzyklad=w["kontrprzyklad"],
                rekomendacja_recenzji=rec.recommendation.value, propozycja=propozycja_decyzji(w["werdykt"], wpis.get("werdykt_weryfikatora")),
                stan_praxis=r.effective_state.value)
    return slad


class _BezZgody:
    """Prowadzący nigdy nie zatwierdza decyzji: każda prośba o zgodę jest odrzucana (decyzja należy do człowieka)."""

    def approve(self, request):
        return None


def _teza_rekordu(r) -> str:
    """Twierdzenie rekordu Praxis: z artefaktu, a dla seeda (pusty artefakt) z tytułu „A ⇒ B (świat: …)”."""
    return r.artifact.claim or r.title.split(" (świat", 1)[0]


def filtr_seedow(wpisy: list[dict], repo=None) -> tuple[list[dict], list[dict]]:
    """Filtr przed zapisem seeda (decyzja Michała 29.11, dopisek do ADR 0007). Odrzuca, z podaniem powodu:
    ZNANA_OBALONA – rdzeń już obalił tezę w czuwaniu (kontrprzykład w pamięci); człowiek nie musi o niej decydować;
    NEGATYWNA_PAMIEC – teza jest w negatywnej pamięci Praxis (REJECT/FALSIFIED lub CONTRADICTED);
    DUPLIKAT – ta sama teza czeka już w magazynie (rekord nie na cmentarzu) albo powtarza się w tej partii.
    Nie odrzuca tez redundantnych (WYNIKA_Z_WIEDZY): o nich decyduje człowiek po recenzji. Filtr niczego nie zapisuje."""
    from matylda_praxis.domain.types import HypothesisState
    from matylda_praxis.protocol.preflight import normalize_claim
    aktywne, negatywne = set(), set()
    if repo is not None:
        aktywne = {normalize_claim(_teza_rekordu(r)) for r in repo.list() if r.effective_state is not HypothesisState.CEMETERY}
        negatywne = {normalize_claim(c) for c in negatywna_pamiec(repo)}
    zostaja, odrzucone, widziane = [], [], set()
    for w in wpisy:
        t = normalize_claim(f"{w['a']} ⇒ {w['b']}")
        powod = ("ZNANA_OBALONA" if w.get("werdykt_weryfikatora") == OBALONA else
                 "NEGATYWNA_PAMIEC" if t in negatywne else
                 "DUPLIKAT" if t in aktywne or t in widziane else None)
        widziane.add(t)
        (odrzucone if powod else zostaja).append({**w, "odfiltrowany": powod} if powod else w)
    return zostaja, odrzucone


def zasiej(prawo: str, rzad=3, ziarno: int = 0, wyj: str | Path = "wyniki/cykl_praxis", filtr: bool = True) -> dict:
    """RDZEŃ: czuwanie → sen → przebudzenie; po filtrze seedy (stan SEED) do KATALOG/praxis.sqlite3,
    a wszystko (także odfiltrowane, z powodem) do KATALOG/przebudzenie.json."""
    from matylda_praxis.adapters.sqlite import SQLiteArtifactRepository
    from matylda_praxis.domain.models import HypothesisRecord
    wyj = Path(wyj)
    wyj.mkdir(parents=True, exist_ok=True)
    o = prototyp(prawo, rzad, ziarno)                      # bez wyj: prototyp niczego nie zapisuje
    repo = SQLiteArtifactRepository(wyj / "praxis.sqlite3")
    zostaja, odrzucone = filtr_seedow(o["wpisy"], repo) if filtr else (o["wpisy"], [])
    for w in zostaja:
        rec = HypothesisRecord.seed(w["tytul"])
        repo.save(rec, expected_revision=None)
        w["praxis_id"], w["praxis_stan"] = rec.id, rec.state.value
    o.update(wpisy=zostaja, odfiltrowane=odrzucone, seedy=len(zostaja),
             filtr={k: sum(x["odfiltrowany"] == k for x in odrzucone) for k in ("ZNANA_OBALONA", "NEGATYWNA_PAMIEC", "DUPLIKAT")},
             praxis={"magazyn": str(wyj / "praxis.sqlite3"), "rekordow": len(repo.list())})
    (wyj / "przebudzenie.json").write_text(json.dumps(o, ensure_ascii=False, indent=1), encoding="utf-8")
    return o


def prowadz_magazyn(wyj: str | Path, prawo: str, rzad=3, slownik: str = SLOWNIK) -> dict:
    """OPERATOR: prowadzi seedy z KATALOG/przebudzenie.json przez protokół Praxis do „czeka na decyzję człowieka”."""
    from matylda_praxis.adapters.sqlite import SQLiteArtifactRepository
    wyj = Path(wyj)
    o = json.loads((wyj / "przebudzenie.json").read_text(encoding="utf-8"))
    if (o["prawo"], o["rzad"]) != (prawo, rzad):
        raise ValueError(f"przebudzenie.json dotyczy H={o['prawo']}, rząd {o['rzad']}, nie H={prawo}, rząd {rzad}")
    repo = SQLiteArtifactRepository(wyj / "praxis.sqlite3")
    sl = [prowadz(repo, w["praxis_id"], w, prawo, rzad, slownik, o["wpisy"]) for w in o["wpisy"]]
    licz = lambda f: {k: sum(1 for s in sl if s.get(f) == k) for k in sorted({s.get(f) for s in sl if s.get(f)})}  # noqa: E731
    pam = {w["praxis_id"]: w["werdykt_weryfikatora"] for w in o["wpisy"]}
    out = {"prawo": prawo, "rzad": rzad, "ziarno": o["ziarno"], "intuicja": o["intuicja"], "wywolania_rdzenia": o["wywolania"],
           "seedy": len(sl), "odfiltrowane_przed_seedem": o.get("filtr", {}), "doszlo_do_decyzji": sum(s["etapy"][-1] == "CZEKA_NA_DECYZJE" for s in sl),
           "zatrzymania": licz("zatrzymanie"), "werdykty": licz("werdykt_benchmarku"),
           "pamiec_czuwania": {k: sum(v == k for v in pam.values()) for k in sorted(set(pam.values()))},
           "rekomendacje": licz("rekomendacja_recenzji"), "decyzje_zapisane": sum(bool(r.decision_memos) for r in repo.list()),
           "integralnosc_sqlite": list(repo.integrity_check()), "magazyn": str(wyj / "praxis.sqlite3"), "slady": sl}
    (wyj / "cykl.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    (wyj / "KOLEJKA_DECYZJI.md").write_text(kolejka(out), encoding="utf-8")
    return out


def kolejka(out: dict) -> str:
    w = [f"# Kolejka decyzji człowieka: H = {out['prawo']}, rząd {out['rzad']}, ziarno {out['ziarno']}", "",
         "Żadna decyzja nie jest zapisana. Każdą zapisuje człowiek komendą `decyduj` w terminalu (pyta o potwierdzenie).",
         "Magazyn SQLite nie jest w repozytorium: odtwarza go `zasiej` + `prowadz` z tymi samymi parametrami.", "",
         "| teza | werdykt weryfikatora | recenzja | propozycja | id |", "|---|---|---|---|---|"]
    for s in out["slady"]:
        if s["etapy"][-1] == "CZEKA_NA_DECYZJE":
            p = s["propozycja"]
            w.append(f"| {s['teza']} | {s['werdykt_benchmarku']} | {s['rekomendacja_recenzji']} | "
                     f"{p['decyzja']}{'/' + p['powod'] if p['powod'] else ''} | `{s['praxis_id']}` |")
    zatrz = [s for s in out["slady"] if s.get("zatrzymanie")]
    if zatrz:
        w += ["", "## Zatrzymane przez protokół", ""] + [f"- {s['teza']}: {s['zatrzymanie']} {s.get('problemy') or s.get('blad', '')}" for s in zatrz]
    return "\n".join(w) + "\n"


ZGODNE = {OBALONA: {("REJECT", "FALSIFIED")}, PUSTO: {("REJECT", "UNTESTABLE"), ("REJECT", "OUT_OF_SCOPE")}}


def sprawdz_zgodnosc(werdykt: str, decyzja: str, powod: str | None) -> None:
    """Decyzja sprzeczna z werdyktem weryfikatora jest odrzucana przed pytaniem człowieka: teza obalona idzie tylko do
    REJECT/FALSIFIED (inaczej nie trafiłaby do negatywnej pamięci); teza nieobalona w zakresie nie może być FALSIFIED."""
    if werdykt in ZGODNE and (decyzja, powod) not in ZGODNE[werdykt]:
        raise ValueError(f"Werdykt {werdykt} dopuszcza tylko {sorted(ZGODNE[werdykt])}, nie ({decyzja}, {powod})")
    if werdykt == NIEOBALONA and powod in ("FALSIFIED", "CONTRADICTED"):
        raise ValueError("Teza nieobalona w zakresie nie może być odrzucona jako FALSIFIED/CONTRADICTED")


def decyduj(magazyn: str, rekord_id: str, decyzja: str, uzasadnienie: str, operator: str, powod: str | None = None,
            potwierdz=None, **kw):
    """Zapis decyzji wyłącznie przez `PraxisService.decide` i `CallbackHumanApproval`.
    `potwierdz` domyślnie: terminal (nie potok), pokazanie tezy i werdyktu, przepisanie słowa decyzji."""
    import sys
    from matylda_praxis.adapters.approval import CallbackHumanApproval
    from matylda_praxis.adapters.sqlite import SQLiteArtifactRepository
    from matylda_praxis.domain.types import DecisionType, RejectionReason
    from matylda_praxis.protocol.service import PraxisService

    repo = SQLiteArtifactRepository(magazyn)
    r = repo.get(rekord_id)
    bench = next((b for b in reversed(r.benchmark_results) if b.artifact_version == r.current.number), None)
    if bench is None or not r.hostile_reviews:
        raise ValueError("Rekord nie przeszedł benchmarku i recenzji; nie ma czego decydować")
    w = odczytaj_werdykt(bench.result)
    sprawdz_zgodnosc(w["werdykt"], decyzja, powod)

    def pytaj(req):
        if not sys.stdin.isatty():
            print("Odmowa: decyzja wymaga terminala człowieka (stdin nie jest terminalem).")
            return False
        print(f"Teza: {r.artifact.claim}\nZakres: {r.artifact.scope}\nWerdykt benchmarku: {w['werdykt']} "
              f"(|W_H| = {w['zakres']}, kontrprzykład {w['kontrprzyklad']})\nRekomendacja recenzji: "
              f"{r.hostile_reviews[-1].recommendation.value}\nDecyzja: {req.decision.value}"
              f"{'/' + powod if powod else ''} — {req.rationale}")
        return input(f"Aby zatwierdzić, przepisz słowo decyzji ({req.decision.value}): ").strip() == req.decision.value

    svc = PraxisService(repo, _Brak(), _Brak(), CallbackHumanApproval(operator, potwierdz or pytaj, channel="cli"))
    return svc.decide(rekord_id, DecisionType(decyzja), uzasadnienie,
                      reason_code=RejectionReason(powod) if powod else None, **kw)


class _Brak:
    def benchmark(self, request):
        raise RuntimeError("decyduj nie uruchamia benchmarku")

    def review(self, request):
        raise RuntimeError("decyduj nie uruchamia recenzji")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="komenda", required=True)
    for nazwa in ("zasiej", "prowadz"):
        q = sub.add_parser(nazwa)
        q.add_argument("--prawo", default="łączna")
        q.add_argument("--rzad", default="3")
        q.add_argument("--wyj", required=True)
        if nazwa == "zasiej":
            q.add_argument("--ziarno", type=int, default=0)
    q = sub.add_parser("decyduj")
    for x in ("--magazyn", "--id", "--decyzja", "--uzasadnienie", "--operator"):
        q.add_argument(x, required=True)
    q.add_argument("--powod")
    q.add_argument("--warunek-powrotu")
    q.add_argument("--data-przegladu")
    q.add_argument("--cel-publikacji")
    a = ap.parse_args()
    if a.komenda == "decyduj":
        kw = {k: v for k, v in (("reentry_condition", a.warunek_powrotu), ("review_date", a.data_przegladu),
                                ("publication_target", a.cel_publikacji)) if v}
        print(decyduj(a.magazyn, a.id, a.decyzja, a.uzasadnienie, a.operator, a.powod, **kw))
    else:
        rz = int(a.rzad) if a.rzad.isdigit() else a.rzad
        o = zasiej(a.prawo, rz, a.ziarno, a.wyj) if a.komenda == "zasiej" else prowadz_magazyn(a.wyj, a.prawo, rz)
        print(json.dumps({k: v for k, v in o.items() if k not in ("slady", "wpisy")}, ensure_ascii=False, indent=1))
