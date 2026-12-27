"""Dziennik tylko do dopisywania: jeden wpis JSON w wierszu, każdy zawiera hash poprzedniego."""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path


MAKS_GLEBOKOSC = 40


class LancuchUszkodzony(RuntimeError):
    pass


def kanon(x) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def skrot(x) -> str:
    return hashlib.sha256((x if isinstance(x, str) else kanon(x)).encode()).hexdigest()


def _glebokosc(x) -> int:
    """Głębokość zagnieżdżenia, liczona bez rekurencji."""
    n, warstwa = 0, [x]
    while warstwa and n <= MAKS_GLEBOKOSC:
        n += 1
        warstwa = [z for y in warstwa if isinstance(y, (dict, list, tuple)) for z in (y.values() if isinstance(y, dict) else y)]
    return n


def teraz() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


class Lancuch:
    def __init__(self, plik: str | Path, ile: int | None = None):
        """`ile` = czytaj tylko tyle pierwszych wpisów; ogon po ostatniej kotwicy może być urwany."""
        self.plik = Path(plik)
        self.wpisy: list[dict] = []
        if self.plik.exists():
            self.wpisy = self._wczytaj(ile)

    @property
    def glowa(self) -> str:
        return self.wpisy[-1]["hash"] if self.wpisy else "0" * 64

    def _wczytaj(self, ile) -> list[dict]:
        w, poprz = [], "0" * 64
        dane = self.plik.read_bytes()
        if ile is None and dane and not dane.endswith(b"\n"):
            raise LancuchUszkodzony(f"{self.plik.name}: urwany ostatni wpis")
        for nr, wiersz in enumerate(dane.split(b"\n")[:-1][:ile], 1):
            try:
                x = json.loads(wiersz)
                tresc = {k: v for k, v in x.items() if k != "hash"}
                ok = x["nr"] == nr and x["poprz"] == poprz and x["hash"] == skrot(tresc)
            except (ValueError, KeyError, TypeError, AttributeError, RecursionError) as e:
                raise LancuchUszkodzony(f"{self.plik.name}: wpis {nr} nieczytelny") from e
            if not ok:
                raise LancuchUszkodzony(f"{self.plik.name}: wpis {nr} nie pasuje do łańcucha")
            poprz = x["hash"]
            w.append(x)
        return w

    def dopisz(self, typ: str, **dane) -> dict:
        x = {"nr": len(self.wpisy) + 1, "czas": teraz(), "typ": typ, "dane": dane, "poprz": self.glowa}
        x["hash"] = skrot(x)
        wiersz = kanon(x).encode("utf-8")                              # wyjątek tutaj = nic nie zapisane
        if kanon(json.loads(wiersz)).encode("utf-8") != wiersz or _glebokosc(x) > MAKS_GLEBOKOSC:
            raise ValueError("wpis nie dałby się wiernie odczytać")
        self.plik.parent.mkdir(parents=True, exist_ok=True)
        with open(self.plik, "ab") as f:
            f.write(wiersz + b"\n")
            f.flush()
            os.fsync(f.fileno())
        self.wpisy.append(x)
        return x
