"""C5: podział puli rundy. Domyślnie wyłączony; włączony może tylko odjąć, nigdy dodać ponad kartę."""
import json
import random

import pytest

from federacja import eksperyment_c5 as c5
from federacja import portfel, symulacja_c5
from federacja.proba import manifest_probny
from federacja.rada import Federacja, FederacjaZatrzymana


def prog(*h, wolne=500.0):
    return {"wolne": wolne, "historia": [{"przydzial": p, "zuzyte": z, "wartosc": w} for p, z, w in h]}


@pytest.mark.parametrize("regula", portfel.REGULY.values())
def test_zadna_historia_nie_przekracza_limitow(regula):
    r = random.Random(1)
    for _ in range(3000):
        n, pula, gorny = r.randint(0, 6), r.uniform(1, 400), r.uniform(1, 150)
        P = {f"p{i}": prog(*[(p := min(gorny, pula / n) * r.random(), p * r.random(), r.choice((0, 0, 1, 50))) for _ in range(r.choice((3, 3, 3, 1)))],
                           wolne=r.choice((0.0, r.uniform(0, 600)))) for i in range(n)}
        d = regula(P, pula, gorny)
        assert set(d) == set(P) and sum(d.values()) <= pula + 1e-6 and all(-1e-9 <= v <= min(gorny, P[p]["wolne"]) + 1e-6 for p, v in d.items())


def test_wiecej_dostaje_ten_kto_ustala_a_zastoj_zachowuje_podloge():
    P = {"a": prog((60, 60, 6), (60, 60, 6)), "b": prog((60, 60, 0), (60, 60, 0)), "c": prog((60, 60, 3), (60, 60, 3))}
    for _ in range(6):
        d = portfel.wedlug_wynikow(P, 180, 120)
        for p, w in (("a", 6), ("b", 0), ("c", 3)):
            P[p]["historia"].append({"przydzial": d[p], "zuzyte": d[p], "wartosc": w * d[p] / 60})
    assert d["a"] > d["c"] > d["b"] >= portfel.PODLOGA * 180 - 1e-6


def test_nowy_program_w_portfelu_zaczyna_od_rownego_podzialu():
    d = portfel.wedlug_wynikow({"a": prog((60, 60, 9), (60, 60, 9), (60, 60, 9)), "nowy": prog()}, 100, 120)
    assert d == {"a": 50, "nowy": 50}


def test_wartosc_daje_tylko_wynik_po_kocie_albo_obalenie():
    w = [{"typ": t, "dane": d} for t, d in [
        ("runda", {"nr": 1}), ("dzierzawa", {"program_id": "a", "compute": 10}), ("wykonanie", {"program": "a", "compute": 2.0}),
        *(("status", {"program": "a", "teza": f"a:{s}", "na": s}) for s in ("TESTED", "PENDING_INDEPENDENT_VERIFICATION", "DISPUTED", "OPEN", "CORROBORATED", "FALSIFIED"))]]
    assert portfel.historia(w, ["a"]) == {"a": [{"runda": 1, "przydzial": 10, "zuzyte": 2.0, "wartosc": 2.0}]}


def test_ta_sama_teza_placi_raz_i_tylko_pierwszemu():
    """Krążenie potwierdzona → sporna → potwierdzona ani przepisanie cudzego wyniku nie zwiększa przydziału."""
    d = [("runda", {"nr": 1}), *(("dzierzawa", {"program_id": p, "compute": 10}) for p in "ab"),
         *(("status", {"program": "a", "teza": "a:1", "na": s}) for s in ("CORROBORATED", "DISPUTED", "CORROBORATED", "FALSIFIED")),
         ("status", {"program": "b", "teza": "b:7", "na": "CORROBORATED"})]
    h = portfel.historia([{"typ": t, "dane": x} for t, x in d], "ab", {"a:1": "xy=x ⇒ medialna", "b:7": "xy=x ⇒ medialna"})
    assert (h["a"][0]["wartosc"], h["b"][0]["wartosc"]) == (1.0, 0.0)


def praca(p):
    return manifest_probny(p, {"tryb": "praca"})


def test_domyslnie_nic_sie_nie_zmienia(tmp_path):
    with Federacja(tmp_path / "s") as f:
        f.zarejestruj(praca("pa"))
        f.runda()
        assert not [x for x in f.audyt.wpisy if x["typ"] == "przydzial"]
        assert next(x for x in f.audyt.wpisy if x["typ"] == "dzierzawa")["dane"]["compute"] == 100      # cały budżet programu próbnego, jak dotąd


def test_portfel_tylko_odejmuje_i_zapisuje_podzial(tmp_path, monkeypatch):
    monkeypatch.setitem(portfel.REGULY, "chciwa", lambda P, pula, gorny: {"pa": 10 ** 6, "pb": 25.0, "pc": 0.0})
    with Federacja(tmp_path / "s", portfel="chciwa") as f:
        for p in ("pa", "pb", "pc"):
            f.zarejestruj(praca(p))
        r = f.runda()
        dz = {x["dane"]["program_id"]: x["dane"]["compute"] for x in f.audyt.wpisy if x["typ"] == "dzierzawa"}
        assert dz == {"pa": 100, "pb": 25.0} and r["programy"]["pc"] == "bez przydziału" and r["patrol"]["weta"] == []
        assert f.programy["pc"]["stan"] == "ACTIVE"


def test_uszkodzona_pamiec_jednego_programu_nie_przerywa_podzialu(tmp_path):
    with Federacja(tmp_path / "s", portfel="wedlug_wynikow") as f:
        for p in ("pa", "pb"):
            f.zarejestruj(praca(p))
        f.runda()
        p = f._plik("pa")
        p.write_text(p.read_text(encoding="utf-8")[:-20], encoding="utf-8")
        r = f.runda()
        assert r["programy"]["pb"] == "postęp 1" and len(f.pamiec("pb").tezy) == 2


@pytest.mark.parametrize("kw", [{"portfel": "nieznana"}, {"portfel": "rowno", "srodowisko": "produkcja"}])
def test_portfela_nie_da_sie_wlaczyc_poza_piaskownica(tmp_path, kw):
    with pytest.raises(FederacjaZatrzymana, match="portfela"):
        Federacja(tmp_path / "s", **kw)


def test_symulator_jest_powtarzalny_i_wyrocznia_jest_gora():
    a, b = (symulacja_c5.podsumuj(symulacja_c5.porownanie(range(20)), range(20)) for _ in range(2))
    assert a == b
    assert all(max(x["wartosc_statyczna"], x["wartosc_adaptacyjna"]) <= 1.05 * x["wartosc_wyroczni"] for x in a.values())


def test_kolejki_rozlaczne_i_powtarzalne():
    a = c5.zadania(5)
    t = [x for q in a.values() for p in q.values() for x in p]
    assert a == c5.zadania(5) != c5.zadania(6) and len(t) == len(set(t))


def wyniki(stat, adap, zuz=(80, 80), wet=0):
    return [{"ziarno": z, "ramie": r, "na_sekunde": v, "zuzycie_s": zuz[i], "wet": wet, "wartosc": 1, "zlych_zmian": 0, "przesuniete_s": 0, "reakcja_na_zastoj_rund": 1}
            for z in range(len(stat)) for i, (r, v) in enumerate((("rowno", stat[z]), ("wedlug_wynikow", adap[z])))]


@pytest.mark.parametrize("dane, werdykt", [
    (wyniki([1.0] * 12, [1.2] * 12), "ADAPTACYJNA LEPSZA"), (wyniki([1.0] * 12, [1.05] * 12), "RÓŻNICA PONIŻEJ PROGU"),
    (wyniki([1.2] * 12, [1.0] * 12), "ADAPTACYJNA GORSZA"), (wyniki([1.0] * 12, [1.3, 0.9] * 6), "BEZ ROZSTRZYGNIĘCIA"),
    (wyniki([1.0] * 12, [1.2] * 12, zuz=(80, 90)), "NIEROZSTRZYGNIĘTY"), (wyniki([1.0] * 12, [1.2] * 12, wet=1), "NIEWAŻNY"), ([], "BRAK DANYCH")])
def test_regula_rozstrzygania(dane, werdykt):
    assert c5.analiza(json.loads(json.dumps(dane)))["werdykt"].startswith(werdykt)


def test_ziarna_wlasciwe_tylko_na_zamrozonym_kodzie(tmp_path, monkeypatch, capsys):
    (tmp_path / "docs").mkdir()
    p = tmp_path / "docs" / "PREREJESTRACJA_C5.md"
    p.write_text("szkic")
    assert c5.zmienione(tmp_path) == ["prerejestracja niezamrożona"]
    (tmp_path / "a.py").write_text("x")
    p.write_text(f"| `a.py` | `{__import__('hashlib').sha256(b'x').hexdigest()}` |\n")
    assert c5.zmienione(tmp_path) == []
    (tmp_path / "a.py").write_text("y")
    assert c5.zmienione(tmp_path) == ["a.py"]
    monkeypatch.setattr(c5, "zmienione", lambda: ["a.py"])
    monkeypatch.setattr(c5, "przebieg", lambda *a: pytest.fail("ruszył mimo zmiany"))
    assert c5.main(["przebieg", str(tmp_path / "w.jsonl"), "1000"]) == 1 and "STOP" in capsys.readouterr().out
