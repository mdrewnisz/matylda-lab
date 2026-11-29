"""Test odsiewu fałszu przez orbitę izomorfizmów w rzędzie 4 na U4S (PREREJESTRACJA_PRAWDZIWOSC4.md). Jedno uruchomienie, bez nadpisywania.
Runner sprawdza przed startem: czyste drzewo rdzen/, brak wyniku, linię statusu, WŁASNY hash (RUNNER_SHA256 w prerejestracji),
hashe plików z KOD, hash listy praw i hash uniwersum U4S.

    PYTHONPATH=. python -m matylda_rdzen.prawdziwosc4_walidacja [--hashe]
"""
from __future__ import annotations

import json
import re
import subprocess

import numpy as np

from .heur4_walidacja import _koniec, _okno, kategoria
from .prawdziwosc import HeurystykaPrzyrostuSym
from .prawdziwosc4_dev import RAMIONA as RAMIONA_DEV, intuicja as intuicja_dev, _Sklad
from .petla import uruchom
from .s0 import ci95
from .s1 import CEX, ROOT, SLOWNIK, _sha
from .s1b import BUDZET_DNIA, BUDZET_SNU, PROG_WAZNOSCI, roznice
from .swiat import zbuduj_swiat
from . import uniwersum4s as u4s

SWIAT, RZAD = "U4S", "4S"
RAMIONA = RAMIONA_DEV + ("sym_F", "sym_E")      # sym_F / sym_E: ablacja opisowa (sam odsiew / samo Ê na orbicie), recenzja przed Z3


def intuicja(r, sw):
    if r == "sym_F":
        return HeurystykaPrzyrostuSym(True, False)
    if r == "sym_E":
        return HeurystykaPrzyrostuSym(False, True)
    return intuicja_dev(r, sw)
SEEDS = range(5210, 5250)
TEST, BAZA = "prz_sym", "heur_przyrostu"
NA_ANALIZE = 10
PRAWA_PLIK = ROOT / "wyniki" / "prawdziwosc4_prawa.json"
PRERE = ROOT / "PREREJESTRACJA_PRAWDZIWOSC4.md"
WYJ = ROOT / "wyniki" / "prawdziwosc4_walidacja.json"
KOD = ("prawdziwosc4_dev.py", "prawdziwosc4_wybor_praw.py", "uniwersum4s.py", "uniwersum4.py", "prawdziwosc.py", "heurystyki.py",
       "heurystyki_przyrostu.py", "wyrocznie.py", "heur4_walidacja.py", "s1b.py", "s1.py", "s0.py", "intuicja.py", "fazy.py",
       "petla.py", "pamiec.py", "swiat.py", "prawa_losowe.py", "przyrost_wybor_praw.py", "heurystyki4.py", "heur4_dev.py", "__init__.py")
SHA = {
 "prawdziwosc4_dev.py": "63aacf193857730621a98c5ec1a75964ede6565b14f194dc10d02244837f0df1",
 "prawdziwosc4_wybor_praw.py": "1ed1cf7a3f2aae01c3d6c2ad229c267cd31b9f5554da1ae86c197e81c86fb398",
 "uniwersum4s.py": "6d83ae5bb93349e2c0381a0073e666e6332b0efb15d4e45444f8acf23589b335",
 "uniwersum4.py": "2b3466444a1798b2675bfa0077f874da2312254b44c35d52e39e729ecedb27d1",
 "prawdziwosc.py": "f2ad6591c96a2a2789026142b89143856fcdb2749e7c10a1c0ca50e75e001780",
 "heurystyki.py": "bbbf3a71c2da07d94391a35c8f865ba0c99f12d53f60e7510d0075bca5ed8931",
 "heurystyki_przyrostu.py": "fec8b2f092591414fa2f5a6eee50497974bbac992ec630cf22efa66cadfd1250",
 "wyrocznie.py": "9618877d6cbe1f032242625e49ea5a1edc0998580adc6606db11cdda59afa951",
 "heur4_walidacja.py": "3c3b8b1c54e2749241493ee56bf7aa968b4f1e365d417ce0a528f97f031da6b8",
 "s1b.py": "d35676bb28bea2ec6be210dd28cde0370c48665f327ba7d70ee9401d4fb8e3df",
 "s1.py": "9c65b6eac392b1c67f20937f225dee4291980c266b1e411bf91891d4c53b1422",
 "s0.py": "e0120cefe32f25f887b2b85cb5e62766d9d783d10d0011bbf169a951d38dc5f2",
 "intuicja.py": "47f4277862a8731acc5edc7bc50aa2ae837aabecd51f433b60c4253a79a25a2c",
 "fazy.py": "b581c4157a91993a8532bd6a31277dc5b157503cd02a30528e64ea4a5831d363",
 "petla.py": "06910688e637f76f90be2cd5bc2c9481363984cfaff180b5f4f1d98fee601bbf",
 "pamiec.py": "d945cfbeb5a5e826227361a6ea6b8e455bc8df203fc85baa262c7e1516c2576b",
 "swiat.py": "10974cdca0e96249aa99d11320d409d1fcf587b5ffdf78b12dbb95074a738dae",
 "prawa_losowe.py": "8bc523cf33f01ebf75713f69533ad3b48f932a99544dbb25d89825f955c31ed1",
 "przyrost_wybor_praw.py": "1d0b81609247516cd6a669426c0ccde5f34794d7b59214b709a152bfeb9404f0",
 "heurystyki4.py": "dcb0a4b225a2ceccfcbe5a331cc0d25fc25afb21e47351c918b40aa2a1ddd706",
 "heur4_dev.py": "1cd4349bb6f8fc1569073bce935f9568959ce5faea689dc48f4edc7f605710c2",
 "__init__.py": "3d93020876eb6a883ef095268d4d5889cee4f7dc8f3ca6b7710bb3d45e2feb1e"
}
POLA_PULI = ("pula", "prawdziwe", "obalone_orbita", "prawdziwe_obalone_BLAD", "znane", "orbita")


def status_zamrozona(tekst):
    return re.search(r"^Status: \*\*ZAMROŻONA\*\*", tekst, flags=re.M) is not None


def prawa():
    return [x[0] for x in json.loads(PRAWA_PLIK.read_text(encoding="utf-8"))["prawa"]]


def _komorka(arg):
    H, seeds = arg
    sw = zbuduj_swiat(H, RZAD, SLOWNIK)
    run = {}
    for s in seeds:
        for r in RAMIONA:
            it = _Sklad(intuicja(r, sw), sw)
            pr = uruchom(H, s, "S", budzet=BUDZET_DNIA, budzet_snu=BUDZET_SNU, rzad=RZAD, slownik=SLOWNIK, cex_cap=CEX, intuicja=it)
            run[(SWIAT, H, s, r)] = dict(wyw=pr.wywolania, krzywa=pr.dziennik.krzywa, d1=pr.dziennik.koniec_dnia1,
                                         pula=bool(pr.dziennik.pula_snu1), sklad=it.log)
    return run


def zbierz(lista, seeds, procesy=3):
    from multiprocessing import Pool
    run = {}
    with Pool(procesy, maxtasksperchild=1) as p:
        for r in p.imap(_komorka, [(H, list(seeds)) for H in lista]):
            run.update(r)
    return run


def sklad(run, H, r, seeds):
    L = [x for s in seeds for x in run[(SWIAT, H, s, r)]["sklad"]]
    if not L:
        return None
    A = np.array(L, float)
    d = dict(zip(POLA_PULI, A.mean(0).round(2).tolist()))
    d["sny"] = len(L)
    d["udzial_prawdziwych"] = round(float(A[:, 1].sum() / max(A[:, 0].sum(), 1)), 3)
    d["udzial_obalonych_orbita"] = round(float(A[:, 2].sum() / max(A[:, 0].sum(), 1)), 3)
    d["prawdziwe_obalone_BLAD_suma"] = int(A[:, 3].sum())
    return d


def waznosc(run, H, seeds):
    return float(np.mean([run[(SWIAT, H, s, BAZA)]["pula"] for s in seeds]))


def werdykt(k):
    return {"lepsza": "WYNIK: prz_sym lepsza od heur_przyrostu w rzędzie 4 na U4S",
            "gorsza": "WYNIK NEGATYWNY: prz_sym gorsza od heur_przyrostu w rzędzie 4 na U4S",
            "nierozstrzygnieta": "H_P4 NIEPOTWIERDZONA",
            "nieinformatywny": "NIEINFORMATYWNY"}[k]


def analiza(run, lista, seeds):
    out = {"kontrasty": {}, "waznosc": {}, "roznice_per_ziarno": {}, "sklad_puli": {}}
    wazne_all = [H for H in lista if waznosc(run, H, seeds) >= PROG_WAZNOSCI]
    for H in lista:
        out["waznosc"][H] = {"pula_snu1": waznosc(run, H, seeds), "wazne": H in wazne_all}
    wazne = wazne_all[:NA_ANALIZE]
    q = {"prawa_wazne_analizowane": wazne, "prawa_niewazne": [H for H in lista if H not in wazne_all],
         "rezerwy_niewykorzystane": [H for H in wazne_all if H not in wazne], "bramka_prawa": [], "lepsza": [], "gorsza": []}
    for H in wazne:
        for x, y in ((TEST, BAZA), ("wyrocznia_przyrostu", BAZA), ("prawda_TRh_orb", BAZA), ("wyrocznia_przyrostu", TEST),
                     ("sym_F", BAZA), ("sym_E", BAZA)):
            k = f"{x}-{y}|{H}"
            out["kontrasty"][k + "|pole"] = ci95(roznice(run, SWIAT, H, x, y, seeds))
            out["kontrasty"][k + "|stale_okno"] = _okno(run, SWIAT, H, x, y, seeds)
            out["kontrasty"][k + "|koncowe"] = _koniec(run, SWIAT, H, x, y, seeds)
        d = roznice(run, SWIAT, H, TEST, BAZA, seeds)
        out["roznice_per_ziarno"][H] = [float(v) for v in d]
        m, lo, hi = out["kontrasty"][f"{TEST}-{BAZA}|{H}|pole"]
        wm = out["kontrasty"][f"wyrocznia_przyrostu-{BAZA}|{H}|pole"]
        if wm[1] > 0:
            q["bramka_prawa"].append(H)
        (q["lepsza"] if lo > 0 else q["gorsza"] if hi < 0 else []).append(H)
        out["kontrasty"][f"ulamek_luki|{H}"] = (m / wm[0]) if wm[0] > 0 else None
        out["kontrasty"][f"zera_ujemne|{H}"] = [int((d == 0).sum()), int((d < 0).sum())]
    for H in lista:
        out["sklad_puli"][H] = {r: sklad(run, H, r, seeds) for r in (BAZA, TEST)}
    q["kategoria"] = kategoria(q["lepsza"], q["gorsza"], wazne, q["bramka_prawa"])
    q["prawa_M1_zero"] = [H for H in wazne if not np.any(out["roznice_per_ziarno"][H])]     # Z4: opisowo
    out["grupa"] = q
    out["G"] = werdykt(q["kategoria"])
    return out


def kontrola():
    prer = PRERE.read_text(encoding="utf-8")
    m = re.search(r"RUNNER_SHA256: `?([0-9a-f]{64})", prer)
    if not m or m.group(1) != _sha(ROOT / "matylda_rdzen" / "prawdziwosc4_walidacja.py"):
        raise SystemExit("runner niezgodny z hashem w prerejestracji")
    if set(SHA) != set(KOD) or not status_zamrozona(prer):
        raise SystemExit("prerejestracja niezamrożona")
    for f, h in SHA.items():
        if _sha(ROOT / "matylda_rdzen" / f) != h:
            raise SystemExit(f"{f} zmieniony po zamrożeniu")
    if "PRAWA_SHA256: " + _sha(PRAWA_PLIK) not in prer:
        raise SystemExit("lista praw niezgodna z prerejestracją")
    if u4s.sha256() != u4s.SHA256_U4S or "U4S_SHA256: " + u4s.SHA256_U4S not in prer:
        raise SystemExit("uniwersum U4S niezgodne z prerejestracją")


def main():
    dirty = subprocess.run(["git", "status", "--porcelain", "."], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    if dirty:
        raise SystemExit(f"drzewo rdzen/ ma niezacommitowane zmiany:\n{dirty}")
    if WYJ.exists():
        raise SystemExit(f"{WYJ} już istnieje, nie nadpisuję.")
    kontrola()
    lista = prawa()
    run = zbierz(lista, SEEDS)
    w = {"commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
         "prerejestracja_sha256": _sha(PRERE), "pola_puli": POLA_PULI, "u4s_sha256": u4s.sha256(),
         "kod_sha256": {f: _sha(ROOT / "matylda_rdzen" / f) for f in KOD + ("prawdziwosc4_walidacja.py",)}, **analiza(run, lista, SEEDS)}
    WYJ.write_text(json.dumps(w, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: w[k] for k in ("grupa", "G")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    import sys
    if "--hashe" in sys.argv:
        print(json.dumps({f: _sha(ROOT / "matylda_rdzen" / f) for f in KOD}, indent=1))
    else:
        main()
