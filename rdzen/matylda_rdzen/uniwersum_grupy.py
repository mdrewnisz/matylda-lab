"""Wszystkie etykietowane GRUPY rzędu 5 i 6 (rzędy "G5", "G6") jako dodatkowy zakres testu tez z rzędu 3 dla H z łącznością.

Po co (decyzja Michała 29.11, „Ruszaj”): trzy tezy TEST („quasigrupa ⇒ komutatywna”, „lewo-/prawo-skracalna ⇒ medialna”)
przechodzą wyczerpująco rzędy 3 i 4, a obala je S3 w rzędzie 6. Tu: tablice Z5 (rząd 5) oraz Z6 i S3 (rząd 6) i ich
wszystkie przenumerowania na nośniku {0,…,n−1}. Liczności: 5!/|Aut Z5| = 30 oraz 6!/|Aut Z6| + 6!/|Aut S3| = 360 + 120 = 480
(OEIS A034383: 1, 2, 3, 16, 30, 480). Że innych grup rzędu 5 i 6 nie ma, to klasyfikacja (wiedza spoza systemu).

ZAKRES: to tylko grupy, NIE wszystkie magmy (ani półgrupy) rzędu 5–6 spełniające H. Brak kontrprzykładu tu nic nie mówi
o niegrupach; obalenie jest ostateczne. Moduł nie zmienia swiat.py.
"""
from __future__ import annotations

import hashlib
from functools import lru_cache
from itertools import permutations, product

import numpy as np

LICZBY = {5: 30, 6: 480}
SHA256 = {5: "782c04ae93d73194b8815b862ff1e2e3c876c1eb30f0a93d5666f853e9f0059b",
          6: "e9e27f7fe5e20720251c15bafc55071c78bf70414050d8baad1cac19adbf1c25"}


def _cykliczna(n):
    return np.array([[(a + b) % n for b in range(n)] for a in range(n)])


def _s3():
    el = list(permutations(range(3)))                         # e jest pierwszy: (0,1,2)
    idx = {p: i for i, p in enumerate(el)}
    return np.array([[idx[tuple(p[q[k]] for k in range(3))] for q in el] for p in el])


def _przenumeruj(m, s):
    s = np.asarray(s)
    v = np.empty_like(m)
    v[s[:, None], s[None, :]] = s[m]
    return v


def _jest_grupa(m) -> bool:
    n = len(m)
    if any(m[m[a, b], c] != m[a, m[b, c]] for a, b, c in product(range(n), repeat=3)):
        return False
    return all(sorted(m[a]) == list(range(n)) and sorted(m[:, a]) == list(range(n)) for a in range(n))


@lru_cache(maxsize=None)
def wczytaj(n: int) -> np.ndarray:
    bazy = {5: [_cykliczna(5)], 6: [_cykliczna(6), _s3()]}[n]
    zb = {tuple(_przenumeruj(g, s).ravel()) for g in bazy for s in permutations(range(n))}
    U = np.array(sorted(zb), dtype=np.int64).reshape(-1, n, n)
    if len(U) != LICZBY[n]:
        raise AssertionError(f"Grup rzędu {n}: {len(U)}, oczekiwano {LICZBY[n]}")
    if not all(_jest_grupa(m) for m in U):
        raise AssertionError("Tablica w uniwersum grup nie jest grupą")
    if SHA256[n] is not None and sha256(n, U) != SHA256[n]:
        raise AssertionError(f"Hash uniwersum G{n} różni się od zamrożonego")
    U.setflags(write=False)
    return U


def sha256(n: int, U: np.ndarray | None = None) -> str:
    U = wczytaj(n) if U is None else U
    return hashlib.sha256(np.ascontiguousarray(U).tobytes()).hexdigest()


def rzad_z_nazwy(rzad) -> int:
    if isinstance(rzad, str) and rzad[:1] == "G" and rzad[1:].isdigit() and int(rzad[1:]) in LICZBY:
        return int(rzad[1:])
    raise ValueError(rzad)


@lru_cache(maxsize=None)
def swiat(H: str, n: int, slownik: str = "literaly"):
    """(world, concepts) na grupach rzędu n. Wymaga „łączna” w H (grupy są łączne; inne składniki H filtrują)."""
    from .swiat import TOP, pojecia
    czesci = H.split(" ∧ ")
    if "łączna" not in czesci:
        raise ValueError("Uniwersum grup jest zakresem tylko dla H zawierającego łączność")
    U = wczytaj(n)
    allc = pojecia(U)

    def _m(c):
        if c.startswith("L:"):
            from .prawa_losowe import maska_prawa
            return maska_prawa(c, U)
        return allc[c]
    world = np.nonzero(np.logical_and.reduce([_m(c) for c in czesci]))[0]
    concepts = {k: v for k, v in allc.items() if k not in czesci}
    if slownik in ("literaly", "tylko_literaly"):
        lit = {f"{a}·{b}={c}": U[:, a, b] == c for a in range(n) for b in range(n) for c in range(n)}
        if slownik == "tylko_literaly":
            concepts = {}
        concepts.update(lit)
    elif slownik != "baza":
        raise ValueError(slownik)
    concepts[TOP] = np.ones(len(U), bool)
    return world, concepts


if __name__ == "__main__":
    for n in LICZBY:
        print(n, len(wczytaj(n)), sha256(n))
