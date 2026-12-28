"""Eksperyment C5 na prawdziwej federacji w piaskownicy: ta sama praca, dwa sposoby podziału puli rundy.

    python -m federacja.eksperyment_c5 przebieg PLIK.jsonl ZIARNO [ZIARNO …]     # oba ramiona dla każdego ziarna; gotowe pomija
    python -m federacja.eksperyment_c5 analiza PLIK.jsonl

Trzy programy próbne dostają prawdziwe tezy i prawdziwych wykonawców. „zastoj” szybko wyczerpuje kolejkę i liczy stare tezy od nowa,
„glodny” ma pracy więcej niż czasu, „odkrywca” dostaje nową partię dopiero w losowej rundzie. Ramiona różnią się tylko regułą podziału.
Miary i progi: `docs/PREREJESTRACJA_C5.md`. Ziarna właściwe ruszają tylko na kodzie o skrótach zapisanych w prerejestracji; każde inne to pilot.
"""
from __future__ import annotations

import hashlib
import json
import random
import re
import sys
import tempfile
from pathlib import Path
from statistics import mean

from kot import algebra

from .proba import manifest_probny
from .rada import TU, Federacja
from .symulacja_c5 import p_znakow

RUNDY, LIMIT_ZADANIA = 8, 1.0
LIMITY = {"runda_compute": 12, "compute_na_runde": 9.6, "budzet": 40}  # te same proporcje co w karcie: 1200/300/120/500 na 8 rund
PROG_ZYSKU, ALFA, TOLERANCJA_ZUZYCIA = 0.10, 0.05, 0.05
REAKCJA = 0.75                                                         # reakcja na zastój = przydział najwyżej 3/4 równej części


WLASCIWE = range(1000, 1012)


def zmienione(tu: Path = TU) -> list[str]:
    """Pliki, których skrót różni się od zapisanego w prerejestracji. Brak tabeli skrótów = prerejestracja niezamrożona."""
    t = re.findall(r"^\| `([\w./]+)` \| `([0-9a-f]{64})` \|$", (tu / "docs" / "PREREJESTRACJA_C5.md").read_text(encoding="utf-8"), re.M)
    return [n for n, s in t if hashlib.sha256((tu / n).read_bytes()).hexdigest() != s] if t else ["prerejestracja niezamrożona"]


def karta(plik: Path) -> Path:
    k = json.loads((TU / "karta.json").read_text(encoding="utf-8"))
    k["nazwa"] = "Karta eksperymentu C5"
    k["stan_zatwierdzenia"] = "tylko eksperyment w piaskownicy"
    k["limity"]["federacja"]["runda_compute"] = LIMITY["runda_compute"]
    k["limity"]["program"].update(compute_na_runde=LIMITY["compute_na_runde"], zadania_na_runde=200)
    k["limity"]["rundy_bez_postepu"] = RUNDY + 1                       # zastój ma zauważyć portfel, a nie zwykła pauza rady
    plik.write_text(json.dumps(k, ensure_ascii=False, indent=1), encoding="utf-8")
    return plik


def zadania(ziarno: int) -> dict:
    """Rozłączne kolejki tez, takie same w obu ramionach. Tezy puste w rzędzie 3 odpadają: nic by nie ustalały."""
    r = random.Random(f"c5-{ziarno}")
    P = sorted(set(algebra.POJECIA) - {"łączna", "⊤"})
    tezy = [f"{a} ⇒ {b}" for a in P for b in P if a != b and algebra.werdykt("3", a, b) != algebra.PUSTO]
    r.shuffle(tezy)
    bierz = lambda n: [tezy.pop() for _ in range(n)]                   # noqa: E731
    od = r.randint(3, 5)
    return {"zastoj": {"1": bierz(r.randint(8, 16))}, "glodny": {"1": bierz(100)}, "odkrywca": {"1": bierz(4), str(od): bierz(100)}}


def przebieg(ziarno: int, regula: str) -> dict:
    with tempfile.TemporaryDirectory(dir="/var/tmp") as t:
        kolejki = zadania(ziarno)
        with Federacja(Path(t) / "stan", karta=karta(Path(t) / "karta.json"), portfel=regula) as f:
            for p, partie in kolejki.items():
                if not f.zarejestruj(manifest_probny(p, {"tryb": "kolejka", "partie": partie, "limit": LIMIT_ZADANIA},
                                                     budget={"compute": LIMITY["budzet"], "tokens": 0, "agent_limit": 2})):
                    raise RuntimeError(f"{p} niezarejestrowany")
            wet = sum(len(f.runda()["patrol"]["weta"]) for _ in range(RUNDY))
            return {"ziarno": ziarno, "ramie": regula, **miary(f.audyt.wpisy, f.indeks()["twierdzenia"], kolejki), "wet": wet}


def miary(audyt: list[dict], twierdzenia: list[dict], kolejki: dict) -> dict:
    """Wszystko z audytu i indeksu. Teza liczy się raz w całej federacji i tylko po kocie (CORROBORATED) albo po obaleniu."""
    wartosc = len({x["claim"] for x in twierdzenia if x["status"] in ("CORROBORATED", "FALSIFIED")})
    zuz = sum(x["dane"]["compute"] for x in audyt if x["typ"] == "wykonanie")
    podzialy = [x["dane"]["podzial"] for x in audyt if x["typ"] == "przydzial"]
    postep = {(x["dane"]["program"], x["dane"]["runda"]): x["dane"]["postep"] for x in audyt if x["typ"] == "rozliczenie"}
    od = {p: [int(k) for k in q] for p, q in kolejki.items()}
    zle = zmian = 0
    przes = 0.0
    for nr, (a, b) in enumerate(zip(podzialy, podzialy[1:]), 2):
        roz = {p: b.get(p, 0) - a.get(p, 0) for p in {*a, *b}}
        if any(abs(v) > 0.1 for v in roz.values()):
            zmian, przes = zmian + 1, przes + sum(max(v, 0) for v in roz.values())
            pracuje = {p: postep.get((p, nr), 0) > 0 for p in roz}     # zły ruch: zabrano programowi, który w tej rundzie coś ustalił, a dano temu, który nic
            zle += any(roz[x] > 0.1 and roz[y] < -0.1 and not pracuje[x] and pracuje[y] for x in roz for y in roz)
    rund = len(podzialy)
    bez = next((n for n in range(1, rund + 1) if not any(postep.get(("zastoj", m), 0) for m in range(n, rund + 1))), None)
    rowny = LIMITY["runda_compute"] / len(kolejki)
    reakcja = next((n - bez for n in range(bez, rund + 1) if podzialy[n - 1].get("zastoj", 0) <= REAKCJA * rowny), None) if bez else None
    return {"wartosc": wartosc, "zuzycie_s": round(zuz, 2), "na_sekunde": round(wartosc / zuz, 4) if zuz else 0.0, "zmian": zmian, "przesuniete_s": round(przes, 1), "zlych_zmian": zle,
            "zastoj_od_rundy": bez, "reakcja_na_zastoj_rund": reakcja, "nowa_partia_od": max(od["odkrywca"]), "podzialy": podzialy}


def analiza(w: list[dict]) -> dict:
    """Reguła rozstrzygania z prerejestracji. Zwraca też miary drugorzędne, które o werdykcie nie decydują."""
    po = {(x["ziarno"], x["ramie"]): x for x in w}
    pary = [(po[z, "rowno"], po[z, "wedlug_wynikow"]) for z in sorted({x["ziarno"] for x in w}) if (z, "rowno") in po and (z, "wedlug_wynikow") in po]
    if not pary:
        return {"werdykt": "BRAK DANYCH", "par": 0}
    sr = lambda i, k: mean(p[i][k] for p in pary)                      # noqa: E731
    zysk = sr(1, "na_sekunde") / sr(0, "na_sekunde") - 1
    p = p_znakow([b["na_sekunde"] - a["na_sekunde"] for a, b in pary])
    odchyl = sr(1, "zuzycie_s") / sr(0, "zuzycie_s") - 1
    if any(x["wet"] for q in pary for x in q):
        werdykt = "NIEWAŻNY: weto kota"
    elif abs(odchyl) > TOLERANCJA_ZUZYCIA:
        werdykt = "NIEROZSTRZYGNIĘTY: budżety nieporównywalne"
    elif p < ALFA and zysk >= PROG_ZYSKU:
        werdykt = "ADAPTACYJNA LEPSZA w tym układzie"
    elif p < ALFA:
        werdykt = "RÓŻNICA PONIŻEJ PROGU"
    elif p_znakow([a["na_sekunde"] - b["na_sekunde"] for a, b in pary]) < ALFA:
        werdykt = "ADAPTACYJNA GORSZA w tym układzie"
    else:
        werdykt = "BEZ ROZSTRZYGNIĘCIA"
    reak = [q[1]["reakcja_na_zastoj_rund"] for q in pary]
    return {"werdykt": werdykt, "par": len(pary), "zysk_na_sekunde": round(zysk, 3), "p_znakow": round(p, 4), "roznica_zuzycia": round(odchyl, 3),
            "wartosc": [round(sr(0, "wartosc"), 1), round(sr(1, "wartosc"), 1)], "zlych_zmian_na_przebieg": round(sr(1, "zlych_zmian"), 2),
            "przesuniete_s_na_przebieg": round(sr(1, "przesuniete_s"), 1), "reakcja_na_zastoj_rund": reak}


def main(argv=None) -> int:
    tryb, plik, *ziarna = argv or sys.argv[1:]
    plik = Path(plik)
    w = [json.loads(x) for x in plik.read_text(encoding="utf-8").splitlines()] if plik.exists() else []
    if tryb == "przebieg":
        if set(map(int, ziarna)) & set(WLASCIWE) and (z := zmienione()):
            print(f"STOP, kod inny niż zamrożony: {z}")
            return 1
        for z in map(int, ziarna):
            for r in ("rowno", "wedlug_wynikow") if z % 2 else ("wedlug_wynikow", "rowno"):
                if not any((x["ziarno"], x["ramie"]) == (z, r) for x in w):
                    x = przebieg(z, r)
                    with plik.open("a", encoding="utf-8") as f:
                        f.write(json.dumps(x, ensure_ascii=False) + "\n")
                    print(f"ziarno {z}, {r}: gotowe" if z in WLASCIWE else json.dumps(x, ensure_ascii=False), flush=True)        # bez podglądu wyników
        return 0
    print(json.dumps(analiza(w), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
