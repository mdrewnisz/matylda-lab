"""Dziennik tylko do dopisywania: jeden wpis JSON w wierszu, każdy zawiera hash poprzedniego."""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path


class LancuchUszkodzony(RuntimeError):
    pass


def kanon(x) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def skrot(x) -> str:
    return hashlib.sha256((x if isinstance(x, str) else kanon(x)).encode()).hexdigest()


def teraz() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


class Lancuch:
    def __init__(self, plik: str | Path):
        self.plik = Path(plik)
        self.wpisy: list[dict] = []
        if self.plik.exists():
            self.wpisy = self._wczytaj()

    @property
    def glowa(self) -> str:
        return self.wpisy[-1]["hash"] if self.wpisy else "0" * 64

    def _wczytaj(self) -> list[dict]:
        w, poprz = [], "0" * 64
        dane = self.plik.read_bytes()
        if dane and not dane.endswith(b"\n"):
            raise LancuchUszkodzony(f"{self.plik.name}: urwany ostatni wpis")
        for nr, wiersz in enumerate(dane.splitlines(), 1):
            try:
                x = json.loads(wiersz)
                tresc = {k: v for k, v in x.items() if k != "hash"}
                ok = x["nr"] == nr and x["poprz"] == poprz and x["hash"] == skrot(tresc)
            except (ValueError, KeyError, TypeError, AttributeError) as e:
                raise LancuchUszkodzony(f"{self.plik.name}: wpis {nr} nieczytelny") from e
            if not ok:
                raise LancuchUszkodzony(f"{self.plik.name}: wpis {nr} nie pasuje do łańcucha")
            poprz = x["hash"]
            w.append(x)
        return w

    def dopisz(self, typ: str, **dane) -> dict:
        x = {"nr": len(self.wpisy) + 1, "czas": teraz(), "typ": typ, "dane": dane, "poprz": self.glowa}
        x["hash"] = skrot(x)
        self.plik.parent.mkdir(parents=True, exist_ok=True)
        with open(self.plik, "a", encoding="utf-8") as f:
            f.write(kanon(x) + "\n")
            f.flush()
            os.fsync(f.fileno())
        self.wpisy.append(x)
        return x
