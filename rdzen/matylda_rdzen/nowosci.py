"""Nowości: tezy przełożone z nowych prac sprawdzane na skończonych światach i własne warianty Matyldy.

    python -m matylda_rdzen.nowosci slownik                                  # dozwolone nazwy i klasy
    python -m matylda_rdzen.nowosci znane --katalog STAN/nowosci             # prace już przejrzane
    python -m matylda_rdzen.nowosci noc --katalog STAN/nowosci --wejscie noc.json [--data RRRR-MM-DD]

Podział ról. Pracę czyta i na tezę przekłada model językowy (zadanie Claude) i zapisuje ją w `noc.json`. Ten moduł nie używa
modelu ani sieci: sam sprawdza tezę, sam nadaje status i sam wyprowadza warianty. Czytający nie może nadać statusu.

Teza: {"klasa": "graf", "zalozenia": ["spojny", "delta >= 2"], "wniosek": "alfa <= n - skojarzenie"} – wyrażenia nad słownikiem
z `nowosci_swiaty` (liczby całkowite, + - * / // %, porównania, and/or/not, min, max, abs). Nic innego nie jest wykonywane.

Statusy (nadaje wyłącznie ten moduł):
- OBALONA: jest konkretny kontrprzykład, sprawdzony drugi raz po losowym przenumerowaniu;
- NIEOBALONA_W_ZAKRESIE: przeszła wszystkie obiekty zakresu; to NIE jest dowód;
- PUSTA: żaden obiekt zakresu nie spełnia założeń, więc wynik nic nie mówi;
- ZLE_POSTAWIONA: wniosek jest nieokreślony dla obiektu spełniającego założenia.
Obalone twierdzenie z pracy prawie zawsze znaczy zły przekład, więc raport oznacza je „sprawdź przekład”, a nie „błąd w pracy”.

Własne warianty: bez jednego założenia, słabsze założenie, zamiana założenia na inne pojęcie, odwrócenie, wzmocnienie nierówności, charakteryzacja równości i naprawa fałszywej tezy
jednym dodatkowym pojęciem. Warianty z wyborem ze słownika (charakteryzacja, naprawa) są SZUKANE na mniejszych rzędach,
a SPRAWDZANE na największym, bo przy ~40 pojęciach część trafień to przypadek. Nowość wariantów nie jest tu oceniana.
"""
from __future__ import annotations

import argparse
import ast
import json
import random
import re
import sys
from datetime import date, datetime
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

from .nowosci_swiaty import KLASY, MAKS, OEIS, obiekty, przenumeruj, slownik

MAKS_TEZ, MAKS_WARIANTOW = 6, 5
MIN_WSPARCIE = {"graf": 5, "polgrupa": 5, "grupa": 3}         # nieprzemiennych grup rzędu ≤ 10 jest tylko 4
OBALONA, NIEOBALONA, PUSTA, ZLE = "OBALONA", "NIEOBALONA_W_ZAKRESIE", "PUSTA", "ZLE_POSTAWIONA"
POCHODZENIE = {"twierdzenie", "hipoteza", "pytanie", "wlasna"}
PRZEKLAD = {"dokladny", "szczegolny_przypadek", "oslabiony"}


class ZlaTeza(ValueError):
    pass


class Nieokreslone(Exception):
    pass


# ---------- język tez ----------

_BIN = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b,
        ast.Div: lambda a, b: Fraction(a) / b, ast.FloorDiv: lambda a, b: a // b, ast.Mod: lambda a, b: a % b}
_POR = {ast.Eq: lambda a, b: a == b, ast.NotEq: lambda a, b: a != b, ast.Lt: lambda a, b: a < b,
        ast.LtE: lambda a, b: a <= b, ast.Gt: lambda a, b: a > b, ast.GtE: lambda a, b: a >= b}
_FUN = {"min": min, "max": max, "abs": abs}


@lru_cache(maxsize=None)
def _drzewo(w: str, klasa: str):
    if not isinstance(w, str) or len(w) > 300:
        raise ZlaTeza("wyrażenie musi być tekstem do 300 znaków")
    try:
        t = ast.parse(w.strip(), mode="eval").body
    except (SyntaxError, ValueError, RecursionError, MemoryError) as e:
        raise ZlaTeza(f"nieczytelne wyrażenie {w!r}") from e
    nazwy = set(slownik(klasa))

    def spr(x):
        if isinstance(x, ast.Constant) and type(x.value) in (int, bool) and abs(x.value) <= 10 ** 6:
            return
        if isinstance(x, ast.Name):
            if x.id not in nazwy:
                raise ZlaTeza(f"nieznane pojęcie {x.id!r} w klasie {klasa}")
        elif isinstance(x, ast.BinOp) and type(x.op) in _BIN:
            spr(x.left), spr(x.right)
        elif isinstance(x, ast.UnaryOp) and isinstance(x.op, (ast.Not, ast.USub)):
            spr(x.operand)
        elif isinstance(x, ast.BoolOp):
            [spr(v) for v in x.values]
        elif isinstance(x, ast.Compare) and all(type(o) in _POR for o in x.ops):
            [spr(v) for v in [x.left, *x.comparators]]
        elif isinstance(x, ast.Call) and isinstance(x.func, ast.Name) and x.func.id in _FUN and not x.keywords:
            if len(x.args) != 1 if x.func.id == "abs" else len(x.args) < 2:
                raise ZlaTeza(f"zła liczba argumentów {x.func.id} w {w!r}")
            [spr(v) for v in x.args]
        else:
            raise ZlaTeza(f"niedozwolony element w {w!r}")
    spr(t)
    return t


def _licz(x, ob):
    if isinstance(x, ast.Constant):
        return x.value
    if isinstance(x, ast.Name):
        v = ob[x.id]
        if v is None:
            raise Nieokreslone(x.id)
        return v
    if isinstance(x, ast.BinOp):
        a, b = _licz(x.left, ob), _licz(x.right, ob)
        try:
            return _BIN[type(x.op)](a, b)
        except ZeroDivisionError as e:
            raise Nieokreslone("dzielenie przez zero") from e
    if isinstance(x, ast.UnaryOp):
        v = _licz(x.operand, ob)
        return not v if isinstance(x.op, ast.Not) else -v
    if isinstance(x, ast.BoolOp):
        if isinstance(x.op, ast.And):
            return all(_licz(v, ob) for v in x.values)
        return any(_licz(v, ob) for v in x.values)
    if isinstance(x, ast.Compare):
        a = _licz(x.left, ob)
        for o, c in zip(x.ops, x.comparators):
            b = _licz(c, ob)
            if not _POR[type(o)](a, b):
                return False
            a = b
        return True
    return _FUN[x.func.id](*[_licz(v, ob) for v in x.args])


def wartosc(w: str, klasa: str, ob) -> bool:
    return bool(_licz(_drzewo(w, klasa), ob))


def _spelnia(zal, klasa, ob) -> bool:
    """Założenia w podanej kolejności; nieokreślone założenie = niespełnione."""
    try:
        return all(wartosc(z, klasa, ob) for z in zal)
    except Nieokreslone:
        return False


def zakres(klasa: str) -> list:
    return [n for n in OEIS[klasa] if n <= MAKS[klasa]]


# ---------- weryfikator ----------

def sprawdz(teza: dict, rzedy=None) -> dict:
    kl, zal, wn = teza["klasa"], list(teza["zalozenia"]), teza["wniosek"]
    if kl not in KLASY:
        raise ZlaTeza(f"nieznana klasa {kl!r}")
    for w in [*zal, wn]:
        _drzewo(w, kl)
    rzedy = zakres(kl) if rzedy is None else rzedy
    wsparcie, razem = 0, 0
    for n in rzedy:                                           # rosnąco, więc pierwszy kontrprzykład ma najmniejszy rząd
        for ob in obiekty(kl, n):
            razem += 1
            if not _spelnia(zal, kl, ob):
                continue
            wsparcie += 1
            try:
                ok = wartosc(wn, kl, ob)
            except Nieokreslone as e:
                return {"status": ZLE, "powod": f"nieokreślone: {e}", "obiekt": ob.opis(), "wsparcie": wsparcie}
            if not ok:
                _potwierdz(ob, zal, wn, kl)
                return {"status": OBALONA, "kontrprzyklad": ob.opis(), "rzad": n, "wartosci": _wartosci(ob, [*zal, wn], kl),
                        "wsparcie": wsparcie - 1}
    return {"status": NIEOBALONA if wsparcie else PUSTA, "wsparcie": wsparcie, "obiektow": razem, "zakres": f"rząd ≤ {max(rzedy)}"}


def _potwierdz(ob, zal, wn, kl):
    p = list(range(ob["n"]))
    random.Random(1).shuffle(p)
    q = przenumeruj(ob, p)
    if not _spelnia(zal, kl, q) or wartosc(wn, kl, q):
        raise AssertionError(f"kontrprzykład nie przetrwał przenumerowania: {ob.opis()}")


def _wartosci(ob, wyr, kl) -> dict:
    nazwy = {x.id for w in wyr for x in ast.walk(_drzewo(w, kl)) if isinstance(x, ast.Name)} & set(slownik(kl))
    return {k: ob[k] for k in sorted(nazwy)}


# ---------- własne warianty ----------

def _pojecia(kl) -> list[str]:
    """Pojęcia logiczne słownika i ich zaprzeczenia."""
    ob = obiekty(kl, min(4, MAKS[kl]))[0]
    b = [k for k in slownik(kl) if isinstance(ob[k], bool)]
    return b + [f"not {k}" for k in b]


def _maska(kl, rzedy, warunki):
    return [_spelnia(warunki, kl, ob) for n in rzedy for ob in obiekty(kl, n)]


def _wyjatki(kl, zal, wn) -> set[int]:
    """Rzędy, w których teza ma kontrprzykład."""
    zle = set()
    for n in zakres(kl):
        for ob in obiekty(kl, n):
            if _spelnia(zal, kl, ob):
                try:
                    if wartosc(wn, kl, ob):
                        continue
                except Nieokreslone:
                    pass
                zle.add(n)
                break
    return zle


def _oslab(teza, i, reszta, wsp, male, duzy, dodaj):
    """Założenie i jest potrzebne. Czy wystarczy słabsze: próg o 1 niższy, tylko od pewnego rzędu, albo inne pojęcie?"""
    kl, wn, z = teza["klasa"], teza["wniosek"], teza["zalozenia"][i]
    t, kand = _drzewo(z, kl), [("bez założenia „%s”" % z, reszta)]
    if isinstance(t, ast.Compare) and len(t.ops) == 1 and isinstance(t.ops[0], (ast.LtE, ast.GtE)) \
            and isinstance(t.comparators[0], ast.Constant):
        c = t.comparators[0].value + (1 if isinstance(t.ops[0], ast.LtE) else -1)
        slabsze = f"{ast.unparse(t.left)} {'<=' if isinstance(t.ops[0], ast.LtE) else '>='} {c}"
        if c >= 0:
            kand.insert(0, (f"słabsze „{slabsze}” zamiast „{z}”", reszta + [slabsze]))
    for opis, zal in kand:
        zle = _wyjatki(kl, zal, wn)
        if not zle:
            if zal != reszta:
                dodaj(opis, zal, wn)
                return
        elif max(zle) <= zakres(kl)[-1] - 2:                  # co najmniej dwa ostatnie rzędy bez wyjątku
            dodaj(f"{opis}, ale tylko dla rzędu > {max(zle)}", zal + [f"n > {max(zle)}"], wn)
            return
    traf = []
    for p in _pojecia(kl):
        if p not in teza["zalozenia"]:
            r = sprawdz({"klasa": kl, "zalozenia": reszta + [p], "wniosek": wn}, male)
            if r["status"] == NIEOBALONA and r["wsparcie"] >= MIN_WSPARCIE[kl]:
                traf.append((r["wsparcie"], p))
    for _, p in sorted(traf, key=lambda x: (-x[0], x[1]))[:1]:
        k = sprawdz({"klasa": kl, "zalozenia": reszta + [p], "wniosek": wn}, duzy)
        if sprawdz({"klasa": kl, "zalozenia": reszta + [p], "wniosek": wn})["wsparcie"] > wsp or k["status"] == OBALONA:
            dodaj(f"zamiana „{z}” na „{p}”", reszta + [p], wn, kontrola=k["status"])


def warianty(teza: dict) -> list[dict]:
    kl, zal, wn = teza["klasa"], list(teza["zalozenia"]), teza["wniosek"]
    baza = sprawdz(teza)
    rz = zakres(kl)
    male, duzy = rz[:-1], rz[-1:]
    if kl == "grupa":                                         # jedna grupa rzędu 15 to za mało na zbiór kontrolny
        male, duzy = [n for n in rz if n <= 10], [n for n in rz if n > 10]
    w = []

    def dodaj(rodzaj, z, c, **poza):
        t = {"klasa": kl, "zalozenia": z, "wniosek": c}
        r = sprawdz(t)
        w.append({"rodzaj": rodzaj, **t, **r, **poza})
        return r

    if baza["status"] == NIEOBALONA:
        for i, z in enumerate(zal):
            reszta = zal[:i] + zal[i + 1:]
            r = sprawdz({"klasa": kl, "zalozenia": reszta, "wniosek": wn})
            if r["status"] == ZLE:                            # założenie potrzebne, żeby wniosek miał sens
                continue
            if r["status"] == NIEOBALONA and r["wsparcie"] == baza["wsparcie"]:
                continue                                      # w zakresie założenie niczego nie wycina
            dodaj(f"bez założenia „{z}”", reszta, wn)
            if r["status"] == OBALONA:
                _oslab(teza, i, reszta, baza["wsparcie"], male, duzy, dodaj)
            r = sprawdz({"klasa": kl, "zalozenia": reszta + [wn], "wniosek": z})
            if r["status"] == NIEOBALONA:                     # obalone odwrócenia to norma, nie wiadomość
                dodaj(f"odwrócenie względem „{z}”", reszta + [wn], z)
        t = _drzewo(wn, kl)
        if isinstance(t, ast.Compare) and len(t.ops) == 1 and isinstance(t.ops[0], (ast.LtE, ast.GtE)):
            L, P = ast.unparse(t.left), ast.unparse(t.comparators[0])
            rowne = f"({L}) == ({P})"
            r = sprawdz({"klasa": kl, "zalozenia": zal, "wniosek": f"not ({rowne})"})
            if r["status"] == NIEOBALONA:
                dodaj("równość nigdy nie zachodzi", zal, f"({L}) {'<' if isinstance(t.ops[0], ast.LtE) else '>'} ({P})")
            elif r["status"] == OBALONA:
                m_z, m_r = _maska(kl, male, zal), _maska(kl, male, zal + [rowne])
                if min(sum(m_r), sum(m_z) - sum(m_r)) >= MIN_WSPARCIE[kl]:
                    for p in _pojecia(kl):
                        if _maska(kl, male, zal + [p]) == m_r:
                            k = sprawdz({"klasa": kl, "zalozenia": zal, "wniosek": f"({rowne}) == ({p})"}, duzy)
                            dodaj(f"równość dokładnie wtedy, gdy „{p}”", zal, f"({rowne}) == ({p})", kontrola=k["status"])
    elif baza["status"] == OBALONA:
        ile = sum(_maska(kl, male, zal))
        kand = []
        for p in _pojecia(kl):
            if p in zal:
                continue
            r = sprawdz({"klasa": kl, "zalozenia": zal + [p], "wniosek": wn}, male)
            if r["status"] == NIEOBALONA and MIN_WSPARCIE[kl] <= r["wsparcie"] < ile:
                kand.append((r["wsparcie"], p))
        for _, p in sorted(kand, key=lambda x: (-x[0], x[1]))[:2]:
            k = sprawdz({"klasa": kl, "zalozenia": zal + [p], "wniosek": wn}, duzy)
            dodaj(f"naprawa: dodatkowo „{p}”", zal + [p], wn, kontrola=k["status"])
    waga = lambda v: (v["status"] != NIEOBALONA, v["status"] != OBALONA, not v["rodzaj"].startswith(("równość", "naprawa", "słabsze", "zamiana")))
    return sorted(w, key=waga)[:MAKS_WARIANTOW]


# ---------- noc ----------

ID = re.compile(r"^[A-Za-z0-9./_-]{3,80}$")


def _waliduj(we: dict) -> list[dict]:
    prace, id_ = we.get("prace"), set()
    if not isinstance(prace, list) or not prace:
        raise ZlaTeza("brak listy „prace”")
    for p in prace:
        for k in ("id", "tytul", "url", "ocena", "powod"):
            if not isinstance(p.get(k), str) or not p[k].strip():
                raise ZlaTeza(f"praca {p.get('id')!r}: brak pola {k!r}")
        if not ID.match(p["id"]) or p["id"] in id_:
            raise ZlaTeza(f"zły albo powtórzony identyfikator {p['id']!r}")
        id_.add(p["id"])
        if not re.match(r"^https://[^\s()<>\[\]]+$", p["url"]):
            raise ZlaTeza(f"praca {p['id']}: adres musi być https")
        if p["ocena"] not in ("tezy", "poza_zasiegiem"):
            raise ZlaTeza(f"praca {p['id']}: ocena {p['ocena']!r}")
        tezy = p.get("tezy", [])
        if (p["ocena"] == "tezy") != bool(tezy) or len(tezy) > MAKS_TEZ:
            raise ZlaTeza(f"praca {p['id']}: tezy niezgodne z oceną albo więcej niż {MAKS_TEZ}")
        for t in tezy:
            if set(t) - {"opis", "miejsce", "pochodzenie", "przeklad", "klasa", "zalozenia", "wniosek"}:
                raise ZlaTeza(f"praca {p['id']}: niedozwolone pola tezy (statusu nie nadaje czytający)")
            if t.get("pochodzenie") not in POCHODZENIE or t.get("przeklad") not in PRZEKLAD:
                raise ZlaTeza(f"praca {p['id']}: pochodzenie/przeklad")
            if not t.get("opis") or not t.get("miejsce") or not isinstance(t.get("zalozenia"), list):
                raise ZlaTeza(f"praca {p['id']}: teza bez opisu, miejsca w pracy albo listy założeń")
            if t.get("klasa") not in KLASY:
                raise ZlaTeza(f"praca {p['id']}: klasa {t.get('klasa')!r}")
            for w in [*t["zalozenia"], t.get("wniosek")]:
                _drzewo(w, t["klasa"])
    return prace


def _wczytaj(p: Path, dom):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else dom


def noc(katalog, wejscie: dict, dzien: str | None = None) -> dict:
    dzien = date.fromisoformat(dzien).isoformat() if dzien else datetime.now(ZoneInfo("Europe/Warsaw")).date().isoformat()
    d = Path(katalog)
    plik = d / "noce" / f"{dzien}.json"
    if plik.exists():
        return {"data": dzien, "stan": "JUZ_BYLA"}
    prace = _waliduj(wejscie)
    znane = _wczytaj(d / "prace.json", {})
    nowe = [p for p in prace if p["id"] not in znane]
    wynik = []
    for p in nowe:
        tezy = []
        for t in p.get("tezy", []):
            r = sprawdz(t)
            u = "sprawdź przekład" if r["status"] == OBALONA and t["pochodzenie"] == "twierdzenie" else None
            # wariantów źle przełożonego twierdzenia nie warto liczyć
            tezy.append({**t, **r, "uwaga": u, "warianty": [] if u else warianty(t)})
        wynik.append({**p, "tezy": tezy})
    w = {"data": dzien, "stan": "NOC", "przejrzane": len(nowe), "pominiete_znane": len(prace) - len(nowe),
         "z_tezami": sum(p["ocena"] == "tezy" for p in nowe), "prace": wynik}
    for p in nowe:
        znane[p["id"]] = {"tytul": p["tytul"], "url": p["url"], "data": dzien, "ocena": p["ocena"], "powod": p["powod"]}
    for k in ("noce", "raporty"):
        (d / k).mkdir(parents=True, exist_ok=True)
    (d / "raporty" / f"{dzien}.md").write_text(raport(w), encoding="utf-8")
    (d / "prace.json").write_text(json.dumps(znane, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    plik.write_text(json.dumps(w, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")   # na końcu: znacznik ukończonej nocy
    return w


def _md(s) -> str:
    return re.sub(r"\s+", " ", str(s)).replace("`", "'").replace("[", "(").replace("]", ")").replace("<", "&lt;").replace("|", "/")


def _formula(t) -> str:
    return f"{t['klasa']}: `{' ∧ '.join(t['zalozenia']) or '(bez założeń)'}` ⇒ `{t['wniosek']}`"


def _status(r) -> str:
    if r["status"] == OBALONA:
        if r.get("kontrola") == OBALONA:
            return f"**OBALONA dopiero w kontroli** (na mniejszych rzędach przeszła, więc była przypadkiem): {r['kontrprzyklad']}"
        return f"**OBALONA**, kontrprzykład: {r['kontrprzyklad']}; wartości {r['wartosci']}"
    if r["status"] == NIEOBALONA:
        k = {None: "", NIEOBALONA: "; przeszła osobną kontrolę na największych rzędach",
             PUSTA: "; kontrola na największych rzędach pusta"}[r.get("kontrola")]
        return f"nieobalona ({r['zakres']}, {r['wsparcie']} obiektów spełnia założenia){k}"
    if r["status"] == PUSTA:
        return "pusta: żaden obiekt zakresu nie spełnia założeń"
    return f"źle postawiona ({r['powod']}): {r['obiekt']}"


def raport(w: dict) -> str:
    x = [f"# Nowości {w['data']}", "",
         f"Przejrzane prace: {w['przejrzane']}, z tezami do sprawdzenia: {w['z_tezami']}, pominięte jako już znane: {w['pominiete_znane']}.", "",
         "„Nieobalona” nie znaczy „udowodniona”. Przekład tezy zrobił model językowy, status nadał weryfikator. "
         "Nowość wariantów nie była sprawdzana.", ""]
    for p in w["prace"]:
        if p["ocena"] != "tezy":
            continue
        x += [f"## [{_md(p['tytul'])}]({p['url']})", ""]
        for i, t in enumerate(p["tezy"], 1):
            x += [f"{i}. {_md(t['opis'])} ({t['pochodzenie']}, {_md(t['miejsce'])}, przekład: {t['przeklad']})",
                  f"    - {_formula(t)}", f"    - {_status(t)}"]
            if t["uwaga"]:
                x.append(f"    - UWAGA: {t['uwaga']}")
            for v in t["warianty"]:
                x.append(f"    - wariant, {v['rodzaj']}: {_formula(v)} — {_status(v)}")
        x.append("")
    poza = [p for p in w["prace"] if p["ocena"] != "tezy"]
    if poza:
        x += ["## Poza zasięgiem", "", *[f"- [{_md(p['tytul'])}]({p['url']}): {_md(p['powod'])}" for p in poza], ""]
    return "\n".join(x)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sp = ap.add_subparsers(dest="co", required=True)
    sp.add_parser("slownik")
    z = sp.add_parser("znane")
    z.add_argument("--katalog", required=True)
    n = sp.add_parser("noc")
    n.add_argument("--katalog", required=True)
    n.add_argument("--wejscie", required=True)
    n.add_argument("--data")
    a = ap.parse_args(argv)
    if a.co == "slownik":
        for k in KLASY:
            print(f"{k} (rząd ≤ {MAKS[k]}): {', '.join(slownik(k))}")
        return 0
    if a.co == "znane":
        print("\n".join(sorted(_wczytaj(Path(a.katalog) / "prace.json", {}))))
        return 0
    try:
        w = noc(a.katalog, json.loads(Path(a.wejscie).read_text(encoding="utf-8")), a.data)
    except (ZlaTeza, json.JSONDecodeError) as e:
        print(f"ZŁE WEJŚCIE, nic nie zapisano: {e}", file=sys.stderr)
        return 2
    print(json.dumps({k: v for k, v in w.items() if k != "prace"}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
