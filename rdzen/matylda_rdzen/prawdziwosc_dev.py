"""Dewelopment: rozpoznawanie prawdziwości kandydatur w puli snu (po ROZMIAR3, wyniki/ROZMIAR3_RECENZJA_PO.md §3–4).

Rząd 3, klasa większych termów (generator praw ziarno 9595, nowe), protokół S-1b, ziarna 2090–2099 (dev).
Krok 1 (--log): zapis składu puli w każdym śnie na ścieżce heur_przyrostu: cechy kandydatur widoczne dla badacza
+ etykieta prawdy (tylko do analizy, intuicja jej nie widzi) → wyniki/prawdziwosc_dev_pule.json (w repo spakowane gzip).
Krok 2 (domyślnie): ramiona na tych samych światach i ziarnach → wyniki/prawdziwosc_dev.json.
    PYTHONPATH=. python -m matylda_rdzen.prawdziwosc_dev [--log] [--potw]
"""
from __future__ import annotations

import json
import sys
from multiprocessing import Pool

import numpy as np

from .heurystyki import HeurystykaGrafu
from .heurystyki_przyrostu import HeurystykaPrzyrostu, porzadek_empiryczny
from .petla import uruchom
from .przyrost_wybor_praw import losuj_prawa_duze
from .s0 import ci95
from .s1 import CEX, ROOT, SLOWNIK, pole
from .s1b import BUDZET_DNIA, BUDZET_SNU
from .swiat import zbuduj_swiat
from .wyrocznie import IntuicjaWyroczniaPrzyrostu

GENERATOR = 9595
POTW = "--potw" in sys.argv
R2 = "--r2" in sys.argv          # druga runda wariantów (wagi P̂) na tych samych światach i ziarnach dev
SEEDS = range(5000, 5010) if POTW else range(2090, 2100)
N_DEV = 24


def prawdziwa(sw, a, b):
    W, c = sw.world, sw.concepts
    return bool(not (c[a][W] & ~c[b][W]).any())


def swiaty_dev(liczba=N_DEV, pomin=0):
    """Pierwsze prawa z generatora 9595 z |TR| ≥ 15 i ≥ 20 magmami, różne światy; połowa < 300 magm, połowa ≥ 300."""
    male, duze, widziane = [], [], set()
    for H in losuj_prawa_duze(4000, GENERATOR):
        sw = zbuduj_swiat(H, 3, SLOWNIK)
        k = tuple(sw.world)
        if len(sw.world) < 20 or len(sw.TR) < 15 or k in widziane:
            continue
        widziane.add(k)
        (male if len(sw.world) < 300 else duze).append(H)
        if len(male) >= pomin + liczba // 2 and len(duze) >= pomin + liczba // 2:
            break
    return male[pomin:pomin + liczba // 2] + duze[pomin:pomin + liczba // 2]


def cechy(kandydaci, ctx):
    """Cechy widoczne dla badacza (bez świata). Zwraca słownik list."""
    p = ctx.pamiec
    obs = np.asarray(list(dict.fromkeys(p.obserwacje)), dtype=np.int64)
    cex = np.asarray([m for m in dict.fromkeys(p.kontrprzyklady) if m not in set(p.obserwacje)], dtype=np.int64)
    zn = np.asarray(ctx.znane_magmy, dtype=np.int64)
    E = porzadek_empiryczny(p.names, p.concepts, ctx.znane_magmy, 1)
    from .prawdziwosc import orbita, sym_krawedzie
    from .swiat import closure
    zo = orbita(zn)
    Rs, idx = closure(p.names, sym_krawedzie(p.prawdziwe))
    out = {k: [] for k in ("smiale", "s", "s_obs", "s_cex", "fA_obs", "fB_obs", "fA", "fB", "nB_notA", "obal_orb", "s_orb", "wyn_sym")}
    for k in kandydaci:
        A, B = p.concepts[k.a], p.concepts[k.b]
        out["smiale"].append(int(k.zrodlo == "sen:smiale"))
        out["s"].append(int(A[zn].sum()))
        out["s_obs"].append(int(A[obs].sum()))
        out["s_cex"].append(int(A[cex].sum()) if len(cex) else 0)
        out["fA_obs"].append(float(A[obs].mean()))
        out["fB_obs"].append(float(B[obs].mean()))
        out["fA"].append(float(A[zn].mean()))
        out["fB"].append(float(B[zn].mean()))
        out["nB_notA"].append(int((B[zn] & ~A[zn]).sum()))
        out["obal_orb"].append(int((A[zo] & ~B[zo]).any()))
        out["s_orb"].append(int(A[zo].sum()))
        out["wyn_sym"].append(int(Rs[idx[k.a], idx[k.b]]))
    return out, {"n_obs": int(len(obs)), "n_cex": int(len(cex)), "n_znane": int(len(zn)), "n_orb": int(len(zo)), "E": len(E),
                 "pula": len(kandydaci), "potwierdzone": len(p.prawdziwe)}


class LogujacaIntuicja:
    """Opakowanie: zapisuje pulę (cechy + prawdę) i deleguje ocenę. Prawda trafia tylko do dziennika."""

    def __init__(self, inner, sw):
        self.inner, self.sw, self.nazwa, self.log = inner, sw, inner.nazwa, []

    def ocen(self, kandydaci, ctx):
        sc = inner = self.inner.ocen(kandydaci, ctx)
        f, g = cechy(kandydaci, ctx)
        f["prawda"] = [int(prawdziwa(self.sw, k.a, k.b)) for k in kandydaci]
        top = np.argsort(-np.asarray(inner, float), kind="stable")[:10]
        f["wybrana"] = [int(i in set(top.tolist())) for i in range(len(kandydaci))]
        self.log.append({"glob": g, "cechy": f})
        return sc


def _log(arg):
    H = arg
    sw = zbuduj_swiat(H, 3, SLOWNIK)
    out = []
    for s in SEEDS:
        it = LogujacaIntuicja(HeurystykaPrzyrostu(1), sw)
        uruchom(H, s, "S", budzet=BUDZET_DNIA, budzet_snu=BUDZET_SNU, rzad=3, slownik=SLOWNIK, cex_cap=CEX, intuicja=it)
        out.append({"seed": s, "sny": it.log})
    return {"H": H, "magmy": int(len(sw.world)), "TR": len(sw.TR), "przebiegi": out}


def ramiona(sw):
    from .prawdziwosc import WyroczniaPrawdyTRh, ARMS_DEV, ARMS_DEV_R2
    if R2:
        return {"grafu": HeurystykaGrafu("oa+ob+kara"), "prz": HeurystykaPrzyrostu(1), "wyr_prz": IntuicjaWyroczniaPrzyrostu(sw),
                **{k: f() for k, f in ARMS_DEV_R2.items()}}
    r = {"grafu": HeurystykaGrafu("oa+ob+kara"), "prz": HeurystykaPrzyrostu(1), "wyr_prz": IntuicjaWyroczniaPrzyrostu(sw),
         "prawda_TRh": WyroczniaPrawdyTRh(sw), "prawda_TRh_orb": WyroczniaPrawdyTRh(sw, True)}
    r.update({k: f() for k, f in ARMS_DEV.items()})
    return r


def _ramiona(H):
    sw = zbuduj_swiat(H, 3, SLOWNIK)
    out = {}
    for s in SEEDS:
        res = {nm: uruchom(H, s, "S", budzet=BUDZET_DNIA, budzet_snu=BUDZET_SNU, rzad=3, slownik=SLOWNIK, cex_cap=CEX, intuicja=it)
               for nm, it in ramiona(sw).items()}
        d1 = res["grafu"].dziennik.koniec_dnia1
        b = min(r.wywolania for r in res.values())
        out[s] = {nm: pole(r.dziennik.krzywa, d1, b) for nm, r in res.items()}
        out[s]["_pula"] = bool(res["grafu"].dziennik.pula_snu1)
        out[s]["_prec"] = {nm: (r.dziennik.ze_snu_prawdziwe, r.dziennik.ze_snu_sprawdzone) for nm, r in res.items()}
    return H, int(len(sw.world)), out


def podsumuj(R, baza="prz"):
    nazwy = [k for k in R[0][2][SEEDS[0]] if not k.startswith("_")]
    for x in nazwy:
        if x == baza:
            continue
        per, plus, minus, ul = [], 0, 0, []
        for H, n, o in R:
            d = np.array([o[s][x] - o[s][baza] for s in SEEDS])
            _, lo, hi = ci95(d)
            per.append(d.mean()); plus += lo > 0; minus += hi < 0
            luka = np.mean([o[s]["wyr_prz"] - o[s][baza] for s in SEEDS])
            ul.append(d.mean() / luka if luka > 0.3 else np.nan)
        prec = np.mean([sum(o[s]["_prec"][x][0] for s in SEEDS) / max(1, sum(o[s]["_prec"][x][1] for s in SEEDS)) for _, _, o in R])
        print(f"{x:14s} − {baza}: śr {np.mean(per):+.3f} med {np.median(per):+.3f}  >0: {plus:2d}  <0: {minus:2d}"
              f"  ułamek luki (med) {np.nanmedian(ul):+.2f}  precyzja snu {prec:.2f}")


if __name__ == "__main__":
    L = swiaty_dev(N_DEV, pomin=N_DEV // 2 if POTW else 0)
    with Pool(4) as p:
        if "--log" in sys.argv:
            R = p.map(_log, L)
            (ROOT / "wyniki" / ("prawdziwosc_dev_pule_potw.json" if POTW else "prawdziwosc_dev_pule.json")).write_text(
                json.dumps(R, ensure_ascii=False), encoding="utf-8")
            print(len(R), "praw zapisanych")
        else:
            R = p.map(_ramiona, L)
            (ROOT / "wyniki" / ("prawdziwosc_dev_potw.json" if POTW else "prawdziwosc_dev_r2.json" if R2 else "prawdziwosc_dev.json")).write_text(
                json.dumps(R, ensure_ascii=False), encoding="utf-8")
            podsumuj(R)
