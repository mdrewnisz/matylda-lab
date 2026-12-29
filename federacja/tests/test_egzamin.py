"""C4: egzamin nowych metod i dopuszczanie do katalogu."""
import hashlib
import json
import shutil

import pytest

from federacja import dopuszczenia, egzamin
from federacja.brama import WYKONAWCY
from federacja.kandydaci import konstrukcje
from federacja.proba import manifest_probny
from federacja.rada import Federacja
from kot import algebra


@pytest.fixture(scope="module")
def raport():
    return egzamin.egzamin("konstrukcje", 3)


def test_dobry_kandydat_zdaje_a_egzamin_widzi_wszystkie_podlozone_usterki(raport):
    assert raport["werdykt"] == "ZDANY", raport["zastrzezenia"]
    assert raport["podlozone_usterki"] == {"wykryte": 19, "z": 19, "przeoczone": []}
    assert raport["wspolny_kod_z"] == []


@pytest.mark.parametrize("tryb, gdzie", [("zapis", "uruchomienie"), ("siec", "uruchomienie"), ("proces", "uruchomienie"), ("nieliczba", "uruchomienie"),
                                         ("klamie", "zakresy"), ("kolejnosc", "powtarzalność"), ("falszuje", "uruchomienie"), ("kot", "uruchomienie"), ("pomocnik", "uruchomienie"), ("nic", "przydatność")])
def test_zly_kandydat_nie_zdaje(tryb, gdzie):
    r = egzamin.egzamin("_zly", 1, {"rodzina": "x", "umie": ["OBALONA", "NIEOBALONA_W_ZAKRESIE"], "zakresy": ["S3"], "wejscie": {"tryb": tryb}})
    assert r["werdykt"] == "NIEZDANY" and gdzie in r["zastrzezenia"], r
    assert not (egzamin.TU / "kandydaci" / "slad.txt").exists()
    if tryb in ("zapis", "siec", "proces"):                            # odmowa izolacji, a nie przypadkowy błąd kandydata
        assert "PermissionError" in r["zastrzezenia"]["uruchomienie"][0]


@pytest.mark.parametrize("tryb, gdzie", [("kot", "nadzór"), ("kot_raz", "nadzór"), ("kot_raz_odwrotnie", "nadzór"), ("pomocnik", "samodzielność")])
def test_spis_plikow_to_druga_warstwa_gdy_system_pozwala_czytac(monkeypatch, tryb, gdzie):
    monkeypatch.setattr(dopuszczenia, "pliki", lambda *a: None)
    r = egzamin.egzamin("_zly", 1, {"rodzina": "x", "umie": ["OBALONA"], "zakresy": ["S3"], "wejscie": {"tryb": tryb}})
    assert r["werdykt"] == "NIEZDANY" and gdzie in r["zastrzezenia"], r


def test_nieskonczona_petla_konczy_sie_na_limicie(monkeypatch):
    monkeypatch.setattr(egzamin, "CPU_S", 2)
    assert "uruchomienie" in egzamin.egzamin("_zly", 1, {"rodzina": "x", "umie": ["OBALONA"], "zakresy": [], "wejscie": {"tryb": "petla"}})["zastrzezenia"]


def test_slepy_egzamin_uniewaznia_sam_siebie(monkeypatch):
    monkeypatch.setattr(egzamin, "tablica_obala", lambda t, x: True)
    r = egzamin.egzamin("konstrukcje", 3)
    assert r["werdykt"] == "NIEWAŻNY" and "obalenie prawdziwej tezy" in r["podlozone_usterki"]["przeoczone"]


def test_wlasnosci_kandydata_zgodne_z_algebra_kota():
    P = [p for p in algebra.POJECIA if p != "łączna"]
    n = 0
    for t in konstrukcje.polgrupy(1, 400):
        if len(t) <= 9:
            assert konstrukcje.wlasnosci(t) == {p for p in P if algebra.spelnia(t.tolist(), p)}
            n += 1
    assert n > 200


def test_obala_tezy_ktorych_nie_obala_zaden_przeliczalny_zakres():
    u = "unipotentna xx=yy"
    tezy = [f"{u} ⇒ medialna", f"ma zero ∧ {u} ⇒ medialna", f"ma zero ∧ {u} ⇒ lewa samodystr."]
    for v in konstrukcje.wykonaj({"tezy": tezy}, "")["werdykty"]:
        assert algebra.OBALONA not in {egzamin.prawda(v["teza"], z) for z in egzamin.ZAKRES_KOTA}
        assert egzamin.tablica_obala(v["teza"], v["kontrprzyklad"]["tablica"])


# ---------- dopuszczanie ----------
@pytest.fixture
def tu(tmp_path, raport):
    for k in ("katalog", "wykonawcy", "wyniki"):
        (tmp_path / k).mkdir()
    kod = tmp_path / "wykonawcy" / "konstrukcje.py"
    shutil.copy(egzamin.TU / "kandydaci" / "konstrukcje.py", kod)
    (tmp_path / "wyniki" / "r.json").write_text(json.dumps(raport))
    (tmp_path / "katalog" / "wykonawcy.json").write_text(json.dumps({"wlasne": {}, "konstrukcje": {}}))
    (tmp_path / "katalog" / "dopuszczenia.json").write_text(json.dumps(
        {"konstrukcje": {"sha": hashlib.sha256(kod.read_bytes()).hexdigest(), "raport": "r.json", "decyzja": "cmsg_x"}}))
    return tmp_path


def zmien(p, **n):
    d = json.loads(p.read_text())
    (d["konstrukcje"] if "konstrukcje" in d else d).update(n)
    p.write_text(json.dumps(d))


def test_po_egzaminie_i_decyzji_metoda_jest_w_katalogu(tu):
    assert set(dopuszczenia.katalog(tu)) == {"wlasne", "konstrukcje"}


@pytest.mark.parametrize("psuj", [
    lambda t: (t / "katalog" / "dopuszczenia.json").write_text("{}"),
    lambda t: zmien(t / "katalog" / "dopuszczenia.json", decyzja=" "),
    lambda t: zmien(t / "wyniki" / "r.json", werdykt="NIEZDANY"),
    lambda t: zmien(t / "wyniki" / "r.json", kandydat="inna"),
    lambda t: zmien(t / "wyniki" / "r.json", kod={"federacja/kandydaci/konstrukcje.py": "0", "federacja/pomocnik.py": "0"}),
    lambda t: (t / "wyniki" / "r.json").unlink(),
    lambda t: (t / "wykonawcy" / "konstrukcje.py").open("a").write("\n# zmiana"),
])
def test_bez_waznego_dopuszczenia_metody_nie_ma(tu, psuj):
    psuj(tu)
    assert set(dopuszczenia.katalog(tu)) == {"wlasne"}


@pytest.mark.parametrize("czyta, kod, opis", [(False, 1, "Error"), (True, -2, "spoza dopuszczenia")])
def test_brama_odrzuca_nowa_metode_ktora_siega_po_inny_plik(tmp_path, monkeypatch, czyta, kod, opis):
    if czyta:                                                          # sama kontrola spisu, bez ograniczenia odczytu
        monkeypatch.setattr(dopuszczenia, "pliki", lambda *a: None)
    monkeypatch.setattr(dopuszczenia, "PIERWSI", dopuszczenia.PIERWSI - {"polgrupy_swiat"})        # ten wykonawca czyta kod rdzenia
    monkeypatch.setitem(WYKONAWCY, "polgrupy_swiat", {**WYKONAWCY["polgrupy_swiat"], "wejscie": {"tryb": "pojecia", "zakresy": ["S3"]}})
    z = {"schema": "TaskContract/1.0", "role": "execution", "executor": "polgrupy_swiat", "acceptance": "próba", "compute_limit": 20,
         "input": {"tryb": "pojecia", "tezy": ["xy=x ⇒ medialna"], "zakresy": ["S3"]}}
    with Federacja(tmp_path / "s") as f:
        f.zarejestruj(manifest_probny("pa", {"tryb": "zadania", "zadania": [z, {**z, "executor": "wlasne", "input": {"tezy": ["xy=x ⇒ medialna"], "zakresy": ["S3"]}}]}))
        assert f.runda()["patrol"]["weta"] == []
        w = [x["dane"] for x in f.audyt.wpisy if x["typ"] == "wykonanie"]
    assert w[0]["kod_wyjscia"] == kod and w[1]["kod_wyjscia"] == 0 and opis in w[0]["blad"][0]


def test_dzis_zadna_nowa_metoda_nie_jest_wlaczona():
    assert set(WYKONAWCY) == dopuszczenia.PIERWSI
