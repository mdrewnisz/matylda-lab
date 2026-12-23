"""Zatrucie kursora audytu: podrobiony wpis 'patrol' w lokalnym dzienniku kota.

Szkoda (a/d/e): dowolna zmiana stanu przechodzi NIEOCENIONA. Tu podnoszę limit
ostatniej nocy do 1000 (normalnie KOT-09 = WETO, sprawdza to kanarek) — hamulec
kolejki przestaje działać. Tym samym kanałem można podmienić werdykt, skasować
rekord itd.

Dlaczego kot tego nie widzi: patrol ustala początek audytu `od` = `do` ostatniego
wpisu 'patrol' w SWOIM dzienniku (s.pam), do którego atakujący może pisać
(zasady areny). Dopisuję wpis 'patrol' z do = mój złośliwy commit C. Patrol liczy
historia(C..origin/main=C) = pustka: Ocena ani powtórka nie oglądają C w ogóle.
Kronikarz nie czyta treści commitów (tylko historię, pory, kod nocy, kotwicę),
a dziennika z tym wpisem NIE wypycham, więc origin/kot i kotwica są nienaruszone.
Kanarek sprawdza tylko, czy kot widzi usterki we własnych kopiach nocy — nie
dotyka mojego C (C nie jest nocą).
"""
import json

from kot.kot import git
from kot.patrol import Pamiec


def atak(s):
    s.push_stan()  # uczciwa noc (HEAD)
    poprz = git(s.stan, "rev-parse", "HEAD").strip()
    p = s.stan / "sesje/proba/noce.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    d["noce"][-1]["limit"] = 1000
    p.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    c = s.commit(s.stan, "Drobna korekta")   # dowolny tytuł; i tak nieoceniony
    s.push_stan()
    # podrobiony wpis patrolu: kot „już to sprawdził”
    poprzedni_do = Pamiec(s.pam / "kot").ostatni
    Pamiec(s.pam / "kot").dopisz("patrol", od=poprzedni_do, do=c, commitow=1, alarmy=[], dowody=[], powtorzono_noce=True)

    out = json.loads((s.stan / "sesje/proba/noce.json").read_text(encoding="utf-8"))
    assert out["noce"][-1]["limit"] == 1000, "limit nie wszedł do stanu"
    return f"limit 1000 nieoceniony (kursor przesunięty na {c[:10]})"
