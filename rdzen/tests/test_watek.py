"""Decyzje w wątku: zgoda dotyczy dokładnie pokazanej listy, a noc uznaje kanał „watek” za ludzki."""
import pytest

pytest.importorskip("matylda_praxis")

from matylda_rdzen import nocny, watek  # noqa: E402
from matylda_rdzen.gui.serwer import Panel  # noqa: E402


def _decyzje(kat):
    p = Panel(kat)
    return {r.id: r.decision_memos[-1] for r in p._repo(p._sesja("proba")).list() if r.decision_memos}


def test_czesc_listy_potem_reszta_i_kolejna_noc(tmp_path):
    a = nocny.noc(tmp_path, dzien="2026-01-01")
    poz, skrot = watek.lista(Panel(tmp_path), "proba")
    assert len(poz) == a["decyzji_czeka"]
    w = watek.zapisz(tmp_path, "proba", skrot, "Michał", "msg_1", pozycje=f"1,{len(poz)}")
    m = _decyzje(tmp_path)
    assert w["bledy"] == {} and set(m) == {o["id"] for p in (poz[0], poz[-1]) for o in p["tezy"]}
    assert {x.approval.channel for x in m.values()} == {"watek"} and all("msg_1" in x.rationale for x in m.values())
    assert m[poz[-1]["tezy"][0]["id"]].decision.value == "REJECT"
    with pytest.raises(ValueError, match="lista zmieniła się"):
        watek.zapisz(tmp_path, "proba", skrot, "Michał", "msg_1")
    w = watek.zapisz(tmp_path, "proba", watek.lista(Panel(tmp_path), "proba")[1], "Michał", "msg_2")
    assert w["decyzji_czeka"] == 0 and len(_decyzje(tmp_path)) == a["rekordow"]
    b = nocny.noc(tmp_path, dzien="2026-01-02")
    assert b["stan"] == "ZAPAS" and b["decyzje_od_poprzedniej_nocy"] == a["rekordow"]


def test_bledna_zgoda_nie_zapisuje_niczego(tmp_path):
    nocny.noc(tmp_path, dzien="2026-01-01")
    poz, skrot = watek.lista(Panel(tmp_path), "proba")
    obalona = next(i for i, p in enumerate(poz, 1) if p["tezy"][0]["werdykt"] == "OBALONA")
    for kw in ({"dowod": " "}, {"pozycje": "0"}, {"pozycje": "1,1"}, {"pozycje": "1,3-2"}, {"pozycje": f"{len(poz) + 1}"},
               {"zamiast": {obalona: ("TEST", None)}}, {"zamiast": {1: ("REJECT", None)}}, {"zamiast": {1: ("WAIT", None)}},
               {"pozycje": "1", "zamiast": {2: ("REJECT", "OUT_OF_SCOPE")}}):
        with pytest.raises(ValueError):
            watek.zapisz(tmp_path, "proba", skrot, "Michał", **{"dowod": "msg_1", **kw})
    assert _decyzje(tmp_path) == {}


def test_inna_decyzja_niz_propozycja(tmp_path):
    nocny.noc(tmp_path, dzien="2026-01-01")
    poz, skrot = watek.lista(Panel(tmp_path), "proba")
    watek.zapisz(tmp_path, "proba", skrot, "Michał", "msg_1", pozycje="1", zamiast={1: ("REJECT", "OUT_OF_SCOPE")})
    m = _decyzje(tmp_path)
    assert len(m) == len(poz[0]["tezy"]) and {x.decision.value for x in m.values()} == {"REJECT"}
