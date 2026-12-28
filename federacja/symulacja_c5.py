"""Symulator eksperymentu C5: federacja statyczna kontra adaptacyjna, na programach o znanej wydajności.

    python -m federacja.symulacja_c5 [--ziarna N] [--od ZIARNO] [--zapisz PLIK]

Sprawdza regułę podziału i miary, zanim ktokolwiek wyda prawdziwe obliczenia. **Nie jest dowodem, że adaptacja pomaga w badaniach:**
wydajności programów są tu założone, a nie zmierzone. Każde ziarno daje obu ramionom te same programy i tę samą pulę.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path
from statistics import mean

from .portfel import REGULY

RUNDY, PULA, GORNY, WOLNE = 8, 150.0, 120.0, 500.0                     # sekundy; razem 1200 = pula federacji, sufit i budżet programu jak w karcie


def _scenariusze(r: random.Random) -> dict:
    """{scenariusz: {program: (wydajność w rundzie t, ile sekund umie zużyć)}}; wydajność = wyników na sekundę."""
    zast, odkr = r.randint(2, 4), r.randint(2, 4)
    return {
        "zastój, głód i odkrycie": {"zastoj": (lambda t: 0.10 if t < zast else 0.0, 120), "glodny": (lambda t: 0.10, 120), "odkrywca": (lambda t: 0.02 if t < odkr else 0.20, 120)},
        "wszystkie równe": {p: (lambda t: 0.08, 120) for p in ("a", "b", "c")},
        "zmienne szczęście": {p: (lambda t, i=i: 0.20 if (t // 2 + i) % 3 == 0 else 0.02, 120) for i, p in enumerate(("a", "b", "c"))},
        "małe potrzeby": {"maly": (lambda t: 0.30, 20), "b": (lambda t: 0.06, 120), "c": (lambda t: 0.06, 120)},
        "późny zastój najlepszego": {"dobry": (lambda t: 0.20 if t < 4 else 0.0, 120), "b": (lambda t: 0.08, 120), "c": (lambda t: 0.05, 120)},
    }


def _poisson(r: random.Random, m: float) -> int:
    k, p, g = 0, 1.0, math.exp(-m)
    while (p := p * r.random()) > g:
        k += 1
    return k


def przebieg(regula, programy: dict, ziarno: str) -> dict:
    los = {(p, t): f"{ziarno}-{p}-{t}" for p in programy for t in range(RUNDY)}      # szum zależy od programu i rundy, nie od ramienia
    stan = {p: {"wolne": WOLNE, "historia": []} for p in programy}
    wartosc = zuzycie = przesuniete = zle = zmian = 0
    reakcja, rowny = {}, PULA / len(programy)
    for t in range(RUNDY):
        poprz = {p: x["historia"][-1]["przydzial"] if x["historia"] else min(rowny, GORNY) for p, x in stan.items()}
        d = regula(stan, PULA, GORNY)
        if sum(d.values()) > PULA + 1e-6 or any(v > min(GORNY, stan[p]["wolne"]) + 1e-6 for p, v in d.items()):
            raise AssertionError("reguła przekroczyła limit")
        roznica = {p: d[p] - poprz[p] for p in d}
        if any(abs(v) > 1 for v in roznica.values()):
            zmian += 1
            przesuniete += sum(max(v, 0) for v in roznica.values())
            tempo = {p: f(t) for p, (f, _) in programy.items()}        # zły ruch: zabrano lepszemu i dano gorszemu, według prawdy, której reguła nie zna
            zle += any(roznica[a] > 1 and roznica[b] < -1 and tempo[a] < tempo[b] for a in d for b in d)
        for p, (f, umie) in programy.items():
            u = min(d[p], umie)
            w = _poisson(random.Random(los[p, t]), f(t) * u)
            stan[p]["wolne"] -= u
            stan[p]["historia"].append({"przydzial": d[p], "zuzyte": u, "wartosc": w})
            wartosc, zuzycie = wartosc + w, zuzycie + u
            if f(t) == 0 and p not in reakcja and d[p] <= 0.75 * rowny:
                reakcja[p] = t - next(s for s in range(RUNDY) if f(s) == 0)
    return {"wartosc": wartosc, "zuzycie_s": round(zuzycie, 1), "zmian": zmian, "przesuniete_s": round(przesuniete, 1), "zlych_zmian": zle,
            "reakcja_na_zastoj_rund": min(reakcja.values(), default=None)}


def porownanie(ziarna) -> dict:
    o = {}
    for z in ziarna:
        for s, programy in _scenariusze(random.Random(f"c5-{z}")).items():
            for n, f in REGULY.items():
                o.setdefault(s, {}).setdefault(n, []).append(przebieg(f, programy, f"{z}-{s}"))
    return o


def sufit(programy: dict) -> float:
    """Oczekiwana wartość wyroczni, która zna wydajności z góry i oddaje każdą sekundę najlepszemu. Zachłanna, więc przybliżona."""
    wolne, pula, w = {p: WOLNE for p in programy}, {t: PULA for t in range(RUNDY)}, 0.0
    for tempo, t, p in sorted(((f(t), t, p) for p, (f, _) in programy.items() for t in range(RUNDY)), reverse=True):
        ile = min(programy[p][1], GORNY, wolne[p], pula[t])
        wolne[p], pula[t], w = wolne[p] - ile, pula[t] - ile, w + ile * tempo
    return w


def p_znakow(roznice: list[float]) -> float:
    """Jednostronny test znaków: szansa na tyle wygranych ramienia adaptacyjnego, gdyby ramiona były równe. Remisy odpadają."""
    r = [x for x in roznice if x]
    k = sum(x > 0 for x in r)
    return sum(math.comb(len(r), i) for i in range(k, len(r) + 1)) / 2 ** len(r) if r else 1.0


def podsumuj(o: dict, ziarna) -> dict:
    w, gora = {}, {}
    for z in ziarna:
        for s, p in _scenariusze(random.Random(f"c5-{z}")).items():
            gora.setdefault(s, []).append(sufit(p))
    for s, ramiona in o.items():
        st, ad = ramiona["rowno"], ramiona["wedlug_wynikow"]
        na_s = lambda x: x["wartosc"] / x["zuzycie_s"]                 # noqa: E731
        roz = [na_s(b) - na_s(a) for a, b in zip(st, ad)]
        reak = [x["reakcja_na_zastoj_rund"] for x in ad if x["reakcja_na_zastoj_rund"] is not None]
        w[s] = {"wartosc_statyczna": round(mean(x["wartosc"] for x in st), 1), "wartosc_adaptacyjna": round(mean(x["wartosc"] for x in ad), 1),
                "wartosc_wyroczni": round(mean(gora[s]), 1), "zuzycie_statyczne_s": round(mean(x["zuzycie_s"] for x in st)), "zuzycie_adaptacyjne_s": round(mean(x["zuzycie_s"] for x in ad)),
                "zysk_na_sekunde": f"{mean(map(na_s, ad)) / mean(map(na_s, st)) - 1:+.0%}", "wygrane_adaptacyjnej": f"{sum(x > 0 for x in roz)}/{len(roz)}", "p_znakow": round(p_znakow(roz), 4),
                "zlych_zmian_na_przebieg": round(mean(x["zlych_zmian"] for x in ad), 2), "zmian_na_przebieg": round(mean(x["zmian"] for x in ad), 2),
                "reakcja_na_zastoj_rund": round(mean(reak), 1) if reak else None, "bez_reakcji": len(ad) - len(reak) if any(f in s for f in ("zastój",)) else None}
    return w


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m federacja.symulacja_c5")
    ap.add_argument("--ziarna", type=int, default=200)
    ap.add_argument("--od", type=int, default=0)
    ap.add_argument("--zapisz")
    a = ap.parse_args(argv)
    ziarna = range(a.od, a.od + a.ziarna)
    t = json.dumps({"ziarna": [a.od, a.od + a.ziarna - 1], "rund": RUNDY, "pula_s": PULA, "scenariusze": podsumuj(porownanie(ziarna), ziarna)}, ensure_ascii=False, indent=1)
    if a.zapisz:
        Path(a.zapisz).write_text(t + "\n", encoding="utf-8")
    print(t)
    return 0


if __name__ == "__main__":
    sys.exit(main())
