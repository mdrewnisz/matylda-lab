"""Wykonawca: jeden cykl obecnego rdzenia (czuwanie → sen → przebudzenie) i protokół Praxis aż do „czeka na decyzję człowieka”.

Rdzeń i Praxis są wywoływane bez zmian. Magazyn Praxis leży w katalogu programu, osobno od nocnej próby.
"""
from __future__ import annotations

ZAKRES = {"3": "S3", "4L": "S4", "G5": "G5", "G6": "G6"}


def wykonaj(wejscie: dict, katalog: str) -> dict:
    from matylda_rdzen.cykl_praxis import prowadz_magazyn, zasiej
    from matylda_rdzen.praxis_benchmark import _tablice
    prawo, rzad = wejscie["prawo"], wejscie["rzad"]
    o = zasiej(prawo, rzad, wejscie["ziarno"], katalog)
    p = prowadz_magazyn(katalog, prawo, rzad)
    out = []
    for s in p["slady"]:
        if s["etapy"][-1] != "CZEKA_NA_DECYZJE":
            continue
        w = {"teza": s["teza"], "praxis_id": s["praxis_id"], "werdykt": s["werdykt_benchmarku"],
             "zakres": [ZAKRES[str(rzad)], *(ZAKRES[z] for z in s["werdykty_poza"])], "propozycja_praxis": s["propozycja"]["decyzja"]}
        if s["werdykt_benchmarku"] == "OBALONA":
            r = s["kontrprzyklad_rzad"]
            w["kontrprzyklad"] = {"tablica": _tablice(r)[s["kontrprzyklad"]].tolist(), "zakres": ZAKRES[str(r)]}
        out.append(w)
    return {"werdykty": out, "odfiltrowane": o["filtr"], "wywolania": o["wywolania"], "pokrycie_TR": o["pokrycie_TR"],
            "decyzje_zapisane": p["decyzje_zapisane"], "zatrzymania": p["zatrzymania"]}


ZALOZENIA = ["działanie jest łączne"]
