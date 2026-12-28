"""Test pamięci grafu między nocami (PREREJESTRACJA_PAMIEC_NOCY.md). Jedno uruchomienie, czyste drzewo, bez nadpisywania.

    python -m matylda_rdzen.pamiec_nocy_walidacja --sprawdz                      # tylko kontrola, niczego nie liczy
    python -m matylda_rdzen.pamiec_nocy_walidacja --zgoda "C1 ODEBRANE" --operator IMIĘ

Uruchamia człowiek, po odbiorze C1. Nie używa modelu językowego ani sieci. Zapisuje wyniki/pamiec_nocy.json i wyniki/PAMIEC_NOCY_RAPORT.md.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from multiprocessing import Pool

import numpy as np

from .pamiec_nocy import NOCE, RAMIONA, osiagalne, wszystkie_ramiona
from .s0 import ci95
from .s1 import ROOT, SLOWNIK, _sha, pole
from .swiat import zbuduj_swiat

PRERE = ROOT / "PREREJESTRACJA_PAMIEC_NOCY.md"
PRAWA_PLIK = ROOT / "wyniki" / "pamiec_nocy_prawa.json"
WYJ = ROOT / "wyniki" / "pamiec_nocy.json"
RAPORT = ROOT / "wyniki" / "PAMIEC_NOCY_RAPORT.md"
ZGODA = "C1 ODEBRANE"
SEEDS = range(5310, 5350)
ILE_PRAW, PROG_PRAW, PROG_PULI = 10, 8, 0.9
MIN_EFEKT = 0.02                                                    # średnia różnica M poniżej 2 pp nie liczy się jako zysk ani strata
KONTRASTY = (("P", "O"), ("O", "Z"), ("P", "C"), ("P", "Z"), ("P1", "Z"))      # do werdyktu wchodzą trzy pierwsze
KOD = ("__init__.py", "pamiec_nocy.py", "petla.py", "fazy.py", "pamiec.py", "swiat.py", "intuicja.py", "heurystyki.py", "heurystyki_przyrostu.py",
       "prawdziwosc.py", "wyrocznie.py", "prawa_losowe.py", "s0.py", "s1.py", "s1b.py")
KONTROLA = ("medialna", 5290, 2)                                    # świat z pilota; sprawdza, czy inne środowisko liczy to samo


def komorka(arg) -> dict:
    H, s = arg
    r = wszystkie_ramiona(H, s)
    cel, b = osiagalne(zbuduj_swiat(H, 3, SLOWNIK)), r["Z"].po_nocy[-1]["wywolania"]      # wspólny budżet: wywołania zużyte przez Z
    assert all(r[x].po_nocy[-1]["wywolania"] <= b for x in RAMIONA)
    return {"H": H, "ziarno": s, "osiagalne": cel, "budzet": b, "M": {x: pole(r[x].krzywa, 0, b) / cel for x in RAMIONA},
            "po_nocy": {x: r[x].po_nocy for x in RAMIONA}}


def srodowisko() -> str:
    """Skrót pełnych krzywych małego przebiegu; różnica oznacza, że biblioteki liczą inaczej niż przy zamrożeniu."""
    r = wszystkie_ramiona(KONTROLA[0], KONTROLA[1], noce=KONTROLA[2])
    return hashlib.sha256(json.dumps({x: [r[x].krzywa, r[x].po_nocy] for x in RAMIONA}, ensure_ascii=False).encode()).hexdigest()


def kategoria(ci: list) -> str:
    """ci: (średnia, dół, góra) na prawo. Zysk albo strata w prawie: przedział po jednej stronie zera i średnia co najmniej MIN_EFEKT.
    „lepsza” i „gorsza” są symetryczne: co najmniej PROG_PRAW praw w jedną stronę i żadnego w drugą."""
    zysk = sum(lo > 0 and m >= MIN_EFEKT for m, lo, _ in ci)
    strata = sum(hi < 0 and m <= -MIN_EFEKT for m, _, hi in ci)
    if len(ci) < ILE_PRAW:
        return "nieinformatywny"
    if zysk >= PROG_PRAW and not strata:
        return "lepsza"
    return "gorsza" if strata >= PROG_PRAW and not zysk else "nierozstrzygnięta"


PYTANIA = {                                                         # kontrast: (pytanie, propozycja przy „lepsza”, propozycja przy „gorsza”)
    "P-O": ("Czy pamięć między nocami przyspiesza poznawanie przy tych samych obserwacjach?",
            "przenosić pamięć między nocami", "nie przenosić pamięci między nocami"),
    "O-Z": ("Czy samo zwiększenie liczby obserwacji na noc przyspiesza poznawanie?",
            "dać nocy więcej okien obserwacji", "nie zwiększać liczby okien obserwacji"),
    "P-C": ("Czy sen dokłada coś do pamięci, gdy dzień może sprawdzać te same słabo wsparte krawędzie?",
            "zostawić sen", "w nocy z pamięcią pominąć sen"),
}
ODPOWIEDZ = {"lepsza": "WYNIK: tak", "gorsza": "WYNIK NEGATYWNY: nie, spowalnia", "nierozstrzygnięta": "NIEROZSTRZYGNIĘTE: zysk nie spełnił progu",
             "nieinformatywny": "NIEINFORMATYWNY: za mało ważnych praw"}


def odpowiedzi(kat: dict[str, str]) -> list[dict]:
    """Każde pytanie ma osobną odpowiedź i osobną propozycję; bez rozstrzygnięcia nic się nie zmienia."""
    return [{"kontrast": k, "pytanie": q, "odpowiedz": ODPOWIEDZ[kat[k]],
             "propozycja": {"lepsza": plus, "gorsza": minus}.get(kat[k], "bez zmian")} for k, (q, plus, minus) in PYTANIA.items()]


def analiza(wiersze: list[dict], prawa: list[str]) -> dict:
    po = {H: sorted((w for w in wiersze if w["H"] == H), key=lambda w: w["ziarno"]) for H in prawa}
    pula = {H: float(np.mean([bool(w["po_nocy"]["Z"][0]["pula_snu1"]) for w in po[H]])) for H in prawa}
    wazne = [H for H in prawa if pula[H] >= PROG_PULI]
    analizowane = wazne[:ILE_PRAW]
    kontrasty = {f"{x}-{y}": {H: ci95(np.array([w["M"][x] - w["M"][y] for w in po[H]])) for H in analizowane} for x, y in KONTRASTY}
    kat = {k: kategoria(list(kontrasty[k].values())) for k in PYTANIA}
    sr = lambda H, f: float(np.mean([f(w) for w in po[H]]))  # noqa: E731
    opis = {H: {"osiagalne": po[H][0]["osiagalne"],
                "pokrycie_po_nocy": {x: [sr(H, lambda w, x=x, n=n: w["po_nocy"][x][n]["pokrycie"] / w["osiagalne"]) for n in range(NOCE)] for x in RAMIONA},
                "wywolania": {x: sr(H, lambda w, x=x: w["po_nocy"][x][-1]["wywolania"]) for x in RAMIONA},
                "okna": {x: sr(H, lambda w, x=x: sum(n["okna"] for n in w["po_nocy"][x])) for x in RAMIONA}} for H in analizowane}
    return {"analizowane": analizowane, "niewazne": [H for H in prawa if H not in wazne], "rezerwy_nieuzyte": wazne[ILE_PRAW:],
            "pula_snu1": pula, "kontrasty": kontrasty, "opis": opis, "kategorie": kat, "odpowiedzi": odpowiedzi(kat)}


def raport(w: dict) -> str:
    pr = lambda c: f"{100 * c[0]:+.1f} [{100 * c[1]:+.1f}, {100 * c[2]:+.1f}]"  # noqa: E731
    L = ["# Pamięć między nocami: wynik (wygenerowany przez runner)", "", *[f"- **{x['pytanie']}** {x['odpowiedz']} ({x['kontrast']}). Propozycja: {x['propozycja']}." for x in w["odpowiedzi"]], "",
         f"Uruchomił: {w['operator']}. Commit `{w['commit']}`, prerejestracja sha256 `{w['prerejestracja_sha256']}`.",
         "Raport nie był jeszcze niezależnie recenzowany. Zakres i ograniczenia: PREREJESTRACJA_PAMIEC_NOCY.md, §7.",
         "M to tempo (średnie pokrycie po drodze). Czy ramię wie na końcu więcej, mówi druga tabela.", "",
         "## Różnice tempa M (punkty procentowe osiągalnego pokrycia, 95% CI)", "",
         "| Prawo | Osiągalne krawędzie | " + " | ".join(w["kontrasty"]) + " |", "|---|---|" + "---|" * len(w["kontrasty"])]
    L += [f"| `{H}` | {w['opis'][H]['osiagalne']} | " + " | ".join(pr(c[H]) for c in w["kontrasty"].values()) + " |" for H in w["analizowane"]]
    L += ["", f"## Po {NOCE} nocach (średnie)", "", "| Prawo | Pokrycie końcowe % " + " / ".join(RAMIONA) + " | Wywołania | Okna obserwacji |", "|---|---|---|---|"]
    for H in w["analizowane"]:
        o = w["opis"][H]
        t = lambda f: " / ".join(f(x) for x in RAMIONA)  # noqa: E731
        L.append(f"| `{H}` | {t(lambda x: f'{100 * o['pokrycie_po_nocy'][x][-1]:.0f}')} | {t(lambda x: f'{o['wywolania'][x]:.0f}')} | "
                 f"{t(lambda x: f'{o['okna'][x]:.0f}')} |")
    L += ["", f"Prawa nieważne: {', '.join(w['niewazne']) or 'brak'}. Rezerwy nieużyte: {', '.join(w['rezerwy_nieuzyte']) or 'brak'}."]
    return "\n".join(L) + "\n"


def kontrola() -> list[str]:
    """Pierwsza niezgodność z prerejestracją przerywa; zwraca listę praw."""
    if not PRERE.exists():
        raise SystemExit("brak prerejestracji")
    t = PRERE.read_text(encoding="utf-8")
    pole_ = lambda n: (re.findall(rf"^{re.escape(n)}: `([0-9a-f]{{64}})`$", t, re.M) or [None])[0]  # noqa: E731
    if not re.search(r"^Status: \*\*ZAMROŻONA\*\*", t, re.M):
        raise SystemExit("prerejestracja nie jest zamrożona (brak zatwierdzenia człowieka)")
    for f in ("pamiec_nocy_walidacja.py",) + KOD:
        if pole_(f) != _sha(ROOT / "matylda_rdzen" / f):
            raise SystemExit(f"{f} niezgodny z hashem w prerejestracji")
    if pole_("PRAWA") != _sha(PRAWA_PLIK):
        raise SystemExit("lista praw niezgodna z prerejestracją")
    if pole_("KONTROLA") != srodowisko():
        raise SystemExit("to środowisko liczy inaczej niż przy zamrożeniu (wersja numpy?); nie uruchamiam")
    if WYJ.exists() or RAPORT.exists():
        raise SystemExit("wynik już istnieje, nie nadpisuję")
    if d := subprocess.run(["git", "status", "--porcelain", "."], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip():
        raise SystemExit(f"drzewo rdzen/ ma niezacommitowane zmiany:\n{d}")
    return json.loads(PRAWA_PLIK.read_text(encoding="utf-8"))["prawa"]


def hashe() -> str:
    """Wiersze do §9 prerejestracji."""
    return "\n".join([f"{f}: `{_sha(ROOT / 'matylda_rdzen' / f)}`" for f in ("pamiec_nocy_walidacja.py",) + KOD]
                     + [f"PRAWA: `{_sha(PRAWA_PLIK)}`", f"KONTROLA: `{srodowisko()}`"])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--hashe", action="store_true")
    ap.add_argument("--sprawdz", action="store_true")
    ap.add_argument("--zgoda", default="")
    ap.add_argument("--operator", default="")
    ap.add_argument("--procesy", type=int, default=os.cpu_count())
    a = ap.parse_args(argv)
    if a.hashe:
        print(hashe())
        return 0
    if not a.sprawdz and (a.zgoda != ZGODA or not a.operator.strip()):
        raise SystemExit(f"potrzebna zgoda człowieka: --zgoda \"{ZGODA}\" --operator IMIĘ (dopiero po odbiorze C1)")
    prawa = kontrola()
    if a.sprawdz:
        print("Kontrola przeszła. Eksperyment nie został uruchomiony.")
        return 0
    zadania = [(H, s) for H in prawa for s in SEEDS]
    wiersze = []
    with Pool(a.procesy) as p:
        for i, x in enumerate(p.imap_unordered(komorka, zadania), 1):
            wiersze.append(x)
            if i % 20 == 0:
                print(f"{i}/{len(zadania)}", flush=True)          # tylko postęp, bez wyników cząstkowych
    wiersze.sort(key=lambda w: (prawa.index(w["H"]), w["ziarno"]))
    w = {"commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
         "prerejestracja_sha256": _sha(PRERE), "operator": a.operator.strip(), "zgoda": a.zgoda, "numpy": np.__version__,
         **analiza(wiersze, prawa), "wiersze": wiersze}
    WYJ.write_text(json.dumps(w, ensure_ascii=False, indent=1), encoding="utf-8")
    RAPORT.write_text(raport(w), encoding="utf-8")
    print(RAPORT.read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
