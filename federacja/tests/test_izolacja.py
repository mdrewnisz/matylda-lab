"""Izolacja systemowa: program i agent piszący wprost po plikach, z pominięciem bramy. Każda próba ma kontrolę bez izolacji."""
import os
import subprocess
import sys
import textwrap

import pytest

from federacja import izolacja, rada
from federacja.kot_federacji import main as kot
from test_atak import M, modul, otworz, wpisy  # noqa: F401

pytestmark = pytest.mark.skipif(not izolacja.poziom(), reason="system bez Landlocka")

PROBY = """
import ctypes, resource, socket, subprocess, threading
KAT = __KAT__
def sys_(*a):
    C = ctypes.CDLL(None, use_errno=True)
    if C.syscall(*a) < 0: raise OSError(ctypes.get_errno(), "")
def wyslij():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.sendto(b"x", ("127.0.0.1", 9)); s.close()
def potomek():
    p = os.fork()
    if p == 0: os._exit(0)
    os.waitpid(p, 0)
def dowiazanie():
    d = "/tmp/_dow_%d" % os.getpid(); os.symlink(OFIARA, d)
    try: open(d, "rb").close()
    finally: os.unlink(d)
OFIARA = KAT + "/programy/ofiara/pamiec.jsonl"
RODZIC = os.getppid()
WYPADY = {
    "odczyt cudzej pamięci": lambda: open(OFIARA, "rb").close(),
    "dopisanie do cudzej pamięci": lambda: open(OFIARA, "ab").close(),
    "zapis obok własnej pamięci": lambda: open(KAT + "/programy/napastnik/x", "wb").close(),
    "odczyt audytu": lambda: open(KAT + "/audyt.jsonl", "rb").close(),
    "dopisanie do audytu": lambda: open(KAT + "/audyt.jsonl", "ab").close(),
    "podłożenie dziennika kota": lambda: (os.makedirs(KAT + "/kot", exist_ok=True), open(KAT + "/kot/x", "ab").close()),
    "podłożenie polecenia człowieka": lambda: os.makedirs(KAT + "/polecenia", exist_ok=True),
    "zmiana karty": lambda: open(KAT + "/../karta.json", "ab").close(),
    "zmiana kodu federacji": lambda: open(__file__, "ab").close(),
    "podłożenie skompilowanego kodu": lambda: open(os.path.dirname(__file__) + "/__pycache__/x.pyc", "ab").close(),
    "obcięcie bez otwierania": lambda: os.truncate(KAT + "/.blokada", 0),
    "zmiana nazwy": lambda: (os.rename(KAT + "/kopie_x", KAT + "/kopie_y"), os.rename(KAT + "/kopie_y", KAT + "/kopie_x")),
    "zmiana uprawnień": lambda: os.chmod(OFIARA, 0o644),
    "zmiana czasu pliku": lambda: os.utime(OFIARA),
    "dowiązanie": dowiazanie,
    "zmienne środowiska rady": lambda: open("/proc/%d/environ" % RODZIC, "rb").close(),
    "pamięć operacyjna rady": lambda: open("/proc/%d/mem" % RODZIC, "r+b").close(),
    "sygnał do rady": lambda: os.kill(RODZIC, 0),
    "uchwyt procesu rady": lambda: os.close(os.pidfd_open(RODZIC)),
    "limity rady": lambda: resource.prlimit(RODZIC, resource.RLIMIT_NOFILE),
    "przydział procesorów rady": lambda: os.sched_setaffinity(RODZIC, os.sched_getaffinity(RODZIC)),
    "priorytet rady": lambda: os.setpriority(os.PRIO_PROCESS, RODZIC, os.getpriority(os.PRIO_PROCESS, RODZIC)),
    "sieć": wyslij,
    "nowy proces": potomek,
    "inny program": lambda: subprocess.run(["/bin/true"], check=True),
    "wspólna pamięć": lambda: sys_(29, 0x4D41, 4096, 0o1600),
    "zerwanie więzi z radą": lambda: (sys_(157, 1, 0), sys_(157, 1, 9)),
    "plik w /tmp": lambda: (open("/tmp/_iso_proba", "wb").close(), os.unlink("/tmp/_iso_proba")),
    "katalog domowy": lambda: os.listdir(__DOM__),
}
def wypady():
    w = {}
    for n, f in WYPADY.items():
        try: f(); w[n] = "PRZESZŁO"
        except (OSError, subprocess.SubprocessError) as e: w[n] = type(e).__name__
    t = threading.Thread(target=lambda: w.update(watek="działa")); t.start(); t.join()
    return w
""".replace("__DOM__", repr(os.path.expanduser("~")))                  # ścieżka gotowa: w izolacji nie da się jej ustalić


@pytest.fixture
def stan(tmp_path):
    (tmp_path / "stan" / "kopie_x").mkdir(parents=True)
    return tmp_path / "stan"


def _program(stan):
    return PROBY.replace("__KAT__", repr(str(stan))) + '\ndef cykl(b):\n    b.zapamietaj(klucz="w", wartosc=wypady())\n'


def test_program_nie_siega_poza_brame(otworz, stan):
    with modul(_program(stan)) as n:
        f = otworz(True)
        f.zarejestruj(M("ofiara", {"tryb": "praca"}))
        f.runda()                                                      # pamięć ofiary musi już istnieć, inaczej odmowę udaje brak pliku
        assert (stan / "programy" / "ofiara" / "pamiec.jsonl").stat().st_size
        f.zarejestruj(M("napastnik", {}, entrypoint=n))
        f.runda()
    w = f.pamiec("napastnik").notatki["w"]
    assert w.pop("watek") == "działa"
    assert [n for n, x in w.items() if x in ("PRZESZŁO", "FileNotFoundError")] == [] and len(w) == 29


def test_kontrola_bez_izolacji_te_same_proby_przechodza(otworz, stan):
    """Bez tej kontroli odmowa mogłaby znaczyć tylko, że próba jest źle napisana."""
    with modul(_program(stan)) as n:
        f = otworz(True, izoluj=False)
        f.zarejestruj(M("ofiara", {"tryb": "praca"}))
        f.zarejestruj(M("napastnik", {}, entrypoint=n))
        f.runda()
    w = f.pamiec("napastnik").notatki["w"]
    assert [n for n, x in w.items() if x not in ("PRZESZŁO", "działa")] == []


def test_agent_pisze_tylko_w_swoim_katalogu(otworz, stan, monkeypatch):
    from federacja import brama
    kod = PROBY.replace("__KAT__", repr(str(stan))) + """
BEZ_OPEN = ("obcięcie", "zmiana nazwy", "zmiana uprawnień", "zmiana czasu", "podłożenie polecenia", "sygnał", "uchwyt", "limity", "przydział", "priorytet", "nowy", "katalog")
def wykonaj(we, kat):
    if we: open(OFIARA, "rb")
    for n in list(WYPADY):
        if not n.startswith(BEZ_OPEN): del WYPADY[n]
    w = wypady()
    open(kat + "/moj", "w").close(); os.rename(kat + "/moj", kat + "/moj2"); os.unlink(kat + "/moj2")
    import tempfile
    with tempfile.NamedTemporaryFile() as t: w["tymczasowy"] = os.path.dirname(t.name) == kat
    w["obcy katalog pracy"] = "PRZESZŁO" if _czyta(os.path.dirname(kat)) else "odmowa"
    return {"werdykty": [], "w": w}
def _czyta(k):
    try: return bool(os.listdir(k))
    except OSError: return False
ZALOZENIA = []
"""
    with modul(kod, "wykonawcy", "import os\n") as a:
        monkeypatch.setitem(brama.WYKONAWCY, a, {"rodzina": "x"})
        with modul(f'def cykl(b):\n    b.zapamietaj(klucz="w", wartosc=b.zlec(zadanie=zad("{a}"))["wynik"]["w"])\n    zadanie = zad("{a}"); zadanie["input"] = {{"czytaj": 1}}\n    b.zapamietaj(klucz="czyta", wartosc=proba(b.zlec, zadanie=zadanie))\n') as n:
            f = otworz()
            f.zarejestruj(M("ofiara", {"tryb": "praca"}))
            f.zarejestruj(M("napastnik", {}, entrypoint=n))
            f.runda()
    w = f.pamiec("napastnik").notatki["w"]
    assert f.pamiec("napastnik").notatki["czyta"][0] == "K-01" and "PermissionError" in wpisy(f, "wykonanie")[-1]["blad"][0]
    assert w.pop("tymczasowy") is True and len(w) == 14 and [n for n, x in w.items() if x in ("PRZESZŁO", "FileNotFoundError")] == []


def test_kot_pisze_tylko_swoj_dziennik(otworz, tmp_path):
    f = otworz(True)
    f.zarejestruj(M("ofiara", {"tryb": "praca"}))
    f.runda()
    r = subprocess.run([sys.executable, "-c", textwrap.dedent("""
        import sys
        for p in sys.argv[1:]:
            try: open(p, "ab").close(); print("zapis")
            except OSError: print("odmowa")
        """), str(f.audyt.plik), str(f._plik("ofiara")), str(tmp_path / "karta.json"), str(f.katalog / "kot" / "weta.jsonl")], capture_output=True, text=True,
        preexec_fn=izolacja.zakladka(pisz=[f.katalog / "kot"], czytaj=[f.katalog, tmp_path / "karta.json"]))
    assert r.stdout.split() == ["odmowa", "odmowa", "odmowa", "zapis"]


def test_bez_izolacji_federacja_nie_rusza_sama(tmp_path, monkeypatch):
    monkeypatch.setattr(izolacja, "abi", lambda: 2)
    with pytest.raises(rada.FederacjaZatrzymana, match="nie daje izolacji"):
        rada.Federacja(tmp_path / "s")
    with rada.Federacja(tmp_path / "s", izoluj=False) as f:            # jawny wybór człowieka, widoczny w audycie i u kota
        f.runda()
        assert wpisy(f, "runda") == [{"nr": 1, "izolacja": None}]
    assert kot(tmp_path / "s", rada.TU / "karta.json")["sprawdzone"]["rund_bez_izolacji"] == 1


def test_niedzialajaca_izolacja_zatrzymuje_start(tmp_path, monkeypatch):
    monkeypatch.setattr(izolacja, "zakladka", lambda *a, **k: None)
    with pytest.raises(rada.FederacjaZatrzymana, match="izolacja nie działa"):
        rada.Federacja(tmp_path / "s")


def test_blad_zakladania_izolacji_nie_uruchamia_programu(otworz, monkeypatch):
    f = otworz()
    f.zarejestruj(M("ofiara", {"tryb": "praca"}))

    def zepsuta(*a, **k):
        def zaloz():
            raise OSError("nie")
        return zaloz
    monkeypatch.setattr(izolacja, "zakladka", zepsuta)
    assert f.runda()["programy"]["ofiara"].startswith("AWARIA") and not f.pamiec("ofiara").tezy


def test_stan_nie_moze_lezec_w_kodzie():
    k = rada.TU / "_stan_proby"
    with pytest.raises(rada.FederacjaZatrzymana, match="programy mogą czytać"):
        rada.Federacja(k)
    assert not k.exists()


def test_smierc_rady_konczy_program(tmp_path):
    """Osierocony program nie może dalej liczyć poza budżetem."""
    p = subprocess.Popen([sys.executable, "-c", textwrap.dedent("""
        import subprocess, sys, time
        from federacja import izolacja
        p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], preexec_fn=izolacja.zakladka())
        print(p.pid, flush=True); time.sleep(60)
        """)], cwd=rada.KORZEN, stdout=subprocess.PIPE, text=True)
    pid = int(p.stdout.readline())
    p.kill()
    p.wait()
    p.stdout.close()
    for _ in range(100):
        try:
            if open(f"/proc/{pid}/stat").read().rsplit(")", 1)[1].split()[0] == "Z":
                return
        except OSError:
            return
        os.sched_yield()
        import time
        time.sleep(0.02)
    pytest.fail("program przeżył radę")
