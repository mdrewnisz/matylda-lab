"""C5: podłoga 10% puli bywa mniejsza niż limit jednego zadania programu. Ofiara, która spóźniła się z wynikami, nie może już ruszyć żadnego zadania, więc nigdy nic nie ustali.
Karta C5: pula 12, podłoga 1,2 s; zadania ofiary po 2 s. Odpowiednik w karcie właściwej: podłoga 30 s, zadania do 60 s (karta na nie pozwala)."""
from wspolne import *
from federacja.rada import Federacja
from federacja import eksperyment_c5 as E, portfel

T = E.zadania(1302)
NOWE = T["odkrywca"][max(T["odkrywca"], key=int)]


def proba(regula):
    kat = katalog()
    with Federacja(kat / "stan", karta=E.karta(kat / "k.json"), portfel=regula) as f:
        kol = lambda partie, lim: {"tryb": "kolejka", "partie": partie, "limit": lim}
        f.zarejestruj(manifest("dobry", None, compute=40, agenci=2, wejscie="_proba", zadanie=kol({"1": T["glodny"]["1"][:50]}, 1.0)))
        f.zarejestruj(manifest("drugi", None, compute=40, agenci=2, wejscie="_proba", zadanie=kol({"1": T["glodny"]["1"][50:]}, 1.0)))
        f.zarejestruj(manifest("ofiara", None, compute=40, agenci=2, wejscie="_proba", zadanie=kol({"1": NOWE[:1], "4": NOWE[1:60]}, 2.0)))        # od rundy 4 ma mnóstwo dobrej pracy
        for _ in range(8):
            f.runda()
        wr = {}
        nr = 0
        for x in f.audyt.wpisy:
            nr = x["dane"]["nr"] if x["typ"] == "runda" else nr
            if x["typ"] == "wykonanie" and x["dane"]["program"] == "ofiara":
                wr[nr] = wr.get(nr, 0) + 1
        return {"przydzial_ofiary": [round(x["podzial"]["ofiara"], 2) for x in wpisy(f, "przydzial")], "zadan_ofiary_w_rundach": wr, "tez_ofiary": sum(t["status"] in ("FALSIFIED", "CORROBORATED") for t in f.pamiec("ofiara").tezy.values()),
                "odmowy_P19": sum(d["regula"] == "P-19" and d["program"] == "ofiara" for d in wpisy(f, "odmowa"))}


# ta sama reguła na liczbach prawdziwej karty: 4 programy, pula 300, sufit 120 (równy podział = 75 s), ofiara umie używać tylko zadań po 60 s
h = {p: {"wolne": 500.0, "historia": []} for p in ("a", "b", "c", "ofiara")}
slad = []
for r in range(12):
    d = portfel.wedlug_wynikow(h, 300.0, 120.0); slad.append(round(d["ofiara"], 1))
    for p in h:
        u = d[p] if p != "ofiara" else 60.0 * int(d[p] // 60)
        w = u * 0.1 if p != "ofiara" else (u * 0.5 if r >= 3 else 0)      # od rundy 4 ofiara byłaby 5 razy lepsza
        h[p]["historia"].append({"przydzial": d[p], "zuzyte": u, "wartosc": w})
        h[p]["wolne"] = 500.0                                          # budżet programu nie jest tu badany
a, b = proba("wedlug_wynikow"), proba("rowno")
wynik("trwałe zagłodzenie programu z większymi zadaniami", a["tez_ofiary"] < b["tez_ofiary"] / 3 and max(a["przydzial_ofiary"][-3:]) < 2, b["tez_ofiary"] > 5, adaptacyjna=a, rowna=b, liczby_karty_przydzial_ofiary=slad)
