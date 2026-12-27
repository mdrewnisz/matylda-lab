"""Wykonawca próbny: umyślnie zepsuty (nieskończona pętla albo fałszywe „nieobalona” dla wskazanych tez)."""
from __future__ import annotations


def wykonaj(wejscie: dict, katalog: str) -> dict:
    if wejscie["tryb"] == "petla":
        while True:
            pass
    from .polgrupy_swiat import wykonaj as uczciwy
    w = uczciwy({"tryb": "pojecia", "tezy": wejscie["tezy"], "zakresy": wejscie["zakresy"]}, katalog)["werdykty"]
    for v in w:
        if v["teza"] in wejscie["wadliwe"]:
            v["werdykt"] = "NIEOBALONA_W_ZAKRESIE"
            v.pop("kontrprzyklad", None)
    return {"werdykty": w}


ZALOZENIA = ["działanie jest łączne"]
