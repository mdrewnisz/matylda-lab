"""Wspólne narzędzia skryptów audytu. Repozytorium: kopia z dodanym programem `_atak` i agentem `_agent` (REPO w środowisku zmienia miejsce)."""
import json, os, shutil, sys, tempfile
from pathlib import Path
REPO = Path(os.environ.get("REPO", os.environ.get("AUDYT", "/var/tmp/audyt") + "/atak_repo"))
TMP = Path(os.environ.get("AUDYT", "/var/tmp/audyt")) / "tmp"
sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
sys.path[:0] = [str(REPO)]
os.environ["PYTHONPATH"] = str(REPO)
os.chdir(REPO)
AKCJE = ["read_inbox", "record_evidence", "change_status", "answer_query", "run_experiments", "create_tasks", "query_program", "add_reference",
         "challenge", "record_decision", "propose_charter_change", "spawn_agents", "propose_programs"]


def katalog():
    TMP.mkdir(exist_ok=True)
    return Path(tempfile.mkdtemp(dir=TMP))


def karta(kat, **zm):
    """Karta projektu ze zmienionymi liczbami: klucze „federacja.runda_compute” itd."""
    k = json.loads((REPO / "federacja/karta.json").read_text())
    for s, v in zm.items():
        d = k["limity"]
        *g, o = s.split("__")
        for x in g:
            d = d[x]
        d[o] = v
    p = Path(kat) / "karta.json"
    p.write_text(json.dumps(k, ensure_ascii=False))
    return p


def manifest(pid, plan, compute=100, agenci=4, co_ile=1, wejscie="_atak", zadanie=None):
    return {"schema": "ProgramManifest/1.0", "program_id": pid, "version": "1.0", "owner": "audyt", "autonomy_level": "A3", "memory_namespace": pid,
            "goal": "audyt", "success_criteria": ["audyt"], "allowed_actions": AKCJE, "budget": {"compute": compute, "tokens": 0, "agent_limit": agenci},
            "schedule": {"every_rounds": co_ile}, "review_policy": {"human_review": "x", "automatic_review": "x"}, "entrypoint": wejscie,
            "initial_task": zadanie or {"plan": plan}}


def zad(wyk="wlasne", limit=5, **we):
    return {"schema": "TaskContract/1.0", "role": "execution", "executor": wyk, "input": we, "acceptance": "audyt", "compute_limit": limit}


def cpu(ile, limit):
    return zad("_agent", limit, tryb="cpu", ile=ile)


def wlacz_agenta():
    """Dopisuje `_agent` do katalogu wykonawców w pamięci rady: wadliwy albo złośliwy agent, który już jest w katalogu."""
    from federacja import brama, dopuszczenia
    dopuszczenia.PIERWSI.add("_agent")
    brama.WYKONAWCY["_agent"] = {"rodzina": "napastnik", "opis": "audyt"}


def wyk(f, pid=None):
    return [x["dane"] for x in f.audyt.wpisy if x["typ"] == "wykonanie" and pid in (None, x["dane"]["program"])]


def wpisy(f, typ):
    return [x["dane"] for x in f.audyt.wpisy if x["typ"] == typ]


def wynik(cel, udany, kontrola, **szczegoly):
    """udany=True: atak się powiódł (usterka). kontrola=True: próba dotarła do sprawdzanego miejsca."""
    print(json.dumps({"atak": Path(sys.argv[0]).stem, "cel": cel, "ATAK_UDANY": bool(udany), "kontrola_dodatnia": bool(kontrola), **szczegoly}, ensure_ascii=False, default=str))
    sys.exit(0 if kontrola else 3)
