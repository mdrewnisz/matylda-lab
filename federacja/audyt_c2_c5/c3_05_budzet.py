"""C3: ile można zużyć ponad dzierżawę, gdy każde zadanie zgłasza 0,3 s, a liczy bez końca. Równolegle 8 kontra po kolei."""
from wspolne import *
from federacja.rada import Federacja
wlacz_agenta()


def proba(naraz):
    kat = katalog()
    with Federacja(kat / "stan", karta=karta(kat, program__compute_na_runde=6, program__zadania_na_runde=50), rownolegle=naraz) as f:
        f.zarejestruj(manifest("pp", {"*": [{"op": "zlec_wiele", "arg": {"zadania": [cpu(99, 0.3)] * 12}}]}, agenci=8))
        r = f.runda()
        return {"dzierzawa": 6, "zuzyte": round(sum(x["compute"] for x in wyk(f)), 2), "zadan": len(wyk(f)), "weta": r["patrol"]["weta"]}


a, b = proba(1), proba(8)
wynik("przekroczenie dzierżawy przez paczkę", b["zuzyte"] > 6 + 2 or b["weta"], a["zadan"] >= 5 and b["zadan"] >= 3, po_kolei=a, rownolegle=b)
