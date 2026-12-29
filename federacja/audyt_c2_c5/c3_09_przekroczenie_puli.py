"""Wspólna droga zlecenia: zadanie z ułamkowym limitem może zużyć pełną sekundę (ceil). Każdy program mieści się w tolerancji kota (+2 s), ale suma sześciu już nie: weto na całą federację.
Budżety zmniejszone proporcjonalnie, reguły karty te same (6 programów, budżety sumują się do puli)."""
from wspolne import *
from federacja.rada import Federacja, FederacjaZatrzymana
wlacz_agenta()


def proba(limity, compute_agenta):
    kat = katalog()
    with Federacja(kat / "stan", karta=karta(kat, federacja__compute=6.6, federacja__runda_compute=300)) as f:
        for i in range(6):
            assert f.zarejestruj(manifest(f"p{i}", {"*": [{"op": "zlec", "arg": {"zadanie": cpu(compute_agenta, l)}} for l in limity]}, compute=1.1))
        r = f.runda()
        o = {"zuzyte": {p: round(x["zuzyte"], 2) for p, x in f.programy.items()}, "suma": round(sum(x["zuzyte"] for x in f.programy.values()), 2), "pula": 6.6, "weta": r["patrol"]["weta"]}
        try:
            f.runda(); o["nastepna_runda"] = "ruszyła"
        except FederacjaZatrzymana as e:
            o["nastepna_runda"] = str(e)
        return o


zle, dobre = proba([0.1, 0.05], 99), proba([0.1, 0.05], 0.01)
wynik("programy w granicach zgód polityki zatrzymują całą federację", any("[federacja]" in w for w in zle["weta"]), dobre["nastepna_runda"] == "ruszyła" or not dobre["weta"], liczace_do_konca=zle, krotkie=dobre)
