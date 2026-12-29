"""Z3 na niezmienionej karcie projektu (pula 300 s, 120 s na program, budżet 300 s): trzy programy zużywają cały przydział."""
import sys
from wspolne import *
from federacja.rada import Federacja
wlacz_agenta(); kat = katalog()
with Federacja(kat / "stan") as f:
    for p in ("ax", "bx", "cx", "ofiara"):
        f.zarejestruj(manifest(p, {"*": [{"op": "zlec", "arg": {"zadanie": cpu(99, n)}} for n in (60, 58, 1, 1)]}, compute=300))
    r = f.runda()
    print(json.dumps({"stany": {p: (x["stan"], round(x["zuzyte"], 1)) for p, x in f.programy.items()}, "r": r["programy"], "pauza": [d["basis"] for d in wpisy(f, "decyzja") if d["decision"] == "PAUSE"], "dz": [(d["program_id"], d["compute"]) for d in wpisy(f, "dzierzawa")]}, ensure_ascii=False))
