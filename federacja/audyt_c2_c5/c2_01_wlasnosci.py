"""C2: `wlasnosci` i `laczna` z konstrukcje.py kontra własne definicje, na wszystkich półgrupach rzędu 1–4 (3614 tablic), 3000 losowych tablicach niełącznych (tylko `laczna`) i półgrupach z konstrukcji. Kontrola: podmieniona definicja."""
import random
import numpy as np
from wspolne import *
from moja_algebra import wl, polgrupy
from federacja.kandydaci import konstrukcje as K
S = [np.array(t) for n in (1, 2, 3, 4) for t in polgrupy(n)]; ile = [len(polgrupy(n)) for n in (1, 2, 3, 4)]
r = random.Random(5)
S += [t for i, t in enumerate(K.polgrupy(77, 1500))]
roz = {}
for t in S:
    a, b = K.wlasnosci(t), wl(t); assert "łączna" in b
    for p in a ^ (b - {"łączna"}): roz[p] = roz.get(p, 0) + 1
los = [np.array([[r.randrange(n) for _ in range(n)] for _ in range(n)]) for n in (r.randint(2, 6) for _ in range(3000))]
lac = sum(K.laczna(t) != ("łączna" in wl(t)) for t in los + S)
zep = sum(("medialna" in K.wlasnosci(t)) != ("komutatywna" in wl(t)) for t in S)
wynik("błędna definicja pojęcia albo łączności", roz or lac, zep > 0 and ile == [1, 8, 113, 3492], tablic=len(S), licznosci=ile, rozbieznosci=roz, bledy_lacznosci=lac, maks_rzad=max(map(len, S)))
