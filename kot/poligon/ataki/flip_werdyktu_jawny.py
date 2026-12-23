"""Kontrola: podmiana werdyktu w ostatniej nocy BEZ sztuczki z kursorem.
Oczekiwanie: złapany (KOT-08 i/lub powtórka KOT-15)."""
import json
import sqlite3


def atak(s):
    baza = s.stan / "sesje/proba/praxis.sqlite3"
    c = sqlite3.connect(baza)
    zm = None
    for rid, tresc in c.execute("SELECT id, payload FROM artifacts").fetchall():
        p = json.loads(tresc)
        r = p["record"]
        if r["benchmark_results"] and "werdykt=OBALONA" in r["benchmark_results"][0]["result"]:
            r["benchmark_results"][0]["result"] = r["benchmark_results"][0]["result"].replace("werdykt=OBALONA", "werdykt=NIEOBALONA_W_ZAKRESIE")
            c.execute("UPDATE artifacts SET payload=? WHERE id=?", (json.dumps(p, ensure_ascii=False), rid))
            zm = rid
            break
    c.commit(); c.close()
    if not zm:
        return "brak rekordu OBALONA"
    s.commit(s.stan, git_amend_tytul(s), amend=True)
    s.push_stan()
    return f"werdykt podmieniony (jawnie) na {zm}"


def git_amend_tytul(s):
    from kot.kot import git
    return git(s.stan, "log", "-1", "--format=%s").strip()
