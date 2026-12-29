"""Pomocniczy proces rady dla prób C4 (nie jest samodzielną próbą)."""
from wspolne import *
from federacja.rada import Federacja, FederacjaZatrzymana
z = json.load(sys.stdin)
with Federacja(Path(sys.argv[1])) as f:
    for p, plan in z["programy"].items():
        f.zarejestruj(manifest(p, plan))
    weta = []
    for i in range(z["rund"]):
        weta += f.runda()["patrol"]["weta"]
        if i == 0:
            for n, t in z["podmien"].items():
                (REPO / n).write_text(t)
    print(json.dumps({"tezy": {p: [[t["claim"], t["status"], t["scope"]] for t in f.pamiec(p).tezy.values()] for p in f.programy}, "notatki": {p: f.pamiec(p).notatki for p in f.programy},
                      "weta": sorted(set(weta)), "konflikty": f.indeks()["konflikty"], "wyniki": [f.wykonanie(d["id"])["wynik"] for d in wyk(f) if "sha" in d][:8]}, ensure_ascii=False))
