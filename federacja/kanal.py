"""Wiersze JSON między procesami, z terminem na cały wiersz.

`select` + `readline` nie wystarcza: urwany wiersz zawiesza czytającego, a druga wiadomość z tej samej porcji ginie w buforze.
"""
from __future__ import annotations

import os
import select
import time

MAKS_WIERSZ = 32 * 1024 * 1024


class Kanal:
    def __init__(self, wej, wyj):
        """`wej`: skąd czytamy, `wyj`: dokąd piszemy (binarne końce potoków, używane wyłącznie przez ten obiekt)."""
        self._wej, self._wyj, self._bufor = wej.fileno(), wyj.fileno(), bytearray()
        os.set_blocking(self._wej, False)
        os.set_blocking(self._wyj, False)

    @staticmethod
    def _czekaj(czyt, pisz, koniec: float) -> None:
        zostalo = koniec - time.monotonic()
        if zostalo <= 0 or not any(select.select(czyt, pisz, [], zostalo)):
            raise TimeoutError("brak całej wiadomości w terminie")

    def czytaj(self, termin_s: float) -> str | None:
        """Jeden wiersz albo None, gdy druga strona zamknęła kanał."""
        koniec, od = time.monotonic() + termin_s, 0
        while (i := self._bufor.find(b"\n", od)) < 0:
            od = len(self._bufor)
            if od > MAKS_WIERSZ:
                raise ValueError("wiadomość za długa")
            self._czekaj([self._wej], [], koniec)
            try:
                porcja = os.read(self._wej, 1 << 16)
            except BlockingIOError:
                continue
            if not porcja:
                return None
            self._bufor += porcja
        w = bytes(self._bufor[:i])
        del self._bufor[:i + 1]
        return w.decode("utf-8")

    def pisz(self, wiersz: str, termin_s: float) -> None:
        koniec, dane = time.monotonic() + termin_s, memoryview(wiersz.encode("utf-8") + b"\n")
        while dane:
            self._czekaj([], [self._wyj], koniec)
            try:
                dane = dane[os.write(self._wyj, dane):]
            except BlockingIOError:
                continue
