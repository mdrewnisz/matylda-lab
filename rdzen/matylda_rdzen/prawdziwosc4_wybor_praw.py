"""Wybór i KWALIFIKACJA praw walidacyjnych dla testu odsiewu fałszu w rzędzie 4 na U4S (PREREJESTRACJA_PRAWDZIWOSC4.md).

Krok 1: klasa większych termów (przyrost_wybor_praw.losuj_prawa_duze), generator ziarno 10202 (jedyne użyte),
  |W_H| ≥ 20 i |TR| ≥ 15 w U4S; Jaccard < 0,5 (świat i transpozycja) z każdym zużytym światem w U4S
  i bez zawierania świata prawa testowanego; lista zakazana = lista PRAWDZIWOSC_MALE + jej prawa walidacyjne i diagnostyczne (10101)
  + światy dev tego testu (heur4_dev.swiaty_dev(12), już w liście jako swiaty_dev(120)).
Krok 2 (kwalifikacja przed zamrożeniem, ziarna 5190–5199, ramię BAZA heur_przyrostu, protokół S-1b):
  ważne ⇔ niepusta pula 1. snu w ≥ 90% ziaren ORAZ mediana wywołań snu ≥ 10. Kwalifikacja nie patrzy na prz_sym ani na wyrocznię.
Pierwsze 12 zakwalifikowanych w kolejności generatora: 10 do analizy + 2 rezerwy.
    PYTHONPATH=. python -m matylda_rdzen.prawdziwosc4_wybor_praw   → wyniki/prawdziwosc4_prawa.json
"""
import json
from multiprocessing import Pool

import numpy as np

from .heurystyki_przyrostu import HeurystykaPrzyrostu
from .petla import uruchom
from .przyrost_wybor_praw import losuj_prawa_duze
from .s1 import CEX, ROOT, SLOWNIK
from .s1b import BUDZET_DNIA, BUDZET_SNU, PROG_WAZNOSCI
from .swiat import _pojecia_u4s, _tablice, zbuduj_swiat

RZAD = "4S"
ZIARNO = 10202
SEEDS_KWAL = range(5190, 5200)
MIN_SNU = 10
LICZBA = 12
MAKS_KANDYDATOW = 40


def maska(H):
    from .prawa_losowe import maska_prawa
    allc, _ = _pojecia_u4s()
    czesci = H.split(" ∧ ")
    U = _tablice(RZAD)
    def lp(c):                                   # porcjami: maska_prawa trzyma |U| × n^zmiennych indeksów
        return np.concatenate([maska_prawa(c, U[i:i + 10000]) for i in range(0, len(U), 10000)])
    return np.logical_and.reduce([lp(c) if c.startswith("L:") else allc[c] for c in czesci])


@__import__("functools").lru_cache(maxsize=None)
def _transpozycja():
    from . import uniwersum4s as u4s
    U = u4s.wczytaj()
    k = u4s.kody(U)
    order = np.argsort(k)
    kt = u4s.kody(np.ascontiguousarray(np.transpose(U, (0, 2, 1))))
    pos = np.searchsorted(k, kt, sorter=order)
    pos = np.minimum(pos, len(k) - 1)
    idx = order[pos]
    return np.where(k[idx] == kt, idx, -1)          # -1: transpozycja spoza U4S


def zbiory(H):
    """Maski boolowskie (świat, transpozycja świata) w U4S."""
    m = maska(H)
    t = _transpozycja()[np.nonzero(m)[0]]
    mt = np.zeros_like(m)
    mt[t[t >= 0]] = True
    return m, mt


def lista_zakazana():
    from . import prawdziwosc_male_wybor_praw as pm   # lista bazowa jak w PRAWDZIWOSC_MALE (odtworzona jawnie niżej)
    from .heur4_dev import swiaty_dev
    from .heur4_walidacja import PRAWA as PRAWA_HEUR4
    from .lmm_trening import _L, _S
    from .prawdziwosc_dev import swiaty_dev as swiaty_dev_prawdziwosc
    from .przyrost_dev import swiaty_dev3
    from .przyrost_walidacja import PRAWA as PRAWA_PRZYROST
    from .s1 import PRAWA_MOCY
    from .swiat import PRAWA_S0
    W = lambda f: json.loads((ROOT / "wyniki" / f).read_text(encoding="utf-8"))  # noqa: E731
    pilot = [H for H, _ in W("przyrost_pilot_prawa.json")]
    r3 = W("rozmiar3_prawa.json")["prawa"]
    PRAWA_R3 = [x[0] for g in ("male", "duze") for x in r3[g]]
    dev = swiaty_dev_prawdziwosc(24, 0) + swiaty_dev_prawdziwosc(24, 12)
    L3 = [H for H, *_ in json.load(open(ROOT / "dane" / "swiaty_v3.json"))]
    dodatkowe = pm._dodatkowe()
    male = [x[0] for x in W("prawdziwosc_male_prawa.json")["prawa"]["male"]]
    diag = [x[0] for v in W("prawdziwosc_male_recenzja_po_prawa10101.json").values() for x in v]
    spent = list(dict.fromkeys(list(PRAWA_S0) + list(PRAWA_MOCY) + _L + _S + L3 + swiaty_dev(120) + list(PRAWA_HEUR4)
                               + swiaty_dev3(40) + list(PRAWA_PRZYROST) + pilot + PRAWA_R3 + dev + dodatkowe + male + diag))
    testowane = set(PRAWA_S0) | set(PRAWA_MOCY) | set(PRAWA_HEUR4) | set(PRAWA_PRZYROST) | set(PRAWA_R3) | set(dodatkowe) | set(male)
    return spent, testowane


def kandydaci():
    spent, testowane = lista_zakazana()
    nazwy, maski = [], []
    for H in spent:
        a, _ = zbiory(H)
        if a.any():
            nazwy.append(H)
            maski.append(a)
    R = np.stack(maski)
    nR = R.sum(1)
    test = np.array([H in testowane for H in nazwy])
    out, lic = [], {}
    for H in losuj_prawa_duze(40000, ZIARNO):
        if len(out) >= MAKS_KANDYDATOW:
            break
        if H in spent:
            lic["na_liscie"] = lic.get("na_liscie", 0) + 1
            continue
        a, at = zbiory(H)
        if a.sum() < 20:
            lic["rozmiar"] = lic.get("rozmiar", 0) + 1
            continue
        jmax, zly = 0.0, False
        for x in (a, at):
            if not x.any():
                continue
            inter = (R & x).sum(1)
            j = inter / (nR + x.sum() - inter)
            jmax = max(jmax, float(j.max()))
            if (j >= 0.5).any() or (test & (inter == nR)).any():     # Jaccard ≥ 0,5 albo zawiera świat prawa testowanego
                zly = True
        if zly:
            lic["jaccard_lub_nadzbior"] = lic.get("jaccard_lub_nadzbior", 0) + 1
            continue
        sw = zbuduj_swiat(H, RZAD, SLOWNIK)
        if len(sw.TR) < 15:
            lic["rozmiar_TR"] = lic.get("rozmiar_TR", 0) + 1
            continue
        out.append((H, int(len(sw.world)), len(sw.TR), round(jmax, 3)))
        R = np.vstack([R, a[None]])
        nR = np.append(nR, a.sum())
        test = np.append(test, False)
    return out, lic, len(spent)


def _kwal(H):
    pule, sen = [], []
    for s in SEEDS_KWAL:
        pr = uruchom(H, s, "S", budzet=BUDZET_DNIA, budzet_snu=BUDZET_SNU, rzad=RZAD, slownik=SLOWNIK, cex_cap=CEX,
                     intuicja=HeurystykaPrzyrostu(1))
        pule.append(bool(pr.dziennik.pula_snu1))
        sen.append(pr.wywolania - pr.dziennik.koniec_dnia1)
    return H, float(np.mean(pule)), float(np.median(sen))


def main():
    kand, lic, nz = kandydaci()
    zbuduj_swiat.cache_clear()                   # pamięć: nie dziedziczyć w procesach potomnych setek światów listy zakazanej
    import gc
    gc.collect()
    with Pool(3) as p:
        kw = p.map(_kwal, [k[0] for k in kand])
    info = {H: (pula, sen) for H, pula, sen in kw}
    tabela = [dict(H=k[0], magmy=k[1], TR=k[2], jaccard=k[3], pula_snu1=info[k[0]][0], med_wywolan_snu=info[k[0]][1],
                   wazne=info[k[0]][0] >= PROG_WAZNOSCI and info[k[0]][1] >= MIN_SNU) for k in kand]
    wybrane = [t for t in tabela if t["wazne"]][:LICZBA]
    return {"ziarno": ZIARNO, "rzad": RZAD, "ziarna_kwalifikacji": [SEEDS_KWAL.start, SEEDS_KWAL.stop - 1], "min_wywolan_snu": MIN_SNU,
            "prawa": [(t["H"], t["magmy"], t["TR"], t["jaccard"]) for t in wybrane],
            "kandydaci": tabela, "odrzucenia": lic, "n_zakazanych": nz}


if __name__ == "__main__":
    w = main()
    (ROOT / "wyniki" / "prawdziwosc4_prawa.json").write_text(json.dumps(w, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: w[k] for k in ("prawa", "odrzucenia", "n_zakazanych")}, ensure_ascii=False, indent=1))
    print(sum(t["wazne"] for t in w["kandydaci"]), "z", len(w["kandydaci"]), "zakwalifikowanych")
