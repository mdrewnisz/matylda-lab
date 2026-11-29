"""DEV (nie walidacja): odsiew fałszu przez orbitę izomorfizmów w rzędzie 4 na uniwersum U4S (uniwersum4s.py).
Światy deweloperskie: prawa z heur4_dev.swiaty_dev (generator 4444, już zużyty na dev HEUR4) liczone na U4S.
Ramiona: heur_przyrostu (baza, obecna domyślna w rzędzie 4), prz_sym[FE], wyrocznia_przyrostu (bramka), prawda_TRh_orb (sufit prawdy).
Miara: pole pod krzywą pokrycia TR po dniu 1 przy równym budżecie (s1b.roznice), protokół S-1b. Ziarna dev: 5180–5189.

    PYTHONPATH=. python -m matylda_rdzen.prawdziwosc4_dev [liczba_swiatow]
"""
from __future__ import annotations

import json
import sys

import numpy as np

from .heur4_dev import swiaty_dev
from .heurystyki_przyrostu import HeurystykaPrzyrostu
from .petla import uruchom
from .prawdziwosc import HeurystykaPrzyrostuSym, WyroczniaPrawdyTRh, orbita
from .s0 import ci95
from .s1 import CEX, ROOT, SLOWNIK
from .s1b import BUDZET_DNIA, BUDZET_SNU, roznice
from .swiat import zbuduj_swiat
from .wyrocznie import IntuicjaWyroczniaPrzyrostu

RZAD = "4S"
SWIAT = "U4S"
SEEDS = range(5180, 5190)
RAMIONA = ("heur_przyrostu", "prz_sym", "wyrocznia_przyrostu", "prawda_TRh_orb")


def intuicja(r, sw):
    return {"heur_przyrostu": lambda: HeurystykaPrzyrostu(1), "prz_sym": lambda: HeurystykaPrzyrostuSym(True, True),
            "wyrocznia_przyrostu": lambda: IntuicjaWyroczniaPrzyrostu(sw), "prawda_TRh_orb": lambda: WyroczniaPrawdyTRh(sw, True)}[r]()


class _Sklad:
    def __init__(self, inner, sw):
        self.inner, self.sw, self.nazwa, self.log = inner, sw, inner.nazwa, []

    def ocen(self, kandydaci, ctx):
        sc = self.inner.ocen(kandydaci, ctx)
        W, c = self.sw.world, self.sw.concepts
        zo = orbita(ctx.znane_magmy, len(next(iter(c.values()))))
        pr = np.array([not (c[k.a][W] & ~c[k.b][W]).any() for k in kandydaci])
        ob = np.array([bool((c[k.a][zo] & ~c[k.b][zo]).any()) for k in kandydaci])
        self.log.append([len(kandydaci), int(pr.sum()), int(ob.sum()), int((pr & ob).sum()), len(ctx.znane_magmy), len(zo)])
        return sc


def komorka(H):
    sw = zbuduj_swiat(H, RZAD, SLOWNIK)
    run = {}
    for s in SEEDS:
        for r in RAMIONA:
            it = _Sklad(intuicja(r, sw), sw)
            pr = uruchom(H, s, "S", budzet=BUDZET_DNIA, budzet_snu=BUDZET_SNU, rzad=RZAD, slownik=SLOWNIK, cex_cap=CEX, intuicja=it)
            run[(SWIAT, H, s, r)] = dict(wyw=pr.wywolania, krzywa=pr.dziennik.krzywa, d1=pr.dziennik.koniec_dnia1,
                                         pula=bool(pr.dziennik.pula_snu1), sklad=it.log)
    return H, len(sw.world), len(sw.TR), run


def main(n=12):
    from multiprocessing import Pool
    prawa = swiaty_dev(n)
    with Pool(4) as p:
        wyn = p.map(komorka, prawa)
    rap = []
    for H, nW, nTR, run in wyn:
        d = roznice(run, SWIAT, H, "prz_sym", "heur_przyrostu", SEEDS)
        w = roznice(run, SWIAT, H, "wyrocznia_przyrostu", "heur_przyrostu", SEEDS)
        t = roznice(run, SWIAT, H, "prawda_TRh_orb", "heur_przyrostu", SEEDS)
        L = np.array([x for s in SEEDS for x in run[(SWIAT, H, s, "heur_przyrostu")]["sklad"]] or [[0] * 6], float)
        rap.append({"H": H, "W": nW, "TR": nTR, "pula_snu1": float(np.mean([run[(SWIAT, H, s, "heur_przyrostu")]["pula"] for s in SEEDS])),
                    "sym-prz": ci95(d), "wyr-prz": ci95(w), "prawdaorb-prz": ci95(t),
                    "ulamek_luki": float(d.mean() / w.mean()) if w.mean() > 0 else None,
                    "udzial_prawdy_w_puli": float(L[:, 1].sum() / max(L[:, 0].sum(), 1)),
                    "obalone_orbita_w_puli": float(L[:, 2].sum() / max(L[:, 0].sum(), 1)),
                    "obalone_prawdziwe_BLAD": int(L[:, 3].sum()),
                    "lepsza": bool(ci95(d)[1] > 0), "gorsza": bool(ci95(d)[2] < 0)})
    out = ROOT / "wyniki" / "prawdziwosc4_dev.json"
    out.write_text(json.dumps(rap, ensure_ascii=False, indent=1), encoding="utf-8")
    for r in rap:
        print(f"{r['H'][:38]:38s} W={r['W']:6d} pula={r['pula_snu1']:.1f} sym-prz={r['sym-prz'][0]:7.2f} [{r['sym-prz'][1]:6.2f},{r['sym-prz'][2]:6.2f}] "
              f"luka={r['ulamek_luki'] if r['ulamek_luki'] is None else round(r['ulamek_luki'], 2)} prawda={r['udzial_prawdy_w_puli']:.2f} "
              f"obal_orb={r['obalone_orbita_w_puli']:.2f} BLAD={r['obalone_prawdziwe_BLAD']}")
    print("lepsza", sum(r["lepsza"] for r in rap), "gorsza", sum(r["gorsza"] for r in rap), "z", len(rap))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 12)
