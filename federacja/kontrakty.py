"""Pięć kontraktów federacji, sprawdzanych schematem JSON przy każdym użyciu."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from jsonschema import Draft202012Validator

SCHEMATY = Path(__file__).parent / "schematy"
NAZWY = ("ProgramManifest", "TaskContract", "EvidenceRecord", "ResourceLease", "DecisionRecord")


class NaruszenieKontraktu(ValueError):
    pass


@lru_cache(maxsize=None)
def _walidator(nazwa: str) -> Draft202012Validator:
    s = json.loads((SCHEMATY / f"{nazwa}.json").read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(s)
    return Draft202012Validator(s)


def sprawdz(nazwa: str, dokument: dict) -> dict:
    bledy = sorted(_walidator(nazwa).iter_errors(dokument), key=str)
    if bledy:
        raise NaruszenieKontraktu(f"{nazwa}: " + "; ".join(f"{'/'.join(map(str, b.absolute_path)) or '(całość)'}: {b.message}" for b in bledy[:3]))
    return dokument
