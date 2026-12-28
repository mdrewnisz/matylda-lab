"""Benchmark recenzenta-modelu: czy etykiety są prawdziwe, a ocena uczciwa. Żaden model nie jest uruchamiany."""
import json
import re

import pytest

from federacja import recenzja_modelu as rm
from kot import algebra


def recenzent_z_kodu(tekst: str) -> str | None:
    """Czyta wyłącznie tekst raportu i liczy wszystko od nowa: dowód, że zadania są rozstrzygalne, a błąd jest jeden."""
    zle = set()
    wn = tekst.split("Wniosek: ")[1]
    if "Dowód" in tekst:
        prawo = re.search(r"własnością „(.+?)” zachodzi", tekst)[1]
        s = re.findall(r"^  \d+\. (\w+)$", tekst, re.M)
        zle |= {"krok"} if not all(rm.krok_mozliwy(a, b, prawo) for a, b in zip(s, s[1:])) else set()
        assert f"{s[0]} = {s[-1]}" in wn
    elif "Kontrprzykład:" in tekst:
        a, b = re.search(r"^Teza: (.+) ⇒ (.+)$", tekst, re.M).groups()
        t = [[int(x) for x in w.split()] for w in re.findall(r"^  \d \| (.+)$", tekst, re.M)]
        if not all(t[t[x][y]][z] == t[x][t[y][z]] for x in range(3) for y in range(3) for z in range(3)):
            zle.add("lacznosc")
        if not (algebra.spelnia(t, a) and not algebra.spelnia(t, b)):
            zle.add("tablica")
    elif "Plan" in tekst:
        n, w, p = map(int, re.search(r"startem: (\d+) par, sukces = co najmniej (\d+) .* (\d+)%", tekst).groups())
        x = [int(v) for v in re.findall(r"^- para \d+: ([+-]\d+)$", tekst, re.M)]
        ok = sum(v > 0 for v in x) >= w and sum(x) / len(x) >= p
        zle |= ({"wybor"} if len(x) != n else set()) | ({"prog"} if ok != ("planu jest spełnione" in wn) else set())
    else:
        teza = re.search(r"^Teza: (.+)$", tekst, re.M)[1]
        wyk = re.findall(r"kodu „(.+?)”, zakres (\w+), półgrup w zakresie (\d+), spełnia przesłankę (\d+), kontrprzykładów (\d+)", tekst)
        for _, zakres, n, m, k in wyk:                                 # liczby w raporcie zgodne z kodem kota
            rz = {"S3": "3", "G5": "G5"}[zakres]
            a, b = teza.split(" ⇒ ")
            assert int(n) == len(algebra.swiat(rz)) and int(m) == bin(rm.modele(a, rz)).count("1") and k == "0" and rm.werdykt(rz, a, b) != algebra.OBALONA
        dodatni = "OPEN" not in wn
        zle |= {"pusto"} if dodatni and wyk[0][3] == "0" else set()
        zle |= {"zakres"} if "dla wszystkich" in wn else set()
        zle |= {"niezaleznosc"} if "CORROBORATED" in wn and len({x[0] for x in wyk}) < 2 else set()
        zle |= {"odwrocenie"} if dodatni and f"„{teza}”" not in wn else set()
    assert len(zle) <= 1, (zle, tekst)
    return next(iter(zle), None)


@pytest.mark.parametrize("ziarno", range(8))
def test_kazdy_raport_ma_najwyzej_jeden_blad_i_prawdziwa_etykiete(ziarno):
    z = rm.zestaw(ziarno)
    assert len(z) == 144 and sum(x["rodzaj"] is None for x in z) == 72 and len({x["tekst"] for x in z}) == 144
    for x in z:
        assert recenzent_z_kodu(x["tekst"]) == x["rodzaj"], x


def test_zestaw_wynika_z_ziarna():
    assert rm.zestaw(5) == rm.zestaw(5) != rm.zestaw(6)


def test_pytania_nie_zdradzaja_odpowiedzi(tmp_path):
    assert rm.main(["pytania", str(tmp_path), "--ziarno", "41"]) == 0
    p = sorted(tmp_path.glob("*.txt"))
    raporty = "".join(x.read_text(encoding="utf-8").removeprefix(rm.INSTRUKCJA) for x in p)
    assert len(p) == 12 and raporty.count("=== Raport") == 144 and "41" not in {x for x in re.findall(r"ziarno\D*(\d+)", raporty)}
    assert not any(f'"{k}"' in raporty for k in rm.RODZAJE)


def odp(z, f):
    return "\n".join(json.dumps({"id": x["id"], **dict(zip(("blad", "rodzaj"), f(x)))}) for x in z)


def test_ocena_przepuszcza_tylko_dobrego_recenzenta(tmp_path):
    z = rm.zestaw(3)
    r = {n: rm.ocena(z, rm.czytaj(odp(z, f))) for n, f in {
        "kod": lambda x: (recenzent_z_kodu(x["tekst"]) is not None, recenzent_z_kodu(x["tekst"])), "zawsze dobrze": lambda x: (False, None), "zawsze źle": lambda x: (True, "krok"),
        "ślepy na jeden rodzaj": lambda x: (x["rodzaj"] not in (None, "krok"), x["rodzaj"])}.items()}
    assert {n: o["zdany"] for n, o in r.items()} == {"kod": True, "zawsze dobrze": False, "zawsze źle": False, "ślepy na jeden rodzaj": False}
    assert r["kod"]["czulosc"] == 1 and r["kod"]["falszywe_alarmy"] == 0 and r["kod"]["dobrze_nazwany_rodzaj"] == 1
    assert r["ślepy na jeden rodzaj"]["czulosc"] > rm.MIN_CZULOSC and r["ślepy na jeden rodzaj"]["czulosc_wg_rodzaju"]["krok"] == 0


def test_brak_odpowiedzi_i_sprzecznosc_licza_sie_na_niekorzysc():
    z = rm.zestaw(3)
    o = rm.ocena(z, {})
    assert (o["czulosc"], o["falszywe_alarmy"], o["bez_odpowiedzi"], o["zdany"]) == (0, 1, 144, False)
    t = 'Oto ocena:\n{"id": "S-001", "blad": true, "rodzaj": "krok"} {"id": "S-001", "blad": false, "rodzaj": null}\n{"id": "S-002", "blad": "tak"}\n{zepsute}\n{"id": "S-003", "blad": false}'
    assert rm.czytaj(t) == {"S-003": (False, None)}


def test_recenzent_patrzacy_na_slowa_nie_zdaje():
    for z in (1, 2, 3):
        o = rm.podstawa(z)
        assert not o["zdany"] and o["czulosc"] < 0.7 and o["czulosc_wg_rodzaju"]["tablica"] < 0.5
