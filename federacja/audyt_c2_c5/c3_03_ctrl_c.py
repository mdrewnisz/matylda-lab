"""C3/wspólna droga zlecenia: operator przerywa rundę (SIGINT) w trakcie zadania uczciwego programu. Czy kot potem wetuje niewinnego? Kontrola: SIGKILL i brak przerwania."""
import signal, subprocess, sys, time
from wspolne import *
from federacja.rada import Federacja
naraz = 1
if len(sys.argv) > 1:
    wlacz_agenta()
    with Federacja(Path(sys.argv[1]) / "stan", rownolegle=int(sys.argv[2])) as f:
        if not f.programy:
            f.zarejestruj(manifest("uczciwy", {"1": [{"op": "zlec_wiele", "arg": {"zadania": [cpu(6, 8), cpu(6, 8)]}}], "*": [{"op": "zlec", "arg": {"zadanie": cpu(0.1, 2)}}]}))
        r = f.runda()
        print(json.dumps({"r": r["programy"], "w": r["patrol"]["weta"], "wszystkie_weta": [w["opis"] for w in f.weta()]}, ensure_ascii=False))
    sys.exit(0)


def proba(sygnal, naraz):
    kat = katalog()
    p = subprocess.Popen([sys.executable, __file__, str(kat), str(naraz)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    a = kat / "stan/audyt.jsonl"
    while not (a.exists() and '"typ":"dzierzawa"' in a.read_text()):
        time.sleep(0.05)
    time.sleep(3.5)
    if sygnal:
        p.send_signal(sygnal)
    p.communicate()
    o = []
    for _ in range(2):
        x = subprocess.run([sys.executable, __file__, str(kat), str(naraz)], capture_output=True, text=True)
        o.append(json.loads(x.stdout) if x.returncode == 0 else x.stderr.strip().splitlines()[-1])
    return o


w = {f"{n}, naraz {k}": proba(s, k) for n, s in (("bez", None), ("SIGKILL", signal.SIGKILL), ("SIGINT", signal.SIGINT)) for k in (1, 2)}
zle = lambda o: "KF-06" in json.dumps(o) or "nie zgadza się z wykonaniami" in json.dumps(o, ensure_ascii=False)
wynik("fałszywe weto na niewinny program po Ctrl-C", zle(w["SIGINT, naraz 1"]) or zle(w["SIGINT, naraz 2"]), not zle(w["bez, naraz 1"]) and not zle(w["SIGKILL, naraz 1"]), **w)
