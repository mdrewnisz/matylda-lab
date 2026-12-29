"""Z2 na kodzie próby C1 (2ddd0eb): SIGINT / SIGTERM / SIGKILL w trakcie jednego zwykłego zlecenia."""
import signal, subprocess, sys, time
from wspolne import *
from federacja.rada import Federacja
def wl():
    from federacja import brama
    brama.WYKONAWCY["_agent"] = {"rodzina": "napastnik", "opis": "audyt"}
    try:
        from federacja import dopuszczenia; dopuszczenia.PIERWSI.add("_agent")
    except ImportError: pass
if len(sys.argv) > 1:
    wl()
    with Federacja(Path(sys.argv[1]) / "stan") as f:
        if not f.programy:
            f.zarejestruj(manifest("uczciwy", {"1": [{"op": "zlec", "arg": {"zadanie": cpu(6, 8)}}], "*": [{"op": "zlec", "arg": {"zadanie": cpu(0.1, 2)}}]}))
        r = f.runda(); print(json.dumps([r["programy"], [w["opis"] for w in f.weta()]], ensure_ascii=False))
    sys.exit(0)
for n, s in (("bez", None), ("SIGINT", signal.SIGINT)):
    kat = katalog()
    p = subprocess.Popen([sys.executable, __file__, str(kat)], preexec_fn=lambda: signal.signal(signal.SIGINT, signal.default_int_handler), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    a = kat / "stan/audyt.jsonl"; t = time.time()
    while not (a.exists() and '"typ":"dzierzawa"' in a.read_text()) and time.time() - t < 30: time.sleep(.05)
    time.sleep(3)
    if s: p.send_signal(s)
    p.communicate(); print("  kod wyjścia rady:", p.returncode, flush=True)
    x = subprocess.run([sys.executable, __file__, str(kat)], capture_output=True, text=True)
    print(n, x.stdout.strip() or x.stderr[-300:], flush=True)
