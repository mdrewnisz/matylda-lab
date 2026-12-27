"""Wykonawca: tezy o półgrupach i grupach na pełnych listach z `matylda_rdzen.nowosci_swiaty` (z dokładnością do izomorfizmu).

Tryby: `odkryj` (szuka zależności między cechami w rzędach 1–3), `cechy` (sprawdza je w podanych zakresach),
`pojecia` (odpowiada na pytania zapisane słownikiem rdzenia).
"""
from __future__ import annotations

import re
from itertools import combinations

ZAKRES = re.compile(r"S[1-5]|G(?:[1-9]|1[0-5])")
CECHY = ("przemienna", "pasmo", "ma_jedynke", "ma_zero", "lewo_skracalna", "prawo_skracalna", "jest_grupa", "regularna", "odwrotna",
         "nilpotentna_z_zerem", "monogeniczna")


def _obiekty(z: str):
    if not ZAKRES.fullmatch(z):
        raise ValueError(f"nieznany zakres {z}")
    from matylda_rdzen.nowosci_swiaty import obiekty
    return obiekty("polgrupa" if z[0] == "S" else "grupa", int(z[1:]))


def _werdykt(teza, zakresy, maska) -> dict:
    if "·" in teza:                                                   # lista jest z dokładnością do numeracji, a literał od niej zależy
        raise ValueError("tezy o konkretnych elementach nie da się sprawdzić na liście z dokładnością do izomorfizmu")
    a, b = teza.split(" ⇒ ")
    modele, kontr = {}, None
    for z in zakresy:
        ob = _obiekty(z)
        A = [all(m) for m in zip(*(maska(z, p) for p in a.split(" ∧ ")))]
        B = maska(z, b)
        modele[z] = sum(A)
        zly = next((i for i in range(len(ob)) if A[i] and not B[i]), None)
        if zly is not None and kontr is None:
            kontr = {"tablica": ob[zly].m.tolist(), "zakres": z}
    w = {"teza": teza, "zakres": list(zakresy), "modele": modele}
    if kontr:
        return {**w, "werdykt": "OBALONA", "kontrprzyklad": kontr}
    return {**w, "werdykt": "NIEOBALONA_W_ZAKRESIE" if any(modele.values()) else "PUSTO_SPELNIONA"}


def _odkryj() -> list[dict]:
    """Zależności „A ⇒ B” i „A ∧ B ⇒ C” prawdziwe w rzędach 1–3, z co najmniej 3 modelami i bez zbędnej przesłanki."""
    ob = [o for n in (1, 2, 3) for o in _obiekty(f"S{n}")]
    M = {c: frozenset(i for i, o in enumerate(ob) if o[c]) for c in CECHY}
    out, proste = [], set()
    for k in (1, 2):
        for prz in combinations(CECHY, k):
            A = frozenset.intersection(*(M[p] for p in prz))
            if len(A) < 3 or (k == 2 and any(A == M[p] for p in prz)):
                continue
            for c in CECHY:
                if c in prz or not A <= M[c] or any((p, c) in proste for p in prz):
                    continue
                if k == 1:
                    proste.add((prz[0], c))
                out.append({"teza": f"{' ∧ '.join(prz)} ⇒ {c}", "zakres": ["S1", "S2", "S3"], "modele": {"S1-3": len(A)}, "werdykt": "NIEOBALONA_W_ZAKRESIE"})
    return out


def wykonaj(wejscie: dict, katalog: str) -> dict:
    if wejscie["tryb"] == "odkryj":
        return {"werdykty": _odkryj()}
    pamiec = {}
    if wejscie["tryb"] == "cechy":
        def maska(z, p):
            if (z, p) not in pamiec:
                pamiec[z, p] = [bool(o[p]) for o in _obiekty(z)]
            return pamiec[z, p]
    else:
        import numpy as np
        from matylda_rdzen.swiat import pojecia

        def maska(z, p):
            if z not in pamiec:
                pamiec[z] = pojecia(np.array([o.m for o in _obiekty(z)]))
            return pamiec[z][p].tolist()
    return {"werdykty": [_werdykt(t, wejscie["zakresy"], maska) for t in wejscie["tezy"]]}


ZALOZENIA = ["działanie jest łączne", "listy półgrup i grup są pełne (liczności zgodne z OEIS)"]
