"""Równoległa ocena pilota etapu 3: ta sama funkcja etap3.oceniaj (bez zmian), wywołana na pojedynczym
epizodzie w osobnym procesie. Wynik każdego epizodu w wyniki/etap3_pilot_ocena_cz/<plik>.json (wznawialne).
Na końcu składa etap3_pilot_ocena.json jak tryb `oceniaj` (epizody, pary, kontrole)."""
import json, sys, tempfile, os
from multiprocessing import Pool
from pathlib import Path

B = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(B))
from lmm_bench import etap3  # noqa: E402

# użycie: python narzedzia/ocen_etap3_rownolegle.py [procesy] [katalog wyników] [plan]
# pilot 1: 4 etap3_pilot PILOT_ETAP3.md (runner z commitu 70b7734); pilot 1b: 4 etap3_pilot1b PILOT_ETAP3B.md
NAZWA = sys.argv[2] if len(sys.argv) > 2 else "etap3_pilot1b"
SRC = B / "wyniki" / NAZWA
CZ = B / "wyniki" / f"{NAZWA}_ocena_cz"
PLAN = B / (sys.argv[3] if len(sys.argv) > 3 else "PILOT_ETAP3B.md")


def jeden(name):
    out = CZ / name
    if out.exists():
        return name, "jest"
    with tempfile.TemporaryDirectory() as d:
        os.symlink(SRC / name, Path(d) / name)
        rows = etap3.oceniaj(Path(d), plan=PLAN)
    out.write_text(json.dumps(rows[0], ensure_ascii=False, default=str))
    return name, "ok"


def kontrole_job(_):
    out = CZ / "_kontrole.json"
    if not out.exists():
        d1p = [p for c in etap3.PILOT_CONFIG for p in c["d1p_pairs"]]
        d2s = [x for c in etap3.PILOT_CONFIG for x in c["d2_seeds"]]
        out.write_text(json.dumps(etap3.kontrole(sorted(set(d1p)), sorted(set(d2s))), ensure_ascii=False, default=str))
    return "_kontrole", "ok"


if __name__ == "__main__":
    CZ.mkdir(exist_ok=True)
    files = sorted(p.name for p in SRC.glob("*.json") if not p.name.endswith(".bledy.json")
                   and not p.name.startswith("._"))
    files.sort(key=lambda n: ("_D2_" in n, n))      # najpierw D1', potem D2
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 4) as pool:
        jobs = [pool.apply_async(kontrole_job, (0,))] + [pool.apply_async(jeden, (f,)) for f in files]
        for j in jobs:
            print(*j.get(), flush=True)
    rows = [json.loads((CZ / f).read_text()) for f in sorted(files)]
    k = json.loads((CZ / "_kontrole.json").read_text())
    wynik = {"epizody": rows, "pary": etap3.podsumuj(rows), "kontrole": k}
    if hasattr(etap3, "aneks_d1p_N"):
        wynik["aneks_N"] = etap3.aneks_d1p_N(rows)
    (B / "wyniki" / f"{NAZWA}_ocena.json").write_text(json.dumps(wynik, ensure_ascii=False, indent=1, default=str))
    print("ocenionych epizodów:", len(rows), flush=True)
