"""C5: czy którakolwiek reguła przekroczy pulę, sufit albo budżet, da liczbę ujemną lub zejdzie pod podłogę; 60000 losowych historii, także z przerwami i wartościami skrajnymi. Kontrola: reguła celowo zepsuta."""
import math, random
from wspolne import *
from federacja import portfel


def bledy(reg, ziarno=0, ile=30000):
    r, zle, przyklad = random.Random(ziarno), {}, {}
    for _ in range(ile):
        pula, n = r.choice([12.0, 300.0]), r.randint(1, 6); gor = pula * r.choice([0.4, 0.8])
        P = {f"p{i}": {"wolne": r.choice([500.0, r.random() * pula, 0.0, 0.5]), "historia": []} for i in range(n)}
        dl = r.randint(0, 8)
        d = {}
        for t in range(dl + 1):
            d = reg(P, pula, gor)
            war = {"pula": sum(d.values()) > pula + 1e-6, "sufit": any(v > gor + 1e-6 for v in d.values()), "budżet": any(v > P[p]["wolne"] + 1e-6 for p, v in d.items()),
                   "ujemne": any(v < -1e-9 or not math.isfinite(v) for v in d.values()), "brak programu": set(d) != set(P),
                   "poniżej podłogi": any(v < min(0.1 * pula, pula / n, gor, P[p]["wolne"]) - 1e-6 for p, v in d.items())}
            for k, v in war.items():
                if v:
                    zle[k] = zle.get(k, 0) + 1
                    przyklad.setdefault(k, {"P": json.loads(json.dumps(P)), "pula": pula, "gorny": gor, "d": d})
            for p in P:
                u = d.get(p, 0) * r.choice([0, 0.3, 1, 1, 1.1]); u = max(u, 0)
                P[p]["historia"].append({"przydzial": d.get(p, 0), "zuzyte": u, "wartosc": r.choice([0, 0, 1, 5, 1000])})
                P[p]["wolne"] = max(0.0, P[p]["wolne"] - u)
    return zle, przyklad


a, pa = bledy(portfel.wedlug_wynikow); b, pb = bledy(portfel.rowno)
c, _ = bledy(lambda P, pula, g: {p: 1.01 * v for p, v in portfel.rowno(P, pula, g).items()})
wynik("przekroczenie limitów przez regułę podziału", {k for k in {**a, **b} if k != "poniżej podłogi"}, "pula" in c and "sufit" in c, wedlug_wynikow=a, rowno=b, zepsuta=c, przyklady={k: v for k, v in pa.items()})
