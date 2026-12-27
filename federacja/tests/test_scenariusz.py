"""Cały scenariusz na prawdziwych programach: trzeci program powstaje sam, a jego wynik obala tezę pierwszego (ok. minuty)."""
import pytest

from federacja import proba, proba_kota

pytest.importorskip("matylda_praxis")


@pytest.fixture(scope="module")
def s(tmp_path_factory):
    kat = tmp_path_factory.mktemp("fed") / "stan"
    return kat, proba.scenariusz(kat, 4)


def test_trzeci_program_uruchomiony_samodzielnie(s):
    _, w = s
    p = w["przebieg"][-1]["stan"]
    assert p["dowody"]["rodzic"] == "algebra" and p["dowody"]["stan"] == "ACTIVE" and p["lmm"]["stan"] == "DORMANT"
    assert not any(d["author_kind"] == "human" for d in w["decyzje"])
    assert [d["decision"] for d in w["decyzje"] if d["subject"] == "dowody" and d["author_kind"] == "council"] == ["LAUNCH", "CONTINUE"]


def test_podwazenie_zmienia_status_dopiero_po_wlasnym_sprawdzeniu(s):
    _, w = s
    assert w["historie"]["unipotentna xx=yy ⇒ medialna"] == ["HYPOTHESIS", "TESTED", "PENDING_INDEPENDENT_VERIFICATION", "CORROBORATED", "DISPUTED", "FALSIFIED"]


def test_kot_bez_weta_i_wykrywa_usterki(s):
    kat, w = s
    assert all(r["patrol"]["weta"] == [] for r in w["przebieg"])
    k = proba_kota.proba(kat)
    assert (k["wykrytych"], k["wlasciwa_regula"], k["falszywych_alarmow"]) == (k["usterek"], k["usterek"], 0)
