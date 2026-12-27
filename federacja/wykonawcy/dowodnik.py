"""Wykonawca: dowód albo skończony kontrprzykład dla tez „A ⇒ B” o WSZYSTKICH półgrupach (nie tylko małych).

W półgrupie term to słowo, więc łączność jest wbudowana w zapis. Szukamy ciągu zamian podsłów według prawa A,
który prowadzi od jednej strony B do drugiej. Trzy możliwe wyniki:

- DOWIEDZIONA: certyfikat = lista słów, w której każdy krok to jedna zamiana; sprawdza go osobny program (`kontroler_dowodu`);
- OBALONA: zbiór C słów osiągalnych z jednej strony B jest skończony, policzony w całości i nie zawiera drugiej strony. Wtedy
  półgrupa ilorazowa (słowa utożsamione, gdy w każdym otoczeniu tak samo trafiają do C) jest skończona, spełnia A i nie spełnia B;
- NIEROZSTRZYGNIĘTA: wyczerpany limit albo pojęcie spoza zakresu dowodnika.
"""
from __future__ import annotations

import re
from collections import deque
from itertools import product

# Prawa jako pary słów; każda litera to zmienna (niepuste słowo).
PRAWA = {
    "komutatywna": ("xy", "yx"), "idempotentna": ("xx", "x"), "unipotentna xx=yy": ("xx", "yy"),
    "xy=x": ("xy", "x"), "xy=y": ("xy", "y"), "stała": ("xy", "zw"), "medialna": ("xyzw", "xzyw"),
    "elastyczna x(yx)=(xy)x": ("xyx", "xyx"), "lewa alternat. x(xy)=(xx)y": ("xxy", "xxy"), "prawa alternat. (yx)x=y(xx)": ("yxx", "yxx"),
    "lewa samodystr.": ("xyz", "xyxz"), "prawa samodystr.": ("yzx", "yxzx"), "x(xy)=y": ("xxy", "y"), "(yx)x=y": ("yxx", "y"),
    "półsymetr. y(xy)=x": ("yxy", "x"), "x(xy)=xy": ("xxy", "xy"),
}
STALE = str.maketrans("xyzw", "abcd")
MAKS_SLOW, MAKS_SLOW_SWIADKA, MAKS_DLUGOSC = 10000, 300, 8


def dopasuj(wzor: str, slowo: str, pod: dict):
    """Wszystkie podstawienia niepustych słów za zmienne, przy których wzor = slowo."""
    if not wzor:
        if not slowo:
            yield dict(pod)
        return
    z, reszta = wzor[0], wzor[1:]
    if z in pod:
        if slowo.startswith(pod[z]):
            yield from dopasuj(reszta, slowo[len(pod[z]):], pod)
        return
    for k in range(1, len(slowo) - len(reszta) + 1):
        yield from dopasuj(reszta, slowo[k:], {**pod, z: slowo[:k]})


def sasiedzi(slowo: str, reguly, alfabet: str):
    """(nowe słowo, krok, czy_pominięto_podstawienia). Zmienne występujące tylko po drugiej stronie dostają krótkie słowa próbne."""
    jedno, do_dwoch = list(alfabet), [*alfabet, *map("".join, product(alfabet, repeat=2))]
    for nr, (l, r, zmienne) in enumerate(reguly):
        for a in range(len(slowo)):
            for b in range(a + 1, len(slowo) + 1):
                if not zmienne:                                       # równość między konkretnymi słowami
                    if slowo[a:b] == l:
                        yield slowo[:a] + r + slowo[b:], [nr, a, b, {}], False
                    continue
                for pod in dopasuj(l, slowo[a:b], {}):
                    wolne = sorted(set(r) - set(pod))
                    for w in product(do_dwoch if len(wolne) == 1 or len(alfabet) <= 3 else jedno, repeat=len(wolne)):
                        p = {**pod, **dict(zip(wolne, w))}
                        yield slowo[:a] + "".join(p[z] for z in r) + slowo[b:], [nr, a, b, p], bool(wolne)


def reguly(prawo_a: str | None, dodatkowe=()):
    w = []
    if prawo_a:
        l, r = PRAWA[prawo_a]
        w += [(l, r, True), (r, l, True)] if l != r else []
    for l, r in dodatkowe:
        w += [(l, r, False), (r, l, False)]
    return w


def szukaj(start: str, cel: str, reg, alfabet: str, tylko_pelna: bool = False, maks: int = MAKS_SLOW):
    """Przeszukiwanie wszerz. Zwraca (droga | None, klasa, pelna): pelna = klasa słowa policzona w całości.
    `tylko_pelna`: interesuje nas wyłącznie skończona klasa, więc pierwsza oznaka nieskończoności kończy szukanie."""
    def droga(x):
        d = []
        while skad[x] is not None:
            poprz, krok = skad[x]
            d.append({"slowo": x, "krok": krok})
            x = poprz
        return [{"slowo": start, "krok": None}] + d[::-1]
    skad, kol, pelna = {start: None}, deque([start]), True
    if start == cel:
        return droga(start), None, False
    while kol:
        s = kol.popleft()
        for n, krok, wolne in sasiedzi(s, reg, alfabet):
            pelna &= not wolne
            if n not in skad:
                if len(n) > MAKS_DLUGOSC:
                    pelna = False
                else:
                    skad[n] = (s, krok)
                    if n == cel:
                        return droga(n), None, False
                    kol.append(n)
            if len(skad) >= maks or (tylko_pelna and not pelna):
                return None, None, False
    return None, set(skad), pelna


def polgrupa_z_klasy(C: set, alfabet: str) -> tuple[list, dict]:
    """Półgrupa syntaktyczna skończonego zbioru słów C: tablica działania i numer każdej litery."""
    czynniki = sorted({s[i:j] for s in C for i in range(len(s)) for j in range(i + 1, len(s) + 1)}, key=lambda s: (len(s), s))

    def profil(u):
        return frozenset((s[:i], s[i + len(u):]) for s in C for i in range(len(s) - len(u) + 1) if s[i:i + len(u)] == u)
    klasy, repr_ = {frozenset(): 0}, [None]                            # klasa 0 = słowa niewystępujące w C (zero)
    for u in czynniki:
        p = profil(u)
        if p not in klasy:
            klasy[p] = len(repr_)
            repr_.append(u)
    nr = lambda u: klasy.get(profil(u), 0)                             # noqa: E731
    t = [[0 if a is None or b is None else nr(a + b) for b in repr_] for a in repr_]
    return t, {z: nr(z) for z in alfabet}


def _rowna(l, r, reg, alfabet, opis, maks=MAKS_SLOW):
    if l == r:
        return {"opis": opis, "slowa": [{"slowo": l, "krok": None}]}, None, None
    droga, C, pelna = szukaj(l, r, reg, alfabet, maks=maks)
    if droga:
        return {"opis": opis, "slowa": droga}, None, None
    if not pelna:                                                      # może klasa drugiej strony jest skończona
        _, C2, pelna2 = szukaj(r, l, reg, alfabet, tylko_pelna=True)
        return (None, (C2, r, l), None) if pelna2 else (None, None, "wyczerpany limit słów")
    return None, (C, l, r), None


def _swiadek(alfabet, warunki, reg):
    """Słowo e nad alfabetem, dla którego wszystkie warunki (l(e) = r(e)) mają dowód."""
    for k in range(1, 4):
        for e in map("".join, product(alfabet, repeat=k)):
            dow = []
            for l, r, opis in warunki(e):
                d, _, _ = _rowna(l, r, reg, "".join(sorted(set(l + r))), opis, MAKS_SLOW_SWIADKA)
                if d is None:
                    break
                dow.append(d)
            else:
                return e, dow
    return None, None


def rozstrzygnij(a: str, b: str) -> dict:
    """Teza „A ⇒ B” w klasie wszystkich półgrup (niepustych)."""
    nie = lambda p: {"werdykt": "NIEROZSTRZYGNIETA", "powod": p}      # noqa: E731
    skr = {"lewo-skracalna", "prawo-skracalna"}
    if a == "quasigrupa" and b in skr:
        return {"werdykt": "DOWIEDZIONA", "certyfikat": {"rodzaj": "definicja", "a": a, "b": b}}
    if a not in PRAWA:
        return nie(f"przesłanka „{a}” nie jest równością; dowodnik jej nie obsługuje")
    reg = reguly(a)
    cert = {"rodzaj": "rownosci", "a": a, "b": b}
    if b in PRAWA:
        l, r = (s.translate(STALE) for s in PRAWA[b])
        d, klasa, powod = _rowna(l, r, reg, "".join(sorted(set(l + r))), "obie strony B")
        if d:
            return {"werdykt": "DOWIEDZIONA", "certyfikat": {**cert, "dowody": [d]}}
        if powod:
            return nie(powod)
        # Kontrprzykład: próbujemy też utożsamić litery, żeby tablica była mniejsza.
        naj, litery = None, sorted(set(l + r))
        for obraz in product(litery, repeat=len(litery)):
            tab = str.maketrans("".join(litery), "".join(obraz))
            l2, r2 = l.translate(tab), r.translate(tab)
            for s, t in ((l2, r2), (r2, l2)):
                if s == t:
                    continue
                _, C, pelna = szukaj(s, t, reg, "".join(sorted(set(s + t))), tylko_pelna=True)
                if C is not None and pelna and t not in C:
                    tabl, lit = polgrupa_z_klasy(C, "".join(sorted(set(s + t))))
                    if naj is None or len(tabl) < len(naj["tablica"]):
                        naj = {"tablica": tabl, "litery": lit, "lewa": l2, "prawa": r2}
        return {"werdykt": "OBALONA", "kontrprzyklad": naj} if naj else nie("brak skończonej klasy")
    if "·" in b and not re.fullmatch(r"[0-9]·[0-9]=[0-9]", b):
        return nie(f"niezrozumiały literał „{b}”")
    if "·" in b:                                                       # literał p·q=r na konkretnych elementach
        pq, c = b.split("=")
        l, r = pq.replace("·", ""), c
        d, _, powod = _rowna(l, r, reg, "".join(sorted(set(l + r))), b)
        return {"werdykt": "DOWIEDZIONA", "certyfikat": {**cert, "dowody": [d]}} if d else nie(powod or "literał nie wynika z prawa")
    if b in ("ma idempotent", "ma lewy neutralny", "ma neutralny", "ma zero"):
        war = {"ma idempotent": lambda e: [(e + e, e, "ee=e")],
               "ma lewy neutralny": lambda e: [(e + "z", "z", "ez=z")],
               "ma neutralny": lambda e: [(e + "z", "z", "ez=z"), ("z" + e, "z", "ze=z")],
               "ma zero": lambda e: [(e + "z", e, "ez=e"), ("z" + e, e, "ze=e")]}[b]
        e, dow = _swiadek("a", war, reg)
        return {"werdykt": "DOWIEDZIONA", "certyfikat": {**cert, "swiadek": e, "dowody": dow}} if e else nie("nie znaleziono świadka")
    if b in skr or b == "quasigrupa":
        dow = {}
        for strona in ("lewo", "prawo") if b == "quasigrupa" else (b.split("-")[0],):
            # a·X = b ma rozwiązanie X (świadek) i jest ono jedyne: z ax = ay wynika x = y (odpowiednio po prawej)
            f = (lambda X: "a" + X) if strona == "lewo" else (lambda X: X + "a")
            e, d1 = _swiadek("ab", lambda X: [(f(X), "b", "istnienie")], reg)
            if not e:
                return nie("nie znaleziono rozwiązania równania")
            d2, _, powod = _rowna("x", "y", reg + reguly(None, [(f("x"), f("y"))]), "axy", "jedyność")
            if not d2:
                return nie(powod or "jedyność nieudowodniona")
            dow[strona] = {"swiadek": e, "istnienie": d1[0], "jedynosc": d2}
        return {"werdykt": "DOWIEDZIONA", "certyfikat": {**cert, "rodzaj": "skracalnosc", "strony": dow}}
    return nie(f"wniosek „{b}” poza zakresem dowodnika")


def wykonaj(wejscie: dict, katalog: str) -> dict:
    out = []
    for teza in wejscie["tezy"]:
        a, b = teza.split(" ⇒ ")
        out.append({"teza": teza, "zakres": ["wszystkie półgrupy"], **rozstrzygnij(a, b)})
    return {"werdykty": out}


ZALOZENIA = ["działanie jest łączne", "nośnik jest niepusty"]
