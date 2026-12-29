"""Domyślna rada (bez portfela): programy z początku rejestru zużywają pulę rundy, a ostatni zostaje WSTRZYMANY z powodem „wyczerpany budżet”, choć nie zużył nic. Wznawia go tylko człowiek."""
from wspolne import *
from federacja.rada import Federacja
wlacz_agenta()


def proba(pula, **kw):
    kat = katalog()                                                    # proporcje karty: pula rundy 300, 120 na program → 6 i 2,4
    with Federacja(kat / "stan", karta=karta(kat, federacja__runda_compute=pula, program__compute_na_runde=2.4), **kw) as f:
        for p in ("a", "b", "c", "ofiara"):
            f.zarejestruj(manifest(f"{p}x", {"*": [{"op": "zlec", "arg": {"zadanie": cpu(99, 1)}}] * 3}))
        for _ in range(2):
            r = f.runda()
        return {"stan": f.programy["ofiarax"]["stan"], "zuzyte": f.programy["ofiarax"]["zuzyte"], "budzet": 100, "runda2": r["programy"],
                "powod": [d["basis"] for d in wpisy(f, "decyzja") if d["decision"] == "PAUSE"]}


a, b, c = proba(6), proba(12), proba(6, portfel="rowno")
wynik("trwałe zagłodzenie ostatniego programu przez kolejność", a["stan"] == "PAUSED" and a["zuzyte"] == 0, b["stan"] == "ACTIVE" and b["zuzyte"] > 0, pula6=a, pula12=b, portfel_rowno_pula6=c)
