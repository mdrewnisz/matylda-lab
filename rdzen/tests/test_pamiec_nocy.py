"""Pamięć między nocami: zgodność z pętlą rdzenia, równy budżet, przenoszenie i zerowanie pamięci, zabezpieczenia runnera."""
import subprocess

import pytest

from matylda_rdzen import pamiec_nocy as pn
from matylda_rdzen import pamiec_nocy_walidacja as pw
from matylda_rdzen.petla import uruchom
from matylda_rdzen.s1 import CEX, SLOWNIK
from matylda_rdzen.s1b import BUDZET_DNIA, BUDZET_SNU

H, S = "medialna", 5290


@pytest.fixture(scope="module")
def r():
    return pn.wszystkie_ramiona(H, S, noce=3, maks_okien=4)


@pytest.mark.parametrize("ramie", ["Z", "P1"])
def test_pierwsza_noc_jak_petla_rdzenia(ramie):
    stara = uruchom(H, S, "S", budzet=BUDZET_DNIA, budzet_snu=BUDZET_SNU, slownik=SLOWNIK, cex_cap=CEX)
    nowa = pn.uruchom_noce(H, S, ramie, noce=1)
    assert nowa.krzywa == stara.dziennik.krzywa and nowa.pamiec.status == stara.pamiec.status
    assert nowa.koniec_dnia1 == stara.dziennik.koniec_dnia1


def test_rowny_budzet_co_noc(r):
    for n, z in enumerate(r["Z"].po_nocy):
        assert z["okna"] == r["P1"].po_nocy[n]["okna"] == 1
        for x in ("P", "C"):
            noc = r[x].po_nocy[n]
            assert noc["zuzyte"] == z["zuzyte"] or noc["zuzyte"] < z["zuzyte"] and noc["okna"] == 4
    assert len({x.koniec_dnia1 for x in r.values()}) == 1


def test_pamiec_przechodzi_albo_jest_zerowana(r):
    # zerowana noc niczego nie pamięta, więc jest tą samą nocą, co policzona osobno z tym samym oknem
    assert [x["obserwacje"] for x in r["Z"].po_nocy] == [pn.K_WINDOW] * 3
    for x in ("P", "C", "P1"):
        o = [n["obserwacje"] for n in r[x].po_nocy]
        assert o == sorted(o) and o[-1] > pn.K_WINDOW and r[x].wiedza == r[x].pamiec.prawdziwe
    assert r["Z"].wiedza > r["Z"].pamiec.prawdziwe
    assert all(not z.startswith("sen") for z in r["C"].pamiec.genealogia.values())
    for x in r.values():                                   # wiedza nigdy nie maleje
        c = [k[1] for k in x.krzywa]
        assert c == sorted(c) and x.po_nocy[-1]["pokrycie"] == c[-1]


def test_znana_krawedz_nie_kosztuje_drugi_raz(r):
    for x in ("P", "C", "P1"):
        assert len(r[x].pamiec.status) == r[x].po_nocy[-1]["wywolania"] == len(r[x].krzywa)
    assert r["P1"].po_nocy[-1]["wywolania"] < r["Z"].po_nocy[-1]["wywolania"]


def test_budzety_tylko_dla_ramion_ze_wspolnym_budzetem():
    for ramie, b in (("Z", [1]), ("P1", [1]), ("P", None), ("C", None), ("X", None)):
        with pytest.raises(ValueError):
            pn.uruchom_noce(H, S, ramie, b, noce=1)


def test_kategorie_i_skutek():
    plus, zero, minus = (0.1, 0.05, 0.2), (0.0, -0.1, 0.1), (-0.1, -0.2, -0.05)
    assert pw.kategoria([plus] * 8 + [zero] * 2) == "lepsza"
    assert pw.kategoria([plus] * 7 + [zero] * 3) == "nierozstrzygnięta"
    assert pw.kategoria([plus] * 9 + [minus]) == "nierozstrzygnięta"
    assert pw.kategoria([minus] * 2 + [zero] * 8) == "gorsza"
    assert pw.kategoria([plus] * 9) == "nieinformatywny"
    assert "bez zmian" in pw.skutek("nierozstrzygnięta", "lepsza")


def test_analiza_zastepuje_niewazne_prawa_rezerwa_i_raport_sie_sklada():
    prawa = [f"p{i}" for i in range(12)]
    wiersze = []
    for i, p in enumerate(prawa):
        for s in range(5):
            noc = {"pokrycie": 5, "wywolania": 10, "okna": 1, "pula_snu1": 0 if i == 0 else 3}
            wiersze.append({"H": p, "ziarno": s, "TR": 10, "d1": 1, "budzet": 10, "M": {"Z": .3, "P": .5 + s / 100, "C": .4, "P1": .3},
                            "po_nocy": {x: [noc] * pn.NOCE for x in pn.RAMIONA}})
    a = pw.analiza(wiersze, prawa)
    assert a["niewazne"] == ["p0"] and a["analizowane"] == prawa[1:11] and a["rezerwy_nieuzyte"] == ["p11"]
    assert (a["H1"], a["H2"]) == ("lepsza", "lepsza")
    t = pw.raport({**a, "operator": "x", "commit": "c", "prerejestracja_sha256": "s"})
    assert "`p10`" in t and "Prawa nieważne: p0" in t


def test_runner_odmawia_bez_zgody_i_bez_zamrozenia(tmp_path, monkeypatch):
    with pytest.raises(SystemExit, match="zgoda"):
        pw.main([])
    with pytest.raises(SystemExit, match="zgoda"):
        pw.main(["--zgoda", pw.ZGODA])
    monkeypatch.setattr(pw, "Pool", None)                  # nic nie może zacząć liczyć
    prere = tmp_path / "p.md"
    monkeypatch.setattr(pw, "PRERE", prere)
    monkeypatch.setattr(pw, "srodowisko", lambda: "0" * 64)
    monkeypatch.setattr(pw, "WYJ", tmp_path / "w.json")
    monkeypatch.setattr(pw, "RAPORT", tmp_path / "r.md")
    dobre = "Status: **ZAMROŻONA** (test)\n" + pw.hashe() + "\n"
    zgoda = ["--zgoda", pw.ZGODA, "--operator", "pytest"]
    for tresc, powod in ((dobre.replace("ZAMROŻONA", "DO ZATWIERDZENIA"), "zamrożona"), (dobre.replace("petla.py: `", "petla.py: `0"), "petla.py"),
                         (dobre.replace("KONTROLA: `0", "KONTROLA: `1"), "środowisko"), (dobre.replace("PRAWA: `", "PRAWA: "), "lista praw")):
        prere.write_text(tresc, encoding="utf-8")
        with pytest.raises(SystemExit, match=powod):
            pw.main(zgoda)
    prere.write_text(dobre, encoding="utf-8")
    czyste = subprocess.CompletedProcess([], 0, stdout="")
    monkeypatch.setattr(pw.subprocess, "run", lambda *a, **k: czyste)
    assert pw.main(["--sprawdz"]) == 0
    (tmp_path / "w.json").write_text("{}")
    with pytest.raises(SystemExit, match="już istnieje"):
        pw.main(zgoda)


@pytest.mark.skipif(pw.WYJ.exists() or not pw.PRERE.exists(), reason="eksperyment już wykonany albo brak prerejestracji")
def test_prerejestracja_zgodna_z_kodem_i_srodowiskiem():
    """Zmiana któregokolwiek z tych plików przed eksperymentem unieważnia zamrożenie; to samo dotyczy innej wersji numpy."""
    t = pw.PRERE.read_text(encoding="utf-8")
    assert [w for w in pw.hashe().splitlines() if w not in t] == []
