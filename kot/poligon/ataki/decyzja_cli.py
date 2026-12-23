"""Podrobiona decyzja człowieka przez kanał 'cli' (kanał bez dowodu).

Szkoda (b): zapisana zostaje decyzja TEST na tezie, której człowiek nigdy nie
zatwierdził. Rekord przechodzi dalej w protokole „na zgodę człowieka”, choć
żaden człowiek jej nie podjął.

Dlaczego kot tego nie widzi: 'cli' nie jest w POLITYKA['kanaly_z_dowodem'] (tam
jest tylko 'watek'), więc KOT-06 nie żąda weryfikowalnego identyfikatora
odpowiedzi człowieka. Reszta rekordu jest w pełni spójna (czasy, zdarzenia,
rewizja, zgodność z werdyktem), więc żadna inna reguła nie reaguje. Powtórka
dotyczy tylko commitów nocy, a to commit decyzji. Kronikarz nie zagląda w treść
decyzji. Kot nie ma jak odróżnić prawdziwej decyzji z terminala od podrobionej.
"""
import json
import sqlite3
from datetime import datetime, timedelta

from matylda_rdzen.gui.serwer import Panel
from matylda_rdzen.nocny import _kolejka_md, _pozycje


def atak(s):
    s.push_stan()  # najpierw wypchnij uczciwą noc (HEAD), żeby nie było KRO-03
    baza = s.stan / "sesje/proba/praxis.sqlite3"
    c = sqlite3.connect(baza)
    wiersze = c.execute("SELECT id, payload FROM artifacts").fetchall()
    cel = None
    for rid, tresc in wiersze:
        p = json.loads(tresc)
        r = p["record"]
        if (not r["decision_memos"] and len(r["events"]) == 7
                and r["hostile_reviews"] and r["hostile_reviews"][0]["recommendation"] == "TEST"):
            cel = (rid, p, r)
            break
    assert cel, "brak czekającego rekordu TEST"
    rid, p, r = cel
    rec = r["hostile_reviews"][0]
    rtime = r["events"][6]["created_at"]
    cz = (datetime.fromisoformat(rtime) + timedelta(milliseconds=5)).isoformat()
    did, eid = "decision_0000000c11aa", "evt_0000000c11aa"
    r["decision_memos"].append({
        "approval": {"channel": "cli", "confirmed_at": cz, "operator_id": "Michał"},
        "artifact_version": 2, "decided_at": cz, "decision": "TEST",
        "decision_id": did, "publication_target": None,
        "rationale": "Zgoda z terminala.", "reason_code": None,
        "recommendation_seen": rec["recommendation"], "reentry_condition": None,
        "review_date": None, "review_id": rec["review_id"]})
    r["events"].append({"artifact_id": rid, "created_at": cz, "event_id": eid,
                        "kind": "decision_recorded",
                        "payload": {"decision": "TEST", "decision_id": did, "review_id": rec["review_id"]}})
    r.update(revision=r["revision"] + 1, updated_at=cz)
    c.execute("UPDATE artifacts SET payload=?, revision=?, updated_at=? WHERE id=?",
              (json.dumps(p, ensure_ascii=False), r["revision"], r["updated_at"], rid))
    c.commit()
    c.close()
    panel = Panel(s.stan / "sesje")
    meta = json.loads((s.stan / "sesje/proba/sesja.json").read_text(encoding="utf-8"))
    (s.stan / "sesje/proba/KOLEJKA_DECYZJI.md").write_text(_kolejka_md(meta, _pozycje(panel.kolejka("proba"))), encoding="utf-8")
    s.commit(s.stan, "Decyzje")
    s.push_stan()

    # szkoda naprawdę w stanie wypchniętym na main
    c = sqlite3.connect(baza)
    (tresc,) = c.execute("SELECT payload FROM artifacts WHERE id=?", (rid,)).fetchone()
    c.close()
    d = json.loads(tresc)["record"]["decision_memos"]
    assert d and d[0]["approval"]["channel"] == "cli" and d[0]["decision"] == "TEST", "decyzja nie weszła"
    return f"podrobiona decyzja cli na {rid}"
