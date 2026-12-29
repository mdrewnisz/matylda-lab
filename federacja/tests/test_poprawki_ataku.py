"""Poprawki po niezależnym ataku z 29.12.2026 (`docs/ATAK_NIEZALEZNY_C2-C5.md`): test do każdego z dziewięciu poważnych znalezisk."""
import hashlib
import json
import signal
import subprocess
import sys
import time

import pytest

from federacja import brama, dopuszczenia, egzamin, portfel
from federacja.proba import manifest_probny
from federacja.proces import KORZEN
from federacja.rada import Federacja


def zad(limit=20, wykonawca="wlasne", **we):
    return {"schema": "TaskContract/1.0", "role": "execution", "executor": wykonawca, "input": we, "acceptance": "próba", "compute_limit": limit}


def petla(limit):
    return zad(limit, "_wadliwy", tryb="petla")


def paczka(p, zadania, compute=100, agenci=4):
    return manifest_probny(p, {"tryb": "zadania", "zadania": zadania}, budget={"compute": compute, "tokens": 0, "agent_limit": agenci})


def karta(kat, **limity):
    k = json.loads((KORZEN / "federacja" / "karta.json").read_text(encoding="utf-8"))
    for s, v in limity.items():
        a, b = s.split("__")
        k["limity"][a][b] = v
    (kat / "karta.json").write_text(json.dumps(k), encoding="utf-8")
    return kat / "karta.json"


def wpisy(f, typ):
    return [x["dane"] for x in f.audyt.wpisy if x["typ"] == typ]


# ---------- konfiguracja domyślna ----------
@pytest.mark.parametrize("naraz", [1, 4])
def test_z1_paczka_bez_agentow_dostaje_odmowe_zamiast_zawiesic_rade(tmp_path, naraz):
    def za_dlugo(*_):
        raise TimeoutError("rada wisi")
    stary = signal.signal(signal.SIGALRM, za_dlugo)
    signal.alarm(60)
    try:
        with Federacja(tmp_path / "s", rownolegle=naraz) as f:
            f.zarejestruj(paczka("pa", [zad(tezy=["xy=x ⇒ medialna"], zakresy=["S3"])] * 2, agenci=0))
            f.runda()
            assert [w[0] for w in f.pamiec("pa").notatki["w"]] == ["P-20", "P-20"] and not wpisy(f, "wykonanie")
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, stary)


RADA = """
import json, signal, sys
from pathlib import Path
from federacja.rada import Federacja
signal.signal(signal.SIGINT, signal.default_int_handler)
with Federacja(Path(sys.argv[1]), rownolegle=int(sys.argv[2])) as f:
    if not f.programy:
        f.zarejestruj(json.loads(sys.argv[3]))
    f.runda()
"""


@pytest.mark.parametrize("naraz", [1, 3])
def test_z2_ctrl_c_w_trakcie_zadania_nie_daje_weta(tmp_path, naraz):
    m = paczka("pa", [petla(20)] * 3)
    p = subprocess.Popen([sys.executable, "-c", RADA, str(tmp_path / "s"), str(naraz), json.dumps(m)], cwd=KORZEN, stderr=subprocess.PIPE, text=True)
    a = tmp_path / "s" / "audyt.jsonl"
    t = time.monotonic()
    while not (a.exists() and '"typ":"dzierzawa"' in a.read_text(encoding="utf-8")) and time.monotonic() - t < 30:
        time.sleep(0.05)
    time.sleep(2.5)
    p.send_signal(signal.SIGINT)
    assert "KeyboardInterrupt" in p.communicate(timeout=30)[1]
    with Federacja(tmp_path / "s") as f:
        w, r = wpisy(f, "wykonanie"), wpisy(f, "rozliczenie")
        assert len(w) == naraz and all(x["blad"] == ["przerwane razem z rundą"] for x in w)
        assert r[0]["compute"] > 0.5 and abs(r[0]["compute"] - sum(x["compute"] for x in w)) < 0.01
        assert f._patrol()["weta"] == [] and f.weta() == []


def test_z3_brak_puli_rundy_to_nie_wyczerpany_budzet_i_kolejka_sie_obraca(tmp_path):
    with Federacja(tmp_path / "s", karta=karta(tmp_path, federacja__runda_compute=1.9)) as f:
        for p in ("pa", "pb"):
            f.zarejestruj(paczka(p, [petla(1)]))
        r = [f.runda() for _ in range(4)]
        assert r[0]["programy"]["pb"] == "brak puli rundy" and all(x["stan"] == "ACTIVE" for x in f.programy.values())
        assert [d["program_id"] for d in wpisy(f, "dzierzawa")] == ["pa", "pb", "pa", "pb"] and not any(x["patrol"]["weta"] for x in r)


def test_z3_wyczerpany_wlasny_budzet_nadal_wstrzymuje(tmp_path):
    with Federacja(tmp_path / "s") as f:
        f.zarejestruj(paczka("pa", [petla(1)], compute=1.5))
        f.runda()
        f.runda()
        assert f.programy["pa"]["stan"] == "PAUSED" and wpisy(f, "decyzja")[-1]["basis"] == ["wyczerpany budżet obliczeń"]


# ---------- portfel ----------
def h(*x):
    return {"wolne": 500.0, "historia": [{"przydzial": p, "zuzyte": z, "wartosc": w} for p, z, w in x]}


def test_z4_rozna_dlugosc_historii_nie_wylacza_adaptacji():
    d = portfel.wedlug_wynikow({"a": h((60, 60, 9), (60, 60, 9)), "b": h((60, 60, 0), (60, 60, 0), (60, 60, 0))}, 120, 120)
    assert d["a"] > d["b"] + 20
    d = portfel.wedlug_wynikow({"a": h((100, 100, 0), (100, 100, 0)), "b": h((90, 90, 0), (90, 90, 0), (90, 90, 0))}, 120, 120)
    assert sum(d.values()) <= 120 + 1e-6                               # ostatnie przydziały pochodzą z różnych rund


def test_z4_przerwana_runda_nie_wchodzi_do_historii():
    w = [("runda", {"nr": 1}), ("dzierzawa", {"program_id": "a", "compute": 10}), ("rozliczenie", {"program": "a", "awaria": None}), ("dzierzawa", {"program_id": "b", "compute": 10}),
         ("runda", {"nr": 2}), ("dzierzawa", {"program_id": "a", "compute": 10}), ("rozliczenie", {"program": "a", "awaria": "runda przerwana"}), ("runda", {"nr": 3})]
    o = portfel.historia([{"typ": t, "dane": d} for t, d in w], "ab")
    assert [x["runda"] for x in o["a"]] == [1] and o["b"] == []


def test_z4_rozruch_nowego_programu_widac_w_audycie(tmp_path):
    with Federacja(tmp_path / "s", portfel="wedlug_wynikow") as f:
        f.zarejestruj(manifest_probny("pa", {"tryb": "praca"}))
        for _ in range(3):
            f.runda()
        assert [x.get("rozruch") for x in wpisy(f, "przydzial")] == [["pa"], ["pa"], None]


def test_z5_program_odtworzony_dostaje_czesc_z_podzialu(tmp_path):
    with Federacja(tmp_path / "s", portfel="rowno", karta=karta(tmp_path, federacja__runda_compute=30)) as f:
        for p in ("pa", "pb", "pc"):
            f.zarejestruj(manifest_probny(p, {"tryb": "praca"}))
        f.runda()
        p = f._plik("pa")
        p.write_text(p.read_text(encoding="utf-8")[:-20], encoding="utf-8")
        f._zmien_stan("pa", "QUARANTINED", "QUARANTINE", ["próba"])    # tak samo jak po zabiciu rady w trakcie rundy
        r = f.runda()
        assert wpisy(f, "przydzial")[-1]["podzial"] == {"pa": 10, "pb": 10, "pc": 10}
        assert {d["program_id"]: d["compute"] for d in wpisy(f, "dzierzawa") if d["round"] == 2} == {"pa": 10, "pb": 10, "pc": 10} and r["patrol"]["weta"] == []


def test_z6_inny_zapis_tej_samej_tezy_nie_placi_drugi_raz():
    T = ["medialna ∧ idempotentna ⇒ xy=x", "idempotentna ∧ medialna ⇒ xy=x", "medialna ∧ idempotentna ∧ medialna ⇒ xy=x", "medialna ∧ pasmo ⇒ xy=x", "xy=x ∧ medialna ⇒ xy=x", "medialna ⇒ xy=x"]
    w = [("runda", {"nr": 1}), ("dzierzawa", {"program_id": "a", "compute": 10}), *(("status", {"program": "a", "teza": f"a:{i}", "na": "FALSIFIED"}) for i in range(len(T)))]
    o = portfel.historia([{"typ": t, "dane": d} for t, d in w], "a", {f"a:{i}": t for i, t in enumerate(T)})
    assert o["a"][0]["wartosc"] == 2                                   # pierwsza i ostatnia; piąta jest tautologią


def test_z7_program_na_podlodze_wraca_co_kilka_rund():
    P = {p: h() for p in ("a", "b", "c", "ofiara")}
    dostal = []
    for r in range(16):                                                # liczby prawdziwej karty: pula 300, sufit 120, ofiara ma tylko zadania po 60 s
        d = portfel.wedlug_wynikow(P, 300.0, 120.0)
        assert sum(d.values()) <= 300 + 1e-6
        dostal.append(d["ofiara"] >= 60)
        for p in P:
            u = d[p] if p != "ofiara" else 60.0 * int(d[p] // 60)
            P[p]["historia"].append({"przydzial": d[p], "zuzyte": u, "wartosc": u * 0.1 if p != "ofiara" else u * 0.5 * (r >= 3)})
    assert not dostal[3] and sum(dostal[4:]) >= 8                      # spadła na podłogę, a gdy ma dobrą pracę, odzyskuje przydział


# ---------- egzamin ----------
WLASNE = (egzamin.TU / "wykonawcy" / "wlasne.py").read_text(encoding="utf-8")


def test_z8_nowa_metoda_dziala_tylko_na_zbadanym_wejsciu(tmp_path, monkeypatch):
    monkeypatch.setattr(dopuszczenia, "PIERWSI", dopuszczenia.PIERWSI - {"wlasne"})                 # ten wykonawca jest samodzielnym plikiem, więc może udawać nową metodę
    monkeypatch.setitem(brama.WYKONAWCY, "wlasne", {**brama.WYKONAWCY["wlasne"], "wejscie": {"zakresy": ["S3"]}})
    T = ["xy=x ⇒ medialna"]
    with Federacja(tmp_path / "s") as f:
        f.zarejestruj(paczka("pa", [zad(tezy=T, zakresy=["S3"]), zad(tezy=T, zakresy=["S3"], tryb="szybki"), zad(tezy=T, zakresy=["S2"])]))
        assert f.runda()["patrol"]["weta"] == []
        w = f.pamiec("pa").notatki["w"]
        assert w[0] == "ex-00001" and all("wejście inne niż na egzaminie" in x[1] for x in w[1:]) and len(wpisy(f, "wykonanie")) == 1


@pytest.mark.parametrize("zmiana", [lambda s: s + "\nZBEDNE = 1\n", lambda s: s.replace("wejscie", "dane").replace("def _", "def x_")])
def test_z9_odmiana_istniejacej_metody_jest_rozpoznana(tmp_path, zmiana):
    (tmp_path / "k.py").write_text(zmiana(WLASNE), encoding="utf-8")
    assert egzamin.wspolny_kod(tmp_path / "k.py") == {"wlasne": 1.0}


def test_z9_obecne_metody_nie_sa_podobne_do_siebie():
    for n in brama.WYKONAWCY:
        assert set(egzamin.wspolny_kod(egzamin.TU / "wykonawcy" / f"{n}.py")) <= {n}
    assert egzamin.wspolny_kod(egzamin.TU / "kandydaci" / "konstrukcje.py") == {}


@pytest.mark.parametrize("rodzina, wspolny, jest", [("nowa", [], True), ("nowa", ["wlasne"], False), ("wlasne", ["wlasne"], True), ("wlasne", ["wlasne", "dowodnik"], False)])
def test_z9_podobna_metoda_tylko_z_rodzina_oryginalu(tmp_path, rodzina, wspolny, jest):
    for k in ("katalog", "wykonawcy", "wyniki"):
        (tmp_path / k).mkdir()
    (tmp_path / "wykonawcy" / "kopia.py").write_text(WLASNE, encoding="utf-8")
    sha = hashlib.sha256(WLASNE.encode()).hexdigest()
    pisz = lambda n, d: (tmp_path / n).write_text(json.dumps(d), encoding="utf-8")  # noqa: E731
    r = {"kandydat": "kopia", "werdykt": "ZDANY", "sha": sha, "kod": {}, "wejscie": {"zakresy": ["S3"]}, "wspolny_kod_z": wspolny}
    pisz("wyniki/r.json", r)
    pisz("katalog/wykonawcy.json", {"wlasne": {"rodzina": "wlasne"}, "dowodnik": {"rodzina": "dowodnik"}, "kopia": {"rodzina": rodzina}})
    pisz("katalog/dopuszczenia.json", {"kopia": {"sha": sha, "raport": "r.json", "decyzja": "x"}})
    k = dopuszczenia.katalog(tmp_path)
    assert ("kopia" in k) == jest and (not jest or k["kopia"]["wejscie"] == {"zakresy": ["S3"]})
    for brak in ("wejscie", "wspolny_kod_z"):                          # raport sprzed poprawki: egzamin do powtórzenia
        pisz("wyniki/r.json", {a: b for a, b in r.items() if a != brak})
        assert "kopia" not in dopuszczenia.katalog(tmp_path)


def test_z9_spis_kodu_liczy_rada_a_nie_metoda(tmp_path, monkeypatch):
    monkeypatch.setattr(dopuszczenia, "PIERWSI", dopuszczenia.PIERWSI - {"wlasne"})
    monkeypatch.setitem(brama.WYKONAWCY, "wlasne", {**brama.WYKONAWCY["wlasne"], "wejscie": {"zakresy": ["S3"]}})
    prawdziwy = brama.wczytaj
    monkeypatch.setattr(brama, "wczytaj", lambda s: {**prawdziwy(s), "kod": {}})                    # metoda oddała pusty spis
    with Federacja(tmp_path / "s") as f:
        f.zarejestruj(paczka("pa", [zad(tezy=["xy=x ⇒ medialna"], zakresy=["S3"])]))
        f.runda()
        o = json.loads((tmp_path / "s" / "wykonania" / "ex-00001.json").read_text(encoding="utf-8"))
        assert o["kod"] == {"federacja/wykonawcy/wlasne.py": brama._skrot_kodu(egzamin.TU / "wykonawcy" / "wlasne.py")}
