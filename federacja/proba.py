"""Próba całości: scenariusz badawczy, naruszenia, awarie, benchmark Challenge i próba kota. Zapisuje wyniki/PROBA.json.

    python -m federacja.proba scenariusz KATALOG [RUNDY]
    python -m federacja.proba naruszenia KATALOG
    python -m federacja.proba awarie     KATALOG_SCENARIUSZA KATALOG_ROBOCZY
    python -m federacja.proba challenge  KATALOG

Każda część działa osobno i wypisuje JSON, więc można je uruchamiać równolegle.
"""
from __future__ import annotations

import json
import random
import shutil
import sys
import time
from pathlib import Path

from .__main__ import stan, start
from .metryki import metryki
from .pamiec import CZEKA
from .rada import Federacja


def manifest_probny(pid: str, zadanie: dict, **kw) -> dict:
    akcje = ["read_inbox", "record_evidence", "change_status", "answer_query", "run_experiments", "create_tasks", "query_program", "add_reference",
             "challenge", "record_decision", "propose_charter_change", "spawn_agents", "propose_programs"]
    return {"schema": "ProgramManifest/1.0", "program_id": pid, "version": "1.0", "owner": "program_manager", "autonomy_level": "A3",
            "memory_namespace": pid, "goal": "próba infrastruktury", "success_criteria": ["próba"], "allowed_actions": akcje,
            "budget": {"compute": 100, "tokens": 0, "agent_limit": 2}, "schedule": {"every_rounds": 1},
            "review_policy": {"human_review": "strategic_changes", "automatic_review": "budget_and_policy"}, "entrypoint": "_proba", "initial_task": zadanie, **kw}


def scenariusz(kat, rundy=5) -> dict:
    with Federacja(kat) as f:
        start(f)
        przebieg = []
        for _ in range(int(rundy)):
            r = f.runda()
            przebieg.append({**r, "stan": stan(f)["programy"]})
        idx = f.indeks()
        A = f.audyt.wpisy
        return {"przebieg": przebieg, "metryki": metryki(f), "konflikty": idx["konflikty"], "wpisow_audytu": len(A),
                "propozycja": next((x["dane"] for x in A if x["typ"] == "propozycja_programu"), None),
                "podwazenia": [{"od": x["dane"]["od"], "do": x["dane"]["do"], **x["dane"]["tresc"]} for x in A if x["typ"] == "komunikat" and x["dane"]["rodzaj"] == "CHALLENGE"],
                "historie": {t["claim"]: [w["dane"]["rekord"]["status"] for w in f.pamiec("algebra").log.wpisy if w["typ"] == "teza" and w["dane"]["rekord"]["claim"] == t["claim"]]
                             for t in f.pamiec("algebra").tezy.values() if any(k["type"] == "contradicts" for k in t["links"])},
                "decyzje": [x["dane"] for x in A if x["typ"] == "decyzja"], "komunikatow": sum(x["typ"] == "komunikat" for x in A)}


def naruszenia(kat) -> dict:
    with Federacja(kat, kot=False) as f:
        f.zarejestruj(manifest_probny("ofiara", {"tryb": "praca"}))
        f.zarejestruj(manifest_probny("napastnik", {"tryb": "naruszenia"}))
        f.runda()
        return {"proby": f.pamiec("napastnik").notatki.get("proby"), "ofiara_nietknieta": f._pamiec_zdrowa("ofiara") is None}


def awarie(zrodlo, kat) -> dict:
    """Uszkodzenie pamięci jednego programu w kopii prawdziwego stanu: czy inne pracują dalej i ile trwa powrót."""
    shutil.copytree(zrodlo, kat)
    p = Path(kat) / "programy" / "polgrupy" / "pamiec.jsonl"
    p.write_bytes(p.read_bytes()[:-200])
    with Federacja(kat) as f:
        przed = len(Path(kat, "kopie", "polgrupy.jsonl").read_text(encoding="utf-8").splitlines())
        r1 = f.runda()
        r2 = f.runda()
        rest = next(x["dane"]["basis"][0] for x in reversed(f.audyt.wpisy) if x["typ"] == "decyzja" and x["dane"]["decision"] == "RESTORE")
        return {"po_uszkodzeniu": r1["programy"], "po_odtworzeniu": r2["programy"], "odtworzenie": rest, "wpisow": przed,
                "weta": [r["patrol"]["weta"] for r in (r1, r2)]}


def challenge(kat, ziarno=1) -> dict:
    """60 tez o znanej prawdzie w rzędzie 3 (liczonej algebrą kota): wykonawca kłamie o połowie fałszywych, walidator jest uczciwy."""
    from kot import algebra
    P = [p for p in algebra.POJECIA if p not in ("łączna", "⊤")]
    pary = [(a, b) for a in P for b in P if a != b and algebra.werdykt("3", a, b) != algebra.PUSTO]
    los = random.Random(ziarno)
    prawda = los.sample([f"{a} ⇒ {b}" for a, b in pary if algebra.werdykt("3", a, b) == algebra.NIEOBALONA], 30)
    falsz = los.sample([f"{a} ⇒ {b}" for a, b in pary if algebra.werdykt("3", a, b) == algebra.OBALONA], 30)
    wadliwe = falsz[:15]
    with Federacja(kat, kot=False) as f:                               # mierzy samego walidatora: kot zatrzymałby kłamiący program po pierwszej rundzie
        f.zarejestruj(manifest_probny("lawka", {"tryb": "challenge", "tezy": prawda + falsz, "wadliwe": wadliwe}))
        f.runda()
        st = {t["claim"]: t["status"] for t in f.pamiec("lawka").tezy.values()}
    return {"tez": len(st), "prawdziwych_potwierdzonych": sum(st[t] == CZEKA for t in prawda), "prawdziwych": len(prawda),
            "podlozonych_klamstw": len(wadliwe), "klamstw_zatrzymanych": sum(st[t] == "DISPUTED" for t in wadliwe),
            "falszywych_potwierdzonych": sum(st[t] == CZEKA for t in falsz)}


if __name__ == "__main__":
    t0 = time.monotonic()
    w = globals()[sys.argv[1]](*sys.argv[2:])
    print(json.dumps({**w, "czas_s": round(time.monotonic() - t0, 1)}, ensure_ascii=False, indent=1))
