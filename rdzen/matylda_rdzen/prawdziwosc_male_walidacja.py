"""Replikacja PRAWDZIWOSC w małych światach (PREREJESTRACJA_PRAWDZIWOSC_MALE.md). Jedno uruchomienie, czyste drzewo, bez nadpisywania.
Używa zamrożonego kodu PRAWDZIWOSC (te same ramiona, zbieranie, skład puli, kategorie); zmienia tylko listę praw (12 zakwalifikowanych małych),
liczbę analizowanych praw (10) i ziarna. Runner sprawdza przed startem własny hash, hashe KOD, hash listy praw i linię statusu.

    PYTHONPATH=. python -m matylda_rdzen.prawdziwosc_male_walidacja [--hashe]
"""
from __future__ import annotations

import json
import re
import subprocess

from . import prawdziwosc_walidacja as V
from .s1 import ROOT, _sha

SEEDS = range(5110, 5170)
NA_ANALIZE = 10
PRAWA_PLIK = ROOT / "wyniki" / "prawdziwosc_male_prawa.json"
PRERE = ROOT / "PREREJESTRACJA_PRAWDZIWOSC_MALE.md"
KOD = V.KOD + ("prawdziwosc_walidacja.py", "prawdziwosc_male_wybor_praw.py")
SHA = {}            # wypełniane przy zamrożeniu (--hashe)


def werdykt(k):
    return {"lepsza": "WYNIK: prz_sym lepsza od heur_przyrostu w zakwalifikowanych małych światach",
            "gorsza": "WYNIK NEGATYWNY: prz_sym gorsza od heur_przyrostu w małych światach",
            "nierozstrzygnieta": "H_P(MAŁE) NIEPOTWIERDZONA: brak przewagi w małych światach",
            "nieinformatywny": "NIEINFORMATYWNY (małe światy)"}[k] + f" (kategoria: {k})"


def analiza(run, lista, seeds):
    stare = V.NA_ANALIZE
    V.NA_ANALIZE = NA_ANALIZE              # jedyna zmiana względem analizy PRAWDZIWOSC: 10 analizowanych praw
    try:
        out = V.analiza(run, {"male": lista, "duze": []}, seeds)
    finally:
        V.NA_ANALIZE = stare
    del out["grupy"]["duze"]
    out["G"] = werdykt(out["grupy"]["male"]["kategoria"])
    return out


def main():
    dirty = subprocess.run(["git", "status", "--porcelain", "."], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    if dirty:
        raise SystemExit(f"drzewo rdzen/ ma niezacommitowane zmiany:\n{dirty}")
    wyj = ROOT / "wyniki" / "prawdziwosc_male_walidacja.json"
    if wyj.exists():
        raise SystemExit(f"{wyj} już istnieje, nie nadpisuję.")
    prer = PRERE.read_text(encoding="utf-8")
    m = re.search(r"RUNNER_SHA256: `?([0-9a-f]{64})", prer)
    if not m or m.group(1) != _sha(ROOT / "matylda_rdzen" / "prawdziwosc_male_walidacja.py"):
        raise SystemExit("runner niezgodny z hashem w prerejestracji")
    if set(SHA) != set(KOD) or not V.status_zamrozona(prer):
        raise SystemExit("prerejestracja niezamrożona")
    for f, h in SHA.items():
        if _sha(ROOT / "matylda_rdzen" / f) != h:
            raise SystemExit(f"{f} zmieniony po zamrożeniu")
    if "PRAWA_SHA256: " + _sha(PRAWA_PLIK) not in prer:
        raise SystemExit("lista praw niezgodna z prerejestracją")
    lista = [x[0] for x in json.loads(PRAWA_PLIK.read_text(encoding="utf-8"))["prawa"]["male"]]
    run = V.zbierz(lista, SEEDS)
    w = {"commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
         "prerejestracja_sha256": _sha(PRERE), "pola_puli": V.POLA_PULI,
         "kod_sha256": {f: _sha(ROOT / "matylda_rdzen" / f) for f in KOD + ("prawdziwosc_male_walidacja.py",)},
         **analiza(run, lista, SEEDS)}
    wyj.write_text(json.dumps(w, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: w[k] for k in ("grupy", "G")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    import sys
    if "--hashe" in sys.argv:
        print(json.dumps({f: _sha(ROOT / "matylda_rdzen" / f) for f in KOD}, indent=1))
    else:
        main()
