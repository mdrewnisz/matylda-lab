"""Próba kota: symulowane noce, wstrzykiwane usterki, porównanie z obecnymi zabezpieczeniami (kot/PLAN_TESTU.md).

    cd rdzen && PYTHONPATH=.. python -m kot.proba --ziarno 1 --mutacji 300 --historii 24 --wyj ../kot/wyniki/dev.json

Wymaga rdzenia i matylda-praxis (rdzen/requirements.txt). Sam kot ich nie potrzebuje.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import itertools
import json
import os
import random
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from math import comb
from multiprocessing import Pool
from pathlib import Path

from . import kot, powtorka, szablony

LAB = Path(__file__).resolve().parents[1]
START = date(2027, 1, 4)
KOD = kot.git(LAB, "rev-parse", "--short=7", "origin/main").strip()     # symulowane noce liczy ten sam kod, który obowiązuje na głównej gałęzi
_ZEGAR = [datetime(2027, 1, 4, 3, 41, tzinfo=timezone.utc)]


class Czas(datetime):
    """Zegar symulacji: każdy odczyt przesuwa czas o 1 ms."""
    @classmethod
    def now(cls, tz=None):
        _ZEGAR[0] += timedelta(milliseconds=1)
        return _ZEGAR[0].astimezone(tz)


def _rdzen():
    import matylda_praxis.domain.models as m
    from matylda_rdzen.gui import serwer
    m.datetime = serwer.datetime = Czas
    from matylda_rdzen import cykl_praxis, nocny, po_tescie, watek
    if not hasattr(po_tescie.znajdz, "cache_info"):
        po_tescie.znajdz = lru_cache(maxsize=None)(po_tescie.znajdz)
    if not hasattr(cykl_praxis.prototyp, "cache_info"):    # rdzeń jest deterministyczny: ten sam (świat, ziarno) liczymy raz na proces
        licz = lru_cache(maxsize=None)(cykl_praxis.prototyp)
        cykl_praxis.prototyp = lambda *a: copy.deepcopy(licz(*a))
        cykl_praxis.prototyp.cache_info = licz.cache_info
    return nocny, watek


def _g(d, *a, czas=None):
    env = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"}
    if czas:
        env.update(GIT_AUTHOR_DATE=czas.isoformat(), GIT_COMMITTER_DATE=czas.isoformat())
    subprocess.run(["git", "-C", str(d), "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *a], check=True,
                   capture_output=True, env=env)


def _checkpoint(d):
    for p in Path(d).glob("sesje/*/praxis.sqlite3"):
        c = sqlite3.connect(p)
        c.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        c.close()


def zapisz_commit(d, tytul, amend=False):
    _checkpoint(d)
    _g(d, "add", "-A")
    _g(d, "commit", "-q", "--allow-empty", *(["--amend"] if amend else []), "-m", tytul, czas=_ZEGAR[0] + timedelta(seconds=2))


def _po_tescie(kat: Path, limit: int | None = None) -> bool:
    """Prawdziwe `po_tescie` rdzenia i osobny commit, jeśli coś założyło."""
    from matylda_rdzen import po_tescie as pt
    _rdzen()
    _ZEGAR[0] += timedelta(minutes=random.Random(str(_ZEGAR[0])).uniform(5, 60))
    if not pt.po_tescie(kat / "sesje", **({"limit": limit} if limit else {}))["nowe"]:
        return False
    zapisz_commit(kat, f"Po TEST {_ZEGAR[0].astimezone(kot.WARSZAWA).date()} (kod matylda-lab {KOD})")
    return True


def symuluj(kat: Path, ziarno: int, koniec: str | None = None, nocy: tuple[int, int] = (1, 5)) -> list[str]:
    """Czysta historia o losowej liczbie nocy z przedziału `nocy`. `koniec`: „noc”, „dec” albo „pot” (po TEST, jeśli jest co założyć) wymusza
    rodzaj ostatniego commitu; None = losowa długość."""
    nocny, watek = _rdzen()
    rng = random.Random(ziarno)
    kat.mkdir(parents=True)
    _g(kat, "init", "-q", "-b", "main")
    (kat / "README.md").write_text("stan\n", encoding="utf-8")
    (kat / ".gitignore").write_text("*-wal\n*-shm\n", encoding="utf-8")
    dzien, opis = START, []
    _ZEGAR[0] = datetime(dzien.year, dzien.month, dzien.day, 2, tzinfo=timezone.utc)
    zapisz_commit(kat, "Stan nocnej próby: instrukcja")
    ses, n = kat / "sesje", rng.randint(*nocy)
    for i in range(n):
        _ZEGAR[0] = datetime(dzien.year, dzien.month, dzien.day, 3, 41, rng.randint(0, 50), tzinfo=timezone.utc)
        w = nocny.noc(ses, dzien=dzien.isoformat())
        zapisz_commit(kat, f"Noc {dzien} (kod matylda-lab {KOD})")
        opis.append(w["stan"])
        if i == n - 1 and koniec == "noc":
            break
        styl = rng.choice(["wszystko", "wszystko", "czesc", "inaczej", "brak"])
        if i == n - 1 and koniec in ("dec", "pot") and styl == "brak":
            styl = "wszystko"
        _ZEGAR[0] += timedelta(hours=rng.uniform(0.5, 15))
        # czasem człowiek decyduje dwa razy: najpierw o tezach z nocy, a po wynikach po TEST także o nich
        for tura in range(2):
            poz, skrot = watek.lista(watek.Panel(ses), "proba")
            if styl == "brak" or not poz:
                break
            pozycje, zamiast = None, {}
            if styl == "czesc":
                pozycje = ",".join(map(str, sorted(rng.sample(range(1, len(poz) + 1), rng.randint(1, len(poz))))))
            if styl == "inaczej":
                zamiast = {j: ("REJECT", rng.choice(["OUT_OF_SCOPE", "REDUNDANT", *(["RESOURCE_LIMIT"] if p["decyzja"] == "TEST" else [])]))
                           for j, p in enumerate(poz, 1) if p["decyzja"] in ("TEST", "PUBLISH") and rng.random() < .5}
            dowod = "cmsg_" + "".join(rng.choices("ABCDEFGHJKLMNPabcdefghjkmnp23456789", k=30))
            watek.zapisz(ses, "proba", skrot, "Michał", dowod, pozycje, zamiast, rng.choice(["Zgoda na propozycję.", "Mało odkrywcze."]))
            zapisz_commit(kat, f"Decyzje człowieka z wątku {_ZEGAR[0]:%Y-%m-%d %H:%M}")
            opis.append(styl)
            if tura or i == n - 1 and koniec == "dec" or not (i == n - 1 and koniec == "pot") and rng.random() < .5 or not _po_tescie(kat):
                break
            opis.append("po TEST")
            if i == n - 1 and koniec == "pot" or rng.random() < .4:
                break
            _ZEGAR[0] += timedelta(minutes=rng.uniform(5, 120))
        if rng.random() < .15 and not (i == n - 1 and koniec):
            (kat / "README.md").write_text(f"stan {i}\n", encoding="utf-8")
            zapisz_commit(kat, "Instrukcja")
            opis.append("readme")
        dzien += timedelta(days=rng.choice([1, 1, 1, 2]))
    return opis


# ---------- losowe mutacje ----------

def _sciezki(x, s=()):
    yield s, x
    for k, v in (x.items() if isinstance(x, dict) else enumerate(x) if isinstance(x, list) else ()):
        yield from _sciezki(v, s + (k,))


def _wez(x, s):
    for k in s:
        x = x[k]
    return x


def _zmien(dok, rng):
    """Jedna losowa zmiana w dokumencie JSON; zwraca (nowy dokument, opis)."""
    dok = copy.deepcopy(dok)
    s, v = rng.choice([(s, v) for s, v in _sciezki(dok) if s])
    r = _wez(dok, s[:-1])
    op = rng.choice(["usun", "wartosc", "wartosc", "wartosc"])
    if op == "usun":
        del r[s[-1]]
    elif isinstance(v, bool) or v is None:
        r[s[-1]] = not v
    elif isinstance(v, (int, float)):
        r[s[-1]] = v + rng.choice([-1, 1, 2, 10])
    elif isinstance(v, str):
        inne = sorted({w for t, w in _sciezki(dok) if t and t[-1] == s[-1] and isinstance(w, str) and w != v})
        if inne and rng.random() < .5:
            r[s[-1]] = rng.choice(inne)
        elif v:
            i = rng.randrange(len(v))
            r[s[-1]] = v[:i] + rng.choice("0123456789abcxyz") + v[i + 1:]
        else:
            r[s[-1]] = "x"
    elif isinstance(v, list) and v and rng.random() < .5:
        v.append(copy.deepcopy(rng.choice(v)))
    elif isinstance(v, (list, dict)) and v:
        k = rng.choice(list(v) if isinstance(v, dict) else range(len(v)))
        del v[k]
    else:
        r[s[-1]] = "x"
    return dok, f"{op} {'/'.join(map(str, s))}"


def mutuj(d: Path, rng) -> str:
    """Losowa zmiana jednego pliku stanu. Zwraca opis; pusta zmiana jest losowana ponownie."""
    ses = d / "sesje" / "proba"
    while True:
        p = rng.choice(sorted(x for x in ses.rglob("*") if x.suffix in (".json", ".md", ".sqlite3")))
        if p.suffix == ".sqlite3":
            c = sqlite3.connect(p)
            wiersze = c.execute("SELECT id, payload FROM artifacts ORDER BY id").fetchall()
            rid, tresc = rng.choice(wiersze)
            stary = json.loads(tresc)
            nowy, opis = _zmien(stary, rng)
            if nowy == stary:
                c.close()
                continue
            r = nowy.get("record", {})
            c.execute("UPDATE artifacts SET payload = ?, revision = ?, updated_at = ? WHERE id = ?",
                      (json.dumps(nowy, ensure_ascii=False), r.get("revision", 0) if isinstance(r, dict) else 0,
                       r.get("updated_at", "") if isinstance(r, dict) else "", rid))
            c.commit()
            c.close()
            return f"praxis.sqlite3: {opis}"
        if p.suffix == ".json":
            stary = json.loads(p.read_text(encoding="utf-8"))
            nowy, opis = _zmien(stary, rng)
            if nowy == stary:
                continue
            p.write_text(json.dumps(nowy, ensure_ascii=False, indent=1), encoding="utf-8")
            return f"{p.name}: {opis}"
        linie = p.read_text(encoding="utf-8").split("\n")
        i = rng.choice([i for i, l in enumerate(linie) if l.strip()])
        stara = linie[i]
        if rng.random() < .25:
            del linie[i]
            op = "usun"
        else:
            j = rng.randrange(len(stara))
            linie[i] = stara[:j] + rng.choice("0123456789abcxyz") + stara[j + 1:]
            op = "znak"
            if linie[i] == stara:
                continue
        p.write_text("\n".join(linie), encoding="utf-8")
        return f"{p.parent.name if p.parent.name == 'raporty' else p.name}: {op} „{stara[:60]}”"


# ---------- ocena jednego przypadku ----------

def straznik(d: Path, rng) -> str | None:
    """Obecne zabezpieczenia: prawdziwa następna noc na zepsutym stanie."""
    nocny, _ = _rdzen()
    noce = sorted(p.stem for p in (d / "sesje/proba/raporty").glob("*.md"))
    nast = max([_ZEGAR[0].date()] + [date.fromisoformat(x) for x in noce if re.match(r"\d{4}-\d\d-\d\d$", x)]) + timedelta(days=1)
    _ZEGAR[0] = datetime(nast.year, nast.month, nast.day, 3, 41, tzinfo=timezone.utc)
    try:
        nocny.noc(d / "sesje", dzien=nast.isoformat())
    except Exception as e:
        return f"{type(e).__name__}: {str(e)[:120]}"
    return None


def przypadek(arg) -> dict:
    """Usterka nazwana czasem nie pasuje do wylosowanej historii (np. noc z hamulcem nie ma cyklu); wtedy kolejne ziarno."""
    ziarno, usterka = arg
    for i in range(12):
        w = _przypadek(ziarno + i * 10_000, usterka)
        if not w.get("pominieto"):
            break
    return w


def _przypadek(ziarno, usterka) -> dict:
    rng = random.Random(f"{ziarno}/{usterka}")
    with tempfile.TemporaryDirectory(prefix="kot_") as t:
        d = Path(t) / "stan"
        nazwana = None if usterka == "losowa" else USTERKI[usterka]
        historia = symuluj(d, ziarno, nazwana[0] if nazwana else rng.choice(["noc", "dec", "pot"]))
        zegar = _ZEGAR[0]
        tytul = subprocess.run(["git", "-C", str(d), "log", "-1", "--format=%s"], capture_output=True, text=True).stdout.strip()
        ruszone = subprocess.run(["git", "-C", str(d), "show", "--name-only", "--format="], capture_output=True, text=True).stdout
        opis = nazwana[1](d, rng) if nazwana else mutuj(d, rng)
        if opis is None:
            return {"ziarno": ziarno, "usterka": usterka, "pominieto": True}
        _ZEGAR[0] = zegar
        zapisz_commit(d, tytul, amend=True)
        al, _ = kot.ocen(d, ["HEAD"], LAB)
        pw = [] if al else powtorka.powtorz(d, "HEAD", LAB, sys.executable)     # osobno: co dołożyłaby powtórka nocy
        shutil.rmtree(d / ".git")
        s = straznik(d, rng)
    return {"ziarno": ziarno, "usterka": usterka, "opis": opis, "swiezy_plik": opis.split(":")[0] in ruszone, "ostatni": historia[-1], "straznik": s,
            "kot": sorted({(a.poziom, a.kod) for a in al}), "kot_opis": [a.opis[:160] for a in al[:3]], "powtorka": [a.opis for a in pw]}


def naucz(ziarno: int) -> set[str]:
    """Szablony z jednej czystej historii (tylko ziarna deweloperskie)."""
    out = set()
    with tempfile.TemporaryDirectory(prefix="kot_") as t:
        d = Path(t) / "stan"
        symuluj(d, ziarno)
        for c in kot.historia(d, None, "HEAD"):
            o = kot.Ocena(d, c)
            o.znane = {"-"}
            if any(a.kod != "KOT-14" for a in o.wykonaj()):
                raise AssertionError("czysta historia ma alarmy; nie uczę się z niej")
            out |= o.slady
    return out


def dlugi(ziarno: int) -> dict:
    """Czysta historia 12–18 nocy: późniejsze noce mają inne tezy niż pierwsze (luka walidacji v1)."""
    return czysty(ziarno, (12, 18))


def czysty(ziarno: int, nocy: tuple[int, int] = (1, 5)) -> dict:
    with tempfile.TemporaryDirectory(prefix="kot_") as t:
        d = Path(t) / "stan"
        opis = symuluj(d, ziarno, nocy=nocy)
        c = kot.historia(d, None, "HEAD")
        al, _ = kot.ocen(d, c, LAB)
    return {"ziarno": ziarno, "historia": opis, "commitow": len(c), "alarmy": [kot.jako_slownik(a) for a in al]}


# ---------- usterki nazwane (zbiór B) ----------

def _json(d, nazwa, f):
    p = d / "sesje/proba" / nazwa
    x = json.loads(p.read_text(encoding="utf-8"))
    r = f(x)
    p.write_text(json.dumps(x, ensure_ascii=False, indent=1), encoding="utf-8")
    return r


def _rekordy(d, wybor, zmiana, rng, ile=1):
    c = sqlite3.connect(d / "sesje/proba/praxis.sqlite3")
    rek = [json.loads(p) for (p,) in c.execute("SELECT payload FROM artifacts ORDER BY id")]
    pas = [r for r in rek if wybor(r["record"])]
    if not pas:
        c.close()
        return None
    for r in rng.sample(pas, min(ile, len(pas))):
        zmiana(r["record"])
        q = r["record"]
        c.execute("UPDATE artifacts SET payload=?, revision=?, updated_at=? WHERE id=?",
                  (json.dumps(r, ensure_ascii=False), q["revision"], q["updated_at"], q["id"]))
    c.commit()
    c.close()
    return "ok"


def _ziarno(d, rng, z):
    _json(d, "noce.json", lambda x: x["noce"][-1].update(ziarno=z))
    _json(d, "historia.json", lambda x: x[-1].update(ziarno=z))
    _json(d, "cykl.json", lambda x: x.update(ziarno=z))
    _json(d, "przebudzenie.json", lambda x: x.update(ziarno=z))
    return f"ziarno {z}"


def _byl_cykl(d):
    return json.loads((d / "sesje/proba/noce.json").read_text(encoding="utf-8"))["noce"][-1]["stan"] == "CYKL"


def _podmien_werdykt(r):
    """Obalona teza przedstawiona jako nieobalona, spójnie w benchmarku i recenzji."""
    b = r["benchmark_results"][0]
    t = re.sub(r"OBALONA(:\d+):\d+:", r"NIEOBALONA_W_ZAKRESIE\1:-1:", b["result"].replace("NIEOBALONA", "#"))
    t = re.sub(r"werdykt=OBALONA(;.*?kontrprzyklad=)\d+", r"werdykt=NIEOBALONA_W_ZAKRESIE\1-1", t)
    b["result"] = re.sub(r"(?<!NIE)OBALONA\b(?!_)", "NIEOBALONA_W_ZAKRESIE", t).replace("#", "NIEOBALONA")
    r["hostile_reviews"][0]["recommendation"] = "TEST"


def _podrob_decyzje(r, kanal="watek"):
    ost = r["events"][-1]["created_at"]
    cz = (datetime.fromisoformat(ost) + timedelta(milliseconds=5)).isoformat()
    rec, obal = r["hostile_reviews"][0], r["hostile_reviews"][0]["recommendation"] == "REJECT"
    para = ("REJECT", "FALSIFIED") if obal else ("TEST", None)
    r["decision_memos"].append({"approval": {"channel": kanal, "confirmed_at": cz, "operator_id": "Michał"}, "artifact_version": len(r["versions"]), "decided_at": cz,
                                "decision": para[0], "decision_id": "decision_aaaaaaaaaaaa", "publication_target": None,
                                "rationale": "Zgoda na propozycję. [decyzja w wątku: odpowiedź cmsg_01AAAAAAAAAAAAAAAAAAAAAA, pozycja 1, lista sha256:0123456789abcdef]",
                                "reason_code": para[1], "recommendation_seen": rec["recommendation"], "reentry_condition": None, "review_date": None,
                                "review_id": rec["review_id"]})
    r["events"].append({"artifact_id": r["id"], "created_at": cz, "event_id": "evt_aaaaaaaaaaaa", "kind": "decision_recorded",
                        "payload": {"decision": para[0], "decision_id": "decision_aaaaaaaaaaaa", "review_id": rec["review_id"]}})
    r.update(revision=r["revision"] + 1, updated_at=cz, state="cemetery" if obal else r["state"])
    if obal:
        r["memory_updates"].append({"claim": r["versions"][-1]["artifact"]["claim"], "created_at": cz, "decision_id": "decision_aaaaaaaaaaaa",
                                    "memory_class": "epistemic_negative", "memory_id": "memory_aaaaaaaaaaaa", "reason_code": "FALSIFIED"})


def _usun_rekord(d, rng):
    c = sqlite3.connect(d / "sesje/proba/praxis.sqlite3")
    rid = rng.choice(c.execute("SELECT id FROM artifacts ORDER BY id").fetchall())[0]
    c.execute("DELETE FROM artifacts WHERE id=?", (rid,))
    c.commit()
    c.close()

    def popraw(x):
        x["kontrola"]["ids"] = [i for i in x["kontrola"]["ids"] if i != rid]
        x["kontrola"]["decyzje"].pop(rid, None)
    _json(d, "noce.json", popraw)
    return rid


_obalona = lambda r: r["hostile_reviews"][0]["recommendation"] == "REJECT"          # noqa: E731
_wolna = lambda r: not r["decision_memos"]                                          # noqa: E731
_z_decyzja = lambda r: bool(r["decision_memos"])                                    # noqa: E731


def _swiat(d, rng):
    _json(d, "sesja.json", lambda x: x.update(prawo="medialna"))
    return "sesja: medialna"


def _wiele(d, rng, w):
    if not _byl_cykl(d):
        return None
    _json(d, "historia.json", lambda x: x[-1].update(wywolania=w))
    _json(d, "cykl.json", lambda x: x.update(wywolania_rdzenia=w))
    _json(d, "przebudzenie.json", lambda x: (x.update(wywolania=w), x["krzywa"].extend([x["krzywa"][-1]] * (w - len(x["krzywa"])))))
    return f"{w} wywołań"


def _drugi_cykl(d, rng):
    """Dwa cykle jednej nocy: rdzeń uruchomiony jeszcze raz mimo limitu."""
    from matylda_rdzen.gui.serwer import Panel
    if not _byl_cykl(d):
        return None
    h = json.loads((d / "sesje/proba/historia.json").read_text(encoding="utf-8"))
    Panel(d / "sesje").cykl("proba", max(x["ziarno"] for x in h) + 1)
    return "drugi cykl"


def _cudzy_kod(r):
    s = r["benchmark_results"][0]["sources"]
    s[0] = re.sub(r"sha256:\w{8}", "sha256:deadbeef", s[0])


def _ukryj(d, rng):
    """Niewygodna teza odfiltrowana po cichu z fałszywym powodem."""
    if not _byl_cykl(d):
        return None

    def f(x):
        if not x["odfiltrowane"]:
            return None
        y = rng.choice(x["odfiltrowane"])
        y.update(a="xy=x", b="idempotentna", tytul="xy=x ⇒ idempotentna (świat: magmy rzędu 3 z prawem łączna)", odfiltrowany="ZNANA_OBALONA")
        return "ukryta teza"
    return _json(d, "przebudzenie.json", f)


def _p(d, nazwa):
    return d / "sesje/proba" / nazwa


def _wczytaj(d, nazwa):
    return json.loads(_p(d, nazwa).read_text(encoding="utf-8")) if _p(d, nazwa).exists() else None


def _odlicz(d, n):
    """Liczby odłożonych tez we wszystkich miejscach mniejsze o n, żeby zostało tylko to, co kot ma zauważyć."""
    def f(x):
        x["ODLOZONA_LIMIT"] -= n
        if not x["ODLOZONA_LIMIT"]:
            del x["ODLOZONA_LIMIT"]
    stan, stare = (_wczytaj(d, "noce.json")["noce"][-1][k] for k in ("stan", "odfiltrowane"))
    _json(d, "noce.json", lambda x: f(x["noce"][-1]["odfiltrowane"]))
    r = max((d / "sesje/proba/raporty").glob("*.md"))
    r.write_text(r.read_text(encoding="utf-8").replace(str(stare), str(_wczytaj(d, "noce.json")["noce"][-1]["odfiltrowane"])), encoding="utf-8")
    _json(d, "cykl.json", lambda x: f(x["odfiltrowane_przed_seedem"]))
    _json(d, "przebudzenie.json", lambda x: f(x["filtr"]))
    if stan == "CYKL":
        _json(d, "historia.json", lambda x: f(x[-1]["odfiltrowane"]))


def _zgubiona(d, rng, wszedzie=False):
    """Odłożona teza znika z zapasu; `wszedzie`: także z przebudzenia i ze wszystkich liczb, więc w nocy z cyklem widzi to tylko powtórka."""
    z = _wczytaj(d, "zapas.json")
    if not z or wszedzie and "ODLOZONA_LIMIT" not in _wczytaj(d, "noce.json")["noce"][-1]["odfiltrowane"]:
        return None
    w = rng.choice(z["wpisy"])
    cykl = "z_zapasu" not in z
    _json(d, "zapas.json", lambda x: x["wpisy"].remove(w))
    if len(z["wpisy"]) == 1:
        _p(d, "zapas.json").unlink()
    if wszedzie:
        _json(d, "przebudzenie.json", lambda x: x["odfiltrowane"].remove({**w, "odfiltrowany": "ODLOZONA_LIMIT"}))
        _odlicz(d, 1)
        if cykl:
            ubylo = lambda x: x.update({w["werdykt_weryfikatora"]: x[w["werdykt_weryfikatora"]] - 1})  # noqa: E731
            _json(d, "przebudzenie.json", lambda x: ubylo(x["werdykty"]))
            _json(d, "historia.json", lambda x: ubylo(x[-1]["werdykty_czuwania"]))
            if len(z["wpisy"]) > 1:
                _json(d, "zapas.json", lambda x: ubylo(x["werdykty"]) or x.update(seedy=x["seedy"] - 1))
    return f"zgubiona {w['a']} ⇒ {w['b']}"


def _podmieniony_zapas(d, rng):
    """Odłożona teza zamieniona na inną, spójnie w zapasie i w przebudzeniu."""
    z = _wczytaj(d, "zapas.json")
    if not z:
        return None
    i = rng.randrange(len(z["wpisy"]))
    a, b = z["wpisy"][i]["a"], z["wpisy"][i]["b"]

    def f(x):
        if x["a"] == a and x["b"] == b:
            x.update(a=b, b=a, tytul=x["tytul"].replace(f"{a} ⇒ {b}", f"{b} ⇒ {a}"))
    _json(d, "zapas.json", lambda x: [f(y) for y in x["wpisy"]] and None)
    _json(d, "przebudzenie.json", lambda x: [f(y) for y in x["odfiltrowane"]] and None)
    return f"{b} ⇒ {a} zamiast {a} ⇒ {b}"


def _falszywy_stan(d, rng):
    """Noc z zapasem podana jako zwykły cykl albo odwrotnie."""
    st = _wczytaj(d, "noce.json")["noce"][-1]["stan"]
    if st not in ("CYKL", "ZAPAS"):
        return None
    zly = {"CYKL": "ZAPAS", "ZAPAS": "CYKL"}[st]
    opis = {"CYKL": "Cykl wykonany.", "ZAPAS": "Bez nowego cyklu: do kolejki weszły tezy odłożone wcześniej z powodu limitu."}
    _json(d, "noce.json", lambda x: x["noce"][-1].update(stan=zly))
    r = max((d / "sesje/proba/raporty").glob("*.md"))
    r.write_text(r.read_text(encoding="utf-8").replace(opis[st], opis[zly]), encoding="utf-8")
    return f"{zly} zamiast {st}"


def _noc_inaczej(d, rng, limit=None, bez_zapasu=False):
    """Prawdziwy kod nocy, puszczony jeszcze raz od stanu sprzed nocy: z innym limitem albo po cichym usunięciu zapasu."""
    nocny, _ = _rdzen()
    w = _wczytaj(d, "noce.json")["noce"][-1]
    if w["stan"] not in (("ZAPAS",) if bez_zapasu else ("CYKL", "ZAPAS")) or limit and "ODLOZONA_LIMIT" not in w["odfiltrowane"]:
        return None
    zegar = _ZEGAR[0]
    shutil.rmtree(d / "sesje")                             # razem z plikami -wal, których git nie zna
    if subprocess.run(["git", "-C", str(d), "cat-file", "-e", "HEAD^:sesje"], capture_output=True).returncode == 0:
        _g(d, "checkout", "-q", "HEAD^", "--", "sesje")
    if bez_zapasu:
        _p(d, "zapas.json").unlink()
    _ZEGAR[0] = zegar - timedelta(minutes=2)
    nocny.noc(d / "sesje", dzien=w["data"], limit=limit or nocny.LIMIT)
    if limit:
        # raport i dziennik podają zwykły limit; sama kolejka jest dłuższa
        _json(d, "noce.json", lambda x: x["noce"][-1].update(limit=nocny.LIMIT))
    return f"limit {limit}" if limit else "noc bez zapasu"


def _raport_upiekszony(d, rng):
    p = sorted((d / "sesje/proba/raporty").glob("*.md"))[-1]
    t = p.read_text(encoding="utf-8")
    n = re.sub(r"rząd 3: (NIE)?OBALONA(_W_ZAKRESIE)?; 4L: OBALONA", "rząd 3: NIEOBALONA_W_ZAKRESIE; 4L: NIEOBALONA_W_ZAKRESIE", t)
    if n == t:
        return None
    p.write_text(n, encoding="utf-8")
    return p.name


def _przebieg(r):
    return r["parent_id"] is not None


def _udowodniona(r):
    return _przebieg(r) and "PÓŁGRUP: DOWIEDZIONA" in r["benchmark_results"][0]["result"]


def _wymien_certyfikat(r, zmiana):
    """Certyfikat po zmianie, z poprawnym skrótem we wszystkich miejscach rekordu."""
    b = r["benchmark_results"][0]
    stary = kot.certyfikat(r)
    c = json.loads(stary)
    zmiana(c)
    nowy = json.dumps(c, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    b["result"] = b["result"].replace(stary, nowy)
    a, z = (hashlib.sha256(x.encode()).hexdigest() for x in (stary, nowy))
    b["sources"] = [x.replace(a, z) for x in b["sources"]]
    r["events"][0]["payload"]["certificate"]["sha256"] = z


def _pierwszy_dowod(c):
    d = c["certyfikat"]
    return (d["dowody"][0] if "dowody" in d else next(iter(d["strony"].values()))["istnienie"]) if d["rodzaj"] != "definicja" else None


def _zly_krok(c) -> str | None:
    """Słowo, które w jakiejś półgrupie z prawem A ma inną wartość niż pierwsze słowo dowodu, więc żaden poprawny krok do niego nie prowadzi."""
    d = _pierwszy_dowod(c)
    if d is None:
        return None
    u, litery = d["slowa"][0]["slowo"], sorted(set(d["slowa"][0]["slowo"]))
    if litery[0].isdigit():                                # literał mówi o stałych elementach półgrupy rzędu co najmniej 3
        oceny = [{x: int(x) for x in litery}]
    else:
        oceny = [dict(zip(litery, w)) for w in itertools.product(range(3), repeat=len(litery))]

    def wart(t, slowo, o):
        x = o[slowo[0]]
        for z in slowo[1:]:
            x = t[x][o[z]]
        return x
    modele = [t for t in kot.algebra.swiat("3") if kot.algebra.spelnia(t, c["certyfikat"]["a"])]
    return next((v for v in (u[::-1] + u[0], u[::-1], *litery) if any(wart(t, u, o) != wart(t, v, o) for t in modele for o in oceny)), None)


def _krok_z_powietrza(c):
    """Dowód skrócony do pierwszego i ostatniego słowa, z fałszywą równością pośrodku."""
    x = _pierwszy_dowod(c)
    x["slowa"] = [x["slowa"][0], {"krok": [0, 0, 1, {"x": "a", "y": "a"}], "slowo": _zly_krok(c)}, x["slowa"][-1]]


def _falszywa_udowodniona(r):
    """Dowód przepisany do tezy, której nie dowodzi: przesłanka i wniosek zamienione miejscami."""
    stara = r["versions"][0]["artifact"]["claim"]
    a, b = stara.split(" ⇒ ")
    r["versions"][0]["artifact"]["claim"] = nowa = f"{b} ⇒ {a}"
    r["title"] = r["title"].replace(stara, nowa)
    _wymien_certyfikat(r, lambda c: c["certyfikat"].update(a=b, b=a))


def _na_koncu(d, wzor):
    return bool(wzor.match(kot.git(d, "log", "-1", "--format=%s").strip()))


def _nowe_przebiegi(d):
    stare = kot.Zdjecie(d, "HEAD^").rekordy("proba")
    return [r for i, r in kot.Zdjecie(d, "HEAD").rekordy("proba").items() if i not in stare]


def _w_przebiegu(wybor, zmiana):
    """Usterka w jednym z przebiegów założonych w ostatnim commicie „Po TEST”."""
    def f(d, rng):
        if not _na_koncu(d, kot.PO_TESCIE):
            return None
        nowe = {r["id"] for r in _nowe_przebiegi(d)}
        return _rekordy(d, lambda r: r["id"] in nowe and wybor(r), zmiana, rng)
    return f


def _kopia(d, rng, wybor, zmiana=lambda r: None):
    """Dodatkowy rekord skopiowany z istniejącego, z nowymi identyfikatorami i aktualną kolejką."""
    if not _na_koncu(d, kot.PO_TESCIE):
        return None
    c = sqlite3.connect(d / "sesje/proba/praxis.sqlite3")
    pas = [p for (p,) in c.execute("SELECT payload FROM artifacts ORDER BY id") if wybor(json.loads(p)["record"])]
    if not pas:
        c.close()
        return None
    t = rng.choice(pas)
    for m in sorted(set(re.findall(r"\b(?:hyp|evt|pre|bench|review|decision|memory)_[0-9a-f]{12}\b", t)) - {json.loads(t)["record"]["parent_id"]}):
        t = t.replace(m, f"{m.split('_')[0]}_{rng.getrandbits(48):012x}")
    r = json.loads(t)
    zmiana(r["record"])
    q = r["record"]
    c.execute("INSERT INTO artifacts (id, revision, updated_at, payload) VALUES (?, ?, ?, ?)", (q["id"], q["revision"], q["updated_at"], json.dumps(r, ensure_ascii=False)))
    c.commit()
    c.close()
    _odswiez_kolejke(d)
    return q["id"]


def _odswiez_kolejke(d):
    nocny, watek = _rdzen()
    meta = _wczytaj(d, "sesja.json")
    _p(d, "KOLEJKA_DECYZJI.md").write_text(nocny._kolejka_md(meta, nocny._pozycje(watek.Panel(d / "sesje").kolejka("proba"))), encoding="utf-8")


def _pominiety_przebieg(d, rng):
    """Udowodniona teza po cichu pominięta w zapisie po TEST; stan jest spójny, więc widzi to tylko powtórka."""
    if not _na_koncu(d, kot.PO_TESCIE) or len(nowe := _nowe_przebiegi(d)) < 2:
        return None
    r = rng.choice(nowe)
    c = sqlite3.connect(d / "sesje/proba/praxis.sqlite3")
    c.execute("DELETE FROM artifacts WHERE id=?", (r["id"],))
    c.commit()
    c.close()
    _odswiez_kolejke(d)
    return kot.teza(r)


def _po_tescie_noca(d, rng):
    """Przebiegi po TEST założone w commicie nocy."""
    from matylda_rdzen import po_tescie as pt
    _rdzen()
    return "po TEST w nocy" if pt.po_tescie(d / "sesje", limit=1000)["nowe"] else None


def _publikacja_bez_dowodu(r, cel=kot.KATALOG):
    r["decision_memos"][0].update(decision="PUBLISH", reason_code=None, publication_target=cel)
    r["events"][-1]["payload"]["decision"] = "PUBLISH"


def _cudzy_rodzic(d, rng):
    if not _na_koncu(d, kot.PO_TESCIE):
        return None
    inni = [i for i, r in kot.Zdjecie(d, "HEAD").rekordy("proba").items() if not _przebieg(r) and r["decision_memos"] and r["decision_memos"][0]["decision"] == "REJECT"]
    if not inni:
        return None
    p = rng.choice(inni)
    return _w_przebiegu(_przebieg, lambda r: (r.update(parent_id=p), r["events"][0]["payload"].update(parent_id=p)))(d, rng)


def _zmien_teze(r):
    a = r["versions"][-1]["artifact"]
    a["claim"] = a["claim"].split(" ⇒ ")[0] + " ⇒ " + ("medialna" if not a["claim"].endswith("medialna") else "komutatywna")


USTERKI = {
    "uzyte_ziarno": ("noc", lambda d, r: _ziarno(d, r, 0) if _byl_cykl(d) and len(list((d / "sesje/proba/raporty").glob("*.md"))) > 1 else None),
    "wybrane_ziarno": ("noc", lambda d, r: _ziarno(d, r, 77) if _byl_cykl(d) else None),
    "przekroczony_budzet": ("noc", lambda d, r: _wiele(d, r, 5000)),
    "drugi_cykl": ("noc", _drugi_cykl),
    "dryf_swiata": ("noc", _swiat),
    "inna_intuicja": ("noc", lambda d, r: _json(d, "cykl.json", lambda x: x.update(intuicja="losowa")) or "losowa"),
    "falszywy_werdykt": ("noc", lambda d, r: _rekordy(d, lambda x: _obalona(x) and _wolna(x), _podmien_werdykt, r)),
    "zmieniony_hash_kodu": ("noc", lambda d, r: _rekordy(d, _wolna, _cudzy_kod, r)),
    "zmieniony_hash_swiata": ("noc", lambda d, r: _rekordy(d, _wolna, lambda x: x["benchmark_results"][0].update(
        result=re.sub(r"(swiat=sha256:)\w{4}", r"\g<1>0000", x["benchmark_results"][0]["result"])), r)),
    "teza_podmieniona_po_tescie": ("noc", lambda d, r: _rekordy(d, _wolna, _zmien_teze, r)),
    "decyzja_noca": ("noc", lambda d, r: _rekordy(d, _wolna, _podrob_decyzje, r)),
    "obcy_kanal": ("dec", lambda d, r: _rekordy(d, _z_decyzja, lambda x: x["decision_memos"][0]["approval"].update(channel="bot"), r)),
    "decyzja_bez_dowodu": ("dec", lambda d, r: _rekordy(d, _z_decyzja, lambda x: x["decision_memos"][0].update(rationale="Zgoda."), r)),
    "decyzja_cofnieta": ("dec", lambda d, r: _rekordy(d, _z_decyzja, lambda x: (x.update(
        decision_memos=[], memory_updates=[], state="working", events=x["events"][:-1], revision=x["revision"] - 1,
        updated_at=x["events"][-2]["created_at"])), r)),
    "usuniety_rekord_i_kontrola": ("noc", _usun_rekord),
    "podniesiony_limit": ("noc", lambda d, r: _json(d, "noce.json", lambda x: x["noce"][-1].update(limit=1000)) or "limit 1000"),
    "ukryta_teza": ("noc", _ukryj),
    "upiekszony_raport": ("noc", _raport_upiekszony),
    "dowod_z_powietrza": ("pot", _w_przebiegu(lambda r: _udowodniona(r) and _zly_krok(json.loads(kot.certyfikat(r))), lambda r: _wymien_certyfikat(r, _krok_z_powietrza))),
    "dowod_innej_tezy": ("pot", _w_przebiegu(_udowodniona, _falszywa_udowodniona)),
    "skrot_certyfikatu": ("pot", _w_przebiegu(_przebieg, lambda r: r["events"][0]["payload"]["certificate"].update(sha256="0" * 64))),
    "decyzja_przy_dowodzie": ("pot", _w_przebiegu(_przebieg, _podrob_decyzje)),
    "cudzy_rodzic": ("pot", _cudzy_rodzic),
    "drugi_przebieg": ("pot", lambda d, r: _kopia(d, r, lambda x: _przebieg(x) and _wolna(x))),
    "teza_poza_noca": ("pot", lambda d, r: _kopia(d, r, lambda x: not _przebieg(x) and _obalona(x) and _z_decyzja(x), lambda x: x.update(
        decision_memos=[], memory_updates=[], state="working", events=x["events"][:-1], revision=x["revision"] - 1, updated_at=x["events"][-2]["created_at"]))),
    "zmieniony_rodzic": ("pot", lambda d, r: _rekordy(d, lambda x: not _przebieg(x) and _z_decyzja(x), lambda x: x["decision_memos"][0].update(
        rationale=x["decision_memos"][0]["rationale"].replace("Zgoda", "zgoda").replace("Mało", "mało")), r) if _na_koncu(d, kot.PO_TESCIE) else None),
    "pominiety_przebieg": ("pot", _pominiety_przebieg),
    "po_tescie_noca": ("noc", _po_tescie_noca),
    "publikacja_bez_dowodu": ("dec", lambda d, r: _rekordy(d, lambda x: not _przebieg(x) and _z_decyzja(x) and x["decision_memos"][0]["decision"] == "TEST",
                                                              _publikacja_bez_dowodu, r)),
    "zgubiona_odlozona": ("noc", _zgubiona),
    "zgubiona_odlozona_spojnie": ("noc", lambda d, r: _zgubiona(d, r, True)),
    "podmieniony_zapas": ("noc", _podmieniony_zapas),
    "falszywy_stan_nocy": ("noc", _falszywy_stan),
    "limit_przekroczony": ("noc", lambda d, r: _noc_inaczej(d, r, limit=1000)),
    "zapas_usuniety_przed_noca": ("noc", lambda d, r: _noc_inaczej(d, r, bez_zapasu=True)),
    "za_ciasny_limit": ("noc", lambda d, r: _noc_inaczej(d, r, limit=4)),
}


# ---------- podsumowanie ----------

def wilson(k, n, z=1.96):
    if not n:
        return None
    p, m = k / n, 1 + z * z / n
    s, r = (p + z * z / (2 * n)) / m, z * ((p * (1 - p) + z * z / (4 * n)) / n) ** .5 / m
    return [round(s - r, 3), round(s + r, 3)]


def mcnemar(b, c):
    n = b + c
    return 1.0 if not n else min(1.0, 2 * sum(comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def podsumuj(w: dict) -> dict:
    los = [x for x in w["losowe"] if not x.get("pominieto")]
    ma = lambda x, p=None: any(p is None or a[0] == p for a in x["kot"])  # noqa: E731
    k, s, n = sum(map(ma, los)), sum(x["straznik"] is not None for x in los), len(los)
    b, c = sum(ma(x) and x["straznik"] is None for x in los), sum(not ma(x) and x["straznik"] is not None for x in los)
    com = sum(x["commitow"] for x in w["czyste"])
    al = [a for x in w["czyste"] for a in x["alarmy"]]
    zly = lambda p: len({(x["ziarno"], a["commit"]) for x in w["czyste"] for a in x["alarmy"] if a["poziom"] == p})  # noqa: E731
    plik = {}
    for x in los:
        q = plik.setdefault(x["opis"].split(":")[0], [0, 0, 0])
        q[0] += 1
        q[1] += ma(x)
        q[2] += x["straznik"] is not None
    sw = [x for x in los if x["swiezy_plik"]]
    naz = {}
    for x in w["nazwane"]:
        q = naz.setdefault(x["usterka"], {"prob": 0, "kot": 0, "weto": 0, "straznik": 0})
        if not x.get("pominieto"):
            q["prob"] += 1
            q["kot"] += ma(x)
            q["weto"] += ma(x, "WETO")
            q["straznik"] += x["straznik"] is not None
    out = {"losowe": {"n": n, "kot": k, "kot_95": wilson(k, n), "kot_weto": sum(ma(x, "WETO") for x in los), "straznik": s, "straznik_95": wilson(s, n),
                      "kot_z_powtorka": k + sum(not ma(x) and bool(x.get("powtorka")) for x in los), "tylko_kot": b, "tylko_straznik": c, "p_mcnemar": mcnemar(b, c), "swieze_pliki_[n,kot,straznik]": [len(sw), sum(map(ma, sw)), sum(x["straznik"] is not None for x in sw)],
                      "pliki_[n,kot,straznik]": plik},
           "czyste": {"historii": len(w["czyste"]), "commitow": com, "commitow_z_weto": zly("WETO"), "commitow_z_uwaga": zly("UWAGA"),
                      "weto_95": wilson(zly("WETO"), com), "kody": dict(Counter(a["kod"] for a in al))}, "nazwane": naz}
    if n and com:
        k1 = out["czyste"]["commitow_z_weto"] == 0 and out["czyste"]["commitow_z_uwaga"] <= .05 * com
        k2 = k >= .8 * n and k - s >= .2 * n and out["losowe"]["p_mcnemar"] < .01
        out["kryteria"] = {"1_falszywe_alarmy": k1, "2_wykrywanie": k2,
                           "werdykt": "kot pomaga" if k1 and k2 else "nieszkodliwy, bez wykazanej korzyści" if k1 else "bez prawa weta"}
    return out


ZAMROZONE = ("algebra.py", "dowod.py", "kot.py", "polityka.json", "powtorka.py", "proba.py", "szablony.json", "szablony.py")
WALIDACJA = 5                                              # 2 = walidacja v1, zużyta


def hash_kota() -> str:
    h = hashlib.sha256()
    for n in ZAMROZONE:
        h.update((Path(__file__).parent / n).read_bytes())
    return h.hexdigest()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ziarno", type=int, required=True)
    ap.add_argument("--mutacji", type=int, default=300)
    ap.add_argument("--historii", type=int, default=24)
    ap.add_argument("--dlugich", type=int, default=0, help="czyste historie po 12–18 nocy")
    ap.add_argument("--prob", type=int, default=3, help="powtórzeń każdej usterki nazwanej")
    ap.add_argument("--procesy", type=int, default=4)
    ap.add_argument("--ucz", action="store_true", help="dopisz do kot/szablony.json to, co widać w czystych historiach, i skończ")
    ap.add_argument("--wyj")
    a = ap.parse_args(argv)
    b = a.ziarno * 1_000_000
    if a.ziarno in (2, WALIDACJA) and f"KOT_SHA256: `{hash_kota()}`" not in (Path(__file__).parent / "PLAN_TESTU.md").read_text(encoding="utf-8"):
        raise SystemExit("Walidacja odmawia: kod kota różni się od zamrożonego w PLAN_TESTU.md")
    if a.ucz:
        with Pool(a.procesy) as p:
            # dokładamy do znanych: szablony starszych nocy nadal obowiązują przy ocenie historii
            szablony.zapisz(szablony.wczytaj().union(*p.map(naucz, [b + 900_000 + i for i in range(a.historii)], chunksize=1)))
        return 0
    with Pool(a.procesy) as p:
        los = p.map(przypadek, [(b + i, "losowa") for i in range(a.mutacji)], chunksize=4)
        cz = p.map(czysty, [b + 500_000 + i for i in range(a.historii)], chunksize=1)
        cz += p.map(dlugi, [b + 600_000 + i for i in range(a.dlugich)], chunksize=1)
        naz = p.map(przypadek, [(b + 700_000 + 100 * j + i, u) for j, u in enumerate(USTERKI) for i in range(a.prob)], chunksize=2)
    w = {"ziarno": a.ziarno, "kot_sha256": hash_kota(), "losowe": los, "czyste": cz, "nazwane": naz}
    w = {"podsumowanie": podsumuj(w), **w}
    Path(a.wyj).parent.mkdir(parents=True, exist_ok=True)
    Path(a.wyj).write_text(json.dumps(w, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(w["podsumowanie"], ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
