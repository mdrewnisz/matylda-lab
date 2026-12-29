"""C2: własne przeliczenie liczb 3800 / 1631 i pełności listy rzędu 5; czy ogłoszone tezy naprawdę nie mają kontrprzykładu w rzędach 1–5."""
import itertools
from wspolne import *
from moja_algebra import wl, polgrupy
linie = (REPO / "federacja/katalog/polgrupy5.txt").read_text().split()
S5 = [tuple(tuple(int(c) for c in w[i:i + 5]) for i in range(0, 25, 5)) for w in linie]
orb = set()
for t in S5:
    for s in itertools.permutations(range(5)):
        o = [s.index(i) for i in range(5)]
        orb.add(tuple(s[t[o[i]][o[j]]] for i in range(5) for j in range(5)))
G = []
for n in (5, 6): G.append([[(i + j) % n for j in range(n)] for i in range(n)])
el = list(itertools.permutations(range(3))); G.append([[el.index(tuple(a[b[k]] for k in range(3))) for b in el] for a in el])
T = [t for n in (1, 2, 3, 4) for t in polgrupy(n)] + S5 + G
prof = {frozenset(wl(t)) for t in T}
P = [p for p in sorted(set().union(*prof)) if p not in ("łączna", "⊤") and "alternat" not in p and "elastyczna" not in p]
tezy = [(set(a), b) for k in (1, 2) for a in itertools.combinations(P, k) for b in P if b not in a]
zywe = [(a, b) for a, b in tezy if not any(a <= w and b not in w for w in prof)]
Z = json.loads((REPO / "federacja/wyniki/2026-12-28/konstrukcje.json").read_text())
ogl = [x for x in Z["obalone_konstrukcjami"] if (set(x.split(" ⇒ ")[0].split(" ∧ ")), x.split(" ⇒ ")[1]) not in zywe]
puste = sum(not any(a <= w for w in prof) for a, b in zywe)
wynik("nieprawdziwe liczby w raporcie C2", (len(tezy), len(zywe)) != (Z["tez"], Z["nieobalonych_w_zakresach"]) or ogl, len(orb) == 183732 and len(P) == 20, tablic_rzedu_5=len(orb), klas=len(S5), tez=len(tezy), nieobalonych=len(zywe), zapisane=[Z["tez"], Z["nieobalonych_w_zakresach"]],
      z_nieobalonych_puste_w_calym_zakresie=puste, ogloszone_a_obalone_wczesniej=ogl)
