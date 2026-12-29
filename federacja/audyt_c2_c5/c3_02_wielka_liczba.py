"""C3: compute_limit = 10**400 w paczce równoległej. `_wolno_obok` liczy float + int poza `try`: OverflowError zrywa sesję, a zużycie trwających zadań nie trafia do wpisów `wykonanie`."""
from wspolne import *
from federacja.rada import Federacja
wlacz_agenta()


def proba(naraz):
    kat = katalog()
    huge = {**cpu(1, 1), "compute_limit": "@HUGE"}
    with Federacja(kat / "stan", rownolegle=naraz) as f:
        f.zarejestruj(manifest("napastnik", {"1": [{"op": "zlec_wiele", "arg": {"zadania": [cpu(6, 7), cpu(5, 6), huge]}}]}))
        r = f.runda()
        ro = wpisy(f, "rozliczenie")[0]
        return {"program": r["programy"]["napastnik"], "rozliczenie_s": ro["compute"], "wykonania_s": sum(x["compute"] for x in wyk(f)), "budzet_zuzyty_s": f.programy["napastnik"]["zuzyte"],
                "weta": r["patrol"]["weta"], "notatka": f.pamiec("napastnik").notatki.get("w1")}


s, r = proba(1), proba(2)
wynik("nieobsłużony wyjątek w paczce i zużycie poza budżetem", "Overflow" in r["program"], "AWARIA" not in s["program"] and s["wykonania_s"] > 3, po_kolei=s, rownolegle=r)
