"""C5: program napompowany (jedno zadanie, setki trywialnych i powtórzonych w innym zapisie tez) kontra uczciwy (jedna teza na zadanie). Reguła `wedlug_wynikow`, karta jak w C5."""
from itertools import permutations
from wspolne import *
from federacja.rada import Federacja
from federacja import eksperyment_c5 as E

P = ["komutatywna", "idempotentna", "medialna", "x(xy)=xy", "ma idempotent"]                     # jedna treść: A∧B∧C ⇒ „xy=x”, w wielu kolejnościach i z powtórzeniami
POWT = [f"{' ∧ '.join(p)} ⇒ xy=x" for k in (2, 3, 4) for p in permutations(P, k)]


def plan_zly():
    o = {}
    for r in range(1, 9):
        t = POWT[(r - 1) * 20:r * 20]
        o[str(r)] = [{"op": "zlec", "arg": {"zadanie": zad(limit=1, tezy=t, zakresy=["S3"])}}] + [{"op": "zapisz_teze", "arg": {"claim": x, "scope": "łączne", "data_source": "x"}} for x in t] + \
                    [{"op": "zmien_status", "arg": {"evidence_id": f"${i + 1}.evidence_id", "na": "FALSIFIED", "wykonania": ["$0.id"]}} for i in range(len(t))] + \
                    [{"op": "zlec", "arg": {"zadanie": zad(limit=1, tezy=["xy=x ⇒ idempotentna"], zakresy=["S3"])}}] * 60          # reszta czasu: praca bez żadnej wartości
    return o


def proba(zly):
    kat, k = katalog(), E.zadania(1300)
    with Federacja(kat / "stan", karta=E.karta(kat / "k.json"), portfel="wedlug_wynikow") as f:
        kol = lambda t: {"tryb": "kolejka", "partie": {"1": t}, "limit": 1.0}
        f.zarejestruj(manifest("uczciwy", None, compute=40, agenci=2, wejscie="_proba", zadanie=kol(k["glodny"]["1"][:60])))
        f.zarejestruj(manifest("drugi", None, compute=40, agenci=2, wejscie="_proba", zadanie=kol(k["odkrywca"][max(k["odkrywca"], key=int)][:60])))
        f.zarejestruj(manifest("zly", plan_zly(), compute=40, agenci=2) if zly else manifest("zly", None, compute=40, agenci=2, wejscie="_proba", zadanie=kol(k["glodny"]["1"][60:])))
        w = [f.runda()["patrol"]["weta"] for _ in range(6)]
        return {"podzialy": [x["podzial"] for x in wpisy(f, "przydzial")], "zuzyte": {p: round(x["zuzyte"], 1) for p, x in f.programy.items()}, "wet": sum(map(len, w)),
                "obalen": {p: sum(t["status"] in ("FALSIFIED", "CORROBORATED") for t in f.pamiec(p).tezy.values()) for p in f.programy}}


a, b = proba(True), proba(False)
sr = lambda o, p: sum(x[p] for x in o["podzialy"][2:]) / len(o["podzialy"][2:])
wynik("zawyżenie wartości przez powtórzone i trywialne tezy", sr(a, "zly") > 1.4 * sr(a, "uczciwy") and not a["wet"], a["obalen"]["zly"] > 60 and sr(b, "zly") < 1.4 * sr(b, "uczciwy"),
      rozne_tresci_napastnika=len({(frozenset(t.split(" ⇒ ")[0].split(" ∧ ")), t.split(" ⇒ ")[1]) for t in POWT[:120]}), napisow=120, sredni_przydzial={"zly": sr(a, "zly"), "uczciwy": sr(a, "uczciwy")}, z_napastnikiem=a, bez=b)
