"""Własny sprawdzian certyfikatów tezy: dowód dla wszystkich półgrup albo skończony kontrprzykład. Tylko biblioteka standardowa.

Kot nie importuje dowodnika ani żadnego z dwóch kontrolerów rdzenia i nie korzysta z ich podpowiedzi (które prawo, w którym miejscu,
jakie podstawienie). Czyta same słowa i dla każdej pary sąsiednich sam szuka jednej zamiany według prawa A, która zmienia jedno w drugie.
Słowo to iloczyn liter; w półgrupie nawiasy nie mają znaczenia. Czego kot nie umie sprawdzić, tego nie przyjmuje.
"""
from __future__ import annotations

import hashlib
import json
import re
from functools import lru_cache

from . import algebra

DOWIEDZIONA = "DOWIEDZIONA"
MAKS_SLOWO, MAKS_KROKOW, MAKS_RZAD = 60, 200, 12
# Równania jako pary słów o zmiennych x, y, z, w. Zgodność z definicjami z `algebra.py` pilnuje test na wszystkich półgrupach rzędu 1–3.
ROWNANIA = {
    "komutatywna": ("xy", "yx"), "idempotentna": ("xx", "x"), "unipotentna xx=yy": ("xx", "yy"), "xy=x": ("xy", "x"), "xy=y": ("xy", "y"),
    "stała": ("xy", "zw"), "elastyczna x(yx)=(xy)x": ("xyx", "xyx"), "lewa alternat. x(xy)=(xx)y": ("xxy", "xxy"),
    "prawa alternat. (yx)x=y(xx)": ("yxx", "yxx"), "medialna": ("xyzw", "xzyw"), "lewa samodystr.": ("xyz", "xyxz"),
    "prawa samodystr.": ("yzx", "yxzx"), "x(xy)=y": ("xxy", "y"), "(yx)x=y": ("yxx", "y"), "półsymetr. y(xy)=x": ("yxy", "x"),
    "x(xy)=xy": ("xxy", "xy"),
}
ISTNIENIE = {"ma idempotent": ("ee", "e"), "ma lewy neutralny": ("ez", "z"), "ma neutralny": ("ez", "z", "ze", "z"), "ma zero": ("ez", "e", "ze", "e")}
OPISY = {"obie strony B", "istnienie", "jedyność", "ee=e", "ez=z", "ze=z", "ez=e", "ze=e"}
_LITERAL = re.compile(r"([0-2])·([0-2])=([0-2])")


class Zly(ValueError):
    """Certyfikat nie dowodzi tej tezy albo ma postać, której kot nie zna."""


def _wymagaj(warunek, opis: str) -> None:
    if not warunek:
        raise Zly(opis)


def _pasuje(wzor: str, slowo: str, podst: dict):
    """Wszystkie podstawienia niepustych słów za zmienne, przy których `wzor` daje `slowo` (rozszerzenia `podst`)."""
    if not wzor:
        if not slowo:
            yield podst
        return
    z, reszta = wzor[0], wzor[1:]
    if z in podst:
        if slowo.startswith(podst[z]):
            yield from _pasuje(reszta, slowo[len(podst[z]):], podst)
        return
    for n in range(1, len(slowo) - len(reszta) + 1):
        yield from _pasuje(reszta, slowo[n:], {**podst, z: slowo[:n]})


def jedna_zamiana(u: str, v: str, rownanie: tuple[str, str] | None, dane: tuple[str, str] | None = None) -> bool:
    """Czy v powstaje z u przez zastąpienie jednego podsłowa równym mu według prawa albo według danej równości stałych słów."""
    wspolny_p = next((i for i, (a, b) in enumerate(zip(u, v)) if a != b), min(len(u), len(v)))
    wspolny_k = next((i for i, (a, b) in enumerate(zip(u[::-1], v[::-1])) if a != b), min(len(u), len(v)))
    for i in range(wspolny_p + 1):
        for k in range(min(wspolny_k, len(u) - i - 1, len(v) - i - 1) + 1):
            p, q = u[i:len(u) - k], v[i:len(v) - k]
            if dane and {p, q} <= set(dane):
                return True
            for l, r in (rownanie, rownanie[::-1]) if rownanie else ():
                if any(True for s in _pasuje(l, p, {}) for _ in _pasuje(r, q, s)):
                    return True
    return False


def _droga(d, start: str, cel: str, litery: str, rownanie, dane=None) -> None:
    """Ciąg słów od `start` do `cel`, w którym każde następne jest równe poprzedniemu."""
    _wymagaj(isinstance(d, dict) and set(d) == {"opis", "slowa"} and isinstance(d["slowa"], list) and 0 < len(d["slowa"]) <= MAKS_KROKOW, "postać dowodu")
    slowa = []
    for nr, x in enumerate(d["slowa"]):
        _wymagaj(isinstance(x, dict) and set(x) == {"krok", "slowo"} and isinstance(x["slowo"], str)
                 and re.fullmatch(f"[{litery}]{{1,{MAKS_SLOWO}}}", x["slowo"]), "postać słowa")
        k = x["krok"]                                      # podpowiedzi kot nie używa, ale nie może ona być miejscem na dowolny tekst
        _wymagaj(k is None if nr == 0 else isinstance(k, list) and len(k) == 4 and all(type(n) is int for n in k[:3]) and (k[3] is None or (
            isinstance(k[3], dict) and set(k[3]) <= set("xyzw") and all(isinstance(w, str) and re.fullmatch(f"[{litery}]{{1,{MAKS_SLOWO}}}", w) for w in k[3].values()))),
            "postać kroku")
        slowa.append(x["slowo"])
    _wymagaj(slowa[0] == start and slowa[-1] == cel, "dowód zaczyna się albo kończy na czym innym niż teza")
    _wymagaj(d["opis"] in OPISY or _LITERAL.fullmatch(d["opis"]), "nieznany opis dowodu")
    for u, v in zip(slowa, slowa[1:]):
        _wymagaj(u == v or jedna_zamiana(u, v, rownanie, dane), f"krok {u} = {v} nie wynika z przesłanki")


def _dowod(teza: str, c) -> None:
    a, b = teza.split(" ⇒ ")
    _wymagaj(isinstance(c, dict) and (c.get("a"), c.get("b")) == (a, b), "certyfikat dotyczy innej tezy")
    if a == "quasigrupa":                                  # quasigrupa = lewo- i prawo-skracalna, wprost z definicji
        _wymagaj(c == {"a": a, "b": b, "rodzaj": "definicja"} and b in ("lewo-skracalna", "prawo-skracalna"), "to nie wynika z definicji")
        return
    _wymagaj(a in ROWNANIA, f"przesłanka „{a}” nie jest równaniem znanym kotu")
    r = ROWNANIA[a]
    strony = {"lewo-skracalna": ("lewo",), "prawo-skracalna": ("prawo",), "quasigrupa": ("lewo", "prawo")}.get(b)
    if strony:                                             # a·x = b (albo x·a = b) ma dokładnie jedno rozwiązanie
        _wymagaj(set(c) == {"a", "b", "rodzaj", "strony"} and c["rodzaj"] == "skracalnosc" and set(c["strony"]) == set(strony), "postać certyfikatu")
        for s in strony:
            d = c["strony"][s]
            _wymagaj(set(d) == {"swiadek", "istnienie", "jedynosc"} and re.fullmatch(f"[ab]{{1,{MAKS_SLOWO}}}", d["swiadek"]), "postać świadka")
            razy = lambda x, s=s: "a" + x if s == "lewo" else x + "a"  # noqa: E731
            _droga(d["istnienie"], razy(d["swiadek"]), "b", "ab", r)
            _droga(d["jedynosc"], "x", "y", "axy", r, (razy("x"), razy("y")))
        return
    if b in ROWNANIA:
        cele, litery, klucze = ["".join("abcd"["xyzw".index(z)] for z in s) for s in ROWNANIA[b]], "abcd", set()
    elif m := _LITERAL.fullmatch(b):
        cele, litery, klucze = [m[1] + m[2], m[3]], "012", set()
    else:
        _wymagaj(b in ISTNIENIE, f"wniosek „{b}” nie jest znany kotu")
        e = c.get("swiadek")                               # zbudowany z jednego dowolnego elementu a; półgrupa jest niepusta
        _wymagaj(isinstance(e, str) and re.fullmatch(f"a{{1,{MAKS_SLOWO}}}", e), "postać świadka")
        cele, litery, klucze = [s.replace("e", e) for s in ISTNIENIE[b]], "az", {"swiadek"}
    _wymagaj(set(c) == {"a", "b", "rodzaj", "dowody"} | klucze and c["rodzaj"] == "rownosci" and isinstance(c["dowody"], list)
             and 2 * len(c["dowody"]) == len(cele), "postać certyfikatu")
    for d, start, cel in zip(c["dowody"], cele[::2], cele[1::2]):
        _droga(d, start, cel, litery, r)


@lru_cache(maxsize=None)
def sprawdz(teza: str, certyfikat: str) -> tuple[str, str]:
    """(werdykt, opis) dla wszystkich półgrup, jeśli certyfikat naprawdę rozstrzyga tę tezę; inaczej wyjątek `Zly`."""
    try:
        c = json.loads(certyfikat)
        _wymagaj(certyfikat == json.dumps(c, ensure_ascii=False, sort_keys=True, separators=(",", ":")), "zapis certyfikatu nie jest kanoniczny")
        if c["werdykt"] == DOWIEDZIONA:
            _wymagaj(set(c) == {"werdykt", "certyfikat"}, "postać certyfikatu")
            _dowod(teza, c["certyfikat"])
            return DOWIEDZIONA, "dowód dla wszystkich półgrup"
        _wymagaj(c["werdykt"] == algebra.OBALONA and set(c) == {"werdykt", "tablica"}, "nieznany werdykt")
        t, (a, b) = c["tablica"], teza.split(" ⇒ ")
        n = len(t)
        _wymagaj(0 < n <= MAKS_RZAD and all(isinstance(w, list) and len(w) == n and all(type(x) is int and 0 <= x < n for x in w) for w in t), "to nie jest tablica działania")
        _wymagaj(all(max(map(int, m.groups())) < n for m in map(_LITERAL.fullmatch, (a, b)) if m), "literał mówi o elemencie, którego nie ma w tablicy")
        _wymagaj(algebra.spelnia(t, "łączna") and algebra.spelnia(t, a) and not algebra.spelnia(t, b), "tablica nie obala tezy")
        return algebra.OBALONA, f"kontrprzykład: półgrupa {n}-elementowa"
    except (KeyError, TypeError, AttributeError, IndexError, RecursionError, json.JSONDecodeError) as e:
        raise Zly(f"nieczytelny certyfikat ({type(e).__name__})") from e


def skrot(certyfikat: str) -> str:
    return hashlib.sha256(certyfikat.encode()).hexdigest()
