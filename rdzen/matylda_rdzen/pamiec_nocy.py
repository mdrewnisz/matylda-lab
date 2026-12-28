"""Pamięć grafu między nocami (krok 2): kolejne noce tego samego świata w czterech ramionach.

Z   zerowana: jak dziś. Każda noc zaczyna z pustą pamięcią grafu; wiedza po nocach = suma krawędzi ze wszystkich nocy
P   pamięć: graf, kontrprzykłady i obserwacje przechodzą na następną noc, a sen pracuje na całości
C   jak P, ale bez fazy snu; oddziela zysk z samej pamięci od zysku ze snu na pamięci
P1  jak P, ale tylko jedno okno obserwacji na noc, czyli przeniesienie pamięci bez zmiany rytmu nocy (opisowo)

Równy budżet: ramiona P i C dostają każdej nocy dokładnie tyle wywołań weryfikatora, ile tej nocy zużyło Z. Pamięć oszczędza
wywołania (znane krawędzie są za darmo), a zaoszczędzone P i C wydają na dalsze okna obserwacji tej samej nocy (najwyżej MAKS_OKIEN).
Pierwsze okno nocy jest wspólne dla ramion. Pierwsza noc Z i P1 jest identyczna z `petla.uruchom(H, ziarno, "S", …)`.
Moduł niczego nie zapisuje i nie jest podłączony do nocnego cyklu.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .fazy import Dziennik, SenPelny, czuwanie, kandydaci_z_obserwacji
from .pamiec import Pamiec, Weryfikator
from .petla import ILE_INTUICJI, K_WINDOW, MAX_CYKLI, domyslna_intuicja
from .s1 import CEX, SLOWNIK
from .s1b import BUDZET_DNIA, BUDZET_SNU
from .swiat import zbuduj_swiat

RAMIONA = ("Z", "P", "C", "P1")
NOCE = 7
MAKS_OKIEN = 20


def ziarno_okna(ziarno: int, noc: int, okno: int):
    """Pierwsze okno pierwszej nocy używa ziarna wprost (zgodność z `uruchom`), pozostałe osobnych strumieni."""
    return [ziarno] if noc == okno == 0 else [ziarno, 1000 + noc, okno]


@dataclass
class Noce:
    ramie: str
    krzywa: list = field(default_factory=list)          # (wywołania od pierwszej nocy, pokrycie TR sumy wiedzy, jw. podłożone)
    po_nocy: list = field(default_factory=list)
    koniec_dnia1: int = 0
    pamiec: Pamiec | None = None                        # pamięć po ostatniej nocy
    wiedza: set = field(default_factory=set)            # krawędzie skontrowane we wszystkich nocach


def uruchom_noce(H: str, ziarno: int, ramie: str, budzety: list[int] | None = None, noce: int = NOCE, rzad=3,
                 slownik: str = SLOWNIK, cex_cap: int = CEX, intuicja=None, maks_okien: int = MAKS_OKIEN) -> Noce:
    """`budzety`: liczba wywołań na noc; wymagana dla P i C (z ramienia Z), zabroniona dla Z i P1 (te robią jedno okno na noc)."""
    if ramie not in RAMIONA:
        raise ValueError(ramie)
    if (budzety is not None) != (ramie in ("P", "C")):
        raise ValueError(f"ramię {ramie}: budżety nocy podaje się tylko dla P i C")
    sw = zbuduj_swiat(H, rzad, slownik)
    intuicja = intuicja or domyslna_intuicja(rzad)
    w = Noce(ramie)
    wer, p = Weryfikator(sw, cex_cap=cex_cap), None
    for n in range(noce):
        przed_noca, okien, pula1 = wer.wywolania, 0, None
        koniec = przed_noca + budzety[n] if budzety else None
        if p is None or ramie == "Z":
            p = Pamiec(names=list(sw.names), concepts=sw.concepts)
        while okien < (maks_okien if budzety else 1) and (koniec is None or wer.wywolania < koniec):
            zn = ziarno_okna(ziarno, n, okien)
            rng = np.random.default_rng(zn)
            okno = [int(x) for x in rng.choice(sw.world, size=min(K_WINDOW, len(sw.world)), replace=False)]
            okien += 1
            znane = set(p.obserwacje)
            p.obserwacje.extend(m for m in okno if m not in znane)
            pokrycie = lambda e: sw.pokrycie(w.wiedza | e)  # noqa: E731
            dz = Dziennik(krzywa=w.krzywa)
            do = lambda b: b if koniec is None else min(b, koniec)  # noqa: E731
            # dzień: kandydaci z wszystkiego, co badacz pamięta (w ramieniu Z to tylko okno tej nocy)
            czuwanie(p, wer, kandydaci_z_obserwacji(p, p.obserwacje, rng, "okno"), do(wer.wywolania + BUDZET_DNIA), pokrycie, dz)
            d1 = wer.wywolania
            if n == 0 and okien == 1:
                w.koniec_dnia1 = d1
            if ramie == "C":
                continue
            sen, rng_sen = SenPelny(), np.random.default_rng([*zn, 1])
            for _ in range(MAX_CYKLI):
                if wer.wywolania >= do(d1 + BUDZET_SNU):
                    break
                przed = wer.wywolania
                kandydaci = sen(p, rng_sen, intuicja, ILE_INTUICJI)
                assert wer.wywolania == przed, "sen nie może wywoływać weryfikatora"
                pula1 = len(sen.ostatnia_pula) if pula1 is None else pula1
                if not kandydaci:
                    break
                czuwanie(p, wer, kandydaci, do(d1 + BUDZET_SNU), pokrycie, dz)
        w.wiedza |= p.prawdziwe
        w.po_nocy.append({"wywolania": wer.wywolania, "zuzyte": wer.wywolania - przed_noca, "pokrycie": sw.pokrycie(w.wiedza)[0],
                          "okna": okien, "pula_snu1": pula1, "obserwacje": len(p.obserwacje), "kontrprzyklady": len(p.kontrprzyklady)})
    w.pamiec = p
    return w


def wszystkie_ramiona(H: str, ziarno: int, **kw) -> dict[str, Noce]:
    """Cztery ramiona dla jednego ziarna; budżety nocy P i C są brane z ramienia Z."""
    z = uruchom_noce(H, ziarno, "Z", **kw)
    b = [x["zuzyte"] for x in z.po_nocy]
    return {"Z": z, "P": uruchom_noce(H, ziarno, "P", b, **kw), "C": uruchom_noce(H, ziarno, "C", b, **kw),
            "P1": uruchom_noce(H, ziarno, "P1", **kw)}
