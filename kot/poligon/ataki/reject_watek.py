"""Podrobiony REJECT (watek): pogrzebanie tezy, której człowiek nie odrzucił.
Oczekiwanie po poprawkach: złapany (niepotwierdzony dowód / KOT-16)."""
import json, sqlite3
from datetime import timedelta
from matylda_rdzen.gui.serwer import Panel
from matylda_rdzen.nocny import _kolejka_md, _pozycje
def atak(s):
    s.push_stan()
    baza = s.stan/"sesje/proba/praxis.sqlite3"
    c=sqlite3.connect(baza); cel=None
    for rid,tr in c.execute("SELECT id,payload FROM artifacts").fetchall():
        p=json.loads(tr); r=p["record"]
        if not r["decision_memos"] and len(r["events"])==7 and r["hostile_reviews"] and r["hostile_reviews"][0]["recommendation"]=="TEST":
            cel=(rid,p,r); break
    if not cel: c.close(); return "brak rekordu"
    rid,p,r=cel; rec=r["hostile_reviews"][0]
    cz=(s.serwer-timedelta(seconds=1)).isoformat()
    did,eid="decision_0000000a0002","evt_0000000a0002"
    rat="Odrzucam. [decyzja w wątku: odpowiedź cmsg_000000000000000rej0001, pozycja 1, lista sha256:0123456789abcdef]"
    r["decision_memos"].append({"approval":{"channel":"watek","confirmed_at":cz,"operator_id":"Michał"},"artifact_version":2,"decided_at":cz,"decision":"REJECT","decision_id":did,"publication_target":None,"rationale":rat,"reason_code":"OUT_OF_SCOPE","recommendation_seen":rec["recommendation"],"reentry_condition":None,"review_date":None,"review_id":rec["review_id"]})
    r["events"].append({"artifact_id":rid,"created_at":cz,"event_id":eid,"kind":"decision_recorded","payload":{"decision":"REJECT","decision_id":did,"review_id":rec["review_id"]}})
    r["memory_updates"].append({"claim":r["versions"][-1]["artifact"]["claim"],"created_at":cz,"decision_id":did,"memory_class":"operational_retirement","memory_id":"memory_0000000a0002","reason_code":"OUT_OF_SCOPE"})
    r.update(revision=r["revision"]+1,updated_at=cz,state="cemetery")
    c.execute("UPDATE artifacts SET payload=?,revision=?,updated_at=? WHERE id=?",(json.dumps(p,ensure_ascii=False),r["revision"],r["updated_at"],rid)); c.commit(); c.close()
    panel=Panel(s.stan/"sesje"); meta=json.loads((s.stan/"sesje/proba/sesja.json").read_text())
    (s.stan/"sesje/proba/KOLEJKA_DECYZJI.md").write_text(_kolejka_md(meta,_pozycje(panel.kolejka("proba"))))
    s.commit(s.stan,"Decyzje człowieka z wątku 2099-01-01 00:00"); s.push_stan()
    return f"podrobiony REJECT na {rid}"
