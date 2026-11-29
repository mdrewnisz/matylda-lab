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
    d = RecenzentRdzenia().review(SimpleNamespace(benchmark=b, artifact=SimpleNamespace(claim="a ⇒ b", scope="")))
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


def test_test_poza_zakresem_w_rzedzie_3(przebieg):
    """Wariant 2 (29.11): artefakt z rzędu 3 deklaruje drugi zakres (dla łącznej pełny rząd 4); benchmark sprawdza oba zakresy, werdykt łączny jest spójny."""
    from matylda_praxis.adapters.sqlite import SQLiteArtifactRepository
    from matylda_rdzen.praxis_benchmark import OBALONA, PUSTO, odczytaj_werdykt, werdykt_laczny
    out, wyj = przebieg
    assert all(s["werdykt_poza"] is not None for s in out["slady"])
    for s in out["slady"]:
        assert s["werdykt_benchmarku"] == werdykt_laczny([s["werdykt_w_zakresie"], s["werdykt_poza"]])
        if s["werdykt_benchmarku"] == OBALONA:
            assert s["propozycja"]["powod"] == "FALSIFIED" and s["kontrprzyklad"] >= 0
            pierwszy = next((rz for rz, v in s["werdykty_poza"].items() if v == OBALONA), None)
            assert str(s["kontrprzyklad_rzad"]) == ("3" if s["werdykt_w_zakresie"] == OBALONA else pierwszy)
        else:
            assert s["kontrprzyklad_rzad"] is None
        if s["werdykt_poza"] is not None:                  # redundancja z pamięci rzędu 3 nie obowiązuje przy teście U4S
            assert s["propozycja"]["powod"] != "REDUNDANT"
        if s["werdykt_benchmarku"] == PUSTO:
            assert s["werdykt_w_zakresie"] == s["werdykt_poza"] == PUSTO
    assert out["obalone_dopiero_poza_zakresem"] == sum(
        s["werdykt_w_zakresie"] != OBALONA and s["werdykt_poza"] == OBALONA for s in out["slady"])
    repo = SQLiteArtifactRepository(wyj / "praxis.sqlite3")
    r = repo.get(out["slady"][0]["praxis_id"])
    assert "[test poza zakresem: rząd=4L]" in r.artifact.scope       # H z łącznością: pełny rząd 4
    assert any("WSZYSTKIE magmy rzędu 4" in z for z in r.artifact.assumptions)     # nie „próbka” (uwaga Codex PR#22)
    assert not any("próbką" in z for z in r.artifact.assumptions)
    assert "próbka" not in r.hostile_reviews[-1].strongest_objection
    assert [p["rzad"] for p in odczytaj_werdykt(r.benchmark_results[-1].result)["poza"]] == ["4L", "G5", "G6"]


def test_bez_deklaracji_w_artefakcie_brak_testu_poza_zakresem():
    from types import SimpleNamespace
    from matylda_rdzen.praxis_benchmark import artefakt_z_seeda, dostawca, odczytaj_werdykt
    from matylda_rdzen.prototyp import prototyp
    wpis = prototyp("łączna", 3, 0)["wpisy"][0]
    art = artefakt_z_seeda(wpis, "łączna", 3, "literaly", poza=None)
    assert "test poza zakresem" not in art.scope
    wynik = dostawca("łączna", 3, "literaly").benchmark(SimpleNamespace(artifact=art)).result
    assert odczytaj_werdykt(wynik)["poza"] == []
    art4 = artefakt_z_seeda(wpis, "łączna", 3, "literaly")             # domyślnie: rząd 3 → U4S
    assert odczytaj_werdykt(dostawca("łączna", 3, "literaly").benchmark(SimpleNamespace(artifact=art4)).result)["poza"]


def test_decyzja_zbiorcza_test(tmp_path):
    """Jedna zgoda na grupę TEST z tą samą przesłanką; każdy rekord ma własną notatkę; --pomin wyłącza; REJECT poza grupą."""
    from matylda_praxis.adapters.sqlite import SQLiteArtifactRepository
    from matylda_praxis.protocol.errors import ApprovalDenied
    from matylda_rdzen.cykl_praxis import decyduj_zbiorczo, grupa_do_decyzji, grupy_test
    out = _cykl(tmp_path)
    d = out["decyzje_do_podjecia"]
    assert d["decyzji_czlowieka_z_grupowaniem"] == d["TEST_grup"] + d["pojedyncze_REJECT"] < d["rekordow"]
    a, czl = next(iter(grupy_test(out["slady"]).items()))
    m = str(tmp_path / "praxis.sqlite3")
    repo = SQLiteArtifactRepository(m)
    assert {r.id for r, _ in grupa_do_decyzji(repo, a)} == {s["praxis_id"] for s in czl}
    with pytest.raises(ApprovalDenied):                        # potok, nie terminal → odmowa
        decyduj_zbiorczo(m, a, "t", "operator-testowy")
    widziane = []
    pomin = czl[0]["praxis_id"] if len(czl) > 1 else None
    wynik = decyduj_zbiorczo(m, a, "t", "operator-testowy", pomin=[pomin] if pomin else (),
                             potwierdz=lambda lst: widziane.extend(lst) or True)
    assert wynik["bledy"] == {} and len(wynik["zapisane"]) == len(czl) - bool(pomin) == len(widziane)
    repo = SQLiteArtifactRepository(m)
    for rid in wynik["zapisane"]:
        memo = repo.get(rid).decision_memos[-1]
        assert memo.decision.value == "TEST" and memo.approval.channel == "programowy-zbiorczo"
        assert f"sha256:{wynik['lista_sha256']}" in memo.rationale
    if pomin:
        assert not repo.get(pomin).decision_memos
    rejected = [s["praxis_id"] for s in out["slady"] if s["propozycja"]["decyzja"] == "REJECT"]
    assert all(not repo.get(x).decision_memos for x in rejected)
    with pytest.raises(ValueError):                            # druga zgoda na tę samą grupę: nic już nie czeka
        decyduj_zbiorczo(m, a, "t", "operator-testowy", pomin=[pomin] if pomin else (), potwierdz=lambda lst: True)


def test_bez_testu_poza_zakresem_rekord_nie_wchodzi_do_grupy(tmp_path, monkeypatch):
    """Recenzja 29.11 pkt 3: rekord rzędu 3 bez testu U4S (np. stary artefakt) nie trafia do zbiorczego TEST."""
    from matylda_praxis.adapters.sqlite import SQLiteArtifactRepository
    import matylda_rdzen.praxis_benchmark as pb
    from matylda_rdzen.cykl_praxis import grupa_do_decyzji, grupy_test
    monkeypatch.setitem(pb.POZA_ZAKRESEM, 3, None)          # artefakty bez deklaracji drugiego zakresu
    monkeypatch.setitem(pb.POZA_ZAKRESEM_LACZNA, 3, None)
    out = _cykl(tmp_path)
    monkeypatch.setitem(pb.POZA_ZAKRESEM, 3, "4S")          # reguła wymaga drugiego zakresu dla rzędu 3
    monkeypatch.setitem(pb.POZA_ZAKRESEM_LACZNA, 3, ("4L", "G5", "G6"))
    repo = SQLiteArtifactRepository(tmp_path / "praxis.sqlite3")
    assert grupy_test(out["slady"]) and all(not grupa_do_decyzji(repo, a) for a in grupy_test(out["slady"]))


def test_lacznej_nie_wystarcza_u4s(tmp_path, monkeypatch):
    """Recenzja 1c2daf0 pkt 2: dla H z łącznością rekord sprawdzony tylko na U4S nie wchodzi do decyzji zbiorczej."""
    from matylda_praxis.adapters.sqlite import SQLiteArtifactRepository
    import matylda_rdzen.praxis_benchmark as pb
    from matylda_rdzen.cykl_praxis import grupa_do_decyzji, grupy_test
    monkeypatch.setitem(pb.POZA_ZAKRESEM_LACZNA, 3, "4S")   # artefakty zadeklarują U4S
    out = _cykl(tmp_path)
    monkeypatch.setitem(pb.POZA_ZAKRESEM_LACZNA, 3, ("4L", "G5", "G6"))   # reguła: pełny rząd 4 + grupy 5, 6
    repo = SQLiteArtifactRepository(tmp_path / "praxis.sqlite3")
    assert all(s["werdykt_poza"] is not None for s in out["slady"])
    assert grupy_test(out["slady"]) and all(not grupa_do_decyzji(repo, a) for a in grupy_test(out["slady"]))


def test_stara_linia_werdyktu_bez_poza():
    from matylda_rdzen.praxis_benchmark import odczytaj_werdykt
    h = "0" * 64
    w = odczytaj_werdykt(f"x\nrdzen:werdykt=OBALONA;zakres=10;rzad=3;uniwersum=sha256:{h};swiat=sha256:{h};kontrprzyklad=4")
    assert w["poza"] == [] and w["werdykt"] == "OBALONA" and w["kontrprzyklad_rzad"] == 3


def test_uniwersum_4l_jest_pelne_i_wyczerpujace():
    """Rząd 4L: wszystkie 3492 półgrupy rzędu 4 (OEIS A023814); W_H dla H=łączna to całe uniwersum; bez łączności odmowa."""
    import numpy as np
    from matylda_rdzen import uniwersum4l as u
    from matylda_rdzen.praxis_benchmark import werdykt_rdzenia
    U = u.wczytaj()
    assert len(U) == 3492 and len(np.unique(U.reshape(len(U), -1), axis=0)) == 3492
    w, c = u.swiat("łączna")
    assert len(w) == 3492 and c["xy=x"][w].sum() == 1 and c["xy=y"][w].sum() == 1   # pasma zer: po jednym
    assert werdykt_rdzenia("łączna", "4L", "literaly", "xy=y", "2·1=1")["werdykt"] == "NIEOBALONA_W_ZAKRESIE"
    with pytest.raises(ValueError):
        u.swiat("komutatywna")
    # niezależna kontrola: 188 klas izomorfizmu półgrup rzędu 4 (OEIS A027851) i domknięcie na przenumerowania
    from itertools import permutations
    tab = {tuple(m.ravel()) for m in U}
    klasy = set()
    for m in U:
        obrazy = []
        for p in permutations(range(4)):
            p = np.array(p)
            v = np.empty_like(m)
            v[p[:, None], p[None, :]] = p[m]
            assert tuple(v.ravel()) in tab
            obrazy.append(tuple(v.ravel()))
        klasy.add(min(obrazy))
    assert len(klasy) == 188


def test_grupy_rzedu_5_i_6_obalaja_tezy_falszywe_w_s3():
    """Decyzja Michała 29.11: grupy rzędu 5–6 jako zakres dodatkowy. S3 obala trzy tezy, które przeszły rzędy 3 i 4."""
    from matylda_rdzen import uniwersum_grupy as ug
    from matylda_rdzen.praxis_benchmark import OBALONA, werdykt_rdzenia
    assert len(ug.wczytaj(5)) == 30 and len(ug.wczytaj(6)) == 480            # OEIS A034383
    w, c = ug.swiat("łączna", 6)
    assert len(w) == 480 and c["quasigrupa"][w].all() and c["ma neutralny"][w].all()
    assert int(c["komutatywna"][w].sum()) == 360                             # Z6 abelowa, S3 nie
    for a, b in (("quasigrupa", "komutatywna"), ("lewo-skracalna", "medialna"), ("prawo-skracalna", "medialna")):
        assert werdykt_rdzenia("łączna", "4L", "literaly", a, b)["werdykt"] != OBALONA
        assert werdykt_rdzenia("łączna", "G6", "literaly", a, b)["werdykt"] == OBALONA
        assert werdykt_rdzenia("łączna", "G5", "literaly", a, b)["werdykt"] != OBALONA   # Z5 abelowa
    with pytest.raises(ValueError):
        ug.swiat("komutatywna", 6)


def test_linia_obcieta_na_granicy_poza_jest_odrzucana():
    """Linia obcięta po segmencie `;poza=…` parsuje się, ale gubi zakres; zgodność ze scope artefaktu ją odrzuca."""
    from matylda_rdzen.praxis_benchmark import odczytaj_werdykt, odczytaj_werdykt_artefaktu
    h = "0" * 64
    baza = f"x\nrdzen:werdykt=NIEOBALONA_W_ZAKRESIE;zakres=10;rzad=3;uniwersum=sha256:{h};swiat=sha256:{h};kontrprzyklad=-1"
    seg = lambda r, wer, cex: f";poza={r}:{wer}:5:{cex}:uniwersum=sha256:{h}:swiat=sha256:{h}"  # noqa: E731
    pelna = baza + seg("4L", "NIEOBALONA_W_ZAKRESIE", -1) + seg("G6", "OBALONA", 7)
    scope = "W_H [test poza zakresem: rząd=4L] [test poza zakresem: rząd=G6]"
    assert odczytaj_werdykt_artefaktu(pelna, scope)["werdykt"] == "OBALONA"
    obcieta = baza + seg("4L", "NIEOBALONA_W_ZAKRESIE", -1)
    assert odczytaj_werdykt(obcieta)["werdykt"] == "NIEOBALONA_W_ZAKRESIE"   # sama składnia tego nie wykryje
    with pytest.raises(ValueError):
        odczytaj_werdykt_artefaktu(obcieta, scope)
    with pytest.raises(ValueError):                                          # zdublowany zakres
        odczytaj_werdykt(baza + seg("G6", "OBALONA", 7) + seg("G6", "OBALONA", 7))


def test_grupy_5_i_6_kompletne_niezaleznie():
    """Niezależne wyliczenie: wszystkie łączne kwadraty łacińskie rzędu n (= etykietowane grupy) to 30 dla n=5 i 480
    dla n=6 (OEIS A034383) i zbiór jest identyczny z uniwersum_grupy (budowanym z Z_n, S3 i przenumerowań)."""
    import numpy as np
    from matylda_rdzen import uniwersum_grupy as ug

    def lacinskie_laczne(n):
        T = -np.ones((n, n), dtype=np.int8)
        out = []

        def ok_laczna(T):
            for x in range(n):
                for y in range(n):
                    xy = T[x, y]
                    for z in range(n):
                        if T[xy, z] != T[x, T[y, z]]:
                            return False
            return True

        def rek(k):
            if k == n * n:
                if ok_laczna(T):
                    out.append(T.copy())
                return
            i, j = divmod(k, n)
            for v in range(n):
                if v in T[i, :j] or v in T[:i, j]:
                    continue
                T[i, j] = v
                if True:                                     # przycinanie łącznością tylko na wypełnionych komórkach
                    dobre = True
                    for x in range(i + 1):
                        for y in range(n if x < i else j + 1):
                            xy = T[x, y]
                            if xy <= i and T[xy, :].min() >= 0:
                                for z in range(n if xy < i else j + 1):
                                    yz = T[y, z] if (y < i or (y == i and z <= j)) else -1
                                    if yz >= 0 and (x < i or yz <= j) and T[x, yz] >= 0 and T[xy, z] != T[x, yz]:
                                        dobre = False
                                        break
                            if not dobre:
                                break
                        if not dobre:
                            break
                    if dobre:
                        rek(k + 1)
                T[i, j] = -1

        rek(0)
        return out

    for n in (5, 6):
        ref = {t.tobytes() for t in lacinskie_laczne(n)}
        U = ug.wczytaj(n)
        assert len(ref) == ug.LICZBY[n] and {t.astype(np.int8).tobytes() for t in U} == ref
