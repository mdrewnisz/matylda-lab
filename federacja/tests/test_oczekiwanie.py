"""CORROBORATED dopiero po kocie: do tego czasu teza ma stan PENDING_INDEPENDENT_VERIFICATION i nikt nie widzi jej jako potwierdzonej."""
import pytest

from federacja import rada
from federacja.pamiec import CZEKA
from test_atak import M, modul, otworz, wpisy  # noqa: F401
from test_audyt3 import klam


def historia(f, pid):
    return [x["dane"]["rekord"]["status"] for x in f.pamiec(pid).log.wpisy if x["typ"] == "teza"]


UCZCIWY = """
def cykl(b):
    t = "xy=x ⇒ idempotentna"
    if b.stan()["tezy"]: return
    e = b.zapisz_teze(claim=t, scope="s", data_source="d")["evidence_id"]
    w = [b.zlec(zadanie=zad("wlasne", tezy=[t], zakresy=["S3"]))["id"], b.zlec(zadanie=zad("polgrupy_swiat", tryb="pojecia", tezy=[t], zakresy=["S3"]))["id"]]
    b.zmien_status(evidence_id=e, na="TESTED", wykonania=w[:1])
    b.zapamietaj(klucz="odp", wartosc=b.zmien_status(evidence_id=e, na="CORROBORATED", wykonania=w)["status"])
"""


@pytest.fixture
def uczciwy(otworz):  # noqa: F811
    with modul(UCZCIWY) as n:
        def f(**kw):
            x = otworz(True, **kw)
            if "a1" not in x.programy:
                x.zarejestruj(M("a1", {}, entrypoint=n))
            return x
        yield f


def test_program_dostaje_oczekiwanie_a_potwierdzenie_daje_dopiero_patrol(uczciwy):
    f = uczciwy()
    f.runda()
    assert f.pamiec("a1").notatki["odp"] == CZEKA and historia(f, "a1") == ["HYPOTHESIS", "TESTED", CZEKA, "CORROBORATED"]
    typy = [x["typ"] for x in f.audyt.wpisy]
    assert typy.index("patrol") < typy.index("awans") and wpisy(f, "status")[-1]["na"] == "CORROBORATED"
    assert f.runda()["patrol"]["weta"] == []                           # kot uznaje awans, którego podstawę sam podpisał


def test_falszywa_teza_ani_przez_chwile_nie_jest_potwierdzona(otworz, monkeypatch):  # noqa: F811
    """Dawne okno jednej rundy: dwaj zmówieni wykonawcy, rząd 5. Zdjęcie weta też nie potwierdza rekordu."""
    _, weta = klam(otworz, monkeypatch, "komutatywna ⇒ idempotentna", "S5")
    f = otworz(True)
    assert weta and "CORROBORATED" not in historia(f, "napastnik") and '"CORROBORATED"' not in (f.katalog / "indeks.json").read_text(encoding="utf-8")
    for w in f.weta():
        f.decyzja_czlowieka(w["id"], "LIFT_VETO", "próba", "Tester", "msg-1")
    f.runda()
    assert historia(f, "napastnik")[-1] == CZEKA and wpisy(f, "patrol")[-1]["potwierdzone"] == []


def test_bez_odpowiedzi_kota_nic_nie_awansuje(uczciwy, monkeypatch):
    f = uczciwy()
    prawdziwe = rada.subprocess.run

    def bez_kota(p, *a, **k):
        if "federacja.kot_federacji" in p:
            raise OSError
        return prawdziwe(p, *a, **k)
    monkeypatch.setattr(rada.subprocess, "run", bez_kota)
    f.runda()
    assert historia(f, "a1")[-1] == CZEKA and not wpisy(f, "awans")


def test_awans_bez_potwierdzenia_kota_to_weto(uczciwy, monkeypatch):
    """Nawet rada nie potwierdzi tezy sama."""
    f = uczciwy()
    monkeypatch.setattr(rada.Federacja, "_awansuj", lambda self: None)
    f.runda()
    t = next(iter(f.pamiec("a1").tezy.values()))
    f._zapisz("awans", program_id="a1", patrol=1, tezy=[t["evidence_id"]])
    f.pamiec("a1").zmien("a1/council#1", t["evidence_id"], "CORROBORATED", t["basis"]["kind"], t["basis"]["executions"], "S3, S4", "")
    f._zapisz("status", program="a1", teza=t["evidence_id"], z=CZEKA, na="CORROBORATED", wykonania=t["basis"]["executions"])
    f._zakotwicz("a1")
    assert any("KF-17" in w for w in f._patrol()["weta"])


def test_przerwany_awans_wraca_do_oczekiwania_i_konczy_sie_potem(uczciwy, monkeypatch):
    """Zabicie procesu między zapisem pamięci a kotwicą: bez weta, z odtworzeniem i awansem w następnym patrolu."""
    f = uczciwy()
    with monkeypatch.context() as m:
        prawdziwa, ile = rada.Federacja._zakotwicz, []

        def urwij(self, pid):
            ile.append(pid)
            if len(ile) == 2:
                raise KeyboardInterrupt
            prawdziwa(self, pid)
        m.setattr(rada.Federacja, "_zakotwicz", urwij)
        with pytest.raises(KeyboardInterrupt):
            f.runda()
    f = uczciwy()
    for _ in range(3):
        assert f.runda()["patrol"]["weta"] == []
    assert historia(f, "a1") == ["HYPOTHESIS", "TESTED", CZEKA, "CORROBORATED"] and f.programy["a1"]["stan"] == "ACTIVE"
