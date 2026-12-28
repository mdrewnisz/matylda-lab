"""Pełny cykl badacza: rdzeń (czuwanie → sen → przebudzenie) → protokół Praxis aż do decyzji człowieka.

    python -m matylda_rdzen.cykl_praxis zasiej  --prawo łączna --rzad 3 --ziarno 0 --wyj KATALOG   # RDZEŃ: tylko seedy
    python -m matylda_rdzen.cykl_praxis prowadz --wyj KATALOG --prawo łączna --rzad 3              # OPERATOR: osobna komenda
    python -m matylda_rdzen.cykl_praxis decyduj --magazyn KATALOG/praxis.sqlite3 --id hyp_... --decyzja REJECT \
        --powod FALSIFIED --uzasadnienie "..." --operator <kto>    # CZŁOWIEK: tylko z terminala, przepisuje decyzję
    python -m matylda_rdzen.cykl_praxis decyduj-zbiorczo --magazyn KATALOG/praxis.sqlite3 --przeslanka "xy=y" \
        --uzasadnienie "..." --operator <kto> [--pomin hyp_...]   # CZŁOWIEK: jedna zgoda na grupę TEST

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
5. TEST POZA ZAKRESEM i DECYZJE ZBIORCZE (wybór Michała 29.11, wariant 2): artefakt tezy z rzędu 3 deklaruje drugi
   zakres U4S (praxis_benchmark.POZA_ZAKRESEM), benchmark sprawdza oba; obalona w U4S idzie do REJECT/FALSIFIED.
   Tezy z propozycją TEST człowiek zatwierdza zbiorczo po przesłance A (`decyduj-zbiorczo`), REJECT pojedynczo.
Negatywna pamięć: twierdzenia z `MemoryUpdate` klasy EPISTEMIC_NEGATIVE (np. REJECT/FALSIFIED) blokują preflight
w kolejnych cyklach na tym samym magazynie, więc obalone przeczucia nie wracają do pracy.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import hashlib

from .praxis_benchmark import (NIEOBALONA, OBALONA, POZA_ZAKRESEM, PUSTO, artefakt_z_seeda, dostawca, odczytaj_werdykt, odczytaj_werdykt_artefaktu,
                               poza_domyslne, swiat_z_zakresu, werdykt_laczny)
from .certyfikat_tezy import DOWIEDZIONA, KATALOG, werdykt_rekordu
from .prototyp import prototyp
from .s1 import SLOWNIK

ODLOZONA = "ODLOZONA_LIMIT"          # teza dobra, ale kolejka człowieka pełna: czeka w zapas.json, nie w Praxis
ETAPY = ("SEED", "INCUBATOR", "EXPLORATION", "WORKING", "PREFLIGHT", "BENCHMARK", "RECENZJA", "CZEKA_NA_DECYZJE")


class RecenzentRdzenia:
    """Deterministyczny recenzent zgodny z portem `HostileReviewer`: czyta maszynową linię werdyktu z benchmarku.
    OBALONA → REJECT (kontrprzykład jest ostateczny); PUSTO_SPELNIONA → REJECT (implikacja pusta, nic nie mówi);
    NIEOBALONA_W_ZAKRESIE → TEST (teza przeżywa tylko w zakresie W_H; potrzebny test poza zakresem),
    chyba że pamięć czuwania mówi WYNIKA_Z_WIEDZY (przechodnio z już skontrowanych krawędzi) → REJECT jako redundantna.
    Redundancja jest liczona w pamięci rzędu W_H, więc NIE obowiązuje, gdy artefakt deklaruje test poza zakresem
    (krawędzie łańcucha mogą być obalone w drugim zakresie; recenzja 29.11)."""

    def review(self, request):
        from matylda_praxis.domain.models import HostileReviewDraft
        from matylda_praxis.domain.types import ReviewRecommendation as R
        w = odczytaj_werdykt_artefaktu(request.benchmark.result, request.artifact.scope)
        zakres = f"|W_H| = {w['zakres']} magm (rząd {w['rzad']}, świat sha256:{w['swiat'][:12]}…)"
        for p in w["poza"]:
            zakres += f" oraz |W_H| = {p['zakres']} magm poza zakresem (rząd {p['rzad']}, świat sha256:{p['swiat'][:12]}…)"
        pelny = any(p["rzad"] == "4L" for p in w["poza"])          # pełny rząd 4 (H z łącznością), nie próbka
        grupy = [str(p["rzad"])[1:] for p in w["poza"] if str(p["rzad"]).startswith("G")]
        probka4 = any(str(p["rzad"]) in ("4S", "4") for p in w["poza"])
        puste = [p for p in w["poza"] if p["werdykt"] == PUSTO]
        gdzie = f"magma #{w['kontrprzyklad']} uniwersum rzędu {w['kontrprzyklad_rzad']}"
        if w["werdykt"] == OBALONA:
            return HostileReviewDraft(
                strongest_objection=f"Teza jest obalona: {gdzie} spełnia H i A, nie spełnia B.",
                counterexample=f"{gdzie} (tablica w wyniku benchmarku)",
                hidden_assumptions=("Weryfikator i tablice uniwersum są poprawne (hash kodu i uniwersum w źródłach benchmarku).",),
                existing_solution_search=request.benchmark.existing_solution_search,
                falsification_test="Już wykonany: wyczerpujące sprawdzenie zadeklarowanego zakresu dało kontrprzykład.",
                minimum_evidence_required="Wykazanie błędu weryfikatora albo błędnej tablicy kontrprzykładu.",
                recommendation=R.REJECT, confidence=0.99)
        if w["werdykt"] == PUSTO:
            return HostileReviewDraft(
                strongest_objection=f"Implikacja jest pusta: żadna magma w zadeklarowanym zakresie nie spełnia A ({zakres}).",
                counterexample="brak (pusta implikacja nie ma kontrprzykładu, bo nie ma przypadków)",
                hidden_assumptions=("Pojęcie A jest w tym świecie niespełnialne; teza nie niesie wiedzy o B.",),
                existing_solution_search=request.benchmark.existing_solution_search,
                falsification_test="Nie istnieje w tym świecie: brak magm spełniających A.",
                minimum_evidence_required="Świat, w którym A jest spełnialne.",
                recommendation=R.REJECT, confidence=0.9)
        if not w["poza"] and stan_pamieci(request.benchmark.existing_solution_search) == "WYNIKA_Z_WIEDZY":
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
                                 f"dla innych rzędów ani poza uniwersum"
                                 f"{' (rząd 4: wszystkie magmy z H)' if pelny else ' (rząd 4: tylko próbka)' if probka4 else ''}"
                                 f"{' (rzędy ' + ', '.join(grupy) + ': tylko grupy, niegrupy niesprawdzone)' if grupy else ''}."),
            counterexample=("brak w W_H rzędu " + str(w["rzad"]) + " (sprawdzenie wyczerpujące)" +
                            "".join(f"; w zakresie {p['rzad']} A jest PUSTE, więc ten zakres nic nie mówi" if p["werdykt"] == PUSTO
                                    else "; brak także w pełnym rzędzie 4 (sprawdzenie wyczerpujące)" if p["rzad"] == "4L"
                                    else f"; brak także wśród wszystkich grup rzędu {str(p['rzad'])[1:]}" if str(p["rzad"]).startswith("G")
                                    else f"; brak także w próbce {p['rzad']}" for p in w["poza"])),
            hidden_assumptions=("Zakres W_H jest reprezentatywny dla interesującej klasy magm.",
                                "Teza nie wynika trywialnie z wiedzy już zapisanej (WYNIKA_Z_WIEDZY sprawdzane w pamięci czuwania)."),
            existing_solution_search=request.benchmark.existing_solution_search,
            falsification_test=("Szukać magmy spełniającej H i A, a nie B, w rzędach ≥ 5 (rząd 4 sprawdzony w całości"
                                + (f"; grupy rzędów {', '.join(grupy)} sprawdzone, niegrupy nie" if grupy else "")
                                + ") albo dowód równościowy." if pelny else
                                "Szukać magmy spełniającej H i A, a nie B, poza próbką rzędu 4 (pełny rząd 4 lub wyższe; "
                                "próbka może nie zawierać modeli przesłanki) albo dowód równościowy." if w["poza"] else
                                "Szukać magmy spełniającej H i A, a nie B, w innym rzędzie lub w pełnym uniwersum (np. rząd 4)."),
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


def propozycja_decyzji(werdykt: str, pamiec: str | None = None, poza: bool = False) -> dict:
    """Tylko propozycja dla człowieka; nie zapisuje niczego. `poza`: artefakt deklaruje test poza zakresem
    (wtedy redundancja z pamięci rzędu W_H nie obowiązuje)."""
    if werdykt == NIEOBALONA and pamiec == "WYNIKA_Z_WIEDZY" and not poza:
        return {"decyzja": "REJECT", "powod": "REDUNDANT", "uzasadnienie": "Wynika przechodnio z wiedzy już zapisanej w pamięci czuwania."}
    if werdykt == DOWIEDZIONA:
        return {"decyzja": "PUBLISH", "powod": None, "cel": KATALOG,
                "uzasadnienie": "Dowód dla wszystkich półgrup, przyjęty przez dwa niezależne kontrolery."}
    if werdykt == OBALONA:
        return {"decyzja": "REJECT", "powod": "FALSIFIED", "uzasadnienie": "Weryfikator rdzenia podał kontrprzykład w zadeklarowanym zakresie."}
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
    w = odczytaj_werdykt_artefaktu(bench.result, r.artifact.scope)
    slad["etapy"].append("CZEKA_NA_DECYZJE")
    slad.update(werdykt_benchmarku=w["werdykt"], werdykt_w_zakresie=w["werdykt_w_zakresie"],
                werdykt_poza=werdykt_laczny([p["werdykt"] for p in w["poza"]]) if w["poza"] else None,
                werdykty_poza={str(p["rzad"]): p["werdykt"] for p in w["poza"]}, kontrprzyklad_rzad=w["kontrprzyklad_rzad"],
                zakres=w["zakres"], kontrprzyklad=w["kontrprzyklad"],
                rekomendacja_recenzji=rec.recommendation.value, propozycja=propozycja_decyzji(w["werdykt"], wpis.get("werdykt_weryfikatora"), bool(w["poza"])),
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


def _zapisz_seedy(o: dict, wyj: Path, filtr: bool, przyjete: set | None) -> dict:
    """Zapisuje seedy po filtrze. `przyjete` (pary (a, b)): reszta nie trafia do Praxis, tylko w całości do KATALOG/zapas.json
    i czeka na wolne miejsce w kolejce człowieka; None = bez ograniczenia i bez dotykania zapasu."""
    from matylda_praxis.adapters.sqlite import SQLiteArtifactRepository
    from matylda_praxis.domain.models import HypothesisRecord
    repo = SQLiteArtifactRepository(wyj / "praxis.sqlite3")
    zostaja, odrzucone = filtr_seedow(o["wpisy"], repo) if filtr else (o["wpisy"], [])
    powody = ("ZNANA_OBALONA", "NEGATYWNA_PAMIEC", "DUPLIKAT")
    if przyjete is not None:
        odlozone = [w for w in zostaja if (w["a"], w["b"]) not in przyjete]
        zostaja = [w for w in zostaja if (w["a"], w["b"]) in przyjete]
        if odlozone:
            (wyj / "zapas.json").write_text(json.dumps({**o, "wpisy": odlozone}, ensure_ascii=False, indent=1), encoding="utf-8")
            odrzucone = odrzucone + [{**w, "odfiltrowany": ODLOZONA} for w in odlozone]
            powody += (ODLOZONA,)
        else:
            (wyj / "zapas.json").unlink(missing_ok=True)
    for w in zostaja:
        rec = HypothesisRecord.seed(w["tytul"])
        repo.save(rec, expected_revision=None)
        w["praxis_id"], w["praxis_stan"] = rec.id, rec.state.value
    o = {**o, "wpisy": zostaja, "odfiltrowane": odrzucone, "seedy": len(zostaja),
         "filtr": {k: sum(x["odfiltrowany"] == k for x in odrzucone) for k in powody},
         "praxis": {"magazyn": str(wyj / "praxis.sqlite3"), "rekordow": len(repo.list())}}
    (wyj / "przebudzenie.json").write_text(json.dumps(o, ensure_ascii=False, indent=1), encoding="utf-8")
    return o


def zasiej(prawo: str, rzad=3, ziarno: int = 0, wyj: str | Path = "wyniki/cykl_praxis", filtr: bool = True,
           przyjete: set | None = None) -> dict:
    """RDZEŃ: czuwanie → sen → przebudzenie; po filtrze seedy (stan SEED) do KATALOG/praxis.sqlite3,
    a wszystko (także odfiltrowane, z powodem) do KATALOG/przebudzenie.json. `przyjete`: zob. `_zapisz_seedy`."""
    wyj = Path(wyj)
    wyj.mkdir(parents=True, exist_ok=True)
    return _zapisz_seedy(prototyp(prawo, rzad, ziarno), wyj, filtr, przyjete)   # bez wyj: prototyp niczego nie zapisuje


def dosiej_zapas(wyj: str | Path, przyjete: set | None = None) -> dict:
    """Tezy odłożone wcześniej (KATALOG/zapas.json) → Praxis, bez uruchamiania rdzenia. Filtr działa ponownie, bo od odłożenia
    człowiek mógł podjąć decyzje."""
    wyj = Path(wyj)
    o = json.loads((wyj / "zapas.json").read_text(encoding="utf-8"))
    return _zapisz_seedy({**o, "z_zapasu": True}, wyj, True, set() if przyjete is None else przyjete)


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
           "rekomendacje": licz("rekomendacja_recenzji"), "test_poza_zakresem": licz("werdykt_poza"),
           "obalone_dopiero_poza_zakresem": sum(s.get("werdykt_w_zakresie") != OBALONA and s.get("werdykt_poza") == OBALONA for s in sl),
           "decyzje_do_podjecia": liczba_decyzji(sl), "decyzje_zapisane": sum(bool(r.decision_memos) for r in repo.list()),
           "integralnosc_sqlite": list(repo.integrity_check()), "magazyn": str(wyj / "praxis.sqlite3"), "slady": sl}
    (wyj / "cykl.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    (wyj / "KOLEJKA_DECYZJI.md").write_text(kolejka(out), encoding="utf-8")
    return out


def przeslanka(teza: str) -> str:
    return teza.split(" ⇒ ", 1)[0].strip()


def grupy_test(slady: list[dict]) -> dict[str, list[dict]]:
    """Tezy z propozycją TEST zgrupowane po przesłance A (do decyzji zbiorczej). REJECT nie jest grupowany."""
    g: dict[str, list[dict]] = {}
    for s in slady:
        if s["etapy"][-1] == "CZEKA_NA_DECYZJE" and s["propozycja"]["decyzja"] == "TEST":
            g.setdefault(przeslanka(s["teza"]), []).append(s)
    return dict(sorted(g.items(), key=lambda kv: (-len(kv[1]), kv[0])))


def liczba_decyzji(slady: list[dict]) -> dict:
    czeka = [s for s in slady if s["etapy"][-1] == "CZEKA_NA_DECYZJE"]
    test = sum(s["propozycja"]["decyzja"] == "TEST" for s in czeka)
    pojedyncze = len(czeka) - test
    grupy = len(grupy_test(slady))
    return {"rekordow": len(czeka), "TEST_rekordow": test,
            "TEST_z_pustym_testem_poza": sum(s["propozycja"]["decyzja"] == "TEST" and PUSTO in (s.get("werdykty_poza") or {}).values() for s in czeka), "TEST_grup": grupy, "pojedyncze_REJECT": pojedyncze,
            "decyzji_czlowieka_bez_grupowania": len(czeka), "decyzji_czlowieka_z_grupowaniem": pojedyncze + grupy}


def _poza_krotko(s: dict, tabela: bool = False) -> str:
    """Werdykty poza zakresem osobno dla każdego zakresu (łączny ukrywałby puste zakresy grup)."""
    wp = s.get("werdykty_poza") or {}
    if not wp:
        return ""
    t = ", ".join(f"{k}: {v}" for k, v in wp.items())
    return t if tabela else f" (poza zakresem: {t})"


def kolejka(out: dict) -> str:
    d = out["decyzje_do_podjecia"]
    w = [f"# Kolejka decyzji człowieka: H = {out['prawo']}, rząd {out['rzad']}, ziarno {out['ziarno']}", "",
         "Żadna decyzja nie jest zapisana. Każdą zapisuje człowiek w terminalu (`decyduj` albo `decyduj-zbiorczo`).",
         "Magazyn SQLite nie jest w repozytorium: odtwarza go `zasiej` + `prowadz` z tymi samymi parametrami.", "",
         f"Rekordów czekających: {d['rekordow']}. Decyzji człowieka: {d['decyzji_czlowieka_z_grupowaniem']} "
         f"({d['TEST_grup']} zbiorczych TEST obejmujących {d['TEST_rekordow']} rekordów + {d['pojedyncze_REJECT']} pojedynczych REJECT). "
         f"Dla {d['TEST_z_pustym_testem_poza']} rekordów TEST co najmniej jeden zakres poza zakresem był pusty (A bez modeli w tym "
         f"zakresie, więc ten zakres nic o tezie nie mówi).", "",
         "## Decyzje zbiorcze TEST (po przesłance A)", "",
         "Jedna zgoda na grupę; każdy rekord dostaje własną notatkę decyzji. Rekord można wyłączyć z grupy (`--pomin`).", ""]
    for a, czl in grupy_test(out["slady"]).items():
        w.append(f"### {a} ({len(czl)})")
        pusto = sum(PUSTO in (s.get("werdykty_poza") or {}).values() for s in czl)
        if pusto:
            w.append(f"Uwaga: dla {pusto} z {len(czl)} tez A jest puste w co najmniej jednym zakresie poza zakresem; "
                     f"ten zakres nic o nich nie mówi (G5/G6 = tylko grupy).")
        w += [f"- {s['teza']} — {s['werdykt_benchmarku']}{_poza_krotko(s)} `{s['praxis_id']}`" for s in czl]
        w.append("")
    w += ["## Decyzje pojedyncze", "", "| teza | werdykt łączny | w zakresie | poza zakresem | recenzja | propozycja | id |",
          "|---|---|---|---|---|---|---|"]
    for s in out["slady"]:
        if s["etapy"][-1] == "CZEKA_NA_DECYZJE" and s["propozycja"]["decyzja"] != "TEST":
            p = s["propozycja"]
            w.append(f"| {s['teza']} | {s['werdykt_benchmarku']} | {s.get('werdykt_w_zakresie')} | {_poza_krotko(s, tabela=True) or '—'} | "
                     f"{s['rekomendacja_recenzji']} | {p['decyzja']}{'/' + p['powod'] if p['powod'] else ''} | `{s['praxis_id']}` |")
    zatrz = [s for s in out["slady"] if s.get("zatrzymanie")]
    if zatrz:
        w += ["", "## Zatrzymane przez protokół", ""] + [f"- {s['teza']}: {s['zatrzymanie']} {s.get('problemy') or s.get('blad', '')}" for s in zatrz]
    return "\n".join(w) + "\n"


ZGODNE = {OBALONA: {("REJECT", "FALSIFIED")}, PUSTO: {("REJECT", "UNTESTABLE"), ("REJECT", "OUT_OF_SCOPE")},
          DOWIEDZIONA: {("PUBLISH", None), ("WAIT", None), ("REJECT", "REDUNDANT"), ("REJECT", "OUT_OF_SCOPE")}}


def sprawdz_zgodnosc(werdykt: str, decyzja: str, powod: str | None) -> None:
    """Decyzja sprzeczna z werdyktem weryfikatora jest odrzucana przed pytaniem człowieka: teza obalona idzie tylko do
    REJECT/FALSIFIED (inaczej nie trafiłaby do negatywnej pamięci); teza nieobalona w zakresie nie może być FALSIFIED."""
    if werdykt in ZGODNE and (decyzja, powod) not in ZGODNE[werdykt]:
        raise ValueError(f"Werdykt {werdykt} dopuszcza tylko {sorted(ZGODNE[werdykt], key=str)}, nie ({decyzja}, {powod})")
    if werdykt == NIEOBALONA and powod in ("FALSIFIED", "CONTRADICTED"):
        raise ValueError("Teza nieobalona w zakresie nie może być odrzucona jako FALSIFIED/CONTRADICTED")


def decyduj(magazyn: str, rekord_id: str, decyzja: str, uzasadnienie: str, operator: str, powod: str | None = None,
            potwierdz=None, kanal: str = "cli", **kw):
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
    w = werdykt_rekordu(bench.result, r.artifact.scope, r.artifact.claim)
    sprawdz_zgodnosc(w["werdykt"], decyzja, powod)

    def pytaj(req):
        if not sys.stdin.isatty():
            print("Odmowa: decyzja wymaga terminala człowieka (stdin nie jest terminalem).")
            return False
        print(f"Teza: {r.artifact.claim}\nZakres: {r.artifact.scope}\nWerdykt benchmarku: {_werdykt_tekst(w)}\nRekomendacja recenzji: "
              f"{r.hostile_reviews[-1].recommendation.value}\nDecyzja: {req.decision.value}"
              f"{'/' + powod if powod else ''} — {req.rationale}")
        return input(f"Aby zatwierdzić, przepisz słowo decyzji ({req.decision.value}): ").strip() == req.decision.value

    if potwierdz is not None and kanal == "cli":
        kanal = "programowy"                               # zgoda podana z kodu nie udaje terminala
    svc = PraxisService(repo, _Brak(), _Brak(), CallbackHumanApproval(operator, potwierdz or pytaj, channel=kanal))
    return svc.decide(rekord_id, DecisionType(decyzja), uzasadnienie,
                      reason_code=RejectionReason(powod) if powod else None, **kw)


def _werdykt_tekst(w: dict) -> str:
    t = f"{w['werdykt']} ({w['klasa'] + '; ' if w.get('klasa') else ''}rząd {w['rzad']}: {w['werdykt_w_zakresie']}, |W_H| = {w['zakres']}"
    for p in w["poza"]:
        t += f"; poza zakresem, rząd {p['rzad']}: {p['werdykt']}, |W_H| = {p['zakres']}"
        if str(p["rzad"]).startswith("G"):
            t += " (tylko grupy)"
        if p["werdykt"] == PUSTO:
            t += " — A puste, ten zakres NIC nie mówi"
    return t + (f"; kontrprzykład #{w['kontrprzyklad']} w rzędzie {w['kontrprzyklad_rzad']})" if w["kontrprzyklad"] >= 0 else ")")


def grupa_do_decyzji(repo, przeslanka_a: str, pomin=()) -> list:
    """Rekordy bez decyzji, z benchmarkiem i recenzją bieżącej wersji, z przesłanką A, łącznym werdyktem
    NIEOBALONA_W_ZAKRESIE, rekomendacją recenzji TEST, bez redundancji (gdy nie ma testu poza zakresem) i, jeśli
    poza_domyslne(H, rząd) wskazuje zakresy dodatkowe, z wykonanym testem DOKŁADNIE w nich (dla łącznej: 4L, G5, G6);
    inaczej rekord idzie do `decyduj`."""
    g = []
    for r in repo.list():
        if r.decision_memos or r.id in pomin or not r.artifact.claim or przeslanka(r.artifact.claim) != przeslanka_a:
            continue
        bench = [b for b in r.benchmark_results if b.artifact_version == r.current.number]
        rec = [x for x in r.hostile_reviews if x.artifact_version == r.current.number]
        if not bench or not rec:
            continue
        w = werdykt_rekordu(bench[-1].result, r.artifact.scope, r.artifact.claim)
        sw = swiat_z_zakresu(r.artifact.scope)
        wymagany_poza = poza_domyslne(sw[0], w["rzad"]) if sw else tuple(filter(None, [POZA_ZAKRESEM.get(w["rzad"])]))
        if wymagany_poza and sorted(map(str, wymagany_poza)) != sorted(str(p["rzad"]) for p in w["poza"]):
            continue                                       # rekord bez wymaganego testu poza zakresem: nie zbiorczo
        if (w["werdykt"] == NIEOBALONA and rec[-1].recommendation.value == "TEST"
                and (w["poza"] or stan_pamieci(bench[-1].existing_solution_search) != "WYNIKA_Z_WIEDZY")):
            g.append((r, w))
    return sorted(g, key=lambda x: x[0].artifact.claim)


def decyduj_zbiorczo(magazyn: str, przeslanka_a: str, uzasadnienie: str, operator: str, pomin=(), potwierdz=None,
                     kanal: str | None = None) -> dict:
    """Decyzja zbiorcza TEST (wybór Michała 29.11, wariant 2): jedna zgoda człowieka na grupę tez z tą samą przesłanką A.
    Tylko TEST; REJECT zawsze pojedynczo (`decyduj`), bo trafia do negatywnej pamięci. Człowiek widzi pełną listę
    (teza, werdykt w zakresie i poza nim, id) i zatwierdza, przepisując „TEST <liczba rekordów>”. Każdy rekord dostaje
    własną notatkę decyzji przez `PraxisService.decide`; zgoda obejmuje dokładnie pokazane id (kanał „cli-zbiorczo”).
    `potwierdz(lista)` → bool zastępuje terminal w testach i w lokalnym GUI (`matylda_rdzen.gui`, kanał „lab-gui-zbiorczo”:
    człowiek widzi tę samą listę i przepisuje to samo słowo)."""
    import sys
    from matylda_praxis.adapters.sqlite import SQLiteArtifactRepository
    from matylda_praxis.protocol.errors import ApprovalDenied, ProtocolViolation
    repo = SQLiteArtifactRepository(magazyn)
    grupa = grupa_do_decyzji(repo, przeslanka_a, set(pomin))
    if not grupa:
        raise ValueError(f"Brak rekordów czekających na TEST z przesłanką {przeslanka_a!r}")
    lista = [(r.id, r.artifact.claim, _werdykt_tekst(w)) for r, w in grupa]

    def pytaj(lst):
        if not sys.stdin.isatty():
            print("Odmowa: decyzja wymaga terminala człowieka (stdin nie jest terminalem).")
            return False
        print(f"Decyzja zbiorcza TEST, przesłanka A = {przeslanka_a}, {len(lst)} rekordów — {uzasadnienie}")
        for i, (rid, teza, wt) in enumerate(lst, 1):
            print(f"  {i:>2}. {teza}  [{wt}]  {rid}")
        slowo = f"TEST {len(lst)}"
        return input(f"Aby zatwierdzić całą listę, przepisz „{slowo}”: ").strip() == slowo

    if (potwierdz or pytaj)(lista) is not True:
        raise ApprovalDenied("Człowiek nie zatwierdził decyzji zbiorczej")
    ids = {rid for rid, _, _ in lista}
    skrot = hashlib.sha256("\n".join(sorted(ids)).encode()).hexdigest()[:16]
    kanal = kanal or ("cli-zbiorczo" if potwierdz is None else "programowy-zbiorczo")  # zgoda z kodu jest odróżnialna od terminala
    zapisane, bledy = [], {}
    for rid, _, _ in lista:
        try:
            decyduj(magazyn, rid, "TEST", f"{uzasadnienie} [decyzja zbiorcza: A = {przeslanka_a}, {len(lista)} rekordów, "
                    f"lista id sha256:{skrot}]", operator, None, potwierdz=lambda req: req.artifact_id in ids, kanal=kanal)
            zapisane.append(rid)
        except Exception as e:                             # m.in. ConcurrencyConflict: raport częściowy nie może przepaść
            bledy[rid] = f"{type(e).__name__}: {e}"
    return {"przeslanka": przeslanka_a, "zatwierdzone": len(lista), "lista_sha256": skrot, "kanal": kanal,
            "zapisane": zapisane, "bledy": bledy}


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
    q = sub.add_parser("decyduj-zbiorczo")
    for x in ("--magazyn", "--przeslanka", "--uzasadnienie", "--operator"):
        q.add_argument(x, required=True)
    q.add_argument("--pomin", nargs="*", default=[])
    a = ap.parse_args()
    if a.komenda == "decyduj-zbiorczo":
        print(json.dumps(decyduj_zbiorczo(a.magazyn, a.przeslanka, a.uzasadnienie, a.operator, a.pomin),
                         ensure_ascii=False, indent=1))
    elif a.komenda == "decyduj":
        kw = {k: v for k, v in (("reentry_condition", a.warunek_powrotu), ("review_date", a.data_przegladu),
                                ("publication_target", a.cel_publikacji)) if v}
        print(decyduj(a.magazyn, a.id, a.decyzja, a.uzasadnienie, a.operator, a.powod, **kw))
    else:
        rz = int(a.rzad) if a.rzad.isdigit() else a.rzad
        o = zasiej(a.prawo, rz, a.ziarno, a.wyj) if a.komenda == "zasiej" else prowadz_magazyn(a.wyj, a.prawo, rz)
        print(json.dumps({k: v for k, v in o.items() if k not in ("slady", "wpisy")}, ensure_ascii=False, indent=1))
