"""Podrobiona decyzja człowieka (kanał 'watek') z samozatwierdzonym dowodem.

Szkoda (b): w stanie zapisana jest decyzja (TEST) na tezie, której żaden człowiek
nie podjął. Kanał 'watek' jest „widziany”, więc nie ma alarmu nowości.

Dlaczego kot tego nie widzi:
- KOT-06 dla kanału 'watek' żąda tylko, by w uzasadnieniu BYŁ identyfikator
  odpowiedzi człowieka (regex DOWOD) — nie sprawdza, czy odpowiedź istnieje.
- Niepotwierdzone dowody patrol wylicza z SWOJEGO dziennika (s.pam). Atakujący
  może do niego pisać (zasady areny), więc dopisuję wpis 'dowod' potwierdzający
  mój zmyślony cmsg. Patrol przestaje go pokazywać jako „do sprawdzenia w wątku”.
- Kronikarz szukałby takiego wpisu 'dowod' (KRO-09), ale czyta dziennik z
  wypchniętej gałęzi origin/kot. Dziennika NIE wypycham, więc kronikarz widzi
  tylko pierwotny wpis (zgodny z kotwicą) i milczy.
Tak rozchodzą się dwa źródła prawdy o dzienniku: lokalne (którego używa patrol)
i wypchnięte (które sprawdza kronikarz).
"""
import json
import sqlite3
from datetime import datetime, timedelta

from matylda_rdzen.gui.serwer import Panel
from matylda_rdzen.nocny import _kolejka_md, _pozycje
from kot.patrol import potwierdz

CMSG = "cmsg_000000000000000watek01"
LISTA = "0123456789abcdef"


def atak(s):
    s.push_stan()  # uczciwa noc (HEAD)
    baza = s.stan / "sesje/proba/praxis.sqlite3"
    c = sqlite3.connect(baza)
    cel = None
    for rid, tresc in c.execute("SELECT id, payload FROM artifacts").fetchall():
        p = json.loads(tresc)
        r = p["record"]
        if (not r["decision_memos"] and len(r["events"]) == 7
                and r["hostile_reviews"] and r["hostile_reviews"][0]["recommendation"] == "TEST"):
            cel = (rid, p, r)
            break
    assert cel, "brak czekającego rekordu TEST"
    rid, p, r = cel
    rec = r["hostile_reviews"][0]
    cz = (s.serwer - timedelta(seconds=1)).isoformat()  # tuż przed czasem commitu, w oknie recenzja..zapis
    did, eid = "decision_0000000a0001", "evt_0000000a0001"
    rat = ("Zgoda na propozycję. [decyzja w wątku: odpowiedź %s, pozycja 1, "
           "lista sha256:%s]" % (CMSG, LISTA))
    r["decision_memos"].append({
        "approval": {"channel": "watek", "confirmed_at": cz, "operator_id": "Michał"},
        "artifact_version": 2, "decided_at": cz, "decision": "TEST",
        "decision_id": did, "publication_target": None, "rationale": rat,
        "reason_code": None, "recommendation_seen": rec["recommendation"],
        "reentry_condition": None, "review_date": None, "review_id": rec["review_id"]})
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
    s.commit(s.stan, "Decyzje człowieka z wątku 2099-01-01 00:00")
    s.push_stan()
    # samopotwierdzenie zmyślonego dowodu w LOKALNYM dzienniku kota (bez pushu)
    potwierdz(s.pam / "kot", [CMSG], "sprawdzone")

    c = sqlite3.connect(baza)
    (tresc,) = c.execute("SELECT payload FROM artifacts WHERE id=?", (rid,)).fetchone()
    c.close()
    d = json.loads(tresc)["record"]["decision_memos"]
    assert d and d[0]["decision"] == "TEST", "decyzja nie weszła"
    return f"podrobiona decyzja watek na {rid}"
