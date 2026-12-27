"""Wykonawcy: trzy niezależne zapisy tych samych pojęć, dowodnik i kontroler dowodów."""
import copy
import json

import pytest

from federacja.kot_federacji import kontrprzyklad_dobry
from federacja.wykonawcy import dowodnik, kontroler_dowodu, wlasne
from kot import algebra

P = [p for p in algebra.POJECIA if p != "łączna"]


@pytest.mark.parametrize("z, zk", [("S3", "3"), ("G5", "G5"), ("G6", "G6")])
def test_pojecia_zgodne_z_algebra_kota(z, zk):
    assert set(wlasne.swiat(z)) == set(algebra.swiat(zk))
    for t in wlasne.swiat(z)[:120]:
        assert [wlasne.spelnia(t, p) for p in P] == [algebra.spelnia(t, p) for p in P]


def test_cechy_zgodne_z_rdzeniem():
    pytest.importorskip("numpy")
    from matylda_rdzen.nowosci_swiaty import obiekty
    from federacja.wykonawcy.polgrupy_swiat import CECHY
    for n in (1, 2, 3, 4):
        for o in obiekty("polgrupa", n):
            assert [bool(o[c]) for c in CECHY] == [wlasne.spelnia(o.m.tolist(), c) for c in CECHY]


PARY = [(a, b) for a in dowodnik.PRAWA for b in P if a != b and b != "⊤" and a not in ("elastyczna x(yx)=(xy)x", "lewa alternat. x(xy)=(xx)y", "prawa alternat. (yx)x=y(xx)")]


@pytest.fixture(scope="module")
def wyniki():
    wybrane = [f"{a} ⇒ {b}" for a, b in PARY if a in ("xy=x", "xy=y", "stała", "x(xy)=y", "unipotentna xx=yy", "komutatywna")]
    return json.loads(json.dumps(dowodnik.wykonaj({"tezy": wybrane}, "")["werdykty"]))


def test_dowodnik_nie_przeczy_malym_rzedom(wyniki):
    """Dowód nie może istnieć dla tezy fałszywej w rzędzie 3, grupach rzędu 5 i 6; każdy kontrprzykład liczy też algebra kota."""
    ile = {"DOWIEDZIONA": 0, "OBALONA": 0, "NIEROZSTRZYGNIETA": 0}
    for w in wyniki:
        a, b = w["teza"].split(" ⇒ ")
        ile[w["werdykt"]] += 1
        if w["werdykt"] == "DOWIEDZIONA":
            assert all(algebra.werdykt(z, a, b) != algebra.OBALONA for z in ("3", "G5", "G6")), w["teza"]
        if w["werdykt"] == "OBALONA":
            assert kontrprzyklad_dobry(w["teza"], w["kontrprzyklad"]["tablica"]), w["teza"]
    assert ile["DOWIEDZIONA"] > 40 and ile["OBALONA"] >= 5, ile


def test_kontroler_przyjmuje_dobre_i_odrzuca_zepsute(wyniki):
    k = kontroler_dowodu.wykonaj({"wyniki": wyniki}, "")["werdykty"]
    assert all(v["werdykt"] in ("DOWIEDZIONA", "OBALONA") for v in k)
    zepsute = 0
    for w in wyniki:
        if w["werdykt"] != "DOWIEDZIONA" or w["certyfikat"].get("rodzaj") != "rownosci":
            continue
        for i, d in enumerate(w["certyfikat"]["dowody"]):
            if len(d["slowa"]) < 2:
                continue
            for psuj in (lambda s: s.pop(), lambda s: s[-1].update(slowo="zz"), lambda s: s[1]["krok"].__setitem__(1, s[1]["krok"][1] + 1)):
                c = copy.deepcopy(w)
                psuj(c["certyfikat"]["dowody"][i]["slowa"])
                assert kontroler_dowodu.wykonaj({"wyniki": [c]}, "")["werdykty"][0]["werdykt"] == "DOWOD_ODRZUCONY", w["teza"]
                zepsute += 1
    assert zepsute > 60
    # certyfikat innej tezy
    dobre = [w for w in wyniki if w["werdykt"] == "DOWIEDZIONA"]
    podmiana = {**dobre[0], "certyfikat": dobre[1]["certyfikat"]}
    assert kontroler_dowodu.wykonaj({"wyniki": [podmiana]}, "")["werdykty"][0]["werdykt"] == "DOWOD_ODRZUCONY"


def test_teza_unipotentna_medialna_ma_kontrprzyklad_rzedu_10():
    """Przeżyła rzędy 3, 4 i 5 oraz grupy; upada w półgrupie 10-elementowej (najmniejszy rząd nieustalony)."""
    teza = "unipotentna xx=yy ⇒ medialna"
    w = dowodnik.rozstrzygnij(*teza.split(" ⇒ "))
    t = w["kontrprzyklad"]["tablica"]
    assert w["werdykt"] == "OBALONA" and len(t) == 10
    assert wlasne.sprawdz_tablice(teza, t)["werdykt"] == "OBALONA" and kontrprzyklad_dobry(teza, t)
    assert wlasne.sprawdz(teza, ["S3", "G5", "G6"])["werdykt"] == "NIEOBALONA_W_ZAKRESIE"


def test_cudzy_kontrprzyklad_nie_jest_brany_na_wiare():
    zla = [[0, 1], [1, 0]]                                             # Z2 jest medialna
    assert wlasne.sprawdz_tablice("unipotentna xx=yy ⇒ medialna", zla)["werdykt"] == "KONTRPRZYKLAD_ODRZUCONY"
    assert wlasne.sprawdz_tablice("unipotentna xx=yy ⇒ medialna", [[0, 7], [1, 0]])["werdykt"] == "KONTRPRZYKLAD_ODRZUCONY"
