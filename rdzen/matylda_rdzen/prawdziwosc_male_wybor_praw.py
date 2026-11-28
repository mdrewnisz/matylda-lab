"""Wybór i KWALIFIKACJA praw dla replikacji PRAWDZIWOSC w małych światach (PREREJESTRACJA_PRAWDZIWOSC_MALE.md).

Krok 1 (reguła jak prawdziwosc_wybor_praw, tylko MALE = [20, 300]): klasa większych termów, |TR| ≥ 15, generator ziarno 9898 (jedyne użyte),
Jaccard < 0,5 ze światem i transpozycją każdego zużytego świata rzędu 3, bez zawierania świata prawa testowanego.
Lista zakazana = lista PRAWDZIWOSC + 14 praw walidacji PRAWDZIWOSC + 12 praw recenzji przed (generator 9797).
Krok 2 (kwalifikacja przed zamrożeniem, ziarna 5090–5099, ramię BAZA heur_przyrostu, jedno uruchomienie protokołu S-1b na ziarno):
  ważne ⇔ niepusta pula 1. snu w ≥ 90% ziaren ORAZ mediana wywołań snu (wywołania − d1) ≥ 10.
  Kwalifikacja nie patrzy na prz_sym ani na wyrocznię; zapisuje oba kryteria dla każdego kandydata (także odrzuconych).
Pierwsze 12 zakwalifikowanych w kolejności generatora: 10 do analizy + 2 rezerwy.
    PYTHONPATH=. python -m matylda_rdzen.prawdziwosc_male_wybor_praw   → wyniki/prawdziwosc_male_prawa.json
"""
import json
from multiprocessing import Pool

import numpy as np

from .heurystyki_przyrostu import HeurystykaPrzyrostu
from .petla import uruchom
from .przyrost_wybor_praw import losuj_prawa_duze, zb
from .s1 import CEX, ROOT, SLOWNIK
from .s1b import BUDZET_DNIA, BUDZET_SNU, PROG_WAZNOSCI

ZIARNO = 9898
MALE = (20, 300)
SEEDS_KWAL = range(5090, 5100)
MIN_SNU = 10
LICZBA = 12
MAKS_KANDYDATOW = 40


def _dodatkowe():
    """Prawa walidacji PRAWDZIWOSC + prawa recenzji przed (generator 9797)."""
    w = json.loads((ROOT / "wyniki" / "prawdziwosc_prawa.json").read_text(encoding="utf-8"))["prawa"]
    r = json.loads((ROOT / "wyniki" / "prawdziwosc_recenzja_przed_prawa9797.json").read_text(encoding="utf-8"))
    return [x[0] for g in ("male", "duze") for x in w[g]] + [x[0] for g in ("male", "duze") for x in r[g]]


def kandydaci():
    from .heur4_dev import swiaty_dev
    from .heur4_walidacja import PRAWA as PRAWA_HEUR4
    from .lmm_trening import _L, _S
    from .prawdziwosc_dev import swiaty_dev as swiaty_dev_prawdziwosc
    from .przyrost_dev import swiaty_dev3
    from .przyrost_walidacja import PRAWA as PRAWA_PRZYROST
    from .s1 import PRAWA_MOCY
    from .swiat import PRAWA_S0
    dodatkowe = _dodatkowe()
    pilot = [H for H, _ in json.loads((ROOT / "wyniki" / "przyrost_pilot_prawa.json").read_text(encoding="utf-8"))]
    r3 = json.loads((ROOT / "wyniki" / "rozmiar3_prawa.json").read_text(encoding="utf-8"))["prawa"]
    PRAWA_R3 = [x[0] for g in ("male", "duze") for x in r3[g]]
    dev = swiaty_dev_prawdziwosc(24, 0) + swiaty_dev_prawdziwosc(24, 12)
    L3 = [H for H, *_ in json.load(open(ROOT / "dane" / "swiaty_v3.json"))]
    spent = list(dict.fromkeys(list(PRAWA_S0) + list(PRAWA_MOCY) + _L + _S + L3 + swiaty_dev(120) + list(PRAWA_HEUR4)
                               + swiaty_dev3(40) + list(PRAWA_PRZYROST) + pilot + PRAWA_R3 + dev + dodatkowe))
    TESTOWANE = set(PRAWA_S0) | set(PRAWA_MOCY) | set(PRAWA_HEUR4) | set(PRAWA_PRZYROST) | set(PRAWA_R3) | set(dodatkowe)
    ref = []
    for H in spent:
        a, at, _ = zb(H, 3)
        if a:
            ref.append((H, a, at))
    out, lic = [], {}
    for H in losuj_prawa_duze(40000, ZIARNO):
        if len(out) >= MAKS_KANDYDATOW:
            break
        if H in spent:
            lic["na_liscie"] = lic.get("na_liscie", 0) + 1
            continue
        a, at, sw = zb(H, 3)
        if len(sw.TR) < 15 or not (MALE[0] <= len(sw.world) <= MALE[1]):
            lic["rozmiar"] = lic.get("rozmiar", 0) + 1
            continue
        jmax, zly = 0.0, False
        for H2, b, bt in ref:
            for x in (a, at):
                j = len(x & b) / len(x | b)
                jmax = max(jmax, j)
                if j >= 0.5 or (H2 in TESTOWANE and b <= x):
                    zly = True
        if zly:
            lic["jaccard_lub_nadzbior"] = lic.get("jaccard_lub_nadzbior", 0) + 1
            continue
        out.append((H, int(len(sw.world)), len(sw.TR), round(jmax, 3)))
        ref.append((H, a, at))
    return out, lic, len(spent)


def _kwal(H):
    pule, sen = [], []
    for s in SEEDS_KWAL:
        pr = uruchom(H, s, "S", budzet=BUDZET_DNIA, budzet_snu=BUDZET_SNU, rzad=3, slownik=SLOWNIK, cex_cap=CEX,
                     intuicja=HeurystykaPrzyrostu(1))
        pule.append(bool(pr.dziennik.pula_snu1))
        sen.append(pr.wywolania - pr.dziennik.koniec_dnia1)
    return H, float(np.mean(pule)), float(np.median(sen))


def main():
    kand, lic, nz = kandydaci()
    with Pool(4) as p:
        kw = p.map(_kwal, [k[0] for k in kand])
    info = {H: (pula, sen) for H, pula, sen in kw}
    tabela = [dict(H=k[0], magmy=k[1], TR=k[2], jaccard=k[3], pula_snu1=info[k[0]][0], med_wywolan_snu=info[k[0]][1],
                   wazne=info[k[0]][0] >= PROG_WAZNOSCI and info[k[0]][1] >= MIN_SNU) for k in kand]
    wybrane = [t for t in tabela if t["wazne"]][:LICZBA]
    return {"ziarno": ZIARNO, "ziarna_kwalifikacji": [SEEDS_KWAL.start, SEEDS_KWAL.stop - 1], "min_wywolan_snu": MIN_SNU,
            "prawa": {"male": [(t["H"], t["magmy"], t["TR"], t["jaccard"]) for t in wybrane], "duze": []},
            "kandydaci": tabela, "odrzucenia": lic, "n_zakazanych": nz}


if __name__ == "__main__":
    w = main()
    (ROOT / "wyniki" / "prawdziwosc_male_prawa.json").write_text(json.dumps(w, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: w[k] for k in ("prawa", "odrzucenia", "n_zakazanych")}, ensure_ascii=False, indent=1))
    print(sum(t["wazne"] for t in w["kandydaci"]), "z", len(w["kandydaci"]), "zakwalifikowanych")
