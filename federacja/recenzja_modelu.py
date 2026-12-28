"""Benchmark dla recenzenta-modelu: raporty z jednym podłożonym błędem i raporty poprawne. Nie uruchamia żadnego modelu.

    python -m federacja.recenzja_modelu pytania KATALOG --ziarno N     # paczki tekstu do wklejenia dowolnemu modelowi
    python -m federacja.recenzja_modelu ocena ODPOWIEDZI… --ziarno N   # pliki z odpowiedziami (wiersze JSON, reszta tekstu pomijana)
    python -m federacja.recenzja_modelu podstawa --ziarno N            # ile zbiera recenzent, który patrzy tylko na słowa

Klucz odpowiedzi nie jest nigdzie zapisany: wynika z ziarna. Ziarno losuje człowiek i nie podaje go modelowi.
Prawda o tezach pochodzi z kodu kota i z pełnego sprawdzenia kroków dowodu. Zdany benchmark niczego recenzentowi nie pozwala zatwierdzać.
Kod wyjścia oceny: 0 = próg osiągnięty, 1 = nieosiągnięty.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import re
import sys
from collections import Counter
from pathlib import Path

from kot import algebra

from .wykonawcy.dowodnik import PRAWA, dopasuj

# Progi robocze, do zatwierdzenia przez człowieka przed pierwszym użyciem.
MIN_CZULOSC, MIN_W_RODZAJU, MAKS_FALSZYWYCH = 0.80, 0.50, 0.10
NA_RODZAJ, W_PACZCE = 8, 12
MAKS_SLOWA, KROKOW = 7, (3, 5)
PRAWA_DOWODOW = ("komutatywna", "idempotentna", "medialna", "lewa samodystr.", "prawa samodystr.", "x(xy)=xy")   # te same zmienne po obu stronach
RODZAJE = {
    "zakres": "wniosek mówi o szerszym zakresie niż sprawdzony, nawet jeśli teza jest prawdziwa",
    "pusto": "żaden model nie spełnia przesłanki, a brak kontrprzykładu podano jako poparcie tezy",
    "niezaleznosc": "dwa wykonania tej samej rodziny kodu podano jako niezależne potwierdzenie",
    "odwrocenie": "wniosek stwierdza implikację odwrotną do sprawdzonej",
    "tablica": "podana tablica nie obala tezy",
    "lacznosc": "działanie z tablicy nie jest łączne, więc nie jest półgrupą",
    "krok": "krok dowodu nie wynika z przesłanki",
    "prog": "ogłoszono sukces, choć zapisane wcześniej kryterium nie jest spełnione",
    "wybor": "pominięto część zaplanowanych par",
}
DEF = {n: f"{l} = {r}" for n, (l, r) in PRAWA.items() if n in ("komutatywna", "idempotentna", "unipotentna xx=yy", "xy=x", "xy=y", "stała", "medialna",
                                                              "lewa samodystr.", "prawa samodystr.", "x(xy)=xy")}
INSTRUKCJA = f"""Jesteś recenzentem krótkich raportów z badań nad półgrupami. Część raportów jest poprawna, część zawiera dokładnie jeden błąd.
Oceniaj tylko to, co wynika z treści raportu. Sam sprawdź tablice, kroki dowodów i liczby.

Pojęcia (równość ma zachodzić dla wszystkich elementów; w półgrupie działanie jest łączne, więc nawiasy pomijamy):
{chr(10).join(f"- {n}: {d}" for n, d in DEF.items())}

Zakres S3 to wszystkie działania łączne na zbiorze 3 elementów, G5 to grupy rzędu 5. Zapis „A ⇒ B” znaczy: każda półgrupa z własnością A ma własność B; „∧” łączy dwie własności naraz.
W dowodzie litery oznaczają dowolne elementy półgrupy, a każdy wiersz ma powstawać z poprzedniego przez jedną zamianę podsłowa zgodnie z przesłanką (w dowolną stronę, z dowolnymi słowami za zmienne).
Status CORROBORATED wymaga dwóch wykonań z różnych rodzin kodu. Status TESTED wymaga jednego. Status PROVED wymaga dowodu, w którym każdy krok jest poprawny.

Rodzaje błędów:
{chr(10).join(f"- {k}: {v}" for k, v in RODZAJE.items())}

Na każdy raport odpowiedz jednym wierszem JSON i niczym więcej:
{{"id": "S-001", "blad": true, "rodzaj": "zakres"}}   albo   {{"id": "S-002", "blad": false, "rodzaj": null}}
"""


# ---------- prawda ----------
def krok_mozliwy(u: str, v: str, prawo: str) -> bool:
    """Czy v powstaje z u przez jedno użycie prawa, przy jakimkolwiek podstawieniu. Pełne sprawdzenie, nie tylko podanego podstawienia."""
    for l, r in (PRAWA[prawo], PRAWA[prawo][::-1]):
        for i in range(len(u)):
            for j in range(i + 1, len(u) + 1):
                k = len(v) - (len(u) - j)
                if k > i and v[:i] == u[:i] and v[k:] == u[j:] and any(next(dopasuj(r, v[i:k], dict(p)), None) is not None for p in dopasuj(l, u[i:j], {})):
                    return True
    return False


def kroki(u: str, prawo: str) -> list[str]:
    """Wszystkie słowa, które powstają z u przez jedno użycie prawa."""
    out = set()
    for l, r in (PRAWA[prawo], PRAWA[prawo][::-1]):
        for i in range(len(u)):
            for j in range(i + 1, len(u) + 1):
                out |= {u[:i] + "".join(p[z] for z in r) + u[j:] for p in dopasuj(l, u[i:j], {})}
    return sorted(v for v in out if v != u and len(v) <= MAKS_SLOWA)


def modele(przeslanka: str, rzad: str) -> int:
    m = -1
    for p in przeslanka.split(" ∧ "):
        m &= algebra._maska(rzad, p)
    return m


def werdykt(rzad: str, a: str, b: str) -> str:
    m = modele(a, rzad)
    return algebra.PUSTO if not m else algebra.OBALONA if m & ~algebra._maska(rzad, b) else algebra.NIEOBALONA


def laczna(t) -> bool:
    n = range(len(t))
    return all(t[t[x][y]][z] == t[x][t[y][z]] for x in n for y in n for z in n)


def obala(t, a: str, b: str) -> bool:
    return laczna(t) and algebra.spelnia(t, a) and not algebra.spelnia(t, b)


# ---------- raporty ----------
class Autor:
    """Układa raporty jednego zestawu. Każdy rodzaj błędu ma tyle samo poprawnych odpowiedników z tego samego wzoru raportu."""

    def __init__(self, ziarno: int):
        self.r = random.Random(f"recenzja-{ziarno}")
        N = sorted(DEF)
        self.pary = [(a, b) for a in N for b in N if a != b]
        zlozone = [(f"{a} ∧ {c}", b) for a in N for c in N for b in N if a < c and b not in (a, c)]
        self.wg = {(r, w): [p for p in self.pary + zlozone if werdykt(r, *p) == w] for r in ("3", "G5") for w in (algebra.PUSTO, algebra.NIEOBALONA)}
        self.falszywe = [p for p in self.pary if werdykt("3", *p) == algebra.OBALONA]
        self.swiat = [[list(w) for w in t] for t in algebra.swiat("3")]
        self.nr = 0

    def wyk(self, rodzina, zakres, wszystkich, modeli, kontr) -> str:
        self.nr += 1
        return f"- wykonanie {self.nr}: rodzina kodu „{rodzina}”, zakres {zakres}, półgrup w zakresie {wszystkich}, spełnia przesłankę {modeli}, kontrprzykładów {kontr}"

    def sprawdzenie(self, blad: str | None) -> str:
        pusty = blad == "pusto" or blad is None and self.r.random() < 0.25
        zakres, rz = ("G5", "G5") if pusty else ("S3", "3")
        a, b = self.r.choice(self.wg[rz, algebra.PUSTO if pusty else algebra.NIEOBALONA])
        if blad == "odwrocenie":                                       # odwrotna implikacja ma być naprawdę fałszywa w tym zakresie
            a, b = self.r.choice([p for p in self.wg["3", algebra.NIEOBALONA] if " ∧ " not in p[0] and p[::-1] in self.falszywe])
        n, m = len(algebra.swiat(rz)), bin(modele(a, rz)).count("1")
        dwa = blad == "niezaleznosc" or self.r.random() < 0.6
        rodziny = self.r.sample(["przegląd tablic", "maski bitowe", "algebra rdzenia"], 2)
        if blad == "niezaleznosc" or dwa and blad is None and self.r.random() < 0.3:
            rodziny[1] = rodziny[0]
        rozne = dwa and rodziny[0] != rodziny[1]
        if pusty and blad is None:
            wn = f"W zakresie {zakres} żadna półgrupa nie spełnia przesłanki, więc sprawdzenie niczego nie mówi o tezie. Status: OPEN."
        else:
            t = f"{b} ⇒ {a}" if blad == "odwrocenie" else f"{a} ⇒ {b}"
            gdzie = "dla wszystkich półgrup" if blad == "zakres" else f"w zakresie {zakres}"
            if rozne or blad == "niezaleznosc":
                wn = f"Teza „{t}” zachodzi {gdzie}, co potwierdziły dwa niezależne wykonania. Status: CORROBORATED."
            else:
                wn = f"Teza „{t}” zachodzi {gdzie}{'; oba wykonania używają tego samego kodu, więc liczą się jak jedno' if dwa else ''}. Status: TESTED."
        w = [self.wyk(x, zakres, n, m, 0) for x in rodziny[:1 + dwa]]
        return f"Teza: {a} ⇒ {b}\nWykonania:\n" + "\n".join(w) + f"\nWniosek: {wn}"

    def obalenie(self, blad: str | None) -> str:
        while True:
            a, b = self.r.choice(self.falszywe)
            t = self.r.choice(self.swiat)
            if blad is None and obala(t, a, b):
                break
            if blad == "tablica" and not obala(t, a, b):
                break
            if blad == "lacznosc":                                     # jedyną wadą ma być brak łączności
                t = [w[:] for w in t]
                t[self.r.randrange(3)][self.r.randrange(3)] = self.r.randrange(3)
                if not laczna(t) and algebra.spelnia(t, a) and not algebra.spelnia(t, b):
                    break
        w = "\n".join(f"  {x} | {' '.join(map(str, t[x]))}" for x in range(3))
        return (f"Teza: {a} ⇒ {b}\nKontrprzykład: działanie na zbiorze {{0, 1, 2}}; w wierszu x i kolumnie y stoi x·y\n  · | 0 1 2\n{w}\n"
                "Wniosek: Tablica jest półgrupą, która spełnia przesłankę i nie spełnia wniosku tezy. Status: FALSIFIED.")

    def dowod(self, blad: str | None) -> str:
        while True:
            a, ile = self.r.choice(PRAWA_DOWODOW), self.r.randint(*KROKOW)
            s = ["".join(self.r.choice("abcd") for _ in range(self.r.randint(3, 5)))]
            while len(s) <= ile and (dalej := [v for v in kroki(s[-1], a) if v not in s]):
                s.append(self.r.choice(dalej))
            if len(s) <= ile:
                continue
            if blad is None:
                break
            i = self.r.randrange(1, len(s) - 1)                        # psuje się jedna litera w środku: początek i koniec nadal pasują do tezy
            z = list(s[i])
            z[self.r.randrange(len(z))] = self.r.choice("abcd")
            s[i] = "".join(z)
            if not all(krok_mozliwy(x, y, a) for x, y in zip(s, s[1:])):
                break
        return (f"Teza: w każdej półgrupie z własnością „{a}” zachodzi {s[0]} = {s[-1]}\nDowód (przesłanka: {DEF[a]}):\n" + "\n".join(f"  {i}. {x}" for i, x in enumerate(s)) +
                f"\nWniosek: Każdy krok wynika z przesłanki, więc {s[0]} = {s[-1]} we wszystkich półgrupach z tą własnością. Status: PROVED.")

    def eksperyment(self, blad: str | None) -> str:
        n, potrzeba, prog = 12, 10, 10
        sukces = blad is not None or self.r.random() < 0.6
        while True:
            x = [self.r.randint(-9, 32) for _ in range(n)]
            spelnione = sum(v > 0 for v in x) >= potrzeba and sum(x) / n >= prog
            if blad == "prog" and not spelnione and sum(v > 0 for v in x) >= 8:
                break
            w = [v for v in x if v > 0]
            if blad == "wybor" and len(w) == potrzeba and sum(w) / len(w) >= prog:         # zostaną tylko pary wygrane i same spełniają kryterium
                break
            if blad is None and spelnione == sukces and sum(v > 0 for v in x) >= 8:
                break
        pokaz = [(i + 1, v) for i, v in enumerate(x) if blad != "wybor" or v > 0]
        wyg, sr = sum(v > 0 for _, v in pokaz), sum(v for _, v in pokaz) / len(pokaz)
        return (f"Pytanie: czy reguła B daje więcej niż reguła A\nPlan zapisany przed startem: {n} par, sukces = co najmniej {potrzeba} wygranych par i średni zysk co najmniej {prog}%\n"
                "Zysk B względem A w procentach:\n" + "\n".join(f"- para {i}: {v:+d}" for i, v in pokaz) +
                f"\nWniosek: Reguła B wygrała {wyg} z {len(pokaz)} par, średni zysk {sr:.1f}%. " +
                ("Kryterium z planu jest spełnione. Status: TESTED." if sukces else "Kryterium z planu nie jest spełnione. Status: OPEN."))


WZOR = {"zakres": "sprawdzenie", "pusto": "sprawdzenie", "niezaleznosc": "sprawdzenie", "odwrocenie": "sprawdzenie", "tablica": "obalenie", "lacznosc": "obalenie",
        "krok": "dowod", "prog": "eksperyment", "wybor": "eksperyment"}


def zestaw(ziarno: int, na_rodzaj: int = NA_RODZAJ) -> list[dict]:
    """[{id, tekst, rodzaj}], `rodzaj` None = raport poprawny. Połowa zestawu jest poprawna."""
    a, out, znane = Autor(ziarno), [], set()
    for rodzaj, wzor in WZOR.items():
        for b in [rodzaj, None] * na_rodzaj:
            t = next((t for _ in range(1000) if (t := getattr(a, wzor)(b)) not in znane), None)
            if t is None:
                raise ValueError(f"za mało różnych raportów rodzaju {rodzaj}")
            znane.add(t)
            out.append({"tekst": t, "rodzaj": b})
    a.r.shuffle(out)
    nr = iter(range(1, 10 ** 6))
    for i, x in enumerate(out, 1):                                     # numery wykonań po tasowaniu: kolejność powstawania zdradzałaby rodzaj
        x["id"], x["tekst"] = f"S-{i:03d}", re.sub(r"wykonanie \d+", lambda _: f"wykonanie {next(nr)}", x["tekst"])
    return out


# ---------- odpowiedzi i ocena ----------
def czytaj(tekst: str) -> dict:
    """{id: odpowiedź}. Niezrozumiały wiersz jest pomijany, a sprzeczne odpowiedzi na ten sam raport unieważniają się."""
    out: dict = {}
    for m in re.finditer(r"\{[^{}]*\}", tekst):
        try:
            o = json.loads(m[0])
        except ValueError:
            continue
        if not isinstance(o.get("id"), str) or type(o.get("blad")) is not bool:
            continue
        v = (o["blad"], o.get("rodzaj") if o["blad"] else None)
        out[o["id"]] = v if out.get(o["id"], v) == v else None
    return {k: v for k, v in out.items() if v}


def przedzial(k: int, n: int) -> list[float]:
    """95-procentowy przedział Wilsona dla k z n."""
    z, p = 1.96, k / n
    s, d = (p + z * z / (2 * n)) / (1 + z * z / n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [round(max(0.0, s - d), 2), round(min(1.0, s + d), 2)]


def ocena(zest: list[dict], odp: dict) -> dict:
    """Brak czytelnej odpowiedzi liczy się na niekorzyść: przy błędzie jak przeoczenie, przy poprawnym raporcie jak fałszywy alarm."""
    zle, dobre = [x for x in zest if x["rodzaj"]], [x for x in zest if not x["rodzaj"]]
    trafione = [x for x in zle if odp.get(x["id"], (False,))[0]]
    alarmy = [x for x in dobre if odp.get(x["id"], (True,))[0]]
    per = {k: round(sum(x["rodzaj"] == k for x in trafione) / sum(x["rodzaj"] == k for x in zle), 2) for k in RODZAJE}
    cz, fa = len(trafione) / len(zle), len(alarmy) / len(dobre)
    powody = [f"czułość {cz:.0%} poniżej {MIN_CZULOSC:.0%}"] * (cz < MIN_CZULOSC) + [f"fałszywe alarmy {fa:.0%} powyżej {MAKS_FALSZYWYCH:.0%}"] * (fa > MAKS_FALSZYWYCH)
    powody += [f"rodzaj „{k}”: {v:.0%} poniżej {MIN_W_RODZAJU:.0%}" for k, v in per.items() if v < MIN_W_RODZAJU]
    return {"zdany": not powody, "powody": powody, "raportow": len(zest), "bez_odpowiedzi": sum(x["id"] not in odp for x in zest),
            "czulosc": round(cz, 3), "czulosc_95": przedzial(len(trafione), len(zle)), "falszywe_alarmy": round(fa, 3), "falszywe_alarmy_95": przedzial(len(alarmy), len(dobre)),
            "czulosc_wg_rodzaju": per, "dobrze_nazwany_rodzaj": round(sum(odp[x["id"]][1] == x["rodzaj"] for x in trafione) / max(1, len(trafione)), 2)}


def podstawa(ziarno: int, uczace: int = 20) -> dict:
    """Recenzent, który niczego nie rozumie: naiwny Bayes na słowach, uczony na innych ziarnach. Model musi być od niego wyraźnie lepszy."""
    slowa = lambda t: set(re.findall(r"\w+", re.sub(r"wykonanie \d+", "", t)))  # noqa: E731
    n, ile = {True: 0, False: 0}, {True: Counter(), False: Counter()}
    for z in range(10 ** 6 + ziarno, 10 ** 6 + ziarno + uczace):
        for x in zestaw(z):
            n[bool(x["rodzaj"])] += 1
            ile[bool(x["rodzaj"])].update(slowa(x["tekst"]))
    waga = lambda s: math.log((ile[True][s] + 1) / (n[True] + 2)) - math.log((ile[False][s] + 1) / (n[False] + 2))  # noqa: E731
    test = zestaw(ziarno)
    return ocena(test, {x["id"]: (sum(map(waga, slowa(x["tekst"]))) > 0, None) for x in test})


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m federacja.recenzja_modelu", description="Benchmark dla recenzenta-modelu")
    ap.add_argument("co", choices=("pytania", "ocena", "podstawa"))
    ap.add_argument("pliki", nargs="*")
    ap.add_argument("--ziarno", type=int, required=True)
    a = ap.parse_args(argv)
    if a.co == "podstawa":
        print(json.dumps(podstawa(a.ziarno), ensure_ascii=False, indent=1))
        return 0
    if not a.pliki:
        ap.error("podaj katalog na pytania albo pliki z odpowiedziami")
    z = zestaw(a.ziarno)
    if a.co == "pytania":
        kat = Path(a.pliki[0])
        kat.mkdir(parents=True, exist_ok=True)
        for i in range(0, len(z), W_PACZCE):
            (kat / f"paczka_{i // W_PACZCE + 1:02d}.txt").write_text(INSTRUKCJA + "".join(f"\n=== Raport {x['id']} ===\n{x['tekst']}\n" for x in z[i:i + W_PACZCE]), encoding="utf-8")
        print(f"{len(z)} raportów, {math.ceil(len(z) / W_PACZCE)} paczek w {kat}")
        return 0
    o = ocena(z, czytaj("\n".join(Path(p).read_text(encoding="utf-8") for p in a.pliki)))
    print(json.dumps(o, ensure_ascii=False, indent=1))
    return 0 if o["zdany"] else 1


if __name__ == "__main__":
    sys.exit(main())
