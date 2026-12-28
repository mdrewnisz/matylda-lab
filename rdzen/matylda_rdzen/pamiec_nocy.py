"""Pamięć grafu między nocami (krok 2): kolejne noce tego samego świata w pięciu ramionach.

Z   zerowana, jak dziś: każda noc zaczyna z pustą pamięcią i jednym oknem obserwacji; wiedza po nocach = suma krawędzi wszystkich nocy
P   pamięć: graf, kontrprzykłady i obserwacje przechodzą na następną noc; sen pracuje na całości
O   obserwacje bez pamięci: jak Z, ale noc zaczyna się od tylu okien, ile tej nocy obejrzało P (te same okna)
C   pamięć bez snu: jak P, ale bez fazy snu; dzień proponuje także krawędzie o wsparciu 1, które w innych ramionach proponuje tylko sen
P1  jak P, ale z jednym oknem na noc (opisowo)

P − O mierzy samą pamięć, O − Z same dodatkowe obserwacje, P − C sam sen. Okna obserwacji nic nie kosztują; kosztem są wywołania
weryfikatora. P, O i C mają w każdej nocy najwyżej tyle wywołań, ile tej nocy zużyło Z, oraz najwyżej MAKS_OKIEN okien.
Pierwsza noc Z i P1 jest identyczna z `petla.uruchom(H, ziarno, "S", …)`. Moduł niczego nie zapisuje i nie jest podłączony do nocnego cyklu.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .fazy import MIN_SUPPORT, Dziennik, SenPelny, czuwanie, kandydaci_z_obserwacji
from .pamiec import Pamiec, Weryfikator
from .petla import ILE_INTUICJI, K_WINDOW, MAX_CYKLI, domyslna_intuicja
from .s1 import CEX, SLOWNIK
from .s1b import BUDZET_DNIA, BUDZET_SNU
from .swiat import TOP, zbuduj_swiat

RAMIONA = ("Z", "P", "O", "C", "P1")
NOCE = 7
MAKS_OKIEN = 20


def ziarno_okna(ziarno: int, noc: int, okno: int):
    """Pierwsze okno pierwszej nocy używa ziarna wprost (zgodność z `uruchom`), pozostałe osobnych strumieni."""
    return [ziarno] if noc == okno == 0 else [ziarno, 1000 + noc, okno]


def osiagalne(sw) -> int:
    """Liczba krawędzi TR, które rdzeń w ogóle może zgłosić. Krawędzi do ⊤ nie proponuje żadna faza, więc gdy żadne pojęcie nie jest
    równoważne ⊤ (wtedy ⊤ jest reprezentantem swojej klasy), nie da się ich zdobyć i nie mogą wchodzić do mianownika."""
    return sum(b != TOP for _, b in sw.TR)


@dataclass
class Noce:
    ramie: str
    krzywa: list = field(default_factory=list)          # (wywołania od pierwszej nocy, pokrycie TR sumy wiedzy, jw. podłożone)
    po_nocy: list = field(default_factory=list)
    pamiec: Pamiec | None = None                        # pamięć po ostatniej nocy
    wiedza: set = field(default_factory=set)            # krawędzie skontrowane we wszystkich nocach


def uruchom_noce(H: str, ziarno: int, ramie: str, budzety: list[int] | None = None, okna: list[int] | None = None, noce: int = NOCE,
                 rzad=3, slownik: str = SLOWNIK, cex_cap: int = CEX, intuicja=None, maks_okien: int = MAKS_OKIEN) -> Noce:
    """`budzety`: najwyższa liczba wywołań na noc (z ramienia Z), wymagana dla P, O i C. `okna`: liczba okien na noc (z ramienia P),
    wymagana tylko dla O. Limity rdzenia (dzień 300, sen 50 wywołań) obowiązują na każde okno."""
    if ramie not in RAMIONA:
        raise ValueError(ramie)
    if (budzety is not None) != (ramie in ("P", "O", "C")) or (okna is not None) != (ramie == "O"):
        raise ValueError(f"ramię {ramie}: budżety podaje się tylko dla P, O i C, a liczbę okien tylko dla O")
    sw = zbuduj_swiat(H, rzad, slownik)
    intuicja = intuicja or domyslna_intuicja(rzad)
    w = Noce(ramie)
    wer, p = Weryfikator(sw, cex_cap=cex_cap), None
    pokrycie = lambda e: sw.pokrycie(w.wiedza | e)  # noqa: E731
    wsparcie = 1 if ramie == "C" else MIN_SUPPORT

    def patrz(p, noc, nr):
        """Kolejne okno obserwacji trafia do pamięci; zwraca strumień losowy tego okna."""
        rng = np.random.default_rng(ziarno_okna(ziarno, noc, nr))
        znane = set(p.obserwacje)
        p.obserwacje.extend(m for m in map(int, rng.choice(sw.world, size=min(K_WINDOW, len(sw.world)), replace=False)) if m not in znane)
        return rng

    for n in range(noce):
        przed_noca, okien, pula1 = wer.wywolania, 0, None
        koniec = przed_noca + budzety[n] if budzety else None
        do = lambda b, koniec=koniec: b if koniec is None else min(b, koniec)  # noqa: E731
        naraz = okna[n] if okna else 1                      # O ogląda wszystkie okna przed pracą, pozostałe po jednym
        if p is None or ramie in ("Z", "O"):
            p = Pamiec(names=list(sw.names), concepts=sw.concepts)
        while okien < (maks_okien if ramie in ("P", "C") else naraz) and (koniec is None or wer.wywolania < koniec):
            pierwsze = okien
            rng = [patrz(p, n, okien + i) for i in range(naraz)][0]
            okien += naraz
            dz = Dziennik(krzywa=w.krzywa)
            czuwanie(p, wer, kandydaci_z_obserwacji(p, p.obserwacje, rng, "okno", min_support=wsparcie),
                     do(wer.wywolania + BUDZET_DNIA * naraz), pokrycie, dz)
            if ramie == "C":
                continue
            d1 = wer.wywolania
            sen, rng_sen = SenPelny(), np.random.default_rng([*ziarno_okna(ziarno, n, pierwsze), 1])
            for _ in range(MAX_CYKLI):
                if wer.wywolania >= do(d1 + BUDZET_SNU * naraz):
                    break
                przed = wer.wywolania
                kandydaci = sen(p, rng_sen, intuicja, ILE_INTUICJI)
                assert wer.wywolania == przed, "sen nie może wywoływać weryfikatora"
                pula1 = len(sen.ostatnia_pula) if pula1 is None else pula1
                if not kandydaci:
                    break
                czuwanie(p, wer, kandydaci, do(d1 + BUDZET_SNU * naraz), pokrycie, dz)
        w.wiedza |= p.prawdziwe
        w.po_nocy.append({"wywolania": wer.wywolania, "zuzyte": wer.wywolania - przed_noca, "pokrycie": sw.pokrycie(w.wiedza)[0],
                          "okna": okien, "pula_snu1": pula1, "obserwacje": len(p.obserwacje), "kontrprzyklady": len(p.kontrprzyklady)})
    w.pamiec = p
    return w


def wszystkie_ramiona(H: str, ziarno: int, **kw) -> dict[str, Noce]:
    """Pięć ramion dla jednego ziarna; budżety nocy są brane z ramienia Z, a liczba okien ramienia O z ramienia P."""
    z = uruchom_noce(H, ziarno, "Z", **kw)
    b = [x["zuzyte"] for x in z.po_nocy]
    p = uruchom_noce(H, ziarno, "P", b, **kw)
    return {"Z": z, "P": p, "O": uruchom_noce(H, ziarno, "O", b, [x["okna"] for x in p.po_nocy], **kw),
            "C": uruchom_noce(H, ziarno, "C", b, **kw), "P1": uruchom_noce(H, ziarno, "P1", **kw)}
