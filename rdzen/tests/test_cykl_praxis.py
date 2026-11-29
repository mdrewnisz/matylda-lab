"""Pełny cykl rdzeń → Praxis (cykl_praxis): seedy przechodzą protokół do stanu „czeka na decyzję człowieka”;
decyzji nie zapisuje nikt poza człowiekiem; negatywna pamięć Praxis blokuje obalone tezy w kolejnym cyklu.
Recenzent jest deterministyczny (nie model). „operator-testowy” poniżej to atrapa zgody w teście, nie decyzja badawcza."""
import pytest

from matylda_rdzen.praxis_most import praxis_dostepny

pytestmark = pytest.mark.skipif(not praxis_dostepny(), reason="matylda_praxis nie jest zainstalowany")


@pytest.fixture(scope="module")
def przebieg(tmp_path_factory):
    wyj = tmp_path_factory.mktemp("cykl")
    return _cykl(wyj), wyj


def _cykl(wyj):
    from matylda_rdzen.cykl_praxis import prowadz_magazyn, zasiej
    zasiej("łączna", 3, 0, wyj)                     # rdzeń: tylko seedy; ziarno deweloperskie 0, bez wniosków badawczych
    return prowadz_magazyn(wyj, "łączna", 3)        # operator: osobny krok


def test_wszystkie_seedy_dochodza_do_decyzji_i_zadna_nie_jest_zapisana(przebieg):
    from matylda_praxis.adapters.sqlite import SQLiteArtifactRepository
    out, wyj = przebieg
    assert out["seedy"] > 0 and out["doszlo_do_decyzji"] == out["seedy"] and out["zatrzymania"] == {}
    assert out["decyzje_zapisane"] == 0 and out["integralnosc_sqlite"] == ["ok"]
    repo = SQLiteArtifactRepository(wyj / "praxis.sqlite3")
    for r in repo.list():
        kinds = [e.kind for e in r.events]
        assert kinds[-1] == "hostile_review_recorded" and "decision_recorded" not in kinds
        assert r.state.value == "working" and not r.decision_memos
    assert (wyj / "KOLEJKA_DECYZJI.md").exists()


def test_recenzja_zgodna_z_werdyktem_i_pamiecia(przebieg):
    out, _ = przebieg
    for s in out["slady"]:
        if s["werdykt_benchmarku"] == "OBALONA":
            assert s["rekomendacja_recenzji"] == "REJECT" and s["kontrprzyklad"] >= 0
            assert s["propozycja"]["powod"] == "FALSIFIED"
        elif s["werdykt_benchmarku"] == "PUSTO_SPELNIONA":
            assert s["rekomendacja_recenzji"] == "REJECT" and s["propozycja"]["powod"] == "UNTESTABLE"
        else:
            assert s["kontrprzyklad"] == -1 and s["rekomendacja_recenzji"] in ("TEST", "REJECT")
            assert (s["rekomendacja_recenzji"] == "REJECT") == (s["propozycja"]["powod"] == "REDUNDANT")


def test_bez_zgody_czlowieka_praxis_odmawia(przebieg):
    from matylda_praxis.protocol.errors import ApprovalDenied
    from matylda_rdzen.cykl_praxis import decyduj
    out, wyj = przebieg
    s = next(x for x in out["slady"] if x["werdykt_benchmarku"] == "OBALONA")
    with pytest.raises(ApprovalDenied):
        decyduj(str(wyj / "praxis.sqlite3"), s["praxis_id"], "REJECT", "test", "operator-testowy", "FALSIFIED",
                potwierdz=lambda req: False)


def test_negatywna_pamiec_blokuje_obalona_teze_w_kolejnym_cyklu(tmp_path):
    from matylda_praxis.adapters.sqlite import SQLiteArtifactRepository
    from matylda_praxis.domain.models import HypothesisRecord
    from matylda_rdzen.cykl_praxis import decyduj, negatywna_pamiec, prowadz
    out = _cykl(tmp_path)
    s = next(x for x in out["slady"] if x["werdykt_benchmarku"] == "OBALONA")
    memo = decyduj(str(tmp_path / "praxis.sqlite3"), s["praxis_id"], "REJECT", "test", "operator-testowy", "FALSIFIED",
                   potwierdz=lambda req: True)
    assert memo.decision.value == "REJECT"
    repo = SQLiteArtifactRepository(tmp_path / "praxis.sqlite3")
    assert s["teza"] in negatywna_pamiec(repo)
    wpis = next(w for w in out_wpisy(tmp_path) if f"{w['a']} ⇒ {w['b']}" == s["teza"])
    nowy = HypothesisRecord.seed("powrót obalonej tezy")
    repo.save(nowy, expected_revision=None)
    sl = prowadz(repo, nowy.id, wpis, "łączna", 3, "literaly", [wpis])
    assert sl["zatrzymanie"] == "PREFLIGHT" and any(p.startswith("negative_memory_match") for p in sl["problemy"])


def test_decyzja_sprzeczna_z_werdyktem_i_potok_sa_odrzucane(przebieg):
    from matylda_praxis.protocol.errors import ApprovalDenied
    from matylda_rdzen.cykl_praxis import decyduj
    out, wyj = przebieg
    ob = next(x for x in out["slady"] if x["werdykt_benchmarku"] == "OBALONA")
    nie = next(x for x in out["slady"] if x["werdykt_benchmarku"] == "NIEOBALONA_W_ZAKRESIE")
    m = str(wyj / "praxis.sqlite3")
    with pytest.raises(ValueError):           # obalona nie może iść jako REDUNDANT (ominęłaby negatywną pamięć)
        decyduj(m, ob["praxis_id"], "REJECT", "t", "operator-testowy", "REDUNDANT", potwierdz=lambda r: True)
    with pytest.raises(ValueError):           # nieobalona w zakresie nie może być FALSIFIED
        decyduj(m, nie["praxis_id"], "REJECT", "t", "operator-testowy", "FALSIFIED", potwierdz=lambda r: True)
    with pytest.raises(ApprovalDenied):       # domyślne pytanie: stdin pytesta nie jest terminalem → odmowa
        decyduj(m, ob["praxis_id"], "REJECT", "t", "operator-testowy", "FALSIFIED")


@pytest.mark.parametrize("werdykt,cex,pamiec,rek", [
    ("OBALONA", 5, "NIEROZSTRZYGNIĘTA", "REJECT"), ("OBALONA", 5, "WYNIKA_Z_WIEDZY", "REJECT"),
    ("PUSTO_SPELNIONA", -1, "brak", "REJECT"), ("NIEOBALONA_W_ZAKRESIE", -1, "WYNIKA_Z_WIEDZY", "REJECT"),
    ("NIEOBALONA_W_ZAKRESIE", -1, "NIEOBALONA_W_ZAKRESIE", "TEST")])
def test_galezie_recenzenta(werdykt, cex, pamiec, rek):
    from types import SimpleNamespace
    from matylda_rdzen.cykl_praxis import RecenzentRdzenia, propozycja_decyzji
    h = "0" * 64
    wynik = f"opis\nrdzen:werdykt={werdykt};zakres=10;rzad=3;uniwersum=sha256:{h};swiat=sha256:{h};kontrprzyklad={cex}"
    b = SimpleNamespace(result=wynik, existing_solution_search=f"Pamięć czuwania rdzenia przed benchmarkiem: {pamiec} (x)")
    d = RecenzentRdzenia().review(SimpleNamespace(benchmark=b, artifact=SimpleNamespace(claim="a ⇒ b")))
    assert d.recommendation.value == rek
    p = propozycja_decyzji(werdykt, pamiec)
    assert p["decyzja"] == ("TEST" if rek == "TEST" else "REJECT")
    if werdykt == "OBALONA":
        assert p["powod"] == "FALSIFIED"                 # obalenie ma pierwszeństwo przed redundancją


def test_ponowne_prowadz_jest_idempotentne_i_wznawia_preflight(tmp_path):
    """Ponowne `prowadz` nie dubluje benchmarków ani recenzji; po decyzji duplikatu niezaliczony preflight można powtórzyć."""
    from matylda_praxis.adapters.sqlite import SQLiteArtifactRepository
    from matylda_praxis.domain.models import HypothesisRecord
    from matylda_rdzen.cykl_praxis import decyduj, prowadz, prowadz_magazyn
    out = _cykl(tmp_path)
    repo = SQLiteArtifactRepository(tmp_path / "praxis.sqlite3")
    przed = {r.id: (len(r.benchmark_results), len(r.hostile_reviews)) for r in repo.list()}
    drugi = prowadz_magazyn(tmp_path, "łączna", 3)
    assert drugi["doszlo_do_decyzji"] == out["doszlo_do_decyzji"] and drugi["zatrzymania"] == {}
    assert {r.id: (len(r.benchmark_results), len(r.hostile_reviews)) for r in repo.list()} == przed
    s = next(x for x in out["slady"] if x["werdykt_benchmarku"] == "OBALONA")
    wpis = next(w for w in out_wpisy(tmp_path) if f"{w['a']} ⇒ {w['b']}" == s["teza"])
    kopia = HypothesisRecord.seed("duplikat")
    repo.save(kopia, expected_revision=None)
    assert prowadz(repo, kopia.id, wpis, "łączna", 3, "literaly", [wpis])["problemy"] == ["active_duplicate:claim"]
    decyduj(str(tmp_path / "praxis.sqlite3"), s["praxis_id"], "REJECT", "t", "operator-testowy", "FALSIFIED", potwierdz=lambda r: True)
    ponow = prowadz(repo, kopia.id, wpis, "łączna", 3, "literaly", [wpis])      # oryginał na cmentarzu → teraz negatywna pamięć
    assert ponow["zatrzymanie"] == "PREFLIGHT" and any(p.startswith("negative_memory_match") for p in ponow["problemy"])
    assert prowadz(repo, s["praxis_id"], wpis, "łączna", 3, "literaly", [wpis])["etapy"] == ["DECYZJA_ZAPISANA"]


def test_filtr_przed_seedem(tmp_path):
    """Decyzja Michała 29.11: rdzeń nie wysyła tez już obalonych w czuwaniu, tez z negatywnej pamięci ani duplikatów."""
    import json
    from matylda_praxis.adapters.sqlite import SQLiteArtifactRepository
    from matylda_rdzen.cykl_praxis import decyduj, filtr_seedow, prowadz_magazyn, zasiej
    from matylda_rdzen.prototyp import prototyp
    pelne = prototyp("łączna", 3, 0)["wpisy"]
    o = zasiej("łączna", 3, 0, tmp_path)
    znane = sum(w["werdykt_weryfikatora"] == "OBALONA" for w in pelne)
    assert znane > 0 and o["filtr"]["ZNANA_OBALONA"] == znane and o["seedy"] == len(pelne) - znane
    assert all(w["werdykt_weryfikatora"] != "OBALONA" for w in o["wpisy"])
    zapis = json.loads((tmp_path / "przebudzenie.json").read_text(encoding="utf-8"))
    assert len(zapis["odfiltrowane"]) == znane                       # odfiltrowane są zapisane z powodem, nie zgubione
    out = prowadz_magazyn(tmp_path, "łączna", 3)
    s = next(x for x in out["slady"] if x["werdykt_benchmarku"] == "OBALONA")
    decyduj(str(tmp_path / "praxis.sqlite3"), s["praxis_id"], "REJECT", "t", "operator-testowy", "FALSIFIED", potwierdz=lambda r: True)
    repo = SQLiteArtifactRepository(tmp_path / "praxis.sqlite3")
    zost, odrz = filtr_seedow(pelne, repo)                          # drugi cykl na tym samym magazynie
    powody = {f"{w['a']} ⇒ {w['b']}": w["odfiltrowany"] for w in odrz}
    assert powody[s["teza"]] == "NEGATYWNA_PAMIEC"
    assert zost == [] and set(powody.values()) == {"ZNANA_OBALONA", "NEGATYWNA_PAMIEC", "DUPLIKAT"}
    zost2, odrz2 = filtr_seedow(pelne + pelne[:1])                   # bez magazynu: duplikat w partii
    assert odrz2[-1]["odfiltrowany"] in ("DUPLIKAT", "ZNANA_OBALONA")


def out_wpisy(wyj):
    import json
    return json.loads((wyj / "przebudzenie.json").read_text(encoding="utf-8"))["wpisy"]
