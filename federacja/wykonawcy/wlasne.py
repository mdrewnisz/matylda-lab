"""Wykonawca: niezależne sprawdzenie tez o półgrupach. Tylko biblioteka standardowa, własne wyliczenie i własne definicje.

Nie importuje rdzenia, `polgrupy_swiat` ani kota i nie czyta ich danych: ma się mylić niezależnie od nich.
Półgrupy powstają z wierszy tablicy (łączność ⇔ L_x∘L_y = L_xy), prawa są zapisane jako termy z nawiasami.
"""
from __future__ import annotations

import re
from functools import lru_cache
from itertools import permutations, product

LITERAL = re.compile(r"([0-9])·([0-9])=([0-9])")
ROWNOSCI = {
    "komutatywna": "x*y = y*x", "idempotentna": "x*x = x", "unipotentna xx=yy": "x*x = y*y", "xy=x": "x*y = x", "xy=y": "x*y = y",
    "stała": "x*y = z*w", "elastyczna x(yx)=(xy)x": "x*(y*x) = (x*y)*x", "lewa alternat. x(xy)=(xx)y": "x*(x*y) = (x*x)*y",
    "prawa alternat. (yx)x=y(xx)": "(y*x)*x = y*(x*x)", "medialna": "(x*y)*(z*w) = (x*z)*(y*w)", "lewa samodystr.": "x*(y*z) = (x*y)*(x*z)",
    "prawa samodystr.": "(y*z)*x = (y*x)*(z*x)", "x(xy)=y": "x*(x*y) = y", "(yx)x=y": "(y*x)*x = y", "półsymetr. y(xy)=x": "y*(x*y) = x",
    "x(xy)=xy": "x*(x*y) = x*y",
}


def rozbierz(s: str):
    """Term z nawiasami → drzewo: litera albo para (lewy, prawy)."""
    s = s.strip()
    glebokosc, gwiazdka = 0, None
    for i, c in enumerate(s):
        glebokosc += (c == "(") - (c == ")")
        if c == "*" and glebokosc == 0:
            gwiazdka = i
    if gwiazdka is not None:
        return rozbierz(s[:gwiazdka]), rozbierz(s[gwiazdka + 1:])
    return rozbierz(s[1:-1]) if s[0] == "(" else s


def slowo(d) -> str:
    return d if isinstance(d, str) else slowo(d[0]) + slowo(d[1])


def _wartosc(d, t, v):
    return v[d] if isinstance(d, str) else t[_wartosc(d[0], t, v)][_wartosc(d[1], t, v)]


@lru_cache(maxsize=None)
def _rownosc(nazwa: str):
    l, r = (rozbierz(x) for x in ROWNOSCI[nazwa].split("="))
    zm = sorted(set(slowo(l) + slowo(r)))
    return lambda t: all(_wartosc(l, t, v) == _wartosc(r, t, v) for v in (dict(zip(zm, w)) for w in product(range(len(t)), repeat=len(zm))))


def _bij(f):
    return len(set(f)) == len(f)


def _lewo(t):
    return all(_bij(w) for w in t)


def _prawo(t):
    return all(_bij(k) for k in zip(*t))


def _idemp(t):
    return [e for e in range(len(t)) if t[e][e] == e]


def _jedynka(t):
    ident = list(range(len(t)))
    return any(list(t[e]) == ident and [w[e] for w in t] == ident for e in ident)


def _zero(t):
    return [z for z in range(len(t)) if set(t[z]) == {z} and {w[z] for w in t} == {z}]


def _nilpotentna(t):
    """Wszystkie iloczyny n elementów są równe zeru (dla skończonych: to samo co „zero jest jedynym idempotentem”)."""
    z, S = _zero(t), set(range(len(t)))
    for _ in t:
        S = {t[a][b] for a in S for b in range(len(t))}
    return bool(z) and S == {z[0]}


def _regularna(t):
    return all(any(t[t[a][x]][a] == a for x in range(len(t))) for a in range(len(t)))


def _generuje(t, a):
    G, x = {a}, a
    while t[x][a] not in G:
        x = t[x][a]
        G.add(x)
    return len(G) == len(t)


WLASNOSCI = {
    "quasigrupa": lambda t: _lewo(t) and _prawo(t), "lewo-skracalna": _lewo, "prawo-skracalna": _prawo, "ma neutralny": _jedynka,
    "ma lewy neutralny": lambda t: any(list(w) == list(range(len(t))) for w in t), "ma zero": lambda t: bool(_zero(t)),
    "ma idempotent": lambda t: bool(_idemp(t)), "⊤": lambda t: True,
    # słownik programu półgrup
    "przemienna": lambda t: [list(w) for w in t] == [list(k) for k in zip(*t)], "pasmo": lambda t: len(_idemp(t)) == len(t),
    "ma_jedynke": _jedynka, "ma_zero": lambda t: bool(_zero(t)), "lewo_skracalna": _lewo, "prawo_skracalna": _prawo,
    "jest_grupa": lambda t: _jedynka(t) and _lewo(t), "regularna": _regularna,
    "odwrotna": lambda t: _regularna(t) and all(t[e][f] == t[f][e] for e in _idemp(t) for f in _idemp(t)),
    "nilpotentna_z_zerem": _nilpotentna, "monogeniczna": lambda t: any(_generuje(t, a) for a in range(len(t))),
}


def _literal(pojecie: str):
    """„a·b=c” na trzech konkretnych elementach albo None; każdy inny zapis z „·” to błąd."""
    if "·" not in pojecie:
        return None
    m = LITERAL.fullmatch(pojecie)
    if not m:
        raise ValueError(f"niezrozumiały literał {pojecie}")
    return tuple(map(int, m.groups()))


def dotyczy(t, teza: str) -> bool:
    """Teza o konkretnych elementach nic nie mówi o tablicy, która tych elementów nie ma."""
    a, b = teza.split(" ⇒ ")
    return all(max(x) < len(t) for x in map(_literal, [*a.split(" ∧ "), b]) if x)


def spelnia(t, pojecie: str) -> bool:
    x = _literal(pojecie)
    if x:
        return t[x[0]][x[1]] == x[2]
    return _rownosc(pojecie)(t) if pojecie in ROWNOSCI else WLASNOSCI[pojecie](t)


def laczna(t) -> bool:
    n = len(t)
    return all(t[t[x][y]][z] == t[x][t[y][z]] for x, y, z in product(range(n), repeat=3))


@lru_cache(maxsize=None)
def polgrupy(n: int) -> tuple:
    """Wszystkie łączne tablice rzędu n (z numerami elementów), budowane wiersz po wierszu."""
    wiersze, wynik = list(product(range(n), repeat=n)), []

    def zgodne(L):
        k = len(L)
        for x in range(k):
            for y in range(k):
                xy = L[x][y]
                if xy < k and any(L[xy][z] != L[x][L[y][z]] for z in range(n)):
                    return False
        return True

    def dalej(L):
        if len(L) == n:
            wynik.append(tuple(L))
            return
        for w in wiersze:
            if zgodne(L + [w]):
                dalej(L + [w])
    dalej([])
    return tuple(wynik)


@lru_cache(maxsize=None)
def grupy(n: int) -> tuple:
    """Grupy rzędu 5 i 6 we wszystkich numeracjach: cykliczne oraz permutacje trzech elementów."""
    bazy = [[[(i + j) % n for j in range(n)] for i in range(n)]]
    if n == 6:
        p = list(permutations("abc"))
        zloz = lambda f, g: tuple(f["abc".index(c)] for c in g)       # noqa: E731
        bazy.append([[p.index(zloz(f, g)) for g in p] for f in p])
    elif n != 5:
        raise ValueError(n)
    w = set()
    for t in bazy:
        for s in permutations(range(n)):
            u = [[0] * n for _ in range(n)]
            for i, j in product(range(n), repeat=2):
                u[s[i]][s[j]] = s[t[i][j]]
            w.add(tuple(map(tuple, u)))
    return tuple(w)


LICZNOSCI = {"S1": 1, "S2": 8, "S3": 113, "S4": 3492, "G5": 30, "G6": 480}   # OEIS A023814; 5!/4 i 6!/2 + 6!/6


@lru_cache(maxsize=None)
def swiat(z: str) -> tuple:
    if z not in LICZNOSCI:
        raise ValueError(f"nieznany zakres {z}")
    w = (polgrupy if z[0] == "S" else grupy)(int(z[1:]))
    if len(w) != LICZNOSCI[z]:
        raise AssertionError(f"zakres {z}: {len(w)} tablic zamiast {LICZNOSCI[z]}")
    return w


@lru_cache(maxsize=None)
def _maska(z: str, pojecie: str) -> tuple:
    x = _literal(pojecie)
    if x and max(x) >= int(z[1:]):
        raise ValueError(f"{pojecie} nie dotyczy zakresu {z}")
    return tuple(spelnia(t, pojecie) for t in swiat(z))


def sprawdz(teza: str, zakresy) -> dict:
    a, b = teza.split(" ⇒ ")
    modele, kontr = {}, None
    for z in zakresy:
        maski = [_maska(z, p) for p in a.split(" ∧ ")]
        A = [i for i in range(len(swiat(z))) if all(m[i] for m in maski)]
        modele[z] = len(A)
        B = _maska(z, b)
        zly = next((i for i in A if not B[i]), None)
        if zly is not None and kontr is None:
            kontr = {"tablica": [list(w) for w in swiat(z)[zly]], "zakres": z}
    w = {"teza": teza, "zakres": list(zakresy), "modele": modele}
    if kontr:
        return {**w, "werdykt": "OBALONA", "kontrprzyklad": kontr}
    return {**w, "werdykt": "NIEOBALONA_W_ZAKRESIE" if any(modele.values()) else "PUSTO_SPELNIONA"}


def sprawdz_tablice(teza: str, tablica) -> dict:
    """Czy podana tablica naprawdę obala tezę (cudzego kontrprzykładu nie przyjmujemy na wiarę)."""
    a, b = teza.split(" ⇒ ")
    n = len(tablica)
    ok = (n > 0 and all(len(w) == n and all(type(v) is int and 0 <= v < n for v in w) for w in tablica) and laczna(tablica) and dotyczy(tablica, teza)
          and all(spelnia(tablica, p) for p in a.split(" ∧ ")) and not spelnia(tablica, b))
    return {"teza": teza, "zakres": [f"jedna półgrupa rzędu {n}"], "werdykt": "OBALONA" if ok else "KONTRPRZYKLAD_ODRZUCONY",
            **({"kontrprzyklad": {"tablica": tablica}} if ok else {})}


def wykonaj(wejscie: dict, katalog: str) -> dict:
    if "tablice" in wejscie:
        return {"werdykty": [sprawdz_tablice(x["teza"], x["tablica"]) for x in wejscie["tablice"]]}
    return {"werdykty": [sprawdz(t, wejscie["zakresy"]) for t in wejscie["tezy"]]}


ZALOZENIA = ["działanie jest łączne"]
