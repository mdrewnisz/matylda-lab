"""C3: czy kolejność wyników, numery wykonań i odmowy są takie same przy losowych czasach trwania i wadliwych zadaniach (własne porównanie, 3 ziarna)."""
import random
from wspolne import *
from federacja.rada import Federacja
wlacz_agenta()


def proba(ziarno, naraz):
    r = random.Random(ziarno); Z = []
    for i in range(12):
        k = r.random()
        Z.append(zad("_agent", 5, tryb="sen", ile=round(r.random(), 2), tezy=[f"z{i}"]) if k < .6 else {"executor": "x"} if k < .7 else zad("nieznany", 1) if k < .8 else
                 cpu(3, 1) if k < .9 else zad("_agent", 100, tryb="cpu", ile=0))
    with Federacja(katalog() / "stan", rownolegle=naraz) as f:
        f.zarejestruj(manifest("pp", {"1": [{"op": "zlec_wiele", "arg": {"zadania": Z}}]}, agenci=8))
        w = f.runda()
        return {"odp": f.pamiec("pp").notatki["w1"][0], "tresc": [f.wykonanie(x["id"])["wejscie"] if "sha" in x else x["kod_wyjscia"] for x in wyk(f)],
                "audyt": [(x["typ"], x["dane"].get("id"), x["dane"].get("regula")) for x in f.audyt.wpisy if x["typ"] in ("wykonanie", "odmowa", "odrzucone")], "weta": w["patrol"]["weta"], "s": w["sekundy"]}


roz, s = [], []
for z in (1, 2, 3):
    a, b = proba(z, 1), proba(z, 6); s.append((a.pop("s"), b.pop("s")))
    if a != b:
        roz.append((z, a, b))
wynik("niezgodność pracy równoległej z kolejną", roz, all(b < a for a, b in s), czasy_po_kolei_i_rownolegle=s, rozbieznosci=roz)
