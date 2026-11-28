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
 "heurystyki4.py": "dcb0a4b225a2ceccfcbe5a331cc0d25fc25afb21e47351c918b40aa2a1ddd706",
 "prawdziwosc_walidacja.py": "368fc67e0cb1c2216b5d592f4c9009d2717fa26aebb0dce602195dd1ff3ae7fc",
 "prawdziwosc_male_wybor_praw.py": "e75f828a25c995c98d8d45ba5ef11b727e3a4cad80eb0e4114411ad5b5c2e2c7"
}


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
