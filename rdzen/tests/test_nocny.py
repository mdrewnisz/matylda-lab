"""Nocny cykl: trwały stan, hamulec, pełna kolejka, żadnej decyzji bez człowieka."""
import json

import pytest

pytest.importorskip("matylda_praxis")

from matylda_rdzen import nocny  # noqa: E402
from matylda_rdzen.gui.serwer import Panel  # noqa: E402


def _zdecyduj_wszystko(kat):
    p = Panel(kat)
    k = p.kolejka("proba")
    for g in k["zbiorcze"]:
        ids = g["do_zatwierdzenia"]
        if ids:
            p.decyzja_zbiorcza("proba", {"przeslanka": g["przeslanka"], "ids": ids, "potwierdzenie": f"TEST {len(ids)}",
                                         "operator": "pytest", "uzasadnienie": "test"})
    for o in k["pojedyncze"]:
        x = o["propozycja"]
        p.decyzja("proba", {"id": o["id"], "decyzja": x["decyzja"], "powod": x["powod"], "potwierdzenie": x["decyzja"],
                            "operator": "pytest", "uzasadnienie": "test"})


def _wszystkie(kat):
    k = Panel(kat).kolejka("proba")
    return [o for g in k["zbiorcze"] for o in g["rekordy"]] + k["pojedyncze"] + k["zdecydowane"]


def test_limit_obowiazuje_po_kazdej_nocy(tmp_path):
    """Usterka z 27.12.2026: hamulec sprawdzał kolejkę tylko przed cyklem i zostawił 16 decyzji przy limicie 10."""
    noce = []
    for i in range(1, 9):
        noce.append(nocny.noc(tmp_path, dzien=f"2026-01-0{i}", limit=4))
        if i % 2 == 0:
            _zdecyduj_wszystko(tmp_path)
    assert all(n["decyzji_czeka"] <= 4 for n in noce) and {"CYKL", "ZAPAS", "HAMULEC"} <= {n["stan"] for n in noce}
    t = [o["teza"] for o in _wszystkie(tmp_path)]
    assert len(t) == len(set(t))


def test_hamulec_powtorka_i_wznowienie_po_decyzjach(tmp_path):
    a = nocny.noc(tmp_path, dzien="2026-01-01")
    assert a["stan"] == "CYKL" and a["decyzji_czeka"] == a["limit"] == a["pokazanych"] and a["decyzji_zapisanych"] == 0
    assert nocny.noc(tmp_path, dzien="2026-01-01")["powtorka"]
    assert nocny.noc(tmp_path, dzien="20260101")["powtorka"]
    b = nocny.noc(tmp_path, dzien="2026-01-02")
    assert b["stan"] == "HAMULEC" and b["rekordow"] == a["rekordow"]
    _zdecyduj_wszystko(tmp_path)
    # nadmiar z pierwszej nocy wchodzi przed nowym cyklem i nic z niego nie ginie
    pelna = nocny.noc(tmp_path / "bez_limitu", dzien="2026-01-01", limit=1000)
    c = nocny.noc(tmp_path, dzien="2026-01-03")
    assert c["stan"] == "ZAPAS" and c["ziarno"] is None and c["decyzje_od_poprzedniej_nocy"] == a["rekordow"]
    assert c["decyzji_czeka"] <= c["limit"] and a["odfiltrowane"]["ODLOZONA_LIMIT"] == pelna["rekordow"] - a["rekordow"]
    tezy = lambda k: {o["teza"] for o in _wszystkie(k)}  # noqa: E731
    assert c["rekordow"] == pelna["rekordow"] and tezy(tmp_path) == tezy(tmp_path / "bez_limitu")
    assert not (tmp_path / "proba" / "zapas.json").exists()
    _zdecyduj_wszystko(tmp_path)
    c = nocny.noc(tmp_path, dzien="2026-01-04")
    assert c["stan"] == "CYKL" and c["ziarno"] == 1
    assert c["odfiltrowane"]["DUPLIKAT"] + c["odfiltrowane"]["NEGATYWNA_PAMIEC"] > 0


def test_kolejka_obejmuje_wszystkie_noce(tmp_path):
    n = [nocny.noc(tmp_path, dzien=f"2026-01-0{i}", limit=1000) for i in (1, 2, 3)]
    czeka = Panel(tmp_path).kolejka("proba")["licznik"]["czeka"]
    md = (tmp_path / "proba" / "KOLEJKA_DECYZJI.md").read_text(encoding="utf-8")
    assert czeka == sum(x["nowe_tezy"] for x in n) == md.count("`hyp_")
    assert [x["ziarno"] for x in n] == [0, 1, 2]


def test_wyczerpany_swiat_zatrzymuje_siew(tmp_path, monkeypatch):
    nocny.noc(tmp_path, dzien="2026-01-01", limit=1000)
    pusty = {"seedy": 0, "odfiltrowane": {}, "zatrzymania": {}}
    monkeypatch.setattr(Panel, "cykl", lambda self, sid, z, **k: {"wpis": pusty})
    stany = [nocny.noc(tmp_path, dzien=f"2026-01-0{i}", limit=1000)["stan"] for i in range(2, 6)]
    assert stany == ["CYKL"] * 3 + ["SWIAT_WYCZERPANY"]


def test_decyzja_spoza_kanalu_czlowieka_i_znikniety_rekord(tmp_path):
    from matylda_rdzen.cykl_praxis import decyduj
    nocny.noc(tmp_path, dzien="2026-01-01")
    d = tmp_path / "proba"
    o = next(x for x in Panel(tmp_path).kolejka("proba")["pojedyncze"] if x["werdykt"] == "OBALONA")
    dz = (d / "noce.json").read_text(encoding="utf-8")
    zly = json.loads(dz)
    zly["kontrola"]["ids"].append("hyp_brak")
    (d / "noce.json").write_text(json.dumps(zly), encoding="utf-8")
    with pytest.raises(nocny.NaruszenieStanu, match="zniknęło"):
        nocny.noc(tmp_path, dzien="2026-01-02")
    (d / "noce.json").write_text(dz, encoding="utf-8")
    decyduj(str(d / "praxis.sqlite3"), o["id"], "REJECT", "test", "bot", "FALSIFIED", potwierdz=lambda r: True)
    assert nocny.main(["--katalog", str(tmp_path), "--data", "2026-01-02"]) == 2
    assert json.loads((d / "noce.json").read_text(encoding="utf-8")) == json.loads(dz)
