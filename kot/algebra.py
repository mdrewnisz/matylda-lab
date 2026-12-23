"""Własny weryfikator tez kota: tylko biblioteka standardowa, bez kodu rdzenia.

Liczy prawdę od nowa (inne wyliczenie magm, inny zapis pojęć), żeby błąd albo podmiana w rdzeniu nie powtórzyły się u kota.
Obsługuje H = „łączna”: rząd 3, pełny rząd 4 („4L”) oraz wszystkie grupy rzędu 5 i 6 („G5”, „G6”).
"""
from __future__ import annotations

import hashlib
import re
from array import array
from functools import lru_cache
from itertools import permutations, product

OBALONA, NIEOBALONA, PUSTO = "OBALONA", "NIEOBALONA_W_ZAKRESIE", "PUSTO_SPELNIONA"
ZAKRESY = ("3", "4L", "G5", "G6")
_LITERAL = re.compile(r"^(\d)·(\d)=(\d)$")


def _r(k):
    return lambda f: lambda t, n: all(f(t, *v) for v in product(range(n), repeat=k))


def _permutacja(w, n):
    return len(set(w)) == n


def _kolumna(t, n, j):
    return [t[i][j] for i in range(n)]


POJECIA = {
    "łączna": _r(3)(lambda t, x, y, z: t[t[x][y]][z] == t[x][t[y][z]]),
    "komutatywna": _r(2)(lambda t, x, y: t[x][y] == t[y][x]),
    "idempotentna": _r(1)(lambda t, x: t[x][x] == x),
    "unipotentna xx=yy": _r(2)(lambda t, x, y: t[x][x] == t[y][y]),
    "xy=x": _r(2)(lambda t, x, y: t[x][y] == x),
    "xy=y": _r(2)(lambda t, x, y: t[x][y] == y),
    "stała": _r(2)(lambda t, x, y: t[x][y] == t[0][0]),
    "elastyczna x(yx)=(xy)x": _r(2)(lambda t, x, y: t[x][t[y][x]] == t[t[x][y]][x]),
    "lewa alternat. x(xy)=(xx)y": _r(2)(lambda t, x, y: t[x][t[x][y]] == t[t[x][x]][y]),
    "prawa alternat. (yx)x=y(xx)": _r(2)(lambda t, x, y: t[t[y][x]][x] == t[y][t[x][x]]),
    "medialna": _r(4)(lambda t, x, y, z, w: t[t[x][y]][t[z][w]] == t[t[x][z]][t[y][w]]),
    "lewa samodystr.": _r(3)(lambda t, x, y, z: t[x][t[y][z]] == t[t[x][y]][t[x][z]]),
    "prawa samodystr.": _r(3)(lambda t, x, y, z: t[t[y][z]][x] == t[t[y][x]][t[z][x]]),
    "x(xy)=y": _r(2)(lambda t, x, y: t[x][t[x][y]] == y),
    "(yx)x=y": _r(2)(lambda t, x, y: t[t[y][x]][x] == y),
    "półsymetr. y(xy)=x": _r(2)(lambda t, x, y: t[y][t[x][y]] == x),
    "x(xy)=xy": _r(2)(lambda t, x, y: t[x][t[x][y]] == t[x][y]),
    "lewo-skracalna": lambda t, n: all(_permutacja(w, n) for w in t),
    "prawo-skracalna": lambda t, n: all(_permutacja(_kolumna(t, n, j), n) for j in range(n)),
    "quasigrupa": lambda t, n: all(_permutacja(w, n) for w in t) and all(_permutacja(_kolumna(t, n, j), n) for j in range(n)),
    "ma neutralny": lambda t, n: any(all(t[e][x] == x == t[x][e] for x in range(n)) for e in range(n)),
    "ma lewy neutralny": lambda t, n: any(all(t[e][x] == x for x in range(n)) for e in range(n)),
    "ma zero": lambda t, n: any(all(t[e][x] == e == t[x][e] for x in range(n)) for e in range(n)),
    "ma idempotent": lambda t, n: any(t[x][x] == x for x in range(n)),
    "⊤": lambda t, n: True,
}


def znane(pojecie: str, prawo: str = "łączna") -> bool:
    """Czy pojęcie należy do słownika świata (samo H nie jest w nim pojęciem; literały na nośniku {0,1,2})."""
    m = _LITERAL.match(pojecie)
    return all(int(x) < 3 for x in m.groups()) if m else pojecie in POJECIA and pojecie != prawo


def spelnia(t, pojecie: str) -> bool:
    m = _LITERAL.match(pojecie)
    if m:
        a, b, c = map(int, m.groups())
        return t[a][b] == c
    return POJECIA[pojecie](t, len(t))


def _polgrupy(n: int):
    """Wszystkie łączne tablice n×n: uzupełnianie pole po polu, z odcięciem przy pierwszej sprzeczności."""
    t = [[None] * n for _ in range(n)]
    pola = [(i, j) for i in range(n) for j in range(n)]
    trojki = list(product(range(n), repeat=3))
    wynik = []

    def zgodna():
        for x, y, z in trojki:
            xy, yz = t[x][y], t[y][z]
            if xy is not None and yz is not None and t[xy][z] is not None and t[x][yz] is not None and t[xy][z] != t[x][yz]:
                return False
        return True

    def dalej(k):
        if k == len(pola):
            wynik.append(tuple(map(tuple, t)))
            return
        i, j = pola[k]
        for v in range(n):
            t[i][j] = v
            if zgodna():
                dalej(k + 1)
        t[i][j] = None

    dalej(0)
    return wynik


def _grupy(n: int):
    bazy = [[[(i + j) % n for j in range(n)] for i in range(n)]]
    if n == 6:
        el = list(permutations(range(3)))
        bazy.append([[el.index(tuple(p[q[k]] for k in range(3))) for q in el] for p in el])
    wynik = set()
    for m in bazy:
        for s in permutations(range(n)):
            odw = [s.index(i) for i in range(n)]
            wynik.add(tuple(tuple(s[m[odw[i]][odw[j]]] for j in range(n)) for i in range(n)))
    return list(wynik)


def _kod3(t) -> int:
    return sum(v * 3 ** k for k, v in enumerate(x for w in t for x in w))


@lru_cache(maxsize=None)
def swiat(rzad: str) -> tuple:
    """Tablice w kolejności numeracji rdzenia: rząd 3 według kodu trójkowego, pozostałe leksykograficznie."""
    if rzad == "3":
        return tuple(sorted(_polgrupy(3), key=_kod3))
    if rzad == "4L":
        return tuple(sorted(_polgrupy(4)))
    if rzad in ("G5", "G6"):
        return tuple(sorted(_grupy(int(rzad[1]))))
    raise ValueError(f"kot nie zna zakresu {rzad}")


@lru_cache(maxsize=None)
def hash_swiata(rzad: str) -> str:
    a = array("q", (v for t in swiat(rzad) for w in t for v in w))
    return hashlib.sha256(a.tobytes()).hexdigest()


def numer(rzad: str, t) -> int:
    """Numer magmy taki, jaki podaje rdzeń; −1, gdy magmy nie ma w zakresie."""
    t = tuple(map(tuple, t))
    if t not in swiat(rzad):
        return -1
    return _kod3(t) if rzad == "3" else swiat(rzad).index(t)


@lru_cache(maxsize=None)
def _maska(rzad: str, pojecie: str) -> int:
    return sum(1 << i for i, t in enumerate(swiat(rzad)) if spelnia(t, pojecie))


def werdykt(rzad: str, a: str, b: str) -> str:
    A, B = _maska(rzad, a), _maska(rzad, b)
    return PUSTO if not A else OBALONA if A & ~B else NIEOBALONA


def laczny(czesci) -> str:
    czesci = list(czesci)
    return OBALONA if OBALONA in czesci else PUSTO if all(c == PUSTO for c in czesci) else NIEOBALONA
