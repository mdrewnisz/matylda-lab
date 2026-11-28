"""Wybór praw dla testu rozpoznawania prawdziwości (PREREJESTRACJA_PRAWDZIWOSC.md).
Reguła jak w rozmiar3_wybor_praw (klasa większych termów, rząd 3, |TR| ≥ 15, przedziały MALE = [20, 300] i DUZE = [500, ∞),
Jaccard < 0,5 ze światem i transpozycją każdego zużytego świata rzędu 3, bez zawierania świata prawa testowanego),
generator ziarno 9696 (jedyne użyte). Lista zakazana = lista ROZMIAR3 + 14 praw ROZMIAR3 + 48 światów dev (generator 9595).
    PYTHONPATH=. python -m matylda_rdzen.prawdziwosc_wybor_praw   → wyniki/prawdziwosc_prawa.json
"""
import json

from .heur4_dev import swiaty_dev
from .heur4_walidacja import PRAWA as PRAWA_HEUR4
from .lmm_trening import _L, _S
from .prawdziwosc_dev import swiaty_dev as swiaty_dev_prawdziwosc
from .przyrost_dev import swiaty_dev3
from .przyrost_walidacja import PRAWA as PRAWA_PRZYROST
from .przyrost_wybor_praw import losuj_prawa_duze, zb
from .rozmiar3_wybor_praw import NA_PRZEDZIAL, przedzial
from .s1 import PRAWA_MOCY, ROOT
from .swiat import PRAWA_S0

ZIARNO = 9696


def main():
    pilot = [H for H, _ in json.loads((ROOT / "wyniki" / "przyrost_pilot_prawa.json").read_text(encoding="utf-8"))]
    r3 = json.loads((ROOT / "wyniki" / "rozmiar3_prawa.json").read_text(encoding="utf-8"))["prawa"]
    PRAWA_R3 = [x[0] for g in ("male", "duze") for x in r3[g]]
    dev = swiaty_dev_prawdziwosc(24, 0) + swiaty_dev_prawdziwosc(24, 12)
    L3 = [H for H, *_ in json.load(open(ROOT / "dane" / "swiaty_v3.json"))]
    spent = list(dict.fromkeys(list(PRAWA_S0) + list(PRAWA_MOCY) + _L + _S + L3 + swiaty_dev(120) + list(PRAWA_HEUR4)
                               + swiaty_dev3(40) + list(PRAWA_PRZYROST) + pilot + PRAWA_R3 + dev))
    TESTOWANE = set(PRAWA_S0) | set(PRAWA_MOCY) | set(PRAWA_HEUR4) | set(PRAWA_PRZYROST) | set(PRAWA_R3)
    ref = []
    for H in spent:
        a, at, _ = zb(H, 3)
        if a:
            ref.append((H, a, at))
    out, lic = {"male": [], "duze": []}, {}
    for H in losuj_prawa_duze(20000, ZIARNO):
        if all(len(v) >= NA_PRZEDZIAL for v in out.values()):
            break
        if H in spent:
            lic["na_liscie"] = lic.get("na_liscie", 0) + 1
            continue
        a, at, sw = zb(H, 3)
        p = przedzial(len(sw.world))
        if len(sw.TR) < 15 or p is None:
            lic["rozmiar"] = lic.get("rozmiar", 0) + 1
            continue
        if len(out[p]) >= NA_PRZEDZIAL:
            continue
        jmax, zly = 0.0, False
        for H2, b, bt in ref:
            for x in (a, at):
                j = len(x & b) / len(x | b)
                jmax = max(jmax, j)
                if j >= 0.5 or (H2 in TESTOWANE and b <= x):
                    zly = True
        if zly:
            lic["jaccard_lub_nadzbior"] = lic.get("jaccard_lub_nadzbior", 0) + 1
            continue
        out[p].append((H, len(sw.world), len(sw.TR), round(jmax, 3)))
        ref.append((H, a, at))
    return {"ziarno": ZIARNO, "prawa": out, "odrzucenia": lic, "n_zakazanych": len(spent)}


if __name__ == "__main__":
    w = main()
    (ROOT / "wyniki" / "prawdziwosc_prawa.json").write_text(json.dumps(w, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(w, ensure_ascii=False, indent=1))
