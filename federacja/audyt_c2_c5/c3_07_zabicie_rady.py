"""C3: SIGKILL rady w połowie paczki. Czy agenci giną, stan daje się otworzyć, a ile zużycia ginie. Drugi przebieg: co rundę zabicie = praca bez budżetu."""
import signal, subprocess, sys, time
from wspolne import *
from federacja.rada import Federacja
if len(sys.argv) > 1:
    wlacz_agenta()
    with Federacja(Path(sys.argv[1]) / "stan", rownolegle=4) as f:
        if not f.programy:
            f.zarejestruj(manifest("pp", {"1": [{"op": "zlec_wiele", "arg": {"zadania": [cpu(8, 9)] + [cpu(0.5, 2)] * 5}}], "*": [{"op": "zlec", "arg": {"zadanie": cpu(0.1, 2)}}]}, agenci=8))
        r = f.runda()
        print(json.dumps({"r": r["programy"], "w": r["patrol"]["weta"], "wyk": [x["compute"] for x in wyk(f)], "zuzyte": f.programy["pp"]["zuzyte"]}, ensure_ascii=False))
    sys.exit(0)
kat = katalog()
p = subprocess.Popen([sys.executable, __file__, str(kat)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
a = kat / "stan/audyt.jsonl"
while not (a.exists() and '"typ":"dzierzawa"' in a.read_text()):
    time.sleep(0.05)
time.sleep(5)
znak = str(kat).encode()
def zyje():
    n = []
    for q in Path("/proc").glob("[0-9]*"):
        try:
            if q.name != str(p.pid) and b"\0agent\0" in (c := (q / "cmdline").read_bytes()) and znak in c: n.append(int(q.name))
        except OSError: pass
    return n
przed = zyje(); zapisanych = a.read_text().count('"typ":"wykonanie"')
p.send_signal(signal.SIGKILL); p.wait(); time.sleep(1)
po = zyje()
o = [subprocess.run([sys.executable, __file__, str(kat)], capture_output=True, text=True) for _ in range(2)]
o = [json.loads(x.stdout) if not x.returncode else x.stderr[-300:] for x in o]
wynik("niespójny stan albo osieroceni agenci po zabiciu rady", po or any(isinstance(x, str) or x["w"] for x in o), bool(przed), agentow_przed=len(przed), agentow_po=len(po), zapisanych_wykonan_przed_zabiciem=zapisanych,
      zakonczonych_ale_niezapisanych="5 zadań po 0,5 s czekało na pierwsze" if zapisanych == 0 else "", potem=o)
