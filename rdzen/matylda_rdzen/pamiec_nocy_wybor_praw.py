"""Wybór i kwalifikacja praw dla testu pamięci między nocami (PREREJESTRACJA_PAMIEC_NOCY.md).

Krok 1: klasa większych termów (losuj_prawa_duze), rząd 3, generator ziarno 10303 (jedyne użyte), |W_H| ≥ 20, |TR| ≥ 15,
  Jaccard < 0,5 (świat i transpozycja) z każdym zużytym światem i bez zawierania świata prawa testowanego.
  Lista zakazana = lista PRAWDZIWOSC4 + 40 jej kandydatów.
Krok 2 (kwalifikacja przed zamrożeniem, ziarna 5300–5309, TYLKO pierwsza noc ramienia Z, więc bez wiedzy o ramionach z pamięcią):
  prawo wchodzi ⇔ jedna noc odkrywa średnio ≤ 75% osiągalnych krawędzi TR (pamiec_nocy.osiagalne) ORAZ niepusta pula 1. snu w ≥ 90% ziaren.
  Pominięte są prawa SPALONE: na nich recenzja przed zamrożeniem uruchamiała ramiona z pamięcią.
Pierwsze 15 zakwalifikowanych w kolejności generatora: 10 do analizy + 5 rezerw.
    python -m matylda_rdzen.pamiec_nocy_wybor_praw   → wyniki/pamiec_nocy_prawa.json
"""
import json
import os
from multiprocessing import Pool

import numpy as np

from .pamiec_nocy import osiagalne, uruchom_noce
from .prawa_losowe import maska_prawa
from .prawdziwosc4_wybor_praw import lista_zakazana
from .przyrost_wybor_praw import losuj_prawa_duze
from .s1 import ROOT, SLOWNIK
from .swiat import ALL, T, zbuduj_swiat

ZIARNO = 10303
SEEDS_KWAL = range(5300, 5310)
MAKS_POKRYCIE = 0.75
MIN_PULA = 0.9
LICZBA = 15
MAKS_KANDYDATOW = 80
SPALONE = ("L:((y*(z*(y*z)))*z)=(z*(y*z))", "L:(((x*x)*y)*y)=(y*((y*z)*y))", "L:(z*(y*z))=(z*((x*y)*(y*z)))", "L:((y*z)*(y*(y*y)))=((y*y)*y)",
           "L:((x*z)*(z*y))=((y*x)*(z*y))", "L:(z*(((x*z)*z)*x))=(z*z)", "L:(((y*y)*(y*y))*x)=(x*x)")
_POT = 3 ** np.arange(9)
_KODY = (T.reshape(len(T), -1) * _POT).sum(1)
_TRANSP = np.argsort(_KODY)[np.searchsorted(np.sort(_KODY), (np.transpose(T, (0, 2, 1)).reshape(len(T), -1) * _POT).sum(1))]


def maska(H):
    return np.logical_and.reduce([maska_prawa(c, T) if c.startswith("L:") else ALL[c] for c in H.split(" ∧ ")])


def kandydaci():
    spent, testowane = lista_zakazana()
    p4 = json.loads((ROOT / "wyniki" / "prawdziwosc4_prawa.json").read_text(encoding="utf-8"))
    spent = list(dict.fromkeys(spent + [k["H"] for k in p4["kandydaci"]]))
    testowane = testowane | {x[0] for x in p4["prawa"]}
    pary = [(H, m) for H in spent if (m := maska(H)).any()]
    R = np.stack([m for _, m in pary])
    test = np.array([H in testowane for H, _ in pary])
    out, lic = [], {}

    def odrzuc(powod):
        lic[powod] = lic.get(powod, 0) + 1

    for H in losuj_prawa_duze(40000, ZIARNO):
        if len(out) >= MAKS_KANDYDATOW:
            break
        if H in spent:
            odrzuc("na_liscie")
            continue
        a = maska(H)
        if a.sum() < 20:
            odrzuc("rozmiar")
            continue
        jmax, zly, nR = 0.0, False, R.sum(1)
        for x in (a, a[_TRANSP]):
            inter = (R & x).sum(1)
            j = inter / (nR + x.sum() - inter)
            jmax = max(jmax, float(j.max()))
            zly |= bool((j >= 0.5).any() or (test & (inter == nR)).any())
        if zly:
            odrzuc("jaccard_lub_nadzbior")
            continue
        tr = len(zbuduj_swiat(H, 3, SLOWNIK).TR)
        if tr < 15:
            odrzuc("rozmiar_TR")
            continue
        out.append((H, int(a.sum()), tr, round(jmax, 3)))
        R, test = np.vstack([R, a[None]]), np.append(test, False)
    return out, lic, len(spent)


def kwalifikacja(H):
    cel = osiagalne(zbuduj_swiat(H, 3, SLOWNIK))
    n = [uruchom_noce(H, s, "Z", noce=1).po_nocy[0] for s in SEEDS_KWAL]
    return float(np.mean([x["pokrycie"] for x in n]) / cel), cel, float(np.mean([bool(x["pula_snu1"]) for x in n]))


def main():
    kand, lic, nz = kandydaci()
    with Pool(os.cpu_count()) as p:
        kw = p.map(kwalifikacja, [k[0] for k in kand], chunksize=1)
    tabela = [dict(H=k[0], magmy=k[1], TR=k[2], jaccard=k[3], osiagalne=cel, pokrycie_1_nocy=round(c, 4), pula_snu1=q,
                   wazne=c <= MAKS_POKRYCIE and q >= MIN_PULA and k[0] not in SPALONE) for k, (c, cel, q) in zip(kand, kw)]
    return {"ziarno": ZIARNO, "rzad": 3, "ziarna_kwalifikacji": [SEEDS_KWAL.start, SEEDS_KWAL.stop - 1],
            "prawa": [t["H"] for t in tabela if t["wazne"]][:LICZBA], "kandydaci": tabela, "odrzucenia": lic, "n_zakazanych": nz}


if __name__ == "__main__":
    w = main()
    (ROOT / "wyniki" / "pamiec_nocy_prawa.json").write_text(json.dumps(w, ensure_ascii=False, indent=1), encoding="utf-8")
    print(w["odrzucenia"], w["n_zakazanych"], sum(t["wazne"] for t in w["kandydaci"]), "z", len(w["kandydaci"]), "zakwalifikowanych")
    for t in w["kandydaci"]:
        if t["wazne"]:
            print(t)
