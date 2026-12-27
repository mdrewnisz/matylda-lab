"""Próba długiej pracy: wiele rund z zabijaniem procesu w losowej chwili i psuciem pamięci. Mierzy, co rośnie i czy federacja sama wraca.

    python -m federacja.proba_dluga KATALOG KARTA RUNDY ZIARNO [prawdziwe]

Bez `prawdziwe` pracują trzy tanie programy próbne, więc rund może być kilkaset. Karta próby może mieć większy budżet niż karta federacji.
Każda runda to osobny proces, tak jak w codziennej pracy. Stan jest kotwiczony w lokalnym rejestrze git.
"""
from __future__ import annotations

import json
import random
import signal
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

KORZEN = Path(__file__).resolve().parent.parent
RUNDA = """
import json, sys
from federacja import rada, rejestr
from federacja.__main__ import start
from federacja.proba import manifest_probny
kat, karta, rej, prawdziwe = sys.argv[1:]
with rada.Federacja(kat, karta=karta, rejestr=rejestr.Rejestr(rej)) as f:
    if prawdziwe == "1":
        start(f)
    else:
        for i in range(3):
            if f"p{i}" not in f.programy:
                f.zarejestruj(manifest_probny(f"p{i}", {"tryb": "dlugo"}, budget={"compute": 5000, "tokens": 0, "agent_limit": 2}))
    r = f.runda()
    print(json.dumps({"runda": r["runda"], "zdrowie": r["zdrowie"], "weta": r["patrol"]["weta"], "programy": r["programy"], "sekundy": r["sekundy"],
                      "praca": [x["dane"]["awaria"] for x in f.audyt.wpisy if x["typ"] == "rozliczenie" and x["dane"]["runda"] == r["runda"]],
                      "patrol": next(x["dane"].get("sekundy") for x in reversed(f.audyt.wpisy) if x["typ"] == "patrol"), "wpisow": len(f.audyt.wpisy)}))
"""


def _git(*a):
    subprocess.run(["git", "-c", "user.name=p", "-c", "user.email=p@localhost", *map(str, a)], check=True, capture_output=True)


def proba(kat, karta, rundy, ziarno, prawdziwe="0") -> dict:
    kat, los = Path(kat), random.Random(int(ziarno))
    kat.mkdir(parents=True)
    rej, stan = kat / "rejestr.git", kat / "stan"
    _git("init", "-q", "--bare", "-b", "main", rej)
    _git("clone", "-q", rej, kat / "r")
    _git("-C", kat / "r", "commit", "-q", "--allow-empty", "-m", "start")
    _git("-C", kat / "r", "push", "-q", "origin", "HEAD:main")
    wyn, zdarzenia, bledy, sredni = [], Counter(), [], 5.0
    while len(wyn) < int(rundy) and len(bledy) < 5:
        if wyn and los.random() < 0.05:                                # uszkodzenie pamięci jednego programu między rundami
            p = los.choice(sorted((stan / "programy").glob("*/pamiec.jsonl")))
            p.write_bytes(p.read_bytes()[:-los.randint(1, 200)])
            zdarzenia["zepsuta pamięć"] += 1
        t0 = time.monotonic()
        p = subprocess.Popen([sys.executable, "-c", RUNDA, str(stan), str(karta), str(rej), "1" if prawdziwe != "0" else "0"], cwd=KORZEN,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            wy, err = p.communicate(timeout=los.uniform(0, sredni) if los.random() < 0.2 else 600)
        except subprocess.TimeoutExpired:
            p.send_signal(signal.SIGKILL)
            p.communicate()
            zdarzenia["zabity proces"] += 1
            continue
        if p.returncode:
            bledy.append({"po_rundzie": wyn[-1]["runda"] if wyn else 0, "blad": err.strip().splitlines()[-1][:400]})
            continue
        sredni = 0.8 * sredni + 0.2 * (time.monotonic() - t0)
        wyn.append(json.loads(wy))
    if not wyn:
        return {"rund": 0, "zdarzenia": dict(zdarzenia), "zatrzymania": bledy}
    st = Counter(w["zdrowie"]["przed"] for w in wyn)
    cz = lambda k, w: round(sum(x[k] for x in w) / len(w), 2)          # noqa: E731
    n = max(1, len(wyn) // 5)
    return {"rund": len(wyn), "rund_z_praca": sum(bool(w["praca"]) for w in wyn),        # wstrzymane programy robią rundy puste: takie niczego nie sprawdzają
            "awarie_programow": dict(Counter(a[:200] for w in wyn for a in w["praca"] if a)), "zdarzenia": dict(zdarzenia), "zatrzymania": bledy, "rund_z_wetem": sum(bool(w["weta"]) for w in wyn),
            "weta": sorted({v for w in wyn for v in w["weta"]})[:10], "stan_przed_runda": dict(st), "ostatni_stan": wyn[-1]["zdrowie"]["po"],
            "sekundy_rundy": {"pierwsza_piata": cz("sekundy", wyn[:n]), "ostatnia_piata": cz("sekundy", wyn[-n:])},
            "sekundy_patrolu": {"pierwsza_piata": cz("patrol", wyn[:n]), "ostatnia_piata": cz("patrol", wyn[-n:])},
            "wpisow_audytu": wyn[-1]["wpisow"], "stan_mb": round(sum(p.stat().st_size for p in stan.rglob("*") if p.is_file()) / 1e6, 1),
            "ostatnia_runda": wyn[-1]["programy"]}


if __name__ == "__main__":
    t = time.monotonic()
    print(json.dumps({**proba(*sys.argv[1:]), "czas_s": round(time.monotonic() - t, 1)}, ensure_ascii=False, indent=1))
