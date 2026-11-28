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
SHA = {
 "prawdziwosc.py": "73c194da09afc67a835c1677862b9ea467f34355ab52629010aff4054d49be42",
 "prawdziwosc_dev.py": "96e8f2f792a6ed108e22b1d5a7921ec65b85fdc5b4b0f22a273cbe6b26a83a08",
 "prawdziwosc_wybor_praw.py": "5e33e23a96e120ad66eaddee3473f3f679e73b55bd111d2881ff54ac38b32087",
 "heurystyki.py": "bbbf3a71c2da07d94391a35c8f865ba0c99f12d53f60e7510d0075bca5ed8931",
 "heurystyki_przyrostu.py": "fec8b2f092591414fa2f5a6eee50497974bbac992ec630cf22efa66cadfd1250",
 "wyrocznie.py": "9618877d6cbe1f032242625e49ea5a1edc0998580adc6606db11cdda59afa951",
 "heur4_walidacja.py": "3c3b8b1c54e2749241493ee56bf7aa968b4f1e365d417ce0a528f97f031da6b8",
 "s1b.py": "d35676bb28bea2ec6be210dd28cde0370c48665f327ba7d70ee9401d4fb8e3df",
 "s1.py": "9c65b6eac392b1c67f20937f225dee4291980c266b1e411bf91891d4c53b1422",
 "s0.py": "e0120cefe32f25f887b2b85cb5e62766d9d783d10d0011bbf169a951d38dc5f2",
 "intuicja.py": "47f4277862a8731acc5edc7bc50aa2ae837aabecd51f433b60c4253a79a25a2c",
 "fazy.py": "b581c4157a91993a8532bd6a31277dc5b157503cd02a30528e64ea4a5831d363",
 "petla.py": "68bd25669c857806761579e2e415d4cdda1fb7a854e84c50d05e6c47950e71a1",
 "pamiec.py": "d945cfbeb5a5e826227361a6ea6b8e455bc8df203fc85baa262c7e1516c2576b",
 "swiat.py": "f762475c1fbf7e3ba9293940f88f55a5404a9758b773b4b964cb9361f41ba103",
 "prawa_losowe.py": "8bc523cf33f01ebf75713f69533ad3b48f932a99544dbb25d89825f955c31ed1",
 "rozmiar3_wybor_praw.py": "451c355776e2134fd7c46b3a3ec65e8bfcd280c99bc7e7e54317dd2a4777a138",
 "przyrost_wybor_praw.py": "1d0b81609247516cd6a669426c0ccde5f34794d7b59214b709a152bfeb9404f0",
 "heur4_dev.py": "1cd4349bb6f8fc1569073bce935f9568959ce5faea689dc48f4edc7f605710c2",
 "przyrost_dev.py": "26dcd6113bd0d567d7f7dbe0b99a6039575c67036a2d8617f2003807480e8068",
 "przyrost_walidacja.py": "9b5ad1a80181ad022e1bc90b5ee6987eebad5318f0165dfa59317a7ef3d84506",
 "lmm_trening.py": "f234146422ea92bd2468de112826a4301a13bb9f8900dc418af44b73e69f01bb",
 "heurystyki4.py": "dcb0a4b225a2ceccfcbe5a331cc0d25fc25afb21e47351c918b40aa2a1ddd706"
}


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
