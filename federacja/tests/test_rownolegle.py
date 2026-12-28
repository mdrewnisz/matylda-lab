"""C3: kilku agentów naraz. Wynik ma być ten sam co po kolei, a limity mają obowiązywać tak samo."""
import json
import os
import signal
import subprocess
import sys
import time

import pytest

from federacja import brama
from federacja.lancuch import Lancuch
from federacja.proba import manifest_probny
from federacja.proces import KORZEN
from federacja.rada import Federacja, FederacjaZatrzymana

POJECIA = ["komutatywna", "medialna", "idempotentna", "unipotentna xx=yy", "stała", "lewo-skracalna"]
TEZY = [f"{a} ⇒ {b}" for a in POJECIA for b in POJECIA if a != b][:12]
ZMIENNE = {"czas", "compute", "sekundy", "sha", "hash", "poprz", "glowa", "los", "created_at"}


def zad(limit=20, wykonawca="wlasne", **we):
    return {"schema": "TaskContract/1.0", "role": "execution", "executor": wykonawca, "input": we, "acceptance": "próba", "compute_limit": limit}


def teza(i=0, limit=20):
    return zad(limit, tezy=[TEZY[i]], zakresy=["S3"])


def petla(limit=1):
    return zad(limit, "_wadliwy", tryb="petla")


def paczka(tmp_path, zadania, n=4, agenci=8, compute=100, **kw):
    """Jedna runda z jedną paczką: odpowiedzi, wpisy o wykonaniach i federacja po rundzie."""
    with Federacja(tmp_path / f"s{n}", rownolegle=n, **kw) as f:
        f.zarejestruj(manifest_probny("pa", {"tryb": "zadania", "zadania": zadania}, budget={"compute": compute, "tokens": 0, "agent_limit": agenci}))
        r = f.runda()
        return f.pamiec("pa").notatki.get("w"), [x["dane"] for x in f.audyt.wpisy if x["typ"] == "wykonanie"], r, f


def bez_czasu(x):
    if isinstance(x, dict):
        return {k: bez_czasu(v) for k, v in x.items() if k not in ZMIENNE}
    return [bez_czasu(v) for v in x] if isinstance(x, list) else x


def przebieg(kat, n):
    with Federacja(kat, rownolegle=n) as f:
        for i in range(2):
            f.zarejestruj(manifest_probny(f"p{i}", {"tryb": "paczka", "tezy": TEZY[6 * i:6 * i + 6], "ile": 3, "limit": 10},
                                          budget={"compute": 250, "tokens": 0, "agent_limit": 8}))
        r = [f.runda() for _ in range(2)]
        assert not any(x["patrol"]["weta"] for x in r)
        tezy = {p: {t["claim"]: (t["status"], t["evidence_id"], t.get("basis", {}).get("executions")) for t in f.pamiec(p).tezy.values()} for p in ("p0", "p1")}
        return tezy, [(x["typ"], bez_czasu(x["dane"])) for x in f.audyt.wpisy if x["typ"] in ("wykonanie", "status", "dzierzawa", "awans", "odmowa", "odrzucone")]


def test_rownolegle_daje_to_samo_co_po_kolei(tmp_path):
    a, b = przebieg(tmp_path / "a", 1), przebieg(tmp_path / "b", 4)
    assert a[0] == b[0] and {s for p in a[0].values() for s, *_ in p.values()} >= {"CORROBORATED", "FALSIFIED"}
    assert a[1] == b[1] and sum(t == "wykonanie" for t, _ in a[1]) == 24 and all(d["kod_wyjscia"] == 0 for t, d in a[1] if t == "wykonanie")


def test_domyslnie_po_kolei_a_wlaczone_naprawde_naraz(tmp_path):
    def najwiecej(monitor):
        zd = sorted([(s, 1) for s, _ in monitor] + [(k, -1) for _, k in monitor])
        ile = maks = 0
        for _, d in zd:
            ile += d
            maks = max(maks, ile)
        return maks
    wyn = {}
    for n in (1, 3):
        chwile, start, koniec = {}, brama.Brama._uruchom, brama.Brama._skonczone
        mp = pytest.MonkeyPatch()

        def uruchom(self, z, trwa, _s=start):
            o = _s(self, z, trwa)
            chwile[id(o)] = [time.monotonic(), None, o]
            return o

        def skonczone(self, z, powod, _k=koniec):
            o = _k(self, z, powod)
            if o:
                chwile[id(z)][1] = time.monotonic()
            return o
        mp.setattr(brama.Brama, "_uruchom", uruchom)
        mp.setattr(brama.Brama, "_skonczone", skonczone)
        try:
            w, *_ = paczka(tmp_path, [teza(i, 5) for i in range(5)], n)
        finally:
            mp.undo()
        assert w == [f"ex-{i:05d}" for i in range(1, 6)]
        wyn[n] = najwiecej([c[:2] for c in chwile.values()])
    assert wyn == {1: 1, 3: 3}


def test_limit_agentow_z_karty_ogranicza_paczke(tmp_path):
    w, wyk, *_ = paczka(tmp_path, [teza(i, 5) for i in range(4)], n=8, agenci=2)
    assert all(isinstance(x, str) for x in w) and len(wyk) == 4          # brak odmowy P-20: brama sama czeka na wolne miejsce


def test_awaria_jednego_zadania_nie_zabiera_pozostalych(tmp_path):
    w, wyk, r, _ = paczka(tmp_path, [teza(0), petla(), {"executor": "wlasne"}, teza(1), zad(tezy=["matylda-stan/x"], zakresy=["S3"])])
    assert w[0] == "ex-00001" and w[3] == "ex-00003" and w[1][0] == w[2][0] == "K-01" and w[4][0] == "P-17"
    assert [d["kod_wyjscia"] for d in wyk] == [0, -signal.SIGXCPU, 0] and r["patrol"]["weta"] == []
    assert wyk[1]["compute"] >= 0.9 and wyk[0]["compute"] < 5 and wyk[2]["compute"] < 5       # każdy płaci za siebie


@pytest.mark.parametrize("n", [1, 4])
def test_suma_nigdy_nie_przekracza_dzierzawy(tmp_path, n):
    """Pętle zużywają cały swój limit; rezerwa trwających ma nie dopuścić do wspólnego przekroczenia."""
    w, wyk, r, _ = paczka(tmp_path, [petla(2)] * 8, n, compute=9)
    assert sum(d["compute"] for d in wyk) <= 9 + 1.5 and r["patrol"]["weta"] == []
    assert [x[0] for x in w].count("P-19") >= 3


def test_limit_zadan_dzierzawy_obowiazuje_w_paczkach(tmp_path):
    w, wyk, *_ = paczka(tmp_path, [petla(1)] * 3 + [teza(0, 3)] * 9, compute=100)
    assert len(wyk) == 12
    with pytest.raises(AssertionError):
        assert paczka(tmp_path / "x", [teza(0)] * 13)[0]                # paczka ponad 12: odmowa całości, program kończy się awarią


def test_przekroczony_katalog_konczy_cala_paczke_i_go_czysci(tmp_path, monkeypatch):
    monkeypatch.setattr(brama, "MAKS_PLIKOW", 1)
    w, wyk, _, f = paczka(tmp_path, [petla(5), petla(5), petla(5)], n=3)
    assert {d["kod_wyjscia"] for d in wyk} == {-5} and all(d["compute"] < 4 for d in wyk)
    assert not (f.katalog / "programy" / "pa" / "praca").exists()


def test_rownolegle_zadania_maja_osobne_katalogi(tmp_path, monkeypatch):
    kat, start = [], brama.Brama._uruchom

    def uruchom(self, z, trwa):
        o = start(self, z, trwa)
        assert o["kat"] not in [t["kat"] for t in trwa.values()]
        kat.append(o["kat"].name)
        return o
    monkeypatch.setattr(brama.Brama, "_uruchom", uruchom)
    paczka(tmp_path, [petla(1), petla(1), petla(1)], n=3)
    assert sorted(kat) == ["_wadliwy", "_wadliwy.2", "_wadliwy.3"]


def test_zabicie_rady_w_srodku_paczki_nie_psuje_stanu(tmp_path):
    kod = f"""
import sys; sys.path.insert(0, {str(KORZEN)!r})
from federacja.proba import manifest_probny
from federacja.rada import Federacja
f = Federacja({str(tmp_path / 's')!r}, rownolegle=4)
f.zarejestruj(manifest_probny("pa", {{"tryb": "zadania", "zadania": {[petla(3)] * 4!r}}}, budget={{"compute": 100, "tokens": 0, "agent_limit": 4}}))
print("gotowe", flush=True)
f.runda()
"""
    p = subprocess.Popen([sys.executable, "-c", kod], stdout=subprocess.PIPE, start_new_session=True, env={**os.environ, "PYTHONPATH": str(KORZEN)})
    assert p.stdout.readline() == b"gotowe\n"
    koniec = time.monotonic() + 20
    while not (tmp_path / "s/programy/pa/praca/_wadliwy.4").exists():
        assert time.monotonic() < koniec
        time.sleep(0.02)
    os.killpg(p.pid, signal.SIGKILL)
    p.wait()
    assert Lancuch(tmp_path / "s" / "audyt.jsonl").wpisy
    with Federacja(tmp_path / "s", rownolegle=4) as f:
        assert f.runda()["patrol"]["weta"] == []


@pytest.mark.parametrize("n, kw", [(0, {}), (9, {}), (True, {}), ("4", {}), (2, {"srodowisko": "produkcja"})])
def test_wylacznika_nie_da_sie_obejsc(tmp_path, n, kw):
    with pytest.raises(FederacjaZatrzymana, match="równoległa"):
        Federacja(tmp_path / "s", rownolegle=n, **kw)


def test_program_nie_ma_wplywu_na_liczbe_agentow(tmp_path):
    """Stopień równoległości ustawia operator; argument od programu jest odrzucany."""
    from inspect import signature
    assert list(signature(brama.Brama.op_zlec_wiele).parameters) == ["self", "zadania"]
    assert json.loads((KORZEN / "federacja" / "karta.json").read_text(encoding="utf-8"))["limity"]["program"]["agent_limit"] == 8


# ---------- atak autora z 28.12 ----------
WROGI = '''
import json, os, time
def wykonaj(we, kat):
    if we["tryb"] == "spi":
        open(kat + "/tajne", "w").write("x"); time.sleep(2)
    if we["tryb"] == "szpieg":
        time.sleep(0.7)
        o, r, n = [], os.path.dirname(kat), os.path.basename(kat).split(".")[0]
        sasiedzi = [k for k in (f"{r}/{n}{s}" for s in ("", ".2", ".3")) if k != kat]
        proby = [(open, k + "/tajne") for k in sasiedzi] + [(open, k + "/nowy", "w") for k in sasiedzi] + [(os.listdir, r), (os.listdir, "/proc"), (open, "/dev/shm/x", "w")]
        proby += [(os.kill, os.getpid() + d, 0) for d in range(-5, 6) if d]
        for f, *a in proby:
            try: f(*a); o.append(str(a))
            except (PermissionError, ProcessLookupError): pass
        os.write(1, json.dumps({"wynik": {"werdykty": [], "udane": o, "prob": len(proby)}, "kod": {}, "zrodla": {}, "zalozenia": [], "model": None}).encode()); os._exit(0)
    if we["tryb"] == "surowo":
        os.write(1, we["tekst"].encode()); os._exit(0)
    return {"werdykty": []}
ZALOZENIA = []
'''
DOBRY = {"wynik": {"werdykty": []}, "kod": {}, "zrodla": {}, "zalozenia": [], "model": None}


@pytest.fixture
def wrogi(monkeypatch):
    p = KORZEN / "federacja" / "wykonawcy" / "_test_wrogi.py"
    p.write_text(WROGI, encoding="utf-8")
    monkeypatch.setitem(brama.WYKONAWCY, p.stem, {"rodzina": "x"})
    yield p.stem
    p.unlink()


def test_agenci_z_jednej_paczki_nie_siegaja_do_siebie(tmp_path, wrogi):
    _, wyk, r, f = paczka(tmp_path, [zad(5, wrogi, tryb=t) for t in ("spi", "szpieg", "spi")], n=3)
    w = f.wykonanie("ex-00002")["wynik"]
    assert [d["kod_wyjscia"] for d in wyk] == [0, 0, 0] and w == {"werdykty": [], "udane": [], "prob": 17} and r["patrol"]["weta"] == []


@pytest.mark.parametrize("zmiana", [{"kod": 3}, {"zrodla": [{}, 1]}, {"zalozenia": None}, {"model": {"a": 1}}, *({k: ...} for k in DOBRY)])
def test_zly_ksztalt_wyniku_nie_gubi_zuzycia_ani_reszty_paczki(tmp_path, wrogi, zmiana):
    """Dawniej brak pola wychodził na jaw dopiero po rozliczeniu: wykonanie znikało z audytu, a kot dawał weto uczciwemu programowi."""
    t = json.dumps({k: v for k, v in {**DOBRY, **zmiana}.items() if v is not ...})
    w, wyk, r, _ = paczka(tmp_path, [zad(5, wrogi, tryb="nic"), zad(5, wrogi, tryb="surowo", tekst=t), zad(5, wrogi, tryb="nic")])
    assert [d["kod_wyjscia"] for d in wyk] == [0, -2, 0] and w[1][0] == "K-01" and r["patrol"]["weta"] == []
