"""C3: `zlec_wiele` przy agent_limit=0. Schemat manifestu dopuszcza 0 (tak ma manifest `lmm`). Domyślna federacja (rownolegle=1)."""
import subprocess, sys, time
from wspolne import *
if len(sys.argv) > 1:
    from federacja.rada import Federacja
    kat, agenci, op = Path(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    z = zad(tezy=["xy=x ⇒ idempotentna"], zakresy=["S3"])
    plan = {"*": [{"op": "zlec_wiele", "arg": {"zadania": [z]}} if op == "wiele" else {"op": "zlec", "arg": {"zadanie": z}}]}
    with Federacja(kat / "stan") as f:
        f.zarejestruj(manifest("napastnik", plan, agenci=agenci)); f.zarejestruj(manifest("ofiara", {"*": [{"op": "zlec", "arg": {"zadanie": z}}]}))
        print(json.dumps(f.runda()["programy"], ensure_ascii=False), f.pamiec("napastnik").notatki, len(wyk(f, "ofiara")), flush=True)
    sys.exit(0)


def proba(agenci, op, termin, stop=False):
    kat = katalog(); t = time.monotonic()
    p = subprocess.Popen([sys.executable, __file__, str(kat), str(agenci), op], stdout=subprocess.PIPE, text=True)
    if stop:
        time.sleep(12)
        from federacja.rada import zatrzymaj
        zatrzymaj(kat / "stan", "federacja", "audyt", "audytor", "test")
    try:
        o, _ = p.communicate(timeout=termin)
        return {"koniec": True, "s": round(time.monotonic() - t, 1), "wyjscie": o.strip()}
    except subprocess.TimeoutExpired:
        u = open(f"/proc/{p.pid}/stat").read().split()
        s = (int(u[13]) + int(u[14])) / os.sysconf("SC_CLK_TCK")
        p.kill(); p.wait()
        return {"koniec": False, "czekano_s": termin + (12 if stop else 0), "cpu_rady_s": s}


a, b, c = proba(1, "wiele", 60), proba(0, "zlec", 60), proba(0, "wiele", 30, stop=True)
wynik("zawieszenie rady przez paczkę programu bez agentów", not c["koniec"], a["koniec"] and b["koniec"] and "P-20" in b["wyjscie"], agent_1_paczka=a, agent_0_zlec=b, agent_0_paczka_i_STOP=c)
