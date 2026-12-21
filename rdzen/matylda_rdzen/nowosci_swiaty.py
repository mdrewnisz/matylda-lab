"""Skończone światy do sprawdzania tez z nowych prac: grafy, półgrupy, grupy (z dokładnością do izomorfizmu).

Zakresy są pełne: wszystkie grafy proste rzędu ≤ 8, wszystkie półgrupy rzędu ≤ 5 i wszystkie grupy rzędu ≤ 15.
Liczności są przy każdym wczytaniu porównywane z OEIS (A000088, A027851, A000001). Pełność listy grup to klasyfikacja
(wiedza spoza systemu); pełność grafów i półgrup wynika z wyliczenia.

Obiekt = (klasa, n, dane); `niezmienniki(obiekt)` daje słownik liczb całkowitych i wartości logicznych, liczonych leniwie.
Wartość None znaczy „nieokreślona” (np. średnica grafu niespójnego, talia lasu).
"""
from __future__ import annotations

import hashlib
from functools import lru_cache, reduce
from itertools import combinations, permutations, product
from math import gcd
from pathlib import Path

import numpy as np

DANE = Path(__file__).resolve().parent.parent / "dane"
OEIS = {"graf": {1: 1, 2: 2, 3: 4, 4: 11, 5: 34, 6: 156, 7: 1044, 8: 12346},
        "polgrupa": {1: 1, 2: 5, 3: 24, 4: 188, 5: 1915},
        "grupa": {1: 1, 2: 1, 3: 1, 4: 2, 5: 1, 6: 2, 7: 1, 8: 5, 9: 2, 10: 2, 11: 1, 12: 5, 13: 1, 14: 2, 15: 1}}
MAKS = {"graf": 8, "polgrupa": 5, "grupa": 15}
SHA_POLGRUPY5 = "5eefd21c0b9c1a86f17135e1329c0ec23f5c9969d5475fad2ce7589e4f0e0570"


# ---------- grafy: krotka masek sąsiedztwa ----------

def _bity(m: int):
    while m:
        b = m & -m
        yield b.bit_length() - 1
        m ^= b


def _ile(m: int) -> int:
    return bin(m).count("1")


def _dopracuj(a, kol):
    while True:
        klucz = [(kol[v], tuple(sorted(kol[u] for u in _bity(a[v])))) for v in range(len(a))]
        nr = {k: i for i, k in enumerate(sorted(set(klucz)))}
        nowe = [nr[k] for k in klucz]
        if len(nr) == len(set(kol)):
            return nowe
        kol = nowe


def postac_kanoniczna(a) -> tuple:
    """Najmniejszy kod po indywidualizacji i uściślaniu kolorów; gałęzie bliźniaków są równoważne, więc liczona jest jedna."""
    n = len(a)

    def rek(kol):
        kol = _dopracuj(a, kol)
        kom = {}
        for v, k in enumerate(kol):
            kom.setdefault(k, []).append(v)
        wielo = [c for _, c in sorted(kom.items()) if len(c) > 1]
        if not wielo:
            poz = sorted(range(n), key=kol.__getitem__)
            nr = {v: i for i, v in enumerate(poz)}
            return tuple(sum(1 << nr[u] for u in _bity(a[v])) for v in poz)
        c = wielo[0]
        repr_ = []
        for v in c:
            if not any((a[v] & ~(1 << u)) == (a[u] & ~(1 << v)) for u in repr_):
                repr_.append(v)
        return min(rek([2 * k + (0 if v == w else 1) for v, k in enumerate(kol)]) for w in repr_)
    return rek([0] * n)


@lru_cache(maxsize=None)
def grafy(n: int) -> tuple:
    if n == 1:
        w = ((0,),)
    else:
        w = set()
        for g in grafy(n - 1):
            for s in range(1 << (n - 1)):
                w.add(postac_kanoniczna(tuple(x | ((s >> v & 1) << (n - 1)) for v, x in enumerate(g)) + (s,)))
        w = tuple(sorted(w))
    if len(w) != OEIS["graf"][n]:
        raise AssertionError(f"grafów rzędu {n}: {len(w)}, OEIS podaje {OEIS['graf'][n]}")
    return w


def _podzbiory(n):
    return range(1 << n)


def _skladowe(a, zb):
    ile = 0
    while zb:
        front = kom = zb & -zb
        while front:
            nast = 0
            for v in _bity(front):
                nast |= a[v]
            front = nast & zb & ~kom
            kom |= front
        zb &= ~kom
        ile += 1
    return ile


def _niezalezne(a):
    n = len(a)
    ok = [True] * (1 << n)
    for s in range(1, 1 << n):
        v = (s & -s).bit_length() - 1
        r = s & (s - 1)
        ok[s] = ok[r] and not (a[v] & r)
    return ok


def _chromatyczne(a):
    """Liczba chromatyczna każdego podgrafu indukowanego (tablica po podzbiorach)."""
    n = len(a)
    ok = _niezalezne(a)
    chi = [0] * (1 << n)
    for s in range(1, 1 << n):
        v = s & -s
        r = s ^ v
        t, best = r, n
        while True:                                          # klasa koloru zawierająca najmniejszy wierzchołek
            if ok[t | v]:
                best = min(best, 1 + chi[s & ~(t | v)])
            if not t:
                break
            t = (t - 1) & r
        chi[s] = best
    return chi


def _odleglosci(a, z):
    d = {z: 0}
    kol = [z]
    for v in kol:
        for u in _bity(a[v]):
            if u not in d:
                d[u] = d[v] + 1
                kol.append(u)
    return d


def _talia(a):
    n, best = len(a), None
    for u in range(n):
        for v in _bity(a[u]):
            if u < v:
                b = list(a)
                b[u] &= ~(1 << v)
                b[v] &= ~(1 << u)
                d = _odleglosci(b, u).get(v)
                if d is not None and (best is None or d + 1 < best):
                    best = d + 1
    return best


def _hamilton(a, cykl):
    n = len(a)
    if n == 1:
        return True
    if cykl and n == 2:
        return False
    pel = (1 << n) - 1
    stany = {(1, 0)} if cykl else {(1 << v, v) for v in range(n)}
    for _ in range(n - 1):
        stany = {(s | 1 << u, u) for s, v in stany for u in _bity(a[v] & ~s)}
    return any(s == pel and (not cykl or a[v] & 1) for s, v in stany)


def _krawedzie(a):
    return [(u, v) for u in range(len(a)) for v in _bity(a[u]) if u < v]


def _skojarzenie(a):
    @lru_cache(maxsize=None)
    def f(s):
        if not s:
            return 0
        v = (s & -s).bit_length() - 1
        r = s & (s - 1)
        return max([f(r)] + [1 + f(r & ~(1 << u)) for u in _bity(a[v] & r)])
    return f((1 << len(a)) - 1)


def _indeks_chrom(a):
    kr = _krawedzie(a)
    D = max(map(_ile, a))
    if not kr:
        return 0
    kr.sort(key=lambda e: -_ile(a[e[0]]) - _ile(a[e[1]]))

    def da_sie(k):
        zaj = [0] * len(a)

        def rek(i, uz):
            if i == len(kr):
                return True
            u, v = kr[i]
            for c in range(min(k, uz + 1)):
                if not (zaj[u] | zaj[v]) >> c & 1:
                    zaj[u] |= 1 << c
                    zaj[v] |= 1 << c
                    if rek(i + 1, max(uz, c + 1)):
                        return True
                    zaj[u] ^= 1 << c
                    zaj[v] ^= 1 << c
            return False
        return rek(0, 0)
    return D if da_sie(D) else D + 1                          # twierdzenie Vizinga


def _indukowany(a, wzor):
    """Czy a zawiera indukowaną kopię wzoru (lista krawędzi na 0..k-1, k)."""
    kr, k = wzor
    E = {frozenset(e) for e in kr}
    n = len(a)

    def rek(m):
        i = len(m)
        if i == k:
            return True
        return any(v not in m and all((a[v] >> m[j] & 1) == (frozenset((i, j)) in E) for j in range(i)) and rek(m + [v])
                   for v in range(n))
    return rek([])


def _sciezka(k):
    return [(i, i + 1) for i in range(k - 1)], k


def _cykl(k):
    return [(i, (i + 1) % k) for i in range(k)], k


class Graf(dict):
    """Leniwy słownik niezmienników grafu."""
    F = {
        "n": lambda g: len(g.a),
        "m": lambda g: sum(map(_ile, g.a)) // 2,
        "delta": lambda g: min(map(_ile, g.a)),
        "Delta": lambda g: max(map(_ile, g.a)),
        "skladowe": lambda g: _skladowe(g.a, (1 << g["n"]) - 1),
        "spojny": lambda g: g["skladowe"] == 1,
        "alfa": lambda g: max(_ile(s) for s, o in enumerate(_niezalezne(g.a)) if o),
        "omega": lambda g: max(_ile(s) for s, o in enumerate(_niezalezne(g.dop())) if o),
        "chi": lambda g: g.chi()[-1],
        "chi_dopelnienia": lambda g: _chromatyczne(g.dop())[-1],
        "indeks_chromatyczny": lambda g: _indeks_chrom(g.a),
        "skojarzenie": lambda g: _skojarzenie(g.a),
        "pokrycie": lambda g: g["n"] - g["alfa"],
        "dominowanie": lambda g: min(_ile(s) for s in _podzbiory(g["n"]) if g.domin(s)),
        "talia": lambda g: _talia(g.a),
        "srednica": lambda g: max(g.ekscentr()) if g["spojny"] else None,
        "promien": lambda g: min(g.ekscentr()) if g["spojny"] else None,
        "trojkaty": lambda g: sum(_ile(g.a[u] & g.a[v]) for u, v in _krawedzie(g.a)) // 3,
        "kappa": lambda g: g.kappa(),
        "lambda_": lambda g: 0 if g["n"] == 1 else min(sum(_ile(g.a[v] & ~s) for v in _bity(s)) for s in range(1, (1 << g["n"]) - 1)),
        "acykliczny": lambda g: g["m"] == g["n"] - g["skladowe"],
        "drzewo": lambda g: g["spojny"] and g["acykliczny"],
        "dwudzielny": lambda g: g["chi"] <= 2,
        "regularny": lambda g: g["delta"] == g["Delta"],
        "pelny": lambda g: g["m"] == g["n"] * (g["n"] - 1) // 2,
        "pusty": lambda g: g["m"] == 0,
        "hamiltonowski": lambda g: _hamilton(g.a, True),
        "trasowalny": lambda g: _hamilton(g.a, False),
        "eulerowski": lambda g: g["spojny"] and all(_ile(x) % 2 == 0 for x in g.a),
        "doskonaly": lambda g: g.doskonaly(),
        "bez_trojkata": lambda g: g["omega"] <= 2,
        "bezszponowy": lambda g: not _indukowany(g.a, ([(0, 1), (0, 2), (0, 3)], 4)),
        "bez_P4": lambda g: not _indukowany(g.a, _sciezka(4)),
        "bez_P5": lambda g: not _indukowany(g.a, _sciezka(5)),
        "bez_C4": lambda g: not _indukowany(g.a, _cykl(4)),
        "bez_C5": lambda g: not _indukowany(g.a, _cykl(5)),
        "cieciwowy": lambda g: not any(_indukowany(g.a, _cykl(k)) for k in range(4, g["n"] + 1)),
        "zbiory_spojne": lambda g: len(g.spojne_zbiory()),
        "suma_spojnych": lambda g: sum(g.spojne_zbiory()),    # suma liczności niepustych zbiorów spójnych
        "sti": lambda g: g.sti(),
        "samodopelniajacy": lambda g: postac_kanoniczna(g.a) == postac_kanoniczna(g.dop()),
    }

    def __init__(self, a):
        super().__init__()
        self.a = tuple(a)
        self._chi = self._spojne = None

    def __missing__(self, k):
        self[k] = v = self.F[k](self)
        return v

    def dop(self):
        p = (1 << len(self.a)) - 1
        return tuple(p & ~x & ~(1 << v) for v, x in enumerate(self.a))

    def chi(self):
        if self._chi is None:
            self._chi = _chromatyczne(self.a)
        return self._chi

    def domin(self, s):
        z = s
        for v in _bity(s):
            z |= self.a[v]
        return z == (1 << len(self.a)) - 1

    def ekscentr(self):
        return [max(_odleglosci(self.a, v).values()) for v in range(len(self.a))]

    def spojne_zbiory(self):
        """Liczności wszystkich niepustych zbiorów wierzchołków indukujących podgraf spójny."""
        if self._spojne is None:
            self._spojne = [_ile(x) for x in range(1, 1 << len(self.a)) if _skladowe(self.a, x) == 1]
        return self._spojne

    def sti(self):
        """Stepwise transmission irregular: graf spójny, transmisje końców każdej krawędzi różnią się dokładnie o 1."""
        if not self["spojny"]:
            return False
        t = [sum(_odleglosci(self.a, v).values()) for v in range(len(self.a))]
        return all(abs(t[u] - t[v]) == 1 for u, v in _krawedzie(self.a))

    def kappa(self):
        n, pel = len(self.a), (1 << len(self.a)) - 1
        if self["pelny"]:
            return n - 1
        return min(_ile(s) for s in _podzbiory(n) if _ile(s) <= n - 2 and _skladowe(self.a, pel & ~s) > 1)

    def doskonaly(self):
        kl = _niezalezne(self.dop())
        om = [0] * len(kl)
        for s in range(1, len(kl)):
            om[s] = _ile(s) if kl[s] else max(om[s & ~(1 << v)] for v in _bity(s))
        return om == self.chi()

    def opis(self):
        return f"graf rzędu {len(self.a)}, krawędzie {_krawedzie(self.a)}"


# ---------- półgrupy i grupy: tablica działania ----------

def _kan_tablicy(m) -> tuple:
    n = len(m)
    best = None
    for p in permutations(range(n)):
        inv = np.argsort(p)
        t = tuple(np.asarray(p)[m[np.ix_(inv, inv)]].ravel())
        if best is None or t < best:
            best = t
    return best


@lru_cache(maxsize=None)
def polgrupy(n: int) -> tuple:
    if n == 5:
        U = np.load(DANE / "polgrupy5.npy")
        if hashlib.sha256(U.tobytes()).hexdigest() != SHA_POLGRUPY5:
            raise AssertionError("Hash dane/polgrupy5.npy różni się od zapisanego")
        w = tuple(np.asarray(m, dtype=int) for m in U)
    elif n == 4:
        from .uniwersum4l import wczytaj
        w = tuple(np.array(t).reshape(4, 4) for t in sorted({_kan_tablicy(m) for m in wczytaj()}))
    else:
        zb = set()
        for t in product(range(n), repeat=n * n):
            m = np.array(t).reshape(n, n)
            if (m[m] == m[:, m]).all():                       # (xy)z == x(yz) dla wszystkich trójek
                zb.add(_kan_tablicy(m))
        w = tuple(np.array(t).reshape(n, n) for t in sorted(zb))
    for m in w:
        if not (m[m] == m[:, m]).all():
            raise AssertionError("tablica niełączna w uniwersum półgrup")
    if len(w) != OEIS["polgrupa"][n]:
        raise AssertionError(f"półgrup rzędu {n}: {len(w)}, OEIS podaje {OEIS['polgrupa'][n]}")
    return w


def _z_elementow(el, mul):
    nr = {e: i for i, e in enumerate(el)}
    return np.array([[nr[mul(a, b)] for b in el] for a in el])


def _abelowa(*rz):
    return _z_elementow(list(product(*map(range, rz))), lambda a, b: tuple((x + y) % r for x, y, r in zip(a, b, rz)))


def _permutacyjna(*gen):
    e = tuple(range(len(gen[0])))
    el, kol = {e}, [e]
    for a in kol:
        for g in gen:
            b = tuple(a[x] for x in g)
            if b not in el:
                el.add(b)
                kol.append(b)
    return _z_elementow(sorted(el), lambda a, b: tuple(a[x] for x in b))


def _dihedralna(k):
    return _z_elementow([(r, s) for s in (0, 1) for r in range(k)],
                        lambda a, b: ((a[0] + (-b[0] if a[1] else b[0])) % k, a[1] ^ b[1]))


def _dicykliczna(k):                                          # rząd 4k; a^(2k)=1, b²=a^k, ba=a⁻¹b
    return _z_elementow([(r, s) for s in (0, 1) for r in range(2 * k)],
                        lambda a, b: ((a[0] + (-b[0] if a[1] else b[0]) + (k if a[1] and b[1] else 0)) % (2 * k), a[1] ^ b[1]))


@lru_cache(maxsize=None)
def grupy(n: int) -> tuple:
    w = [_abelowa(n)]
    w += {4: [_abelowa(2, 2)], 8: [_abelowa(2, 4), _abelowa(2, 2, 2), _dihedralna(4), _dicykliczna(2)], 9: [_abelowa(3, 3)],
          12: [_abelowa(2, 6), _dihedralna(6), _dicykliczna(3), _permutacyjna((1, 2, 0, 3), (1, 0, 3, 2))]}.get(n, [])
    if n in (6, 10, 14):
        w.append(_dihedralna(n // 2))
    podpisy = set()
    for m in w:
        if len(m) != n or not (m[m] == m[:, m]).all() or not all(len(set(x)) == n for x in [*m, *m.T]):
            raise AssertionError(f"tablica rzędu {n} nie jest grupą")
        t = Tablica(m)
        podpisy.add((t["przemienna"], tuple(sorted(t.rzedy()))))
    if len(w) != OEIS["grupa"][n] or len(podpisy) != len(w):  # w rzędach ≤ 15 te podpisy rozróżniają wszystkie grupy
        raise AssertionError(f"grupy rzędu {n}: {len(w)} tablic, {len(podpisy)} różnych podpisów")
    return tuple(w)


class Tablica(dict):
    """Leniwy słownik niezmienników półgrupy (także grupy) zadanej tablicą."""
    F = {
        "n": lambda s: len(s.m),
        "przemienna": lambda s: bool((s.m == s.m.T).all()),
        "idempotenty": lambda s: int((s.m.diagonal() == np.arange(len(s.m))).sum()),
        "pasmo": lambda s: s["idempotenty"] == s["n"],
        "polkrata": lambda s: s["pasmo"] and s["przemienna"],
        "ma_jedynke": lambda s: s.jedynka() is not None,
        "ma_zero": lambda s: s.zero() is not None,
        "lewo_skracalna": lambda s: all(len(set(r)) == s["n"] for r in s.m),
        "prawo_skracalna": lambda s: all(len(set(r)) == s["n"] for r in s.m.T),
        "jest_grupa": lambda s: s["lewo_skracalna"] and s["prawo_skracalna"],
        "regularna": lambda s: all(any(s.m[s.m[a, x], a] == a for x in range(s["n"])) for a in range(s["n"])),
        "odwrotna": lambda s: all(sum(s.m[s.m[a, x], a] == a and s.m[s.m[x, a], x] == x for x in range(s["n"])) == 1 for a in range(s["n"])),
        "nilpotentna_z_zerem": lambda s: s["ma_zero"] and s["idempotenty"] == 1,
        "rzad_kwadratu": lambda s: len(set(s.m.ravel().tolist())),
        "rzad_centrum": lambda s: int((s.m == s.m.T).all(1).sum()),
        "pary_przemienne": lambda s: int((s.m == s.m.T).sum()),
        "podpolgrupy": lambda s: len(s.podstruktury()),
        "min_generatorow": lambda s: s.ranga(),
        "monogeniczna": lambda s: s["min_generatorow"] == 1,
        "wykladnik": lambda s: reduce(lambda a, b: a * b // gcd(a, b), s.rzedy()),
        "maks_rzad_elementu": lambda s: max(s.rzedy()),
        "automorfizmy": lambda s: s.automorfizmy(),
        # tylko grupy:
        "inwolucje": lambda s: s.gr(lambda: sum(r == 2 for r in s.rzedy())),
        "klasy_sprzezonosci": lambda s: s.gr(lambda: s["pary_przemienne"] // s["n"]),   # lemat Burnside'a
        "rzad_komutanta": lambda s: s.gr(lambda: len(s.domknij({s.m[s.m[a, b], s.odw(s.m[b, a])] for a in range(s["n"]) for b in range(s["n"])}))),
        "podgrupy": lambda s: s.gr(lambda: len(s.podstruktury())),
        "podgrupy_normalne": lambda s: s.gr(lambda: sum(all(s.m[s.m[g, x], s.odw(g)] in H for g in range(s["n"]) for x in H) for H in s.podstruktury())),
        "prosta": lambda s: s.gr(lambda: s["podgrupy_normalne"] == 2),
    }

    def __init__(self, m):
        super().__init__()
        self.m = np.asarray(m)
        self._pod = None

    def __missing__(self, k):
        self[k] = v = self.F[k](self)
        return v

    def gr(self, f):
        return f() if self["jest_grupa"] else None

    def jedynka(self):
        ar = np.arange(len(self.m))
        return next((e for e in ar if (self.m[e] == ar).all() and (self.m[:, e] == ar).all()), None)

    def zero(self):
        return next((z for z in range(len(self.m)) if (self.m[z] == z).all() and (self.m[:, z] == z).all()), None)

    def odw(self, a):
        return int(np.nonzero(self.m[a] == self.jedynka())[0][0])

    def rzedy(self):
        """Rząd elementu = liczba różnych potęg (dla grup zwykły rząd elementu)."""
        w = []
        for a in range(len(self.m)):
            z, x = set(), a
            while x not in z:
                z.add(x)
                x = int(self.m[x, a])
            w.append(len(z))
        return w

    def domknij(self, G) -> frozenset:
        G = {int(x) for x in G}
        while True:
            N = G | {int(self.m[a, b]) for a in G for b in G}
            if N == G:
                return frozenset(G)
            G = N

    def podstruktury(self):
        """Niepuste podzbiory zamknięte na działanie."""
        if self._pod is None:
            zb = {self.domknij({a}) for a in range(len(self.m))}
            kol = list(zb)
            for H in kol:
                for a in range(len(self.m)):
                    if a not in H:
                        K = self.domknij(H | {a})
                        if K not in zb:
                            zb.add(K)
                            kol.append(K)
            self._pod = zb
        return self._pod

    def ranga(self):
        n = len(self.m)
        return next(k for k in range(1, n + 1) if any(len(self.domknij(c)) == n for c in combinations(range(n), k)))

    def automorfizmy(self):
        n = len(self.m)
        k = self["min_generatorow"]
        gen = next(c for c in combinations(range(n), k) if len(self.domknij(c)) == n)
        rz, ile = self.rzedy(), 0
        for ob in permutations(range(n), k):
            if any(rz[a] != rz[b] for a, b in zip(gen, ob)):
                continue
            f, ok = dict(zip(gen, ob)), True
            kol = list(gen)
            for x in kol:
                for g in gen:
                    y, z = int(self.m[x, g]), int(self.m[f[x], f[g]])
                    if y not in f:
                        f[y] = z
                        kol.append(y)
                    elif f[y] != z:
                        ok = False
            if ok and len(set(f.values())) == n:
                p = np.array([f[i] for i in range(n)])
                ile += bool((p[self.m] == self.m[np.ix_(p, p)]).all())
        return ile

    def opis(self):
        return f"{'grupa' if self['jest_grupa'] else 'półgrupa'} rzędu {len(self.m)}, tablica {self.m.tolist()}"


KLASY = {"graf": (Graf, grafy), "polgrupa": (Tablica, polgrupy), "grupa": (Tablica, grupy)}
TYLKO_GRUPY = {"inwolucje", "klasy_sprzezonosci", "rzad_komutanta", "podgrupy", "podgrupy_normalne", "prosta"}


@lru_cache(maxsize=None)
def obiekty(klasa: str, n: int) -> tuple:
    typ, zrodlo = KLASY[klasa]
    return tuple(typ(x) for x in zrodlo(n))


def slownik(klasa: str) -> list[str]:
    typ = KLASY[klasa][0]
    return [k for k in typ.F if klasa != "polgrupa" or k not in TYLKO_GRUPY]


def przenumeruj(ob, p):
    """Ten sam obiekt z innymi numerami elementów (kontrola: niezmienniki muszą się zgadzać)."""
    if isinstance(ob, Graf):
        inv = sorted(range(len(p)), key=p.__getitem__)
        return Graf(tuple(sum(1 << p[u] for u in _bity(ob.a[v])) for v in inv))
    inv = np.argsort(p)
    return Tablica(np.asarray(p)[ob.m[np.ix_(inv, inv)]])
