"""Rozpoznawanie prawdziwości kandydatur w puli snu (dev; wyniki/ROZMIAR3_RECENZJA_PO.md §4).

Sygnał symetrii (rząd 3; od 29.11 także uniwersum "4S" = U4 domknięte na izomorfizm, uniwersum4s.py): świat W_H to magmy spełniające równość H, więc jest zamknięty na izomorfizm (przenumerowanie elementów
permutacją σ zbioru {0, 1, 2}). Pojęcia bazowe są niezmiennicze, literał a·b=c przechodzi w σa·σb=σc. Badacz zna tylko magmy
widziane, ale jeśli zna m, to wie, że σ(m) też leży w świecie: obrazy znanych magm są „znane za darmo”. Analogicznie prawdziwa
krawędź A ⇒ B daje prawdziwe σA ⇒ σB. To założenie strukturalne o klasie światów (równościowe), nie dostęp do świata.
"""
from __future__ import annotations

import re
from functools import lru_cache
from itertools import permutations

import numpy as np

from .swiat import T

PERMS = list(permutations(range(3)))
_LIT = re.compile(r"^(\d)·(\d)=(\d)$")


@lru_cache(maxsize=None)
def _obrazy():
    """J[σ, m] = indeks magmy σ(m) w T (rząd 3)."""
    pw = 3 ** np.arange(9)
    out = []
    for s in PERMS:
        s = np.array(s)
        U = np.empty_like(T)
        U[:, s[:, None], s[None, :]] = s[T]
        out.append((U.reshape(len(U), -1) * pw).sum(1))
    return np.stack(out)


UNIWERSA = ("3", "4S")


def _uniwersum(nm: int, oczekiwane=None):
    """Uniwersum zamknięte na izomorfizm: (tablica obrazów J, permutacje).
    Rząd 3: pełne M3. Rząd 4: tylko U4S (uniwersum4s, U4 domknięte na izomorfizm); U4 i 4T nie są zamknięte → ValueError.
    oczekiwane ("3" albo "4S"): uniwersum zadeklarowane z góry; liczba magm musi mu odpowiadać (utwardzenie Z5 z PRAWDZIWOSC4).
    Bez deklaracji rozpoznanie idzie po liczbie magm i odmawia, gdy liczba pasuje do uniwersum niezamkniętego (U4)."""
    if oczekiwane is not None and oczekiwane not in UNIWERSA:
        raise ValueError(f"nieznane uniwersum {oczekiwane!r}; dozwolone: {UNIWERSA}")
    if nm == len(T) and oczekiwane in (None, "3"):
        return _obrazy(), PERMS
    from . import uniwersum4 as u4
    from . import uniwersum4s as u4s
    n4s = len(u4s.wczytaj())
    if nm == n4s and oczekiwane in (None, "4S") and nm != len(u4.wczytaj()):
        return u4s.obrazy(), u4s.PERMS
    raise ValueError(f"prz_sym wymaga uniwersum zamkniętego na izomorfizm: rząd 3 (pełne M3) albo \"4S\" (U4S); "
                     f"dostała {nm} magm (oczekiwane: {oczekiwane}); w rzędzie 4 (U4) użyj HeurystykaPrzyrostu(1)")


def orbita(magmy, nm: int = len(T)):
    """Indeksy magm: znane i ich obrazy izomorficzne (bez powtórzeń, posortowane)."""
    m = np.asarray(magmy, dtype=np.int64)
    if len(m) == 0:
        return m
    J, _ = _uniwersum(nm)
    return np.unique(J[:, m].ravel())


def sym_pojecie(nazwa, s):
    m = _LIT.match(nazwa)
    if not m:
        return nazwa
    a, b, c = (int(x) for x in m.groups())
    return f"{s[a]}·{s[b]}={s[c]}"


def sym_krawedzie(krawedzie, perms=PERMS):
    return {(sym_pojecie(a, s), sym_pojecie(b, s)) for a, b in krawedzie for s in perms}


# ---------------------------------------------------------------- ramiona dev

from .heurystyki import HeurystykaGrafu  # noqa: E402
from .heurystyki_przyrostu import porzadek_empiryczny  # noqa: E402
from .swiat import closure, klasy_i_redukcja  # noqa: E402
from .wyrocznie import WYSOKO, K_PACZKI, oceny_z_kolejnosci, zachlanny_przyrost  # noqa: E402


class HeurystykaPrzyrostuSym:
    """Heurystyka przyrostu (m = 1) z sygnałem symetrii.
    filtr: kandydatury obalone przez obraz znanej magmy idą na koniec (prawdopodobieństwo prawdy 0).
    ehat: porządek empiryczny Ê liczony na orbicie znanych magm zamiast na samych znanych.
    waga: opcjonalna funkcja (kandydaci, ctx, dozw) -> mnożnik przyrostu (P̂ prawdy).
    uniwersum: "3" albo "4S" — zadeklarowane uniwersum (sprawdzane z liczbą magm); None = rozpoznanie po liczbie magm."""

    def __init__(self, filtr=True, ehat=True, waga=None, nazwa=None, sym_potw=False, uniwersum=None):
        self.filtr, self.ehat, self.waga, self.sym_potw = filtr, ehat, waga, sym_potw
        self.uniwersum = uniwersum
        self.nazwa = nazwa or f"prz_sym[{'F' if filtr else ''}{'E' if ehat else ''}]"
        self._g = HeurystykaGrafu("oa+ob+kara")

    def ocen(self, kandydaci, ctx):
        p = ctx.pamiec
        nm = len(next(iter(p.concepts.values())))
        _, perms = _uniwersum(nm, self.uniwersum)   # ValueError poza uniwersami zamkniętymi na izomorfizm
        g = self._g.ocen(kandydaci, ctx)
        zo = orbita(ctx.znane_magmy, nm)
        E = porzadek_empiryczny(p.names, p.concepts, zo if self.ehat else ctx.znane_magmy, 1)
        R, idx = closure(p.names, set(E) | (sym_krawedzie(p.prawdziwe, perms) if self.sym_potw else set(p.prawdziwe)))
        D = {(a, b) for a in p.names for b in p.names if a != b and R[idx[a], idx[b]]}
        _, TRh = klasy_i_redukcja(p.names, D)
        obal = np.array([bool((p.concepts[k.a][zo] & ~p.concepts[k.b][zo]).any()) for k in kandydaci]) if self.filtr \
            else np.zeros(len(kandydaci), bool)
        dozw = [i for i in range(len(kandydaci)) if g[i] > -1e5 and not obal[i]]
        w = self.waga(kandydaci, ctx, dozw) if self.waga else None
        wybor = zachlanny_przyrost(p.names, p.prawdziwe, sorted(TRh), [kandydaci[i].a for i in dozw],
                                   [kandydaci[i].b for i in dozw], g[dozw], waga=w)
        remis = g.copy()
        remis[obal] -= 2 * WYSOKO * (K_PACZKI + 2)
        return oceny_z_kolejnosci(len(kandydaci), [dozw[j] for j in wybor], remis)


class WyroczniaPrawdyTRh:
    """Ramię kalibracyjne (rozbicie bramki): zna PRAWDĘ kandydatur, ale porządek bierze z Ê na znanych magmach (jak heur_przyrostu).
    Mierzy, ile daje sama znajomość prawdy przy kolejności heurystyki. Z ehat_orb=True Ê liczone na orbicie, jak w prz_sym
    (porównanie dla prz_sym; recenzja przed B2). Nie jest to sufit w sensie ścisłym (zachłanność, kolejne pule)."""

    def __init__(self, swiat, ehat_orb=False):
        self._sw, self.ehat_orb = swiat, ehat_orb
        self.nazwa = "prawda_TRh_orb" if ehat_orb else "prawda_TRh"
        self._g = HeurystykaGrafu("oa+ob+kara")

    def ocen(self, kandydaci, ctx):
        sw, p = self._sw, ctx.pamiec
        W, c = sw.world, sw.concepts
        g = self._g.ocen(kandydaci, ctx)
        zn = orbita(ctx.znane_magmy, len(next(iter(p.concepts.values())))) if self.ehat_orb else ctx.znane_magmy
        E = porzadek_empiryczny(p.names, p.concepts, zn, 1)
        R, idx = closure(p.names, set(E) | set(p.prawdziwe))
        D = {(a, b) for a in p.names for b in p.names if a != b and R[idx[a], idx[b]]}
        _, TRh = klasy_i_redukcja(p.names, D)
        prawdziwe = [i for i, k in enumerate(kandydaci) if g[i] > -1e5 and not (c[k.a][W] & ~c[k.b][W]).any()]
        wybor = zachlanny_przyrost(p.names, p.prawdziwe, sorted(TRh), [kandydaci[i].a for i in prawdziwe],
                                   [kandydaci[i].b for i in prawdziwe], g[prawdziwe])
        remis = g.copy()
        falsz = np.ones(len(kandydaci), bool)
        falsz[prawdziwe] = False
        remis[falsz] -= 2 * WYSOKO * (K_PACZKI + 2)
        return oceny_z_kolejnosci(len(kandydaci), [prawdziwe[j] for j in wybor], remis)


ARMS_DEV = {
    "sym_F": lambda: HeurystykaPrzyrostuSym(True, False),
    "sym_E": lambda: HeurystykaPrzyrostuSym(False, True),
    "sym_FE": lambda: HeurystykaPrzyrostuSym(True, True),
}


def waga_sym(p_inne=0.5):
    """P̂ = 1 dla kandydatur wynikających z symetrycznych obrazów krawędzi potwierdzonych, p_inne dla pozostałych."""
    def f(kandydaci, ctx, dozw):
        p = ctx.pamiec
        R, idx = closure(p.names, sym_krawedzie(p.prawdziwe))
        return [1.0 if R[idx[kandydaci[i].a], idx[kandydaci[i].b]] else p_inne for i in dozw]
    return f


def waga_kalibrowana(p_min=0.2):
    """P̂ z własnej historii badacza: odsetek prawdziwych wśród sprawdzonych kandydatur ze snu (wygładzony, Beta(1,1));
    1 dla wynikających z obrazów symetrycznych. Bez świata: używa tylko statusów w pamięci."""
    def f(kandydaci, ctx, dozw):
        p = ctx.pamiec
        sen = [s for e, s in p.status.items() if p.genealogia.get(e, "").startswith("sen")]
        c = (sum(s == "skontrowana" for s in sen) + 1) / (len(sen) + 2)
        R, idx = closure(p.names, sym_krawedzie(p.prawdziwe))
        return [1.0 if R[idx[kandydaci[i].a], idx[kandydaci[i].b]] else max(c, p_min) for i in dozw]
    return f


def waga_fB():
    """P̂ rosnące z częstością następnika B na orbicie znanych magm (AUC w puli po filtrze ≈ 0,58): 0,5 + 0,5·fB."""
    def f(kandydaci, ctx, dozw):
        zo = orbita(ctx.znane_magmy)
        c = ctx.pamiec.concepts
        return [0.5 + 0.5 * float(c[kandydaci[i].b][zo].mean()) for i in dozw]
    return f


ARMS_DEV_R2 = {
    "sym_FES": lambda: HeurystykaPrzyrostuSym(True, True, sym_potw=True),
    "sym_FE_fB": lambda: HeurystykaPrzyrostuSym(True, True, waga_fB()),
    "sym_FE": lambda: HeurystykaPrzyrostuSym(True, True),
    "sym_FE_w5": lambda: HeurystykaPrzyrostuSym(True, True, waga_sym(0.5)),
    "sym_FE_w2": lambda: HeurystykaPrzyrostuSym(True, True, waga_sym(0.2)),
    "sym_FE_wk": lambda: HeurystykaPrzyrostuSym(True, True, waga_kalibrowana()),
}
