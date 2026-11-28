"""Test rozpoznawania prawdziwości w puli snu (PREREJESTRACJA_PRAWDZIWOSC.md). Jedno uruchomienie, czyste drzewo, bez nadpisywania.
Runner sprawdza przed startem: hashe plików z KOD (SHA niżej), WŁASNY hash względem linii „RUNNER_SHA256:” w prerejestracji,
hash listy praw i linię statusu. Zapisuje skład puli w każdym śnie (Z3 recenzji ROZMIAR3) i rozdziela prawa nieważne od rezerw.

    PYTHONPATH=. python -m matylda_rdzen.prawdziwosc_walidacja [--hashe]
"""
from __future__ import annotations

import json
import re
import subprocess

import numpy as np

from .heur4_walidacja import _koniec, _okno, kategoria
from .heurystyki import HeurystykaGrafu
from .heurystyki_przyrostu import HeurystykaPrzyrostu
from .petla import uruchom
from .prawdziwosc import HeurystykaPrzyrostuSym, WyroczniaPrawdyTRh, orbita
from .s0 import ci95
from .s1 import CEX, ROOT, SLOWNIK, _sha
from .s1b import BUDZET_DNIA, BUDZET_SNU, PROG_WAZNOSCI, roznice
from .swiat import zbuduj_swiat
from .wyrocznie import IntuicjaWyroczniaPrzyrostu

SWIAT = "T1"
RZAD = 3
SEEDS = range(5010, 5070)
RAMIONA = ("heur_grafu", "heur_przyrostu", "prz_sym", "wyrocznia_przyrostu", "prawda_TRh", "prawda_TRh_orb", "sym_F", "sym_E")
TEST, BAZA = "prz_sym", "heur_przyrostu"
PRAWA_PLIK = ROOT / "wyniki" / "prawdziwosc_prawa.json"
PRERE = ROOT / "PREREJESTRACJA_PRAWDZIWOSC.md"
KOD = ("prawdziwosc.py", "prawdziwosc_dev.py", "prawdziwosc_wybor_praw.py", "heurystyki.py", "heurystyki_przyrostu.py", "wyrocznie.py",
       "heur4_walidacja.py", "s1b.py", "s1.py", "s0.py", "intuicja.py", "fazy.py", "petla.py", "pamiec.py", "swiat.py",
       "prawa_losowe.py", "rozmiar3_wybor_praw.py", "przyrost_wybor_praw.py", "heur4_dev.py", "przyrost_dev.py",
       "przyrost_walidacja.py", "lmm_trening.py", "heurystyki4.py")
NA_ANALIZE = 5      # pierwsze 5 WAŻNYCH praw przedziału w kolejności generatora (z 7 prerejestrowanych)
SHA = {}            # wypełniane przy zamrożeniu (python -m matylda_rdzen.prawdziwosc_walidacja --hashe)


def status_zamrozona(tekst):
    return re.search(r"^Status: \*\*ZAMROŻONA\*\*", tekst, flags=re.M) is not None


def prawa():
    w = json.loads(PRAWA_PLIK.read_text(encoding="utf-8"))
    return {g: [x[0] for x in w["prawa"][g]] for g in ("male", "duze")}


def intuicja(r, sw):
    return {"heur_grafu": lambda: HeurystykaGrafu("oa+ob+kara"), "heur_przyrostu": lambda: HeurystykaPrzyrostu(1),
            "prz_sym": lambda: HeurystykaPrzyrostuSym(True, True), "wyrocznia_przyrostu": lambda: IntuicjaWyroczniaPrzyrostu(sw),
            "prawda_TRh": lambda: WyroczniaPrawdyTRh(sw), "prawda_TRh_orb": lambda: WyroczniaPrawdyTRh(sw, True),
            "sym_F": lambda: HeurystykaPrzyrostuSym(True, False), "sym_E": lambda: HeurystykaPrzyrostuSym(False, True)}[r]()


class _SkladPuli:
    """Opakowanie TYLKO do dziennika: skład puli w każdym śnie. Prawdę liczy runner ze świata; intuicja jej nie dostaje."""

    def __init__(self, inner, sw):
        self.inner, self.sw, self.nazwa, self.log = inner, sw, inner.nazwa, []

    def ocen(self, kandydaci, ctx):
        sc = self.inner.ocen(kandydaci, ctx)
        W, c = self.sw.world, self.sw.concepts
        zo = orbita(ctx.znane_magmy)
        pr = np.array([not (c[k.a][W] & ~c[k.b][W]).any() for k in kandydaci])
        ob = np.array([bool((c[k.a][zo] & ~c[k.b][zo]).any()) for k in kandydaci])
        top = np.argsort(-np.asarray(sc, float), kind="stable")[:10]
        self.log.append([len(kandydaci), int(pr.sum()), int(ob.sum()), int((pr & ~ob).sum()), int(pr[top].sum()), len(top),
                         len(ctx.znane_magmy), len(zo)])
        return sc


POLA_PULI = ("pula", "prawdziwe", "obalone_orbita", "prawdziwe_po_filtrze", "prawdziwe_wybrane", "wybrane", "znane", "orbita")


def _komorka(arg):
    H, seeds = arg
    sw = zbuduj_swiat(H, RZAD, SLOWNIK)
    run = {}
    for s in seeds:
        for r in RAMIONA:
            it = _SkladPuli(intuicja(r, sw), sw)
            pr = uruchom(H, s, "S", budzet=BUDZET_DNIA, budzet_snu=BUDZET_SNU, rzad=RZAD, slownik=SLOWNIK, cex_cap=CEX, intuicja=it)
            run[(SWIAT, H, s, r)] = dict(wyw=pr.wywolania, krzywa=pr.dziennik.krzywa, d1=pr.dziennik.koniec_dnia1,
                                         pula=bool(pr.dziennik.pula_snu1), sklad=it.log)
    return run


def zbierz(lista, seeds, procesy=4):
    from multiprocessing import Pool
    run = {}
    with Pool(procesy) as p:
        for r in p.map(_komorka, [(H, list(seeds)) for H in lista]):
            run.update(r)
    return run


def sklad(run, H, r, seeds):
    """Średnie po snach i ziarnach (opisowo)."""
    L = [x for s in seeds for x in run[(SWIAT, H, s, r)]["sklad"]]
    if not L:
        return None
    A = np.array(L, float)
    d = dict(zip(POLA_PULI, A.mean(0).round(2).tolist()))
    d["sny"] = len(L)
    d["udzial_prawdziwych"] = round(float(A[:, 1].sum() / max(A[:, 0].sum(), 1)), 3)
    d["udzial_prawdziwych_po_filtrze"] = round(float(A[:, 3].sum() / max((A[:, 0] - A[:, 2]).sum(), 1)), 3)
    d["precyzja_wybranych"] = round(float(A[:, 4].sum() / max(A[:, 5].sum(), 1)), 3)
    S1 = np.array([run[(SWIAT, H, s, r)]["sklad"][0] for s in seeds if run[(SWIAT, H, s, r)]["sklad"]], float)
    d["precyzja_wybranych_snu1"] = round(float(S1[:, 4].sum() / max(S1[:, 5].sum(), 1)), 3) if len(S1) else None   # Z2: pula 1. snu wspólna
    return d


def waznosc(run, H, seeds):
    """Jak s1b.waznosc, ale na ramieniu heur_grafu (tu nie ma ramienia losowego). Pula 1. snu zależy tylko od wspólnego dnia 1."""
    sen = float(np.mean([bool(run[(SWIAT, H, s, "heur_grafu")]["pula"]) for s in seeds]))
    limit = float(np.mean([run[(SWIAT, H, s, "heur_grafu")]["d1"] >= BUDZET_DNIA for s in seeds]))
    return sen, limit


def werdykt(km, kd):
    """Tabela §4 prerejestracji."""
    if "gorsza" in (km, kd):
        return f"WYNIK NEGATYWNY: prz_sym gorsza od heur_przyrostu (małe: {km}; duże: {kd})"
    if km == kd == "lepsza":
        return "WYNIK: prz_sym lepsza od heur_przyrostu w małych i w dużych światach (małe: lepsza; duże: lepsza)"
    if "lepsza" in (km, kd):
        return f"WYNIK CZĘŚCIOWY: prz_sym lepsza w jednym przedziale (małe: {km}; duże: {kd})"
    if km == kd == "nieinformatywny":
        return "NIEINFORMATYWNY (małe: nieinformatywny; duże: nieinformatywny)"
    uw = "; jeden przedział nieinformatywny" if "nieinformatywny" in (km, kd) else ""      # Z5
    return f"H_P NIEPOTWIERDZONA (małe: {km}; duże: {kd}{uw})"


def analiza(run, P, seeds):
    out = {"kontrasty": {}, "grupy": {}, "waznosc": {}, "roznice_per_ziarno": {}, "sklad_puli": {}}
    for g, lista in P.items():
        wazne_all = []
        for H in lista:
            sen, lim = waznosc(run, H, seeds)
            out["waznosc"][H] = {"pula_snu1": sen, "dzien_na_limicie": lim, "wazne": sen >= PROG_WAZNOSCI}
            if sen >= PROG_WAZNOSCI:
                wazne_all.append(H)
        wazne = wazne_all[:NA_ANALIZE]
        q = {"prawa_wazne_analizowane": wazne, "prawa_niewazne": [H for H in lista if H not in wazne_all],
             "rezerwy_niewykorzystane": [H for H in wazne_all if H not in wazne],
             "bramka_prawa": [], "lepsza": [], "gorsza": []}
        for H in wazne:
            for x, y in ((TEST, BAZA), ("wyrocznia_przyrostu", BAZA), ("prawda_TRh", BAZA), ("prawda_TRh_orb", BAZA),
                         ("sym_F", BAZA), ("sym_E", BAZA), (TEST, "heur_grafu"), (BAZA, "heur_grafu"), ("wyrocznia_przyrostu", TEST)):
                k = f"{g}|{x}-{y}|{H}"
                out["kontrasty"][k + "|pole"] = ci95(roznice(run, SWIAT, H, x, y, seeds))
                out["kontrasty"][k + "|stale_okno"] = _okno(run, SWIAT, H, x, y, seeds)
                out["kontrasty"][k + "|koncowe"] = _koniec(run, SWIAT, H, x, y, seeds)
            out["roznice_per_ziarno"][H] = [float(v) for v in roznice(run, SWIAT, H, TEST, BAZA, seeds)]
            m, lo, hi = out["kontrasty"][f"{g}|{TEST}-{BAZA}|{H}|pole"]
            wm = out["kontrasty"][f"{g}|wyrocznia_przyrostu-{BAZA}|{H}|pole"]
            pm = out["kontrasty"][f"{g}|prawda_TRh_orb-{BAZA}|{H}|pole"][0]
            if wm[1] > 0:
                q["bramka_prawa"].append(H)
            (q["lepsza"] if lo > 0 else q["gorsza"] if hi < 0 else []).append(H)
            out["kontrasty"][f"{g}|ulamek_luki|{H}"] = (m / wm[0]) if wm[0] > 0 else None
            out["kontrasty"][f"{g}|ulamek_prawdy_orb|{H}"] = (m / pm) if pm > 0 else None    # (TEST − BAZA) / (prawda_TRh_orb − BAZA)
        for H in lista:
            out["sklad_puli"][H] = {r: sklad(run, H, r, seeds) for r in (BAZA, TEST, "wyrocznia_przyrostu")}
        q["kategoria"] = kategoria(q["lepsza"], q["gorsza"], wazne, q["bramka_prawa"])
        out["grupy"][g] = q
    out["G"] = werdykt(out["grupy"]["male"]["kategoria"], out["grupy"]["duze"]["kategoria"])
    return out


def main():
    dirty = subprocess.run(["git", "status", "--porcelain", "."], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    if dirty:
        raise SystemExit(f"drzewo rdzen/ ma niezacommitowane zmiany:\n{dirty}")
    wyj = ROOT / "wyniki" / "prawdziwosc_walidacja.json"
    if wyj.exists():
        raise SystemExit(f"{wyj} już istnieje, nie nadpisuję.")
    prer = PRERE.read_text(encoding="utf-8")
    m = re.search(r"RUNNER_SHA256: `?([0-9a-f]{64})", prer)
    if not m or m.group(1) != _sha(ROOT / "matylda_rdzen" / "prawdziwosc_walidacja.py"):
        raise SystemExit("runner niezgodny z hashem w prerejestracji")
    if set(SHA) != set(KOD) or not status_zamrozona(prer):
        raise SystemExit("prerejestracja niezamrożona")
    for f, h in SHA.items():
        if _sha(ROOT / "matylda_rdzen" / f) != h:
            raise SystemExit(f"{f} zmieniony po zamrożeniu")
    if "PRAWA_SHA256: " + _sha(PRAWA_PLIK) not in prer:
        raise SystemExit("lista praw niezgodna z prerejestracją")
    P = prawa()
    run = zbierz(P["male"] + P["duze"], SEEDS)
    w = {"commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
         "prerejestracja_sha256": _sha(PRERE), "pola_puli": POLA_PULI,
         "kod_sha256": {f: _sha(ROOT / "matylda_rdzen" / f) for f in KOD + ("prawdziwosc_walidacja.py",)}, **analiza(run, P, SEEDS)}
    wyj.write_text(json.dumps(w, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: w[k] for k in ("grupy", "G")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    import sys
    if "--hashe" in sys.argv:
        print(json.dumps({f: _sha(ROOT / "matylda_rdzen" / f) for f in KOD}, indent=1))
    else:
        main()
