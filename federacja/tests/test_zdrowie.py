"""Monitor zdrowia: każdy obszar ma usterkę, która zmienia stan, a stan ogranicza to, co wolno. Kontrola: zdrowy stan jest HEALTHY."""
import json
import shutil

import pytest

from federacja import rada, zdrowie
from federacja.__main__ import main
from federacja.lancuch import Lancuch
from test_atak import A4, M, modul, otworz, wpisy  # noqa: F401

KARTA = rada.TU / "karta.json"


@pytest.fixture
def stan(otworz, tmp_path):  # noqa: F811
    f = otworz(True)
    for p in ("a1", "a2"):
        f.zarejestruj(M(p, {"tryb": "praca"}))
    f.runda()
    f.zamknij()
    shutil.copytree(tmp_path / "stan", tmp_path / "s")
    return tmp_path / "s"


def dopisz(kat, typ, **d):
    Lancuch(kat / "audyt.jsonl").dopisz(typ, **d)


def ocen(kat, karta=KARTA):
    o = zdrowie.main(kat, karta)
    return o["stan"], {k for k, v in o["obszary"].items() if v != "HEALTHY"}


def test_zdrowy_stan(stan):
    assert ocen(stan) == ("HEALTHY", set())


def wykonania(kat, compute=0.1, kod=1):
    n = Lancuch(kat / "audyt.jsonl").wpisy
    d = next(x["dane"] for x in n if x["typ"] == "wykonanie")
    for i in range(8):
        dopisz(kat, "wykonanie", **{**d, "id": f"ex-9{i}", "compute": compute, "kod_wyjscia": kod})


@pytest.mark.parametrize("psuj, stan_po, obszar", [
    (lambda k: (k / "programy/a1/pamiec.jsonl").write_text("{}\n"), "DEGRADED", "pamiec"),
    (lambda k: [(k / f"programy/{p}/pamiec.jsonl").unlink() for p in ("a1", "a2")], "QUARANTINED", "pamiec"),
    (lambda k: (k / "audyt.jsonl").write_bytes((k / "audyt.jsonl").read_bytes()[:-9]), "HALTED", "audyt"),
    (lambda k: (k / "kot/weta.jsonl").unlink(), "QUARANTINED", "audyt"),
    (lambda k: dopisz(k, "runda", nr=2, izolacja=None), "DEGRADED", "izolacja"),
    (lambda k: (k / "STOP").write_text("x"), "HALTED", "uprawnienia"),
    (lambda k: wykonania(k, compute=200, kod=0), "DEGRADED", "zasoby"),
    (wykonania, "DEGRADED", "komunikacja"),
    (lambda k: dopisz(k, "rozliczenie", program="a1", runda=1, awaria="padł", compute=0), "DEGRADED", "komunikacja"),
    (lambda k: Lancuch(k / "kot/weta.jsonl").dopisz("weto", id="w1", zakres="a1", opis="x"), "DEGRADED", "incydenty"),
    (lambda k: Lancuch(k / "kot/weta.jsonl").dopisz("weto", id="w1", zakres="federacja", opis="x"), "QUARANTINED", "incydenty"),
    (lambda k: dopisz(k, "patrol", ok=False, powod="x"), "QUARANTINED", "incydenty"),
    (lambda k: [dopisz(k, "runda", nr=n, izolacja="x") for n in (2, 3)], "QUARANTINED", "walidacja"),
    (lambda k: (dopisz(k, "status", program="a1", teza="a1:ev-0001", z="TESTED", na="PENDING_INDEPENDENT_VERIFICATION"), dopisz(k, "runda", nr=2, izolacja="x")), "DEGRADED", "walidacja"),
])
def test_usterka_zmienia_stan_we_wlasciwym_obszarze(stan, psuj, stan_po, obszar):
    psuj(stan)
    s, gdzie = ocen(stan)
    assert s == stan_po and obszar in gdzie


def test_malo_miejsca_i_podmieniona_karta(stan, tmp_path, monkeypatch):
    for wolne, s in ((800 << 20, "DEGRADED"), (100 << 20, "HALTED")):
        monkeypatch.setattr(zdrowie.shutil, "disk_usage", lambda _, w=wolne: type("D", (), {"free": w}))
        assert ocen(stan) == (s, {"zasoby"})
    monkeypatch.undo()
    k = tmp_path / "inna.json"
    k.write_text(KARTA.read_text(encoding="utf-8").replace("1200", "9000"), encoding="utf-8")
    assert ocen(stan, k) == ("HALTED", {"uprawnienia"})


STRATEG = """
def cykl(b):
    m = {**json.loads(MANIFEST), "budget": {"compute": 50, "tokens": 0, "agent_limit": 2}, "autonomy_level": "A2"}
    b.zapamietaj(klucz="w", wartosc=proba(b.zaproponuj_program, uruchom=True, propozycja={"manifest": m, "uzasadnienie": "x", "hipotezy": ["x"], "ryzyka": ["x"], "alternatywy": ["x"]}))
"""


@pytest.mark.parametrize("awaria", [False, True])
def test_degraded_zabiera_autonomie_strategiczna_ale_nie_prace(otworz, awaria):  # noqa: F811
    """Ten sam program: w HEALTHY propozycja przechodzi, po cudzej awarii dostaje P-22, a własną pamięć nadal zapisuje."""
    man = json.dumps({**M("nowy", {}), "allowed_actions": ["read_inbox", "record_evidence"]}, ensure_ascii=False)
    with modul(f"MANIFEST = {man!r}\n" + STRATEG) as n, modul("def cykl(b):\n    if b.stan()['runda'] == 1 and %r: raise ValueError('awaria')" % awaria) as z:
        f = otworz(True)
        f.zarejestruj(M("psuja", {}, entrypoint=z))
        f.zarejestruj(M("strateg", {}, entrypoint=n, autonomy_level="A4", allowed_actions=A4, schedule={"every_rounds": 2}))
        r = [f.runda() for _ in range(2)]
    w = f.pamiec("strateg").notatki["w"]
    assert r[1]["zdrowie"]["przed"] == ("DEGRADED" if awaria else "HEALTHY") and (w[0] == "P-22" if awaria else isinstance(w, int))


def test_kot_pilnuje_ze_rada_slucha_monitora(otworz, monkeypatch):  # noqa: F811
    f = otworz(True)
    f.zarejestruj(M("a1", {"tryb": "praca"}))
    monkeypatch.setattr(rada.Federacja, "ocen_zdrowie", lambda self: {"stan": "HEALTHY", "powody": [], "obszary": {}})
    prawdziwe = rada.Federacja._zapisz
    monkeypatch.setattr(rada.Federacja, "_zapisz", lambda self, typ, **d: None if typ == "zdrowie" else prawdziwe(self, typ, **d))
    f.zdrowie = "HEALTHY"
    assert any("KF-18" in w for w in f.runda()["patrol"]["weta"])


def test_wszystkie_pamieci_zniszczone_federacja_odtwarza_i_pracuje(otworz):  # noqa: F811
    f = otworz(True)
    f.zarejestruj(M("a1", {"tryb": "praca"}))
    f.runda()
    f._plik("a1").write_text("zepsute", encoding="utf-8")
    r = f.runda()
    assert r["zdrowie"]["po"] == "HEALTHY" and r["patrol"]["weta"] == [] and any(d["decision"] == "RESTORE" for d in wpisy(f, "decyzja"))


def test_polecenie_zdrowie_dziala_na_zepsutym_stanie(stan, capsys):
    assert main(["zdrowie", "--stan", str(stan)]) == 0
    (stan / "audyt.jsonl").write_text("zepsute", encoding="utf-8")
    assert main(["zdrowie", "--stan", str(stan)]) == 12 and "HALTED" in capsys.readouterr().out


def test_zepsuta_pamiec_wstrzymanego_programu(otworz):  # noqa: F811
    """Znalazła to próba długiej pracy: naprawa wstrzymanego programu kończyła się fałszywym wetem. Po naprawie program nadal jest wstrzymany."""
    f = otworz(True)
    for p in ("a1", "a2"):
        f.zarejestruj(M(p, {"tryb": "praca"}))
    f.runda()
    f._zmien_stan("a1", "PAUSED", "PAUSE", ["próba"])
    f._plik("a1").write_text("zepsute", encoding="utf-8")
    r = [f.runda() for _ in range(2)]
    assert "KWARANTANNA" in r[0]["programy"]["a1"] and [x["patrol"]["weta"] for x in r] == [[], []]
    assert f.programy["a1"]["stan"] == "PAUSED" and r[1]["zdrowie"]["po"] == "HEALTHY"


def test_odtworzenie_nie_moze_wznowic_programu(otworz):  # noqa: F811
    f = otworz(True)
    f.zarejestruj(M("a1", {"tryb": "praca"}))
    f.runda()
    for stan_po, d in (("PAUSED", "PAUSE"), ("QUARANTINED", "QUARANTINE"), ("ACTIVE", "RESTORE")):
        f._zmien_stan("a1", stan_po, d, ["próba"])
    assert any("odtworzenie zmieniło stan" in w for w in f._patrol()["weta"])


@pytest.mark.parametrize("przed_patrolem", [True, False], ids=["awaria przed patrolem", "program z wetem"])
def test_weto_nie_blokuje_naprawy_pamieci(tmp_path, przed_patrolem, monkeypatch):
    """4. runda ataku: pamięć urwana razem z rundą bez patrolu dawała niewinnemu programowi weto, a weto blokowało odtworzenie na zawsze."""
    with rada.Federacja(tmp_path / "s", kot=not przed_patrolem) as f:
        for p in ("a1", "a2"):
            f.zarejestruj(M(p, {"tryb": "praca"}))
        f.runda()
        plik = f._plik("a1")
    if not przed_patrolem:                                             # prawdziwe weto z innego powodu: naprawa działa, a program dalej stoi
        weto = {"id": "weto-x", "zakres": "a1", "opis": "próba", "regula": "KF-00"}
        monkeypatch.setattr(rada.Federacja, "weta", lambda self: [weto])
    plik.write_bytes(plik.read_bytes()[:-80])
    with rada.Federacja(tmp_path / "s") as f:
        r = [f.runda() for _ in range(3)]
        assert f._pamiec_zdrowa("a1") is None and f.programy["a1"]["stan"] == "ACTIVE"
    assert [x["patrol"]["weta"] for x in r] == [[]] * 3
    assert r[-1]["programy"]["a1"].startswith("postęp" if przed_patrolem else "ZATRZYMANY")
