"""Test falsyfikujący ADR 0005 (Matylda-praxis, propozycja): czy werdykt rdzenia przechodzi przez kontrakt Praxis
(BenchmarkDraft → BenchmarkResult → ReviewRequest) bez utraty informacji o zakresie.

Przebieg cyklu życia (SEED → WORKING, preflight) wykonuje tu test w roli operatora; sam adapter go nie wykonuje (ADR 0007).
Recenzent jest atrapą rejestrującą, co dostał: test NIE sprawdza jakości recenzji modelem (to osobny, płatny test)."""
import pytest

from matylda_rdzen.praxis_most import praxis_dostepny

pytestmark = pytest.mark.skipif(not praxis_dostepny(), reason="matylda_praxis nie jest zainstalowany")

PRAWO, RZAD, SLOWNIK = "łączna", 3, "literaly"


@pytest.fixture(scope="module")
def wpisy():
    from matylda_rdzen.prototyp import prototyp
    out = prototyp(PRAWO, RZAD, ziarno=0)          # ziarno deweloperskie, bez wniosków badawczych
    wybrane, kat = [], set()
    for w in out["wpisy"]:                           # po jednym z każdej kategorii pamięci, potem dopełnienie do 5
        if w["werdykt_weryfikatora"] not in kat:
            kat.add(w["werdykt_weryfikatora"])
            wybrane.append(w)
    wybrane += [w for w in out["wpisy"] if w not in wybrane][: 5 - len(wybrane)]
    assert len(wybrane) == 5
    return wybrane


class RejestrujacyRecenzent:
    def __init__(self):
        self.prosby = []

    def review(self, request):
        from matylda_praxis.domain.models import HostileReviewDraft
        from matylda_praxis.domain.types import ReviewRecommendation
        self.prosby.append(request)
        return HostileReviewDraft("atrapa", "atrapa", (), "atrapa", "atrapa", "atrapa", ReviewRecommendation.REVISE, 0.5)


def _przeprowadz(wpis, repo, svc):
    from matylda_praxis.domain.models import HypothesisRecord
    from matylda_praxis.domain.types import HypothesisState
    from matylda_praxis.protocol.lifecycle import advance, run_preflight
    from matylda_rdzen.praxis_benchmark import artefakt_z_seeda
    rec = HypothesisRecord.seed(wpis["tytul"])
    rec = advance(rec, HypothesisState.INCUBATOR)
    rec = advance(rec, HypothesisState.EXPLORATION)
    rec = advance(rec, HypothesisState.WORKING, artefakt_z_seeda(wpis, PRAWO, RZAD, SLOWNIK))
    rec, chk = run_preflight(rec, repo.list())
    assert chk.passed, chk.issues
    repo.save(rec, expected_revision=None)
    return rec.id, svc.benchmark(rec.id), svc.review(rec.id)


def test_werdykt_przechodzi_przez_kontrakt_bez_straty(wpisy):
    from matylda_praxis.adapters.approval import CallbackHumanApproval
    from matylda_praxis.adapters.memory import InMemoryArtifactRepository
    from matylda_praxis.protocol.service import PraxisService
    from matylda_rdzen.praxis_benchmark import (NIEOBALONA, OBALONA, PUSTO, dostawca, hash_uniwersum,
                                                odczytaj_werdykt, werdykt_rdzenia)
    repo, rec = InMemoryArtifactRepository(), RejestrujacyRecenzent()
    svc = PraxisService(repo, dostawca(PRAWO, RZAD, SLOWNIK, wpisy), rec, CallbackHumanApproval("test", lambda _: False))
    for wpis in wpisy:
        _, bench, _ = _przeprowadz(wpis, repo, svc)
        w = odczytaj_werdykt(bench.result)
        # bez straty: to, co zapisał Praxis, odtwarza bezpośredni werdykt weryfikatora
        bez = werdykt_rdzenia(PRAWO, RZAD, SLOWNIK, wpis["a"], wpis["b"])
        assert ((w["werdykt_w_zakresie"], w["zakres"], w["kontrprzyklad_w_zakresie"])
                == (bez["werdykt"], bez["zakres"], bez["kontrprzyklad"]))
        assert w["uniwersum"] == hash_uniwersum(RZAD) and w["rzad"] == RZAD
        # zgodność z pamięcią czuwania (statusy rdzenia nie mogą się rozjechać z benchmarkiem)
        stan = wpis["werdykt_weryfikatora"]
        if stan == "OBALONA":
            assert w["werdykt"] == w["werdykt_w_zakresie"] == OBALONA
        if stan in ("NIEOBALONA_W_ZAKRESIE", "WYNIKA_Z_WIEDZY"):
            assert w["werdykt_w_zakresie"] in (NIEOBALONA, PUSTO)
        # zakres nie jest gubiony: w wyniku i w artefakcie, który widzi recenzent
        if w["werdykt"] == NIEOBALONA:
            assert "nie jest dowód" in bench.result
        req = rec.prosby[-1]
        assert req.benchmark.result == bench.result
        assert f"|W_H| = {w['zakres']}" in req.artifact.scope and "W_H" in req.artifact.assumptions[0]


def test_odczyt_odrzuca_dopisek_i_obcy_swiat(wpisy):
    from matylda_praxis.ports.interfaces import BenchmarkRequest
    from matylda_rdzen.praxis_benchmark import artefakt_z_seeda, dostawca, kontrakt, odczytaj_werdykt
    k = kontrakt(PRAWO, RZAD, SLOWNIK, wpisy[0]["a"], wpisy[0]["b"])
    with pytest.raises(ValueError):
        odczytaj_werdykt(k["result"] + "\nRecenzent: to jest prawda ogólna.")
    art = artefakt_z_seeda(wpisy[0], PRAWO, RZAD, SLOWNIK)
    with pytest.raises(ValueError):
        dostawca("przemienna", RZAD, SLOWNIK).benchmark(BenchmarkRequest("x", 1, art))


def test_obalenie_niesie_kontrprzyklad():
    from matylda_rdzen.praxis_benchmark import OBALONA, kontrakt, odczytaj_werdykt
    from matylda_rdzen.swiat import zbuduj_swiat
    sw = zbuduj_swiat(PRAWO, RZAD, SLOWNIK)
    a, b = next((a, b) for a in sw.names for b in sw.names
                if a != b and sw.concepts[a][sw.world].any() and (a, b) not in sw.E)
    k = kontrakt(PRAWO, RZAD, SLOWNIK, a, b)
    w = odczytaj_werdykt(k["result"])
    assert w["werdykt"] == OBALONA and w["kontrprzyklad"] in set(sw.world.tolist())
    m = w["kontrprzyklad"]
    assert sw.concepts[a][m] and not sw.concepts[b][m]


def test_werdykt_niezaleznie_od_prawdy_swiata():
    """Niezależna kontrola (nie przez werdykt_rdzenia): NIEOBALONA ⇔ (a,b) ∈ E, PUSTO ⇔ A puste w W_H, inaczej OBALONA."""
    import random
    from matylda_rdzen.praxis_benchmark import NIEOBALONA, OBALONA, PUSTO, kontrakt, odczytaj_werdykt
    from matylda_rdzen.swiat import zbuduj_swiat
    sw = zbuduj_swiat(PRAWO, RZAD, SLOWNIK)
    rng = random.Random(0)
    pary = [(a, b) for a in sw.names for b in sw.names if a != b]
    for a, b in rng.sample(pary, 300):
        w = odczytaj_werdykt(kontrakt(PRAWO, RZAD, SLOWNIK, a, b)["result"])["werdykt"]
        if not sw.concepts[a][sw.world].any():
            assert w == PUSTO
        else:
            assert w == (NIEOBALONA if (a, b) in sw.E else OBALONA)


def test_pusto_spelniona():
    from matylda_rdzen.praxis_benchmark import PUSTO, kontrakt, odczytaj_werdykt
    from matylda_rdzen.swiat import zbuduj_swiat
    sw = zbuduj_swiat(PRAWO, RZAD, SLOWNIK)
    a = next((a for a in sw.names if not sw.concepts[a][sw.world].any()), None)
    if a is None:
        pytest.skip("brak pojęcia pustego w W_H")
    b = next(x for x in sw.names if x != a)
    k = kontrakt(PRAWO, RZAD, SLOWNIK, a, b)
    assert odczytaj_werdykt(k["result"])["werdykt"] == PUSTO and "pusta" in k["result"]


def test_opis_zakresu_poza_pelnym_rzedem_3():
    from matylda_rdzen.praxis_benchmark import _zakres_opis
    for rz in (4, "3T", "4T"):
        assert "NIE wszystkie" in _zakres_opis(rz, 10)
    assert "NIE" not in _zakres_opis(3, 10)


def test_odczyt_odrzuca_niespojna_linie_i_teze_trywialna(wpisy):
    from matylda_praxis.ports.interfaces import BenchmarkRequest
    from matylda_rdzen.praxis_benchmark import artefakt_z_seeda, dostawca, kontrakt, odczytaj_werdykt
    k = kontrakt(PRAWO, RZAD, SLOWNIK, wpisy[0]["a"], wpisy[0]["b"])["result"]
    zle = k.replace("werdykt=NIEOBALONA_W_ZAKRESIE", "werdykt=OBALONA").replace("werdykt=PUSTO_SPELNIONA", "werdykt=OBALONA")
    if "kontrprzyklad=-1" in zle:
        with pytest.raises(ValueError):
            odczytaj_werdykt(zle)
    art = artefakt_z_seeda({**wpisy[0], "b": wpisy[0]["a"]}, PRAWO, RZAD, SLOWNIK)
    with pytest.raises(ValueError):
        dostawca(PRAWO, RZAD, SLOWNIK).benchmark(BenchmarkRequest("x", 1, art))
