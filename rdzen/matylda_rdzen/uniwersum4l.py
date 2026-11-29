"""Pełny rząd 4 dla prawa łączności (rząd "4L"): WSZYSTKIE łączne magmy rzędu 4 na nośniku {0,1,2,3}.

Po co (prośba Michała 29.11 „przejrzyj w całości rząd 4”): test poza zakresem na U4S był pusty dla przesłanek
xy=x i xy=y, bo próbka nie zawiera tych półgrup. Tu nie ma próbki: wyliczenie z nawrotami daje wszystkie 3492
etykietowane półgrupy rzędu 4 (OEIS A023814: 1, 8, 113, 3492, ...). Dla H zawierającego „łączna” W_H w tym uniwersum
to więc DOKŁADNIE wszystkie magmy rzędu 4 spełniające H, a brak kontrprzykładu jest wyczerpujący w rzędzie 4.
Dla H bez łączności to uniwersum nie jest pełne i `swiat` odmawia.

Moduł nie zmienia swiat.py (hashe zamrożonych runnerów zostają nienaruszone). Kolejność = leksykograficzna tablic.

    python -m matylda_rdzen.uniwersum4l   # rozmiar i hash
"""
from __future__ import annotations

import hashlib
from functools import lru_cache
from itertools import product

import numpy as np

N = 4
LICZBA_OEIS = 3492
SHA256_U4L = "765a8d186b5a72e70ce70c3d737cf304da64a7530b0785492ed694e87f6f9843"   # sprawdzany w wczytaj()
RZAD = "4L"


def _wylicz() -> np.ndarray:
    t = [-1] * (N * N)
    out = []
    trojki = list(product(range(N), repeat=3))

    def ok():
        for x, y, z in trojki:
            xy, yz = t[x * N + y], t[y * N + z]
            if xy < 0 or yz < 0:
                continue
            a, b = t[xy * N + z], t[x * N + yz]
            if a >= 0 and b >= 0 and a != b:
                return False
        return True

    def rek(i):
        if i == N * N:
            out.append(tuple(t))
            return
        for v in range(N):
            t[i] = v
            if ok():
                rek(i + 1)
        t[i] = -1

    rek(0)
    return np.array(sorted(out), dtype=np.int64).reshape(-1, N, N)


@lru_cache(maxsize=None)
def wczytaj() -> np.ndarray:
    U = _wylicz()
    if len(U) != LICZBA_OEIS:
        raise AssertionError(f"Wyliczono {len(U)} półgrup rzędu 4, OEIS A023814 podaje {LICZBA_OEIS}")
    # pełna kontrola łączności po wyliczeniu (niezależna od przycinania w _wylicz)
    for m in U:
        for a, b, c in product(range(N), repeat=3):
            if m[m[a, b], c] != m[a, m[b, c]]:
                raise AssertionError("Magma w uniwersum 4L nie jest łączna")
    if sha256(U) != SHA256_U4L:
        raise AssertionError("Hash uniwersum 4L różni się od zamrożonego")
    U.setflags(write=False)
    return U


def sha256(U: np.ndarray | None = None) -> str:
    U = wczytaj() if U is None else U
    return hashlib.sha256(np.ascontiguousarray(U).tobytes()).hexdigest()


def czesci_prawa(H: str) -> list[str]:
    return H.split(" ∧ ")


@lru_cache(maxsize=None)
def swiat(H: str, slownik: str = "literaly"):
    """(world, concepts) jak w swiat.zbuduj_swiat, ale na pełnym rzędzie 4 łącznych magm. Wymaga „łączna” w H."""
    from .swiat import TOP, pojecia
    czesci = czesci_prawa(H)
    if "łączna" not in czesci:
        raise ValueError("Uniwersum 4L jest pełne tylko dla H zawierającego łączność")
    U = wczytaj()
    allc = pojecia(U)

    def _m(c):
        if c.startswith("L:"):
            from .prawa_losowe import maska_prawa
            return maska_prawa(c, U)
        return allc[c]
    maska = np.logical_and.reduce([_m(c) for c in czesci])
    world = np.nonzero(maska)[0]
    concepts = {k: v for k, v in allc.items() if k not in czesci}
    if slownik in ("literaly", "tylko_literaly"):
        lit = {f"{a}·{b}={c}": U[:, a, b] == c for a in range(N) for b in range(N) for c in range(N)}
        if slownik == "tylko_literaly":
            concepts = {}
        concepts.update(lit)
    elif slownik != "baza":
        raise ValueError(slownik)
    concepts[TOP] = np.ones(len(U), bool)
    return world, concepts


if __name__ == "__main__":
    U = wczytaj()
    print(len(U), sha256(U))
