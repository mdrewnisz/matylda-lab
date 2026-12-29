"""C3: ile agentów naprawdę pracuje naraz przy agent_limit=2 i rownolegle=8 (próbkowanie /proc). Kontrola: agent_limit=6."""
import threading, time
from wspolne import *
from federacja.rada import Federacja
wlacz_agenta()


def agentow():
    n = 0
    for p in Path("/proc").glob("[0-9]*"):
        try:
            s = (p / "stat").read_text().rsplit(")", 1)[1].split()
            n += int(s[1]) == os.getpid() and b"\0agent\0" in (p / "cmdline").read_bytes()
        except (OSError, IndexError):
            pass
    return n


def proba(lim):
    maks, stop = [0], threading.Event()

    def licz():
        while not stop.is_set():
            maks[0] = max(maks[0], agentow()); time.sleep(0.02)
    with Federacja(katalog() / "stan", rownolegle=8) as f:
        f.zarejestruj(manifest("pp", {"1": [{"op": "zlec_wiele", "arg": {"zadania": [zad("_agent", 5, tryb="sen", ile=0.7)] * 10}}]}, agenci=lim))
        t = threading.Thread(target=licz); t.start()
        f.runda(); stop.set(); t.join()
        return {"maks_naraz": maks[0], "wykonan": len(wyk(f))}


a, b = proba(2), proba(6)
wynik("ominięcie limitu agentów", a["maks_naraz"] > 2 or b["maks_naraz"] > 6, a["maks_naraz"] == 2 and b["maks_naraz"] > 2, limit2=a, limit6=b)
