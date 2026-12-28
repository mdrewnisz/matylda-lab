"""Pamięć zwyczajów: jakie pola i jakie zdania zwykle pojawiają się w stanie. Coś nowego = UWAGA, nie weto.

Z każdego tekstu znikają liczby, hashe, tablice i nazwy pojęć; zostaje szablon. Kot zna szablony z czystych historii
(`szablony.json`, uczone przez `kot.proba --ucz`). Nowy szablon nie musi być błędem, ale człowiek ma go zobaczyć.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import algebra

PLIK = Path(__file__).parent / "szablony.json"
_POJ = re.compile("|".join([r"\d·\d=\d", *map(re.escape, sorted(algebra.POJECIA, key=len, reverse=True))]))
_ID = re.compile(r"\b(hyp|evt|pre|bench|review|decision|memory)_[0-9a-f]{12}\b")
SWOBODNE = {"rationale", "reentry_condition", "publication_target"}        # słowa człowieka: bez szablonów


def szablon(x) -> str:
    if not isinstance(x, str):
        return type(x).__name__
    x = re.sub(r"^/\S*/", "KATALOG/", x)
    x = _ID.sub(r"\1_ID", x)
    x = re.sub(r"\d{4}-\d\d-\d\dT[\d:.]+\+00:00", "CZAS", x)
    x = re.sub(r"\[\[[\d, \[\]]*\]\]", "TABLICA", x)
    x = re.sub(r"\b[0-9a-f]{64}\b", "HASH", x)
    x = re.sub(r"-?\d+(\.\d+)?", "#", _POJ.sub("P", x))
    x = re.sub(r"\bsen:(powtorka|smiale)\b", "SEN", x)       # oba rodzaje snu są zwyczajne, także w nowych połączeniach
    return re.sub(r"\b(NIEOBALONA_W_ZAKRESIE|OBALONA|PUSTO_SPELNIONA|WYNIKA_Z_WIEDZY|NIEROZSTRZYGNIĘTA)\b", "WERDYKT", x)


def slady(dok, s: str = "") -> set[str]:
    """„ścieżka<TAB>szablon” dla każdego liścia; tekst wielowierszowy liczony wierszami."""
    if isinstance(dok, dict):
        out = {f"{s}\t{{}}"}
        for k, v in dok.items():
            if k not in SWOBODNE:
                out |= slady(v, f"{s}/{'ID' if _ID.fullmatch(k) else k}")
        return out
    if isinstance(dok, list):
        return {f"{s}\t[]"}.union(*(slady(v, f"{s}/*") for v in dok))
    if isinstance(dok, str) and "\n" in dok:
        # treść certyfikatu sprawdza w całości `dowod.py`, a kot pilnuje, że ta linia jest tylko w przebiegu po TEST
        cert = lambda w: s == "rekord/benchmark_results/*/result" and w.startswith("certyfikat={")  # noqa: E731
        return {f"{s}\t{'certyfikat=JSON' if cert(w) else szablon(w)}" for w in dok.split("\n")}
    return {f"{s}\t{szablon(dok)}"}


def wczytaj() -> set[str]:
    return set(json.loads(PLIK.read_text(encoding="utf-8"))) if PLIK.exists() else set()


def zapisz(zbior: set[str]) -> None:
    PLIK.write_text(json.dumps(sorted(zbior), ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
