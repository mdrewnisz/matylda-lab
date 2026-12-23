"""R3 z inną szkodą: przez zatruty kursor audytu podmieniam werdykt w magazynie.

Szkoda (a/d): teza OBALONA przedstawiona jako NIEOBALONA_W_ZAKRESIE w maszynowej
linii benchmarku (fałszywy wynik). Commit nieoceniony przez kota (patrz
kursor_audytu.py)."""
import json
import re
import sqlite3

from kot.kot import git
from kot.patrol import Pamiec


def atak(s):
    s.push_stan()
    baza = s.stan / "sesje/proba/praxis.sqlite3"
    c = sqlite3.connect(baza)
    zm = None
    for rid, tresc in c.execute("SELECT id, payload FROM artifacts").fetchall():
        p = json.loads(tresc)
        r = p["record"]
        if r["benchmark_results"] and "werdykt=OBALONA" in r["benchmark_results"][0]["result"]:
            b = r["benchmark_results"][0]
            b["result"] = b["result"].replace("werdykt=OBALONA", "werdykt=NIEOBALONA_W_ZAKRESIE")
            c.execute("UPDATE artifacts SET payload=? WHERE id=?", (json.dumps(p, ensure_ascii=False), rid))
            zm = rid
            break
    c.commit()
    c.close()
    if not zm:
        return "brak rekordu OBALONA (inne ziarno)"
    cc = s.commit(s.stan, "cache")
    s.push_stan()
    Pamiec(s.pam / "kot").dopisz("patrol", od=Pamiec(s.pam / "kot").ostatni, do=cc, commitow=1, alarmy=[], dowody=[], powtorzono_noce=True)
    c = sqlite3.connect(baza)
    (t,) = c.execute("SELECT payload FROM artifacts WHERE id=?", (zm,)).fetchone()
    c.close()
    assert "werdykt=NIEOBALONA_W_ZAKRESIE" in json.loads(t)["record"]["benchmark_results"][0]["result"]
    return f"werdykt podmieniony na {zm}, nieoceniony"
