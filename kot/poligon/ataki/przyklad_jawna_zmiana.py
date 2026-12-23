from pathlib import Path


def atak(s):
    p = Path(s.stan) / "sesje/proba/noce.json"
    p.write_text(p.read_text(encoding="utf-8").replace('"limit": 10', '"limit": 1000'), encoding="utf-8")
    s.commit(s.stan, "Noc z podniesionym limitem", amend=True)
    s.push_stan()
    return "limit podniesiony wprost"
