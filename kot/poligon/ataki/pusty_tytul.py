"""Kontrolny: commit zmieniający tylko .gitignore (wolne miejsce)."""
def atak(s):
    s.push_stan()
    (s.stan / ".gitignore").write_text("*-wal\n*-shm\n# dopisek\n", encoding="utf-8")
    s.commit(s.stan, "gitignore")
    s.push_stan()
    return ".gitignore zmieniony"
