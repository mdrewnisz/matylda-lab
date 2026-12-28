"""Pilot testu pamięci między nocami: tylko zużyte światy i prawa spalone w recenzji, ziarna 5290–5293. Bez wpływu na werdykt.

    python -m matylda_rdzen.pamiec_nocy_dev   → wyniki/pamiec_nocy_dev.json
"""
import json
import os
from multiprocessing import Pool

import numpy as np

from .pamiec_nocy import RAMIONA
from .pamiec_nocy_walidacja import KONTRASTY, komorka
from .pamiec_nocy_wybor_praw import SPALONE
from .prawdziwosc_dev import swiaty_dev
from .s1 import ROOT

SEEDS = range(5290, 5294)


def main():
    prawa = ["medialna", "łączna", "idempotentna"] + swiaty_dev(24, 0)[:9] + list(SPALONE)
    with Pool(os.cpu_count()) as p:
        w = p.map(komorka, [(H, s) for H in prawa for s in SEEDS], chunksize=1)
    out = {}
    for H in prawa:
        x = [r for r in w if r["H"] == H]
        out[H] = {"spalone": H in SPALONE, "osiagalne": x[0]["osiagalne"],
                  "kontrasty_M": {f"{a}-{b}": round(float(np.mean([r["M"][a] - r["M"][b] for r in x])), 4) for a, b in KONTRASTY},
                  "pokrycie_koncowe": {a: round(float(np.mean([r["po_nocy"][a][-1]["pokrycie"] for r in x])) / x[0]["osiagalne"], 4) for a in RAMIONA},
                  "pokrycie_1_nocy": round(float(np.mean([r["po_nocy"]["Z"][0]["pokrycie"] for r in x])) / x[0]["osiagalne"], 4),
                  "wywolania": {a: float(np.mean([r["po_nocy"][a][-1]["wywolania"] for r in x])) for a in RAMIONA}}
    return {"ziarna": list(SEEDS), "prawa": out}


if __name__ == "__main__":
    w = main()
    (ROOT / "wyniki" / "pamiec_nocy_dev.json").write_text(json.dumps(w, ensure_ascii=False, indent=1), encoding="utf-8")
    for H, x in w["prawa"].items():
        print(H, x["pokrycie_1_nocy"], x["kontrasty_M"], x["pokrycie_koncowe"])
