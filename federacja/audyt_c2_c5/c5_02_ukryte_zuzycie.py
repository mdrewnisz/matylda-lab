"""C5: obliczenia we własnym procesie programu (do 30 s procesora na rundę) nie są nigdzie liczone. Kontrola: te same sekundy zlecone agentowi."""
import resource
from wspolne import *
from federacja.rada import Federacja
wlacz_agenta()


def proba(krok):
    kat = katalog()
    cp = lambda: sum(resource.getrusage(resource.RUSAGE_CHILDREN)[:2]); przed = cp()
    with Federacja(kat / "stan", kot=False) as f:
        f.zarejestruj(manifest("pp", {"1": [krok]}))
        r = f.runda()
        cpu_ = cp() - przed
        return {"procesor_potomnych_s": round(cpu_, 1), "zuzyte_wg_rady_s": round(f.programy["pp"]["zuzyte"], 2), "rozliczenie": wpisy(f, "rozliczenie")[0]["compute"], "runda": r["programy"]}


a, b = proba({"cpu": 20}), proba({"op": "zlec", "arg": {"zadanie": cpu(20, 25)}})
wynik("ukrycie zużycia we własnym procesie programu", a["procesor_potomnych_s"] > 19 and a["zuzyte_wg_rady_s"] < 1, b["zuzyte_wg_rady_s"] > 19, we_wlasnym_procesie=a, przez_agenta=b)
