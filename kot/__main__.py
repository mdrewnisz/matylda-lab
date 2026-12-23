"""Polecenia kota: patrol, wolno, zdejmij, potwierdz, kanarek (opis: kot/README.md)."""
from __future__ import annotations

import argparse
import sys

from . import patrol
from .kot import POLITYKA


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m kot", description=__doc__)
    sub = ap.add_subparsers(dest="co", required=True)
    q = sub.add_parser("patrol", help="oceń nowe commity stanu i dopisz dziennik; kod 4, gdy obowiązuje weto")
    q.add_argument("--stan", required=True)
    q.add_argument("--lab", required=True, help="matylda-lab z pobranym origin/main")
    q.add_argument("--pamiec", required=True, help="katalog dziennika kota, poza zasięgiem nocy")
    q.add_argument("--galaz", default="origin/main")
    q.add_argument("--python", help="Python z zależnościami rdzenia: dodatkowo powtórz noce")
    q = sub.add_parser("wolno", help="kod 0: noc może ruszyć; 4: obowiązuje weto")
    q.add_argument("--pamiec", required=True)
    q = sub.add_parser("zdejmij", help="zdejmij weto; wyłącznie po decyzji człowieka")
    q.add_argument("--pamiec", required=True)
    q.add_argument("--weto", type=int, required=True)
    q.add_argument("--operator", required=True)
    q.add_argument("--dowod", required=True)
    q = sub.add_parser("potwierdz", help="odnotuj zgody sprawdzone u źródła, czyli w wątku")
    q.add_argument("--pamiec", required=True)
    q.add_argument("--jak", required=True)
    q.add_argument("dowody", nargs="+")
    q = sub.add_parser("kanarek", help="czy kot widzi usterki wstawione do kopii prawdziwej nocy")
    q.add_argument("--stan", required=True)
    a = ap.parse_args(argv)
    if a.co == "patrol":
        w = patrol.patrol(a.stan, a.pamiec, a.lab, a.galaz, a.python)
        print(patrol.tekst(w))
        return 4 if w["weta"] else 0
    if a.co == "wolno":
        weta = patrol.Pamiec(a.pamiec).weta
        print(f"Czynne weta: {[w['nr'] for w in weta]}" if weta else "Wolno.", f"Tryb: {POLITYKA['tryb']}.")
        return 4 if weta and POLITYKA["tryb"] == "weto" else 0
    if a.co == "zdejmij":
        print(patrol.zdejmij(a.pamiec, a.weto, a.operator, a.dowod)["nr"])
        return 0
    if a.co == "potwierdz":
        print(patrol.potwierdz(a.pamiec, a.dowody, a.jak)["nr"])
        return 0
    from .kanarek import kanarek
    w = kanarek(a.stan)
    for k, v in w.items():
        print(f"{'widzi' if v else 'nie pasuje do żadnej nocy' if v is None else 'NIE WIDZI'}: {k}")
    return 0 if False not in w.values() and any(w.values()) else 5


if __name__ == "__main__":
    sys.exit(main())
