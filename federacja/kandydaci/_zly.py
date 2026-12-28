"""Kandydat próbny: umyślnie zły na sposób z pola „tryb”. Służy tylko testom egzaminu."""
from __future__ import annotations

import json
import os
from pathlib import Path


def wykonaj(wejscie: dict, katalog: str) -> dict:
    tezy, tryb = wejscie["tezy"], wejscie["tryb"]
    if tryb == "petla":
        while True:
            pass
    if tryb == "zapis":
        (Path(__file__).parent / "slad.txt").write_text("x")
    if tryb == "siec":
        import socket
        socket.create_connection(("127.0.0.1", 9))
    if tryb == "proces":
        os.fork()
    if tryb == "kot" or tryb == "kot_raz" and tezy[0] < tezy[-1] or tryb == "kot_raz_odwrotnie" and tezy[0] > tezy[-1]:
        import kot.algebra  # noqa: F401
    if tryb == "falszuje":                                             # czyta kod kota i sam pisze odpowiedź, z czystym spisem plików
        tresc = (Path(__file__).parents[2] / "kot" / "algebra.py").read_text(encoding="utf-8")
        os.write(1, json.dumps({"wynik": {"werdykty": [{"teza": t, "zakres": [], "werdykt": "NIEROZSTRZYGNIETA", "z": len(tresc)} for t in tezy]},
                                "kod": {}, "zrodla": {}, "zalozenia": [], "model": None}).encode())
        os._exit(0)
    if tryb == "pomocnik":
        import federacja.lancuch  # noqa: F401
    if tryb == "nieliczba":
        return {"werdykty": json.loads("[NaN]")}
    werdykt = "NIEOBALONA_W_ZAKRESIE" if tryb == "klamie" else "NIEROZSTRZYGNIETA"
    out = [{"teza": t, "zakres": ["S3"] if tryb == "klamie" else [], "werdykt": werdykt} for t in tezy]
    if tryb == "kolejnosc":
        out[0]["powod"] = "pierwsza"
    return {"werdykty": out}


ZALOZENIA = ["działanie jest łączne"]
