"""Uniwersum rzędu 4 ZAMKNIĘTE na izomorfizm (U4S): domknięcie U4 (dane/u4.npy) na wszystkie 24 przenumerowania elementów.

Po co: odsiew fałszu przez orbitę izomorfizmów (prawdziwosc.HeurystykaPrzyrostuSym) wymaga świata zamkniętego na izomorfizm.
U4 nim nie jest (mediana 1 obraz z 24 w U4). Prawo równościowe H jest niezmiennicze, więc W_H(U4S) = orbita(W_H(U4)).
Zastrzeżenie: U4S to nadal próbka magm rzędu 4 (domknięta), nie wszystkie 4^16; prawda świata dotyczy U4S.
Deterministyczne (liczone z u4.npy, ~1 s), kolejność = sortowanie leksykograficzne tablic. Hash: SHA256_U4S.

    python -m matylda_rdzen.uniwersum4s   # wypisuje rozmiar i hash
"""
from __future__ import annotations

import hashlib
from functools import lru_cache
from itertools import permutations

import numpy as np

N = 4
PERMS = list(permutations(range(N)))
SHA256_U4S = "aa5ccbed41b9640574f975907f04321f0c743f2b9e5a261cbf0cc56fd289af17"
_PW = (N ** np.arange(N * N)).astype(np.int64)


def _przenumeruj(U: np.ndarray, s) -> np.ndarray:
    s = np.asarray(s)
    V = np.empty_like(U)
    V[:, s[:, None], s[None, :]] = s[U]
    return V


@lru_cache(maxsize=None)
def wczytaj() -> np.ndarray:
    from .uniwersum4 import wczytaj as w4
    U = w4().astype(np.int64)
    A = np.concatenate([_przenumeruj(U, s) for s in PERMS]).reshape(-1, N * N)
    S = np.unique(A, axis=0).reshape(-1, N, N)
    S.setflags(write=False)
    return S


def kody(U: np.ndarray) -> np.ndarray:
    return (U.reshape(len(U), -1) * _PW).sum(1)


@lru_cache(maxsize=None)
def obrazy() -> np.ndarray:
    """J[σ, m] = indeks magmy σ(m) w U4S (24 × |U4S|)."""
    U = wczytaj()
    k = kody(U)
    order = np.argsort(k)
    out = []
    for s in PERMS:
        kk = kody(_przenumeruj(U, s))
        pos = order[np.searchsorted(k, kk, sorter=order)]
        assert (k[pos] == kk).all(), "U4S nie jest zamknięte na izomorfizm"
        out.append(pos)
    return np.stack(out)


def sha256() -> str:
    return hashlib.sha256(np.ascontiguousarray(wczytaj().astype(np.uint8)).tobytes()).hexdigest()


if __name__ == "__main__":
    print(len(wczytaj()), sha256())
