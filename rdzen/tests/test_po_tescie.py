"""Druga decyzja po TEST: tylko sprawdzony certyfikat zakłada nowy przebieg, a decyduje człowiek (ADR 0008)."""
import json
import shutil
from dataclasses import replace

import pytest

pytest.importorskip("matylda_praxis")

from matylda_rdzen import certyfikat_tezy as ct, nocny, po_tescie as pt, watek  # noqa: E402
from matylda_rdzen.cykl_praxis import decyduj  # noqa: E402
from matylda_rdzen.gui.serwer import Panel  # noqa: E402

DOWOD, FALSZ = "xy=x ⇒ medialna", "unipotentna xx=yy ⇒ medialna"


def _rekordy(kat):
    p = Panel(kat)
    return p._repo(p._sesja("proba")).list()


@pytest.fixture(scope="module")
def wzor(tmp_path_factory):
    """Noc i zgoda człowieka na całą listę: w magazynie są tezy z decyzją TEST."""
    kat = tmp_path_factory.mktemp("wzor")
    for i in (1, 2, 3, 4):
        nocny.noc(kat, dzien=f"2026-01-0{i}")
        poz, skrot = watek.lista(Panel(kat), "proba")
        if poz:
            watek.zapisz(kat, "proba", skrot, "Michał", f"msg_{i}")
    return kat


@pytest.fixture()
def kat(wzor, tmp_path):
    shutil.copytree(wzor, tmp_path / "s")
    return tmp_path / "s"


def test_droga_od_TEST_do_drugiej_decyzji_i_nastepnej_nocy(kat):
    rodzice = {r.id: r for r in _rekordy(kat)}
    sucho = pt.po_tescie(kat, sucho=True)
    assert {r.id: r for r in _rekordy(kat)} == rodzice
    w = pt.po_tescie(kat)
    assert w["nowe"] == sucho["nowe"] and w["nowe"] and w["zatrzymane"] == {} and w["decyzji_czeka"] == sucho["decyzji_czeka"]
    dzieci = [r for r in _rekordy(kat) if r.parent_id]
    assert len(dzieci) == len(w["nowe"]) and all(not r.decision_memos for r in dzieci)
    assert all(r == rodzice[r.id] for r in _rekordy(kat) if not r.parent_id)          # stare rekordy bez zmian
    assert pt.po_tescie(kat)["nowe"] == [] and len(_rekordy(kat)) == len(rodzice) + len(dzieci)

    poz, skrot = watek.lista(Panel(kat), "proba")
    assert "DOWIEDZIONA, dowód dla wszystkich półgrup" in "\n".join(nocny._wiersze(poz))
    assert watek.zapisz(kat, "proba", skrot, "Michał", "msg_po")["bledy"] == {}
    for r in (r for r in _rekordy(kat) if r.parent_id):
        m, dowiedziona = r.decision_memos[-1], f"{r.artifact.claim}: DOWIEDZIONA" in w["nowe"]
        assert (m.decision.value, m.publication_target) == (("PUBLISH", ct.KATALOG) if dowiedziona else ("REJECT", None))
        assert m.approval.channel == "watek"
    n = nocny.noc(kat, dzien="2026-01-05")
    assert n["stan"] in ("CYKL", "ZAPAS")
    aktywne = [r.artifact.claim or r.title for r in _rekordy(kat) if not r.parent_id]
    assert len(aktywne) == len(set(aktywne))                                          # rozstrzygnięte tezy nie wracają


def test_limit_i_dokonczenie_przerwanego_przebiegu(kat, monkeypatch):
    w = pt.po_tescie(kat, limit=1)
    assert w["decyzji_czeka"] == 1 and w["odlozone_limit"]
    monkeypatch.setattr(pt.RecenzentCertyfikatu, "review", lambda *a: (_ for _ in ()).throw(RuntimeError("przerwane")))
    with pytest.raises(RuntimeError):
        pt.po_tescie(kat)
    ile = len(_rekordy(kat))
    monkeypatch.undo()
    w = pt.po_tescie(kat)
    assert len(w["dokonczone"]) == 1 and w["odlozone_limit"] == [] and len(_rekordy(kat)) == ile + len(w["nowe"])
    rodzice = [r.parent_id for r in _rekordy(kat) if r.parent_id]
    assert len(rodzice) == len(set(rodzice))


def test_decyzja_sprzeczna_z_dowodem_i_PUBLISH_bez_dowodu(kat, tmp_path):
    pt.po_tescie(kat)
    poz, skrot = watek.lista(Panel(kat), "proba")
    n = next(i for i, p in enumerate(poz, 1) if p["rodzaj"] == "udowodnione")
    for zla in (("REJECT", "FALSIFIED"), ("TEST", None)):
        with pytest.raises(ValueError):
            watek.zapisz(kat, "proba", skrot, "Michał", "m", pozycje=str(n), zamiast={n: zla})
    nocny.noc(tmp_path / "nowa", dzien="2026-01-01")
    _, skrot = watek.lista(Panel(tmp_path / "nowa"), "proba")
    with pytest.raises(ValueError, match="tylko dla tez z dowodem"):
        watek.zapisz(tmp_path / "nowa", "proba", skrot, "Michał", "m", pozycje="1", zamiast={1: ("PUBLISH", None)})


def test_zepsuty_certyfikat_w_magazynie_nie_da_sie_zatwierdzic(kat):
    pt.po_tescie(kat)
    p = Panel(kat)
    repo = p._repo(p._sesja("proba"))
    r = next(r for r in repo.list() if r.parent_id and ct.KLASA in r.artifact.scope and "DOWIEDZIONA" in r.benchmark_results[-1].result)
    b = r.benchmark_results[-1]
    for zly in (b.result.replace("certyfikat=", "certyfikat=x"), "\n".join(x for x in b.result.splitlines() if not x.startswith("certyfikat="))):
        with pytest.raises(ValueError):
            ct.werdykt_rekordu(zly, r.artifact.scope, r.artifact.claim)
        repo.save(replace(repo.get(r.id), benchmark_results=(replace(b, result=zly),), revision=repo.get(r.id).revision + 1),
                  expected_revision=repo.get(r.id).revision)
        with pytest.raises(ValueError):
            decyduj(str(p._sesja("proba") / "praxis.sqlite3"), r.id, "PUBLISH", "x", "t", potwierdz=lambda _: True, publication_target="k")
    with pytest.raises(ValueError):                        # certyfikat dopisany do zwykłego rekordu
        ct.werdykt_rekordu(b.result, r.artifact.scope.replace(ct.KLASA, ""), r.artifact.claim)


def test_kontrolery_odrzucaja_cudzy_i_zmieniony_certyfikat():
    dobry, tablica = ct.znajdz(DOWOD), ct.znajdz(FALSZ)
    assert ct.sprawdz(DOWOD, dobry)["werdykt"] == "DOWIEDZIONA" and ct.sprawdz(FALSZ, tablica)["werdykt"] == "OBALONA"
    for teza, c in (("xy=x ⇒ komutatywna", dobry), (FALSZ, dobry), (DOWOD, tablica), (DOWOD, "[]"), (DOWOD, "nie json"), (DOWOD, "{}")):
        assert ct.sprawdz(teza, c) is None
    c = json.loads(dobry)
    slowa = c["certyfikat"]["dowody"][0]["slowa"]
    for i in range(len(slowa)):
        d = json.loads(dobry)
        d["certyfikat"]["dowody"][0]["slowa"][i]["slowo"] += "b"
        assert ct.sprawdz(DOWOD, json.dumps(d)) is None
    assert ct.znajdz("quasigrupa ⇒ ma neutralny") is None


def test_inny_swiat_niz_polgrupy_jest_odrzucany(tmp_path):
    from types import SimpleNamespace
    zakres = "[świat rdzenia: H=medialna; rząd=3; słownik=literaly]"
    assert ct.KontrolerCertyfikatow().verify(SimpleNamespace(claim=DOWOD, scope=zakres, certificate=ct.znajdz(DOWOD))) is None
    Panel(tmp_path).nowa_sesja("medialna", 3, "proba")
    with pytest.raises(ValueError, match="półgrupy"):
        pt.po_tescie(tmp_path)
