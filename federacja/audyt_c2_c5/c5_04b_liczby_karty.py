"""Uzupełnienie c5_04: sama czysta reguła na liczbach prawdziwej karty, bez federacji (deterministyczne). Kontrola: zadania po 30 s nie wpadają w pułapkę."""
from wspolne import *
from federacja import portfel
def slad(zad, n=4):
    N = ["p%d" % i for i in range(n - 1)] + ["ofiara"]; h = {p: {"wolne": 500.0, "historia": []} for p in N}; s = []
    for r in range(12):
        d = portfel.wedlug_wynikow(h, 300.0, 120.0); s.append(round(d["ofiara"], 1))
        for p in h:
            u = d[p] if p != "ofiara" else zad * int(d[p] // zad)
            h[p]["historia"].append({"przydzial": d[p], "zuzyte": u, "wartosc": u * 0.1 if p != "ofiara" else (u * 0.5 if r >= 3 else 0)})
    return s
a, k, t = slad(60.0), slad(20.0), slad(60.0, 3)
wynik("zagłodzenie na liczbach prawdziwej karty (4 programy, zadania 60 s)", max(a[-6:]) < 60, k[-1] > 75, zadania_60s_4_programy=a, zadania_20s_4_programy=k, zadania_60s_3_programy=t)
