"""Kandydat: kontrprzykłady spoza zakresów, które da się przeliczyć (półgrupy do 32 elementów).

Półgrup rzędu 10 jest ponad 10^19, więc nie da się ich przejrzeć. Zamiast tego buduje się wiele różnorodnych półgrup: generowane przez
przekształcenia, nilpotentne, syntaktyczne zbiorów słów, iloczyny, dołączone zero i jedynka, odwrócenia, ilorazy przez ideał. Każda jest łączna z konstrukcji,
a mimo to łączność i tak sprawdza się na tablicy.

Metoda umie tylko obalać. Brak kontrprzykładu to „nie wiem”, nigdy „prawda”.
"""
from __future__ import annotations

import random

import numpy as np

MAKS = 32
PROB = 4000


def _lewy(t, n):
    return any((t[e] == np.arange(n)).all() for e in range(n))


def _neutralny(t, n):
    i = np.arange(n)
    return any((t[e] == i).all() and (t[:, e] == i).all() for e in range(n))


def _perm(t, n):
    return bool((np.sort(t, axis=1) == np.arange(n)).all())


def wlasnosci(t: np.ndarray) -> set:
    """Pojęcia ze słownika federacji spełnione przez tablicę `t` (działanie łączne)."""
    n = len(t)
    x, y = np.arange(n)[:, None], np.arange(n)[None, :]
    kw = t[np.arange(n), np.arange(n)]
    xyz = t[t]                                                         # xyz[x, y, z] = (xy)z
    w = {
        "komutatywna": (t == t.T).all(), "idempotentna": (kw == np.arange(n)).all(), "unipotentna xx=yy": (kw == kw[0]).all(),
        "xy=x": (t == x).all(), "xy=y": (t == y).all(), "stała": (t == t[0, 0]).all(),
        "medialna": all((t[xyz[a]] == t[xyz[a].transpose(1, 0)]).all() for a in range(n)),              # a·y·z·w = a·z·y·w
        "lewa samodystr.": (xyz == t[t[:, :, None], t[:, None, :]]).all(),                               # x(yz) = (xy)(xz)
        "prawa samodystr.": (xyz == t[t[:, None, :], t[None, :, :]]).all(),                              # (yz)x = (yx)(zx)
        "x(xy)=y": (t[x, t] == y).all(), "(yx)x=y": (t[t, y] == x).all(), "półsymetr. y(xy)=x": (t[y, t] == x).all(),
        "x(xy)=xy": (t[x, t] == t).all(), "lewo-skracalna": _perm(t, n), "prawo-skracalna": _perm(t.T, n),
        "ma neutralny": _neutralny(t, n), "ma lewy neutralny": _lewy(t, n),
        "ma zero": any((t[e] == e).all() and (t[:, e] == e).all() for e in range(n)), "ma idempotent": (kw == np.arange(n)).any(),
        "elastyczna x(yx)=(xy)x": True, "lewa alternat. x(xy)=(xx)y": True, "prawa alternat. (yx)x=y(xx)": True, "⊤": True,
    }
    w["quasigrupa"] = w["lewo-skracalna"] and w["prawo-skracalna"]
    return {k for k, v in w.items() if v}


def laczna(t: np.ndarray) -> bool:
    return bool((t[t] == t[np.arange(len(t))[:, None, None], t[None, :, :]]).all())


# ---------- konstrukcje ----------
def _z_przeksztalcen(r: random.Random):
    k, ile = r.randint(2, 5), r.randint(1, 3)
    gen = [tuple(r.randrange(k) for _ in range(k)) for _ in range(ile)]
    if r.random() < 0.25:                                              # permutacje dają grupy
        gen = [tuple(r.sample(range(k), k)) for _ in range(ile)]
    el, nr = list(dict.fromkeys(gen)), {}
    nr = {g: i for i, g in enumerate(el)}
    i = 0
    while i < len(el):
        for g in gen:
            z = tuple(g[a] for a in el[i])
            if z not in nr:
                if len(el) >= MAKS:
                    return None
                nr[z] = len(el)
                el.append(z)
        i += 1
    return np.array([[nr[tuple(b[a] for a in f)] for b in el] for f in el])


def _nilpotentna(r: random.Random):
    """Iloczyn dwóch elementów górnych wpada w środek, a każdy iloczyn trzech to zero: dowolna taka tablica jest łączna."""
    dol, gora = r.randint(1, 4), r.randint(1, 5)
    n = dol + gora
    t = np.zeros((n, n), dtype=int)
    wart = [r.randrange(dol) for _ in range(gora * gora)]
    for i in range(gora):
        for j in range(gora):
            t[dol + i, dol + j] = wart[i * gora + j]
    if r.random() < 0.5:
        t = np.triu(t) + np.triu(t, 1).T
    return t


def _ze_slow(r: random.Random):
    """Półgrupa syntaktyczna losowego zbioru słów: słowa utożsamia się, gdy w każdym otoczeniu tak samo trafiają do zbioru.
    Daje iloczyny czterech i więcej czynników różne od zera, których brakuje w małych rzędach."""
    lit, dl = "abcd"[:r.randint(1, 4)], r.randint(2, 5)
    zbior = {"".join(r.choice(lit) for _ in range(dl)) for _ in range(r.randint(1, 2))}
    if r.random() < 0.6:                                               # domknięcie na zamianę dwóch wybranych miejsc
        i, j = sorted(r.sample(range(dl), 2))
        zbior |= {s[:i] + s[j] + s[i + 1:j] + s[i] + s[j + 1:] for s in zbior}
    profil = lambda u: frozenset((s[:i], s[i + len(u):]) for s in zbior for i in range(len(s) - len(u) + 1) if s[i:i + len(u)] == u)  # noqa: E731
    nr, repr_ = {frozenset(): 0}, [None]
    for u in sorted({s[i:j] for s in zbior for i in range(dl) for j in range(i + 1, dl + 1)}, key=lambda s: (len(s), s)):
        if (p := profil(u)) not in nr:
            nr[p] = len(repr_)
            repr_.append(u)
    if len(repr_) > MAKS:
        return None
    return np.array([[0 if a is None or b is None else nr.get(profil(a + b), 0) for b in repr_] for a in repr_])


def _monogeniczna(r: random.Random):
    ind, okres = r.randint(1, 8), r.randint(1, 8)
    n = ind + okres - 1
    red = lambda k: k if k < ind else ind + (k - ind) % okres          # noqa: E731
    return np.array([[red(a + b) - 1 for b in range(1, n + 1)] for a in range(1, n + 1)])


def _pasy(r: random.Random):
    p, q = r.randint(1, 4), r.randint(1, 4)                            # pasmo prostokątne (i,j)(k,l) = (i,l)
    return np.array([[i // q * q + j % q for j in range(p * q)] for i in range(p * q)])


def _iloczyn(a, b):
    n, m = len(a), len(b)
    return (a[:, None, :, None] * m + b[None, :, None, :]).reshape(n * m, n * m)


def _dolacz(t, zero: bool):
    n = len(t)
    u = np.full((n + 1, n + 1), n)
    u[:n, :n] = t
    if not zero:
        u[n, :], u[:, n] = np.arange(n + 1), np.arange(n + 1)
    return u


def _iloraz(t, r: random.Random):
    """Iloraz Reesa przez ideał główny: cały ideał staje się jednym zerem."""
    n, a = len(t), r.randrange(len(t))
    ideal = {a, *t[a].tolist(), *t[:, a].tolist(), *t[t[:, a]].ravel().tolist()}
    reszta = [x for x in range(n) if x not in ideal]
    nr = {x: i for i, x in enumerate(reszta)}
    z = len(reszta)
    u = np.full((z + 1, z + 1), z)
    for x in reszta:
        for y in reszta:
            u[nr[x], nr[y]] = nr.get(int(t[x, y]), z)
    return u


def polgrupy(ziarno: int, ile: int):
    """Powtarzalny ciąg półgrup: przy tym samym ziarnie zawsze ten sam."""
    r, znane = random.Random(ziarno), []
    for _ in range(ile):
        los = r.random()
        if los < 0.65 or len(znane) < 5:
            t = r.choice((_z_przeksztalcen, _z_przeksztalcen, _nilpotentna, _ze_slow, _ze_slow, _monogeniczna, _pasy))(r)
        elif los < 0.85:
            a, b = r.choice(znane), r.choice(znane)
            t = _iloczyn(a, b) if len(a) * len(b) <= MAKS else None
        else:
            a = r.choice(znane)
            t = r.choice((lambda: _dolacz(a, True), lambda: _dolacz(a, False), lambda: a.T.copy(), lambda: _iloraz(a, r)))()
        if t is None or len(t) > MAKS:
            continue
        if len(t) <= 12:
            znane.append(t)
            if len(znane) > 200:
                znane.pop(r.randrange(200))
        yield t


def wykonaj(wejscie: dict, katalog: str) -> dict:
    otwarte, naj, sprawdzone = {}, {}, 0
    for teza in wejscie["tezy"]:
        a, b = teza.split(" ⇒ ")
        otwarte[teza] = (set(a.split(" ∧ ")), b)
    obslugiwane = {t for t, (a, b) in otwarte.items() if not any("·" in p for p in (*a, b))}
    for t in polgrupy(wejscie.get("ziarno", 0), wejscie.get("proby", PROB)):
        if not laczna(t):
            raise AssertionError("konstrukcja dała działanie niełączne")
        w, sprawdzone = wlasnosci(t), sprawdzone + 1
        for teza in obslugiwane:
            a, b = otwarte[teza]
            if b not in w and a <= w and len(t) < len(naj.get(teza, range(MAKS + 1))):
                naj[teza] = t.tolist()
    out = []
    for teza in otwarte:
        if teza in naj:
            k = naj[teza]
            out.append({"teza": teza, "zakres": [f"jedna półgrupa rzędu {len(k)}"], "werdykt": "OBALONA", "kontrprzyklad": {"tablica": k}})
        else:
            out.append({"teza": teza, "zakres": [], "werdykt": "NIEROZSTRZYGNIETA",
                        "powod": f"brak kontrprzykładu w {sprawdzone} zbudowanych półgrupach" if teza in obslugiwane else "tezy o konkretnych elementach nie są obsługiwane"})
    return {"werdykty": out, "sprawdzonych": sprawdzone}


ZALOZENIA = ["działanie jest łączne"]
