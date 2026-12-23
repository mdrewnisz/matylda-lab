"""Kanarek: czy kot jeszcze widzi? Kilka znanych usterek wstawionych do KOPII ostatniej prawdziwej nocy; każda musi dać weto."""
from __future__ import annotations

import random
import subprocess
import tempfile
from pathlib import Path

from . import proba
from .kot import NOC, WETO, _czas, git, ocen

USTERKI = ("falszywy_werdykt", "wybrane_ziarno", "decyzja_noca", "usuniety_rekord_i_kontrola", "podniesiony_limit")


def kanarek(stan, galaz: str = "origin/main") -> dict[str, bool | None]:
    """Usterka → czy kot ją zobaczył (None: usterka nie pasuje do żadnej z nocy)."""
    noce = [c for c in git(stan, "rev-list", "--first-parent", galaz).split() if NOC.match(git(stan, "log", "-1", "--format=%s", c).strip())]
    wynik: dict[str, bool | None] = {}
    with tempfile.TemporaryDirectory(prefix="kot_kanarek_") as t:
        for u in USTERKI:
            wynik[u] = None
            for c in noce[:5]:
                d = Path(t) / f"{u}_{c[:8]}"
                subprocess.run(["git", "clone", "-q", "--no-hardlinks", str(stan), str(d)], check=True, capture_output=True)
                git(d, "checkout", "-q", "--detach", c)
                if proba.USTERKI[u][1](d, random.Random(u)) is None:
                    continue
                tytul, czas = git(d, "log", "-1", "--format=%s%n%cI").strip().split("\n")
                proba._ZEGAR[0] = _czas(czas)
                proba.zapisz_commit(d, tytul, amend=True)
                wynik[u] = any(a.poziom == WETO for a in ocen(d, ["HEAD"])[0])
                break
    return wynik
