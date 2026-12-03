"""Panel rdzenia (matylda_rdzen.gui): klient nad cykl_praxis; decyzje tylko z przepisanym słowem, kanał lab-gui."""
import json
import threading
import urllib.error
import urllib.request

import pytest

pytest.importorskip("matylda_praxis")

from matylda_rdzen.gui.serwer import Panel, serwer  # noqa: E402


@pytest.fixture(scope="module")
def sesja(tmp_path_factory):
    p = Panel(tmp_path_factory.mktemp("sesje"))
    s, m = p.obsluz("POST", "/api/sesje", {"prawo": "łączna", "rzad": 3})
    assert s == 201
    s, c = p.obsluz("POST", f"/api/sesje/{m['id']}/cykl", {"ziarno": 0})
    assert s == 200 and c["wpis"]["prowadzony"]
    return p, m["id"]


def test_kolejka_zgodna_z_cyklem(sesja):
    p, sid = sesja
    _, h = p.obsluz("GET", f"/api/sesje/{sid}")
    dd = h["historia"][-1]["decyzje_do_podjecia"]
    _, k = p.obsluz("GET", f"/api/sesje/{sid}/kolejka")
    assert k["licznik"]["czeka"] == dd["rekordow"]
    assert len(k["zbiorcze"]) == dd["TEST_grup"]
    assert k["licznik"]["decyzji_czlowieka"] == dd["decyzji_czlowieka_z_grupowaniem"]
    assert h["przebudzenie"]["krzywa"], "prototyp zapisuje krzywą pokrycia do podglądu"


def test_decyzja_wymaga_slowa_i_zgodnosci_z_werdyktem(sesja):
    p, sid = sesja
    _, k = p.obsluz("GET", f"/api/sesje/{sid}/kolejka")
    o = next(x for x in k["pojedyncze"] if x["werdykt"] == "OBALONA")
    baza = {"id": o["id"], "uzasadnienie": "test", "operator": "pytest"}
    s, _ = p.obsluz("POST", f"/api/sesje/{sid}/decyzja", {**baza, "decyzja": "REJECT", "powod": "FALSIFIED", "potwierdzenie": "tak"})
    assert s == 403
    s, _ = p.obsluz("POST", f"/api/sesje/{sid}/decyzja", {**baza, "decyzja": "TEST", "potwierdzenie": "TEST"})
    assert s == 400                                   # sprawdz_zgodnosc: obalona tylko REJECT/FALSIFIED
    s, r = p.obsluz("POST", f"/api/sesje/{sid}/decyzja", {**baza, "decyzja": "REJECT", "powod": "FALSIFIED", "potwierdzenie": "REJECT"})
    assert s == 200 and r["kanal"] == "lab-gui"
    _, rek = p.obsluz("GET", f"/api/sesje/{sid}/rekord/{o['id']}")
    assert rek["opis"]["decyzja"]["kanal"] == "lab-gui" and rek["opis"]["decyzja"]["operator"] == "pytest"


def test_zbiorcza_tylko_na_widziana_liste(sesja):
    p, sid = sesja
    _, k = p.obsluz("GET", f"/api/sesje/{sid}/kolejka")
    g = k["zbiorcze"][0]
    ids, n = g["do_zatwierdzenia"], len(g["do_zatwierdzenia"])
    baza = {"przeslanka": g["przeslanka"], "uzasadnienie": "test", "operator": "pytest"}
    s, _ = p.obsluz("POST", f"/api/sesje/{sid}/decyzja-zbiorcza", {**baza, "ids": ids[:-1], "potwierdzenie": f"TEST {n}"})
    assert s == 403                                   # lista na serwerze inna niż widziana
    s, r = p.obsluz("POST", f"/api/sesje/{sid}/decyzja-zbiorcza", {**baza, "ids": ids, "potwierdzenie": f"TEST {n}"})
    assert s == 200 and sorted(r["zapisane"]) == sorted(ids) and r["kanal"] == "lab-gui-zbiorczo"


def test_drugi_cykl_filtruje_duplikaty_i_negatywna_pamiec(sesja):
    p, sid = sesja
    s, c = p.obsluz("POST", f"/api/sesje/{sid}/cykl", {"ziarno": 0})
    assert s == 200 and c["uwagi"]
    assert c["wpis"]["seedy"] == 0 and c["wpis"]["odfiltrowane"]["DUPLIKAT"] > 0


def test_raporty_tylko_z_listy(sesja):
    p, _ = sesja
    _, lista = p.obsluz("GET", "/api/raporty")
    assert lista and p.obsluz("GET", "/api/raport?p=" + lista[0]["sciezka"])[0] == 200
    assert p.obsluz("GET", "/api/raport?p=../../etc/passwd")[0] == 404


def test_http_zapis_wymaga_naglowka(tmp_path):
    s = serwer(Panel(tmp_path), port=0)
    t = threading.Thread(target=s.serve_forever, daemon=True)
    t.start()
    url = f"http://127.0.0.1:{s.server_address[1]}"
    try:
        req = urllib.request.Request(url + "/api/sesje", data=json.dumps({"prawo": "łączna"}).encode(), method="POST")
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(req)
        assert e.value.code == 403
        assert b"Matylda" in urllib.request.urlopen(url + "/").read()
        obcy = urllib.request.Request(url + "/api/sesje", headers={"Host": "atak.example:80"})
        with pytest.raises(urllib.error.HTTPError) as e:          # DNS rebinding: obcy Host
            urllib.request.urlopen(obcy)
        assert e.value.code == 403
        req = urllib.request.Request(url + "/api/sesje", data=b"{}", method="POST",
                                     headers={"X-Matylda": "1", "Origin": "http://atak.example"})
        with pytest.raises(urllib.error.HTTPError) as e:          # obcy Origin
            urllib.request.urlopen(req)
        assert e.value.code == 403
    finally:
        s.shutdown()
        s.server_close()
