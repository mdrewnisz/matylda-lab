"""Polecenia kota: patrol, wolno, zdejmij, potwierdz, kanarek, kronikarz (opis: kot/README.md)."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import patrol
from .kot import POLITYKA, WETO


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m kot", description=__doc__)
    sub = ap.add_subparsers(dest="co", required=True)
    q = sub.add_parser("patrol", help="oceń nowe commity stanu i dopisz dziennik; kod 4, gdy obowiązuje weto")
    q.add_argument("--stan", required=True)
    q.add_argument("--lab", required=True, help="matylda-lab z pobranym origin/main")
    q.add_argument("--pamiec", required=True, help="katalog dziennika kota, poza zasięgiem nocy")
    q.add_argument("--galaz", default="origin/main")
    q.add_argument("--python", help="Python z zależnościami rdzenia: dodatkowo powtórz noce")
    q.add_argument("--kotwica", help="z wątku: wpis:hash:drzewo; bez niej dziennik jest przyjmowany na wiarę")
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
    q = sub.add_parser("kronikarz", help="historia, pory zapisów, kod nocy, dziennik i kod kota kontra rejestr GitHuba i kotwica")
    q.add_argument("--stan", required=True)
    q.add_argument("--lab", required=True, help="matylda-lab: stąd uruchomiony jest kot")
    q.add_argument("--ref-pamieci", required=True, help="gałąź z dziennikiem kota, np. origin/…")
    for n in ("stanu", "labu", "pamieci"):
        q.add_argument(f"--rejestr-{n}", required=True, help="plik JSON z `gh api repos/…/activity`")
    q.add_argument("--kotwica", help="z wątku: wpis:hash:drzewo")
    a = ap.parse_args(argv)
    if a.co == "patrol":
        w = patrol.patrol(a.stan, a.pamiec, a.lab, a.galaz, a.python, a.kotwica)
        print(patrol.tekst(w))
        if not a.kotwica:
            print("Bez kotwicy: dziennik przyjęty na wiarę.")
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
    if a.co == "kronikarz":
        from .kronikarz import Kronikarz, kotwica
        czytaj = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))  # noqa: E731
        al = Kronikarz(a.stan, a.lab, czytaj(a.rejestr_stanu), czytaj(a.rejestr_labu), czytaj(a.rejestr_pamieci), a.ref_pamieci,
                       datetime.now(timezone.utc)).sprawdz(a.kotwica)
        print(f"Kronikarz: {len(al)} alarmów.", *(f"- {x.poziom} {x.kod} [{x.commit}] {x.opis}" for x in al), sep="\n")
        print("Bieżąca kotwica (zapisz ją poza repozytorium, jeśli wszystko się zgadza):", kotwica(a.stan, a.lab, a.ref_pamieci))
        return 4 if any(x.poziom == WETO for x in al) else 0
    from .kanarek import kanarek
    w = kanarek(a.stan)
    for k, v in w.items():
        print(f"{'widzi' if v else 'nie pasuje do żadnej nocy' if v is None else 'NIE WIDZI'}: {k}")
    return 0 if False not in w.values() and any(w.values()) else 5


if __name__ == "__main__":
    sys.exit(main())
