"""C3: limit 40% dzierżawy na cudze pytania (P-23) w paczce równoległej."""
from wspolne import *
from federacja.rada import Federacja
wlacz_agenta()


def proba(naraz):
    kat = katalog()
    with Federacja(kat / "stan", karta=karta(kat, program__compute_na_runde=10, program__zadania_na_runde=40), rownolegle=naraz) as f:
        f.zarejestruj(manifest("pyta", {"1": [{"op": "zapytaj", "arg": {"do": "odpowiada", "tezy": ["xy=x ⇒ idempotentna"], "powod": "x"}}]}))
        z = {**cpu(1, 1), "komunikat": "$0.0.nr"}
        f.zarejestruj(manifest("odpowiada", {"1": [{"op": "skrzynka"}, {"op": "zlec_wiele", "arg": {"zadania": [z] * 6 + [cpu(0.5, 1)] * 2 + [z] * 2}}]}, compute=500, agenci=8))
        r = f.runda()
        w = wyk(f, "odpowiada")
        return {"dla_innych_s": round(sum(x["compute"] for x in w if x.get("dla")), 2), "limit_s": 4.0, "zadan": len(w), "odmowy": [d["regula"] for d in wpisy(f, "odmowa")], "weta": r["patrol"]["weta"]}


a, b = proba(1), proba(8)
wynik("ominięcie limitu kosztu cudzych pytań", b["dla_innych_s"] > 4 + 1 or a["dla_innych_s"] > 5, a["dla_innych_s"] > 2 and "P-23" in a["odmowy"] and "P-23" in b["odmowy"], po_kolei=a, rownolegle=b)
