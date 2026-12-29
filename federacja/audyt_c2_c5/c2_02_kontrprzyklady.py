"""C2: czy każde OBALONA z metody jest prawdziwe (własny sprawdzian), dla 400 losowych tez i pięciu ogłoszonych; ziarna 0 i 12345. Kontrola: zepsuta tablica i teza prawdziwa odrzucone."""
import random
from wspolne import *
from moja_algebra import obala
from federacja.kandydaci import konstrukcje as K
from federacja import egzamin as G
G5 = json.loads((REPO / "federacja/wyniki/2026-12-28/konstrukcje.json").read_text())["obalone_konstrukcjami"]
tezy = sorted({*G.zadania(1, 200), *G.zadania(2, 200), *G5}); zle, ob, rz = [], 0, {}
for z in (0, 12345):
    for v in K.wykonaj({"tezy": tezy, "ziarno": z}, "")["werdykty"]:
        if v["werdykt"] == "OBALONA":
            t = v["kontrprzyklad"]["tablica"]; ob += 1
            if not obala(v["teza"], t) or v["zakres"] != [f"jedna półgrupa rzędu {len(t)}"]: zle.append(v)
            if v["teza"] in G5: rz.setdefault(v["teza"], []).append(len(t)); wz = (v["teza"], t)
t = [w[:] for w in wz[1]]; t[-1][-1] = (t[-1][-1] + 1) % len(t); zep = [obala(wz[0], t), obala("xy=x ⇒ idempotentna", wz[1])]
wynik("fałszywy kontrprzykład", zle, ob > 100 and len(rz) == 5 and zep == [False, False], obalen=ob, zle=zle[:3], ogloszone_rzedy=rz, zapisane={k: v["rzad"] for k, v in G5.items()})
