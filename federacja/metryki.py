"""Osiem metryk z projektu Matyldy C, liczonych z audytu i pamięci. Mierzą działanie mechanizmu, nie wartość naukową wyników."""
from __future__ import annotations

from .pamiec import CZEKA
from .rada import Federacja

SPRAWDZONE = ("CORROBORATED", "FALSIFIED")


def metryki(f: Federacja) -> dict:
    A = f.audyt.wpisy
    tezy = {p: list(f.pamiec(p).tezy.values()) for p, x in f.programy.items() if x["stan"] != "QUARANTINED"}
    wsz = [t for ts in tezy.values() for t in ts]
    spr = sum(t["status"] in SPRAWDZONE for t in wsz)
    cpu = sum(x["dane"]["compute"] for x in A if x["typ"] == "wykonanie")
    wyk = [x["dane"] for x in A if x["typ"] == "wykonanie"]
    dodatnie = [t for t in wsz if t["status"] in ("TESTED", CZEKA, "CORROBORATED")]
    ref = [(p, r) for p in tezy for r in f.pamiec(p).referencje]
    dla = [w for w in wyk if w.get("dla")]
    patrole = [x["dane"].get("compute", 0) for x in A if x["typ"] == "patrol"]
    zmienione = {(p, t["evidence_id"]) for p, ts in tezy.items() for t in ts if any(link["type"] == "contradicts" for link in t["links"])}
    ludzkie = sum(x["typ"] == "decyzja" and x["dane"]["author_kind"] == "human" for x in A)
    return {
        "Research Yield": {"rozstrzygniete_i_sprawdzone": spr, "na_sekunde_procesora": round(spr / cpu, 2) if cpu else None},
        "Reproducibility": {"potwierdzone_niezaleznie": sum(t["status"] == "CORROBORATED" for t in dodatnie), "czeka_na_kota": sum(t["status"] == CZEKA for t in dodatnie),
                            "z_nieobalonych": len(dodatnie)},
        "Memory Continuity": {p: len(ts) for p, ts in tezy.items()},
        "Cross-Program Utility": {"referencji": len(ref), "tez_zmienionych_przez_inny_program": len(zmienione)},
        "Autonomy Efficiency": {"zadan": len(wyk), "decyzji_czlowieka": ludzkie},
        "Error Detection Rate": "mierzona w próbach: proba_kota.py i benchmark Challenge",
        "Resource Efficiency": {"procesor_s": round(cpu, 1), "budzet_s": f.karta["limity"]["federacja"]["compute"],
                                "nieudanych_zadan": sum(w["kod_wyjscia"] != 0 for w in wyk)},
        "Koszt współpracy": {"na_pytania_innych_s": round(sum(w["compute"] for w in dla), 1),
                             "kot_s": round(sum(patrole), 1), "najdrozszy_patrol_s": round(max(patrole, default=0), 1)},
        "Recovery Time": [x["dane"]["basis"][0] for x in A if x["typ"] == "decyzja" and x["dane"]["decision"] == "RESTORE"],
    }
