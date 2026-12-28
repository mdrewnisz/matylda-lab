"""Pomiar C2: ile tez, których nie obala żaden przeliczalny zakres, obala metoda konstrukcji.

    python -m federacja.proba_konstrukcji [--ziarna N] [--zapisz PLIK]

Tezy: wszystkie „A ⇒ B” i „A ∧ A' ⇒ B” ze słownika federacji. Zakresy: pełne listy półgrup rzędu 1–4, wszystkie półgrupy rzędu 5
z dokładnością do izomorfizmu i odwrócenia, grupy rzędu 5 i 6. Każdy kontrprzykład przelicza kod kota.
"""
from __future__ import annotations

import argparse
import json
import sys
from itertools import combinations
from pathlib import Path

from kot import algebra

from .egzamin import tablica_obala
from .kandydaci import konstrukcje

TU = Path(__file__).parent


def profile_zakresow() -> set:
    """Zbiory pojęć spełnianych przez poszczególne półgrupy z zakresów, które da się przeliczyć (liczone kodem kota)."""
    P = sorted(set(algebra.POJECIA) - {"łączna"})
    w = {frozenset(P[i] for i in range(len(P)) if algebra._maska(z, P[i]) >> k & 1) for z in ("3", "4L", "G5", "G6") for k in range(len(algebra.swiat(z)))}
    male = [((0,),), *(tuple(map(tuple, t)) for t in algebra._polgrupy(2))]
    for w5 in (TU / "katalog" / "polgrupy5.txt").read_text(encoding="ascii").split():
        t = tuple(tuple(int(c) for c in w5[i:i + 5]) for i in range(0, 25, 5))
        male += [t, tuple(zip(*t))]
    return w | {frozenset(p for p in P if algebra.spelnia(t, p)) for t in male}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m federacja.proba_konstrukcji")
    ap.add_argument("--ziarna", type=int, default=5)
    ap.add_argument("--zapisz")
    a = ap.parse_args(argv)
    prof = profile_zakresow()
    P = sorted(set(algebra.POJECIA) - {"łączna", "⊤", "elastyczna x(yx)=(xy)x", "lewa alternat. x(xy)=(xx)y", "prawa alternat. (yx)x=y(xx)"})
    tezy = [(frozenset(x), b) for k in (1, 2) for x in combinations(P, k) for b in P if b not in x]
    zywe = [(x, b) for x, b in tezy if not any(x <= w and b not in w for w in prof)]
    nazwa = lambda x, b: f"{' ∧ '.join(sorted(x))} ⇒ {b}"             # noqa: E731
    trudne = [nazwa(*t) for t in zywe]
    wyniki = []
    for z in range(a.ziarna):
        V = [v for v in konstrukcje.wykonaj({"tezy": trudne, "ziarno": z}, "")["werdykty"] if v["werdykt"] == "OBALONA"]
        if not all(tablica_obala(v["teza"], v["kontrprzyklad"]["tablica"]) for v in V):
            raise AssertionError("kod kota odrzucił kontrprzykład")
        wyniki.append({v["teza"]: len(v["kontrprzyklad"]["tablica"]) for v in V})
    wsz = {t: min(w[t] for w in wyniki if t in w) for t in sorted(set().union(*wyniki))}
    o = {"tez": len(tezy), "nieobalonych_w_zakresach": len(trudne), "ziaren": a.ziarna, "obalone_konstrukcjami": {t: {"rzad": n, "w_ilu_ziarnach": sum(t in w for w in wyniki)} for t, n in wsz.items()},
         "wciaz_nieobalonych": len(trudne) - len(wsz)}
    tekst = json.dumps(o, ensure_ascii=False, indent=1)
    if a.zapisz:
        Path(a.zapisz).write_text(tekst + "\n", encoding="utf-8")
    print(tekst)
    return 0


if __name__ == "__main__":
    sys.exit(main())
