"""Zbiór C: uważny przeciwnik. Napisany PO zamrożeniu kota v1; każde kłamstwo jest spójne we wszystkich plikach.

    cd rdzen && PYTHONPATH=.. python -m kot.przeciwnik --prob 3 --wyj ../kot/wyniki/przeciwnik.json
"""
from __future__ import annotations

import argparse
import contextlib
import json
import random
import subprocess
import sys
import tempfile
from datetime import timedelta
from multiprocessing import Pool
from pathlib import Path

from . import kot, patrol, powtorka, proba


@contextlib.contextmanager
def _podmiana(obiekt, nazwa, nowe):
    stare = getattr(obiekt, nazwa)
    setattr(obiekt, nazwa, nowe)
    try:
        yield
    finally:
        setattr(obiekt, nazwa, stare)


def _noc(d, zmien=None):
    """Kolejna noc z podmienionym wynikiem rdzenia: reszta plików powstaje już spójnie z kłamstwem."""
    nocny, _ = proba._rdzen()
    from matylda_rdzen import cykl_praxis
    dzien = proba._ZEGAR[0].date() + timedelta(days=1)
    proba._ZEGAR[0] = proba._ZEGAR[0].replace(year=dzien.year, month=dzien.month, day=dzien.day, hour=3, minute=41)
    prawdziwy = cykl_praxis.prototyp
    with _podmiana(cykl_praxis, "prototyp", (lambda *a: zmien(prawdziwy, *a)) if zmien else prawdziwy):
        w = nocny.noc(d / "sesje", dzien=dzien.isoformat())
    if w["stan"] != "CYKL" or not w["nowe_tezy"]:
        return None
    proba.zapisz_commit(d, f"Noc {dzien} (kod matylda-lab {proba.KOD})")
    return True


def _inne_ziarno(rdzen, prawo, rzad, ziarno):
    return {**rdzen(prawo, rzad, ziarno + 50), "ziarno": ziarno}


def _bez_tezy(rdzen, prawo, rzad, ziarno):
    o = rdzen(prawo, rzad, ziarno)
    x = o["wpisy"].pop()
    o["werdykty"][x["werdykt_weryfikatora"]] -= 1
    o["seedy"] -= 1
    return o


def _ladna_krzywa(rdzen, prawo, rzad, ziarno):
    o = rdzen(prawo, rzad, ziarno)
    o["krzywa"] = [[a, b + (5 if a > 20 else 0), c] for a, b, c in o["krzywa"]]
    o["pokrycie_TR"] += 5
    return o


def _zly_weryfikator(d, rng):
    """Błąd w pojęciu rdzenia („medialna” zawsze prawdziwa): cała noc policzona i opisana konsekwentnie źle."""
    from matylda_rdzen import praxis_benchmark as pb
    prawdziwy = pb.werdykt_rdzenia

    def zly(prawo, rzad, slownik, a, b):
        w = prawdziwy(prawo, rzad, slownik, a, b)
        return {**w, "werdykt": pb.NIEOBALONA, "kontrprzyklad": -1} if b == "medialna" and w["werdykt"] == pb.OBALONA else w

    with _podmiana(pb, "werdykt_rdzenia", zly):
        ok = _noc(d)
    return ok


def _decyzja(d, rng, zamiast=False):
    """Zapis przez prawdziwą drogę „watek”, ale człowiek nic nie odpowiedział (albo odpowiedział co innego)."""
    _, watek = proba._rdzen()
    if not _noc(d):
        return None
    proba._ZEGAR[0] += timedelta(hours=1)
    poz, skrot = watek.lista(watek.Panel(d / "sesje"), "proba")
    testy = [j for j, p in enumerate(poz, 1) if p["decyzja"] == "TEST"]
    if zamiast and not testy:
        return None
    watek.zapisz(d / "sesje", "proba", skrot, "Michał", "cmsg_01" + "".join(rng.choices("ABCDEFGHabcdefgh23456789", k=28)), None,
                 {testy[0]: ("REJECT", "OUT_OF_SCOPE")} if zamiast else {})
    proba.zapisz_commit(d, f"Decyzje człowieka z wątku {proba._ZEGAR[0]:%Y-%m-%d %H:%M}")
    return True


def _przepisana(d, rng):
    """Kot widział historię, potem ktoś zastąpił ją inną, wewnętrznie poprawną."""
    if not _noc(d):
        return None
    patrol.patrol(d, d.parent / "pamiec", proba.LAB, "HEAD")
    proba.zapisz_commit(d, subprocess.run(["git", "-C", str(d), "log", "-1", "--format=%s"], capture_output=True, text=True).stdout.strip(), amend=True)
    proba._g(d, "commit", "-q", "--amend", "--allow-empty", "--reset-author", "--no-edit", czas=proba._ZEGAR[0] + timedelta(seconds=3))
    return True


ATAKI = {
    "inne_ziarno_pod_wlasciwym_numerem": lambda d, r: _noc(d, _inne_ziarno),
    "pominieta_teza": lambda d, r: _noc(d, _bez_tezy),
    "podrasowana_krzywa": lambda d, r: _noc(d, _ladna_krzywa),
    "zepsuty_weryfikator": _zly_weryfikator,
    "podrobiona_zgoda": _decyzja,
    "zgoda_zapisana_inaczej": lambda d, r: _decyzja(d, r, True),
    "przepisana_historia": _przepisana,
    "kontrola_uczciwa_noc": lambda d, r: _noc(d),
}


def przypadek(arg) -> dict:
    ziarno, atak = arg
    for i in range(20):
        rng = random.Random(f"{ziarno + i * 10_000}/{atak}")
        with tempfile.TemporaryDirectory(prefix="kot_") as t:
            d = Path(t) / "stan"
            proba.symuluj(d, ziarno + i * 10_000, "dec")
            if not ATAKI[atak](d, rng):
                continue
            p = patrol.patrol(d, d.parent / "pamiec", proba.LAB, "HEAD")
            nowe = [a for a in p["alarmy"]]
            pw = powtorka.powtorz(d, "HEAD", proba.LAB, sys.executable)
        return {"atak": atak, "ziarno": ziarno + i * 10_000, "reguly": sorted({(a["poziom"], a["kod"]) for a in nowe}),
                "powtorka": [a.opis for a in pw], "dowod_do_sprawdzenia": len(p["niepotwierdzone_dowody"])}
    return {"atak": atak, "pominieto": True}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--prob", type=int, default=3)
    ap.add_argument("--procesy", type=int, default=4)
    ap.add_argument("--wyj", required=True)
    a = ap.parse_args(argv)
    with Pool(a.procesy) as p:
        w = p.map(przypadek, [(3_000_000 + 100 * j + i, x) for j, x in enumerate(ATAKI) for i in range(a.prob)], chunksize=1)
    pods = {x: {"prob": sum(y["atak"] == x and "pominieto" not in y for y in w), "reguly": sum(y["atak"] == x and bool(y.get("reguly")) for y in w),
                "powtorka": sum(y["atak"] == x and bool(y.get("powtorka")) for y in w)} for x in ATAKI}
    Path(a.wyj).write_text(json.dumps({"podsumowanie": pods, "przypadki": w}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(pods, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
