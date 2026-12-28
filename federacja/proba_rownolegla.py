"""Próba C3: ta sama praca po kolei i równolegle. Sprawdza, czy stan wychodzi identyczny, i mierzy czas.

    python -m federacja.proba_rownolegla [--naraz 4] ZIARNO…

Kod wyjścia 0 = każda para zgodna i bez weta kota. Czas zależy od maszyny; zgodność nie.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import tempfile
from pathlib import Path

from .proba import manifest_probny
from .rada import Federacja
from .wykonawcy.polgrupy_swiat import CECHY

ZMIENNE = {"czas", "compute", "sekundy", "sha", "created_at"}          # różnią się między każdymi dwoma przebiegami, także po kolei
PORCJA, RUND, PROGRAMOW = 6, 2, 2


def tezy(ziarno: int) -> list[str]:
    p = [x for x in json.loads((Path(__file__).parent / "katalog" / "pojecia.json").read_text(encoding="utf-8")) if x not in (*CECHY, "łączna", "⊤")]
    return random.Random(ziarno).sample([f"{a} ⇒ {b}" for a in p for b in p if a != b], PORCJA * RUND * PROGRAMOW)


def _bez_czasu(x):
    if isinstance(x, dict):
        return {k: _bez_czasu(v) for k, v in x.items() if k not in ZMIENNE}
    return [_bez_czasu(v) for v in x] if isinstance(x, list) else x


def przebieg(ziarno: int, naraz: int) -> dict:
    t = tezy(ziarno)
    with tempfile.TemporaryDirectory() as kat, Federacja(kat, rownolegle=naraz) as f:
        for i in range(PROGRAMOW):
            f.zarejestruj(manifest_probny(f"p{i}", {"tryb": "paczka", "tezy": t[i::PROGRAMOW], "ile": PORCJA, "limit": 6},
                                          budget={"compute": 400, "tokens": 0, "agent_limit": 8}))
        r = [f.runda() for _ in range(RUND)]
        wyk = [x["dane"] for x in f.audyt.wpisy if x["typ"] == "wykonanie"]
        return {"stan": {"tezy": {p: {x["claim"]: [x["status"], x["evidence_id"], x.get("basis", {}).get("executions")] for x in f.pamiec(p).tezy.values()} for p in f.programy},
                         "audyt": [[x["typ"], _bez_czasu(x["dane"])] for x in f.audyt.wpisy if x["typ"] in ("wykonanie", "status", "dzierzawa", "awans", "odmowa", "odrzucone")],
                         "wyniki": [_bez_czasu(f.wykonanie(d["id"])) for d in wyk if "sha" in d]},
                "wet": sum(len(x["patrol"]["weta"]) for x in r), "sekundy": sum(x["sekundy"] for x in r), "wykonan": len(wyk), "nieudanych": sum(d["kod_wyjscia"] != 0 for d in wyk),
                "procesor": round(sum(d["compute"] for d in wyk), 1)}


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--naraz", type=int, default=4)
    a.add_argument("ziarna", type=int, nargs="+")
    a = a.parse_args()
    ok = True
    for z in a.ziarna:
        p, r = (przebieg(z, n) for n in (1, a.naraz))
        zgodne = p["stan"] == r["stan"] and not p["wet"] + r["wet"]
        ok &= zgodne
        s = [x[0] for d in p["stan"]["tezy"].values() for x in d.values()]
        print(json.dumps({"ziarno": z, "zgodne": zgodne, "naraz": a.naraz, "wykonan": p["wykonan"], "nieudanych": p["nieudanych"], "statusy": {x: s.count(x) for x in sorted(set(s))},
                          "sekundy": [round(x["sekundy"], 1) for x in (p, r)], "przyspieszenie": round(p["sekundy"] / r["sekundy"], 2),
                          "procesor": [p["procesor"], r["procesor"]]}, ensure_ascii=False), flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
