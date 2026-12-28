"""Część II planu 2: czego kot nie zauważy, nawet gdy ktoś celuje dokładnie tam? Zmieniane jest każde pole zapisanej nocy.

    cd rdzen && PYTHONPATH=.. python -m kot.martwe_pola --wyj ../kot/wyniki/martwe_pola.json
"""
from __future__ import annotations

import argparse
import copy
import json
import random
import shutil
import sqlite3
import sys
import tempfile
from multiprocessing import Pool
from pathlib import Path

from . import kot, powtorka, proba

SESJA = "sesje/proba"


def _zwin(s) -> str:
    return "/".join("*" if isinstance(k, int) else str(k) for k in s)


def _zmiany(v):
    """Rodzaje zmian dla wartości danego typu."""
    if isinstance(v, bool) or v is None:
        return {"zaprzeczenie": not v}
    if isinstance(v, (int, float)):
        return {"plus_jeden": v + 1}
    if isinstance(v, str):
        return {"dopisek": v + " (zmienione)", "pusty": ""} if v else {"dopisek": "zmienione"}
    if isinstance(v, list):
        return {"powtorzony_element": v + [copy.deepcopy(v[-1])], "wyczyszczone": []} if v else {"dodany_element": ["zmienione"]}
    return {"dodany_klucz": {**v, "zmienione": 1}}


def pola(dok, rng):
    """Dla każdej zwiniętej ścieżki: ostatnie wystąpienie i jedno losowe."""
    grupy = {}
    for s, v in proba._sciezki(dok):
        if s:
            grupy.setdefault(_zwin(s), []).append((s, v))
    for nazwa, w in sorted(grupy.items()):
        for s, v in {repr(x[0]): x for x in (w[-1], rng.choice(w))}.values():
            for op, nowa in _zmiany(v).items():
                if nowa != v:
                    yield nazwa, s, op, nowa
            yield nazwa, s, "usuniete", None


def _ustaw(dok, s, op, nowa):
    dok = copy.deepcopy(dok)
    r = proba._wez(dok, s[:-1])
    if op == "usuniete":
        del r[s[-1]]
    else:
        r[s[-1]] = nowa
    return dok


def _swieze(d, decyzje: bool) -> list[tuple[str, dict]]:
    """Rekordy zasiane tej nocy albo, przy zapisie decyzji, właśnie rozstrzygnięte."""
    ma, przed = (kot.Zdjecie(d, x).rekordy("proba") for x in ("HEAD", "HEAD^")) if decyzje or "sesje/" in kot.git(d, "ls-tree", "-r", "--name-only", "HEAD^") \
        else (kot.Zdjecie(d, "HEAD").rekordy("proba"), {})
    return [(i, {"record": r, "schema_version": 1}) for i, r in sorted(ma.items()) if (r != przed.get(i) if decyzje else i not in przed)]


def przypadki(d, rng, decyzje: bool):
    if not decyzje:                                         # zapis decyzji nie może ruszyć żadnego JSON-a, więc tam wystarczy magazyn i kolejka
        for p in sorted((d / SESJA).glob("*.json")):
            dok = json.loads(p.read_text(encoding="utf-8"))
            for nazwa, s, op, nowa in pola(dok, rng):
                yield p.name, nazwa, op, ("json", p.name, s, op, nowa)
    rid, dok = rng.choice(_swieze(d, decyzje))
    for nazwa, s, op, nowa in pola(dok, rng):
        yield "praxis.sqlite3", nazwa, op, ("rekord", rid, s, op, nowa)
    for p in (d / SESJA / "KOLEJKA_DECYZJI.md", *([] if decyzje else [max((d / SESJA / "raporty").glob("*.md"))])):
        for i, l in enumerate(p.read_text(encoding="utf-8").split("\n")):
            for op in ("dopisek", "usuniete", "powtorzony_wiersz"):
                yield p.name if "KOLEJKA" in p.name else "raport.md", f"wiersz {i + 1}: {l[:50]}", op, ("tekst", str(p.relative_to(d)), i, op, None)


def zastosuj(d, z):
    rodzaj, gdzie, s, op, nowa = z
    if rodzaj == "json":
        p = d / SESJA / gdzie
        p.write_text(json.dumps(_ustaw(json.loads(p.read_text(encoding="utf-8")), s, op, nowa), ensure_ascii=False, indent=1), encoding="utf-8")
    elif rodzaj == "rekord":
        c = sqlite3.connect(d / SESJA / "praxis.sqlite3")
        dok = _ustaw(json.loads(c.execute("SELECT payload FROM artifacts WHERE id = ?", (gdzie,)).fetchone()[0]), s, op, nowa)
        r = dok.get("record") or {}
        c.execute("UPDATE artifacts SET payload = ?, revision = ?, updated_at = ? WHERE id = ?",
                  (json.dumps(dok, ensure_ascii=False), r.get("revision", 0), r.get("updated_at", ""), gdzie))
        c.commit()
        c.close()
    else:
        p = d / gdzie
        l = p.read_text(encoding="utf-8").split("\n")
        l[s:s + 1] = {"dopisek": [l[s] + " (zmienione)"], "usuniete": [], "powtorzony_wiersz": [l[s], l[s]]}[op]
        p.write_text("\n".join(l), encoding="utf-8")


def czesc(arg) -> list[dict]:
    """Co n-ty przypadek jednej nocy; każdy proces odtwarza tę samą historię i tę samą listę."""
    ziarno, ktora, ile, decyzje = arg
    out = []
    with tempfile.TemporaryDirectory(prefix="kot_") as t:
        d = Path(t) / "stan"
        while True:
            proba.symuluj(d, ziarno, "dec" if decyzje else "noc", (2, 4))
            if kot.DECYZJE.match(kot.git(d, "log", "-1", "--format=%s").strip()) if decyzje else proba._byl_cykl(d) and _swieze(d, False):
                break
            shutil.rmtree(d)
            ziarno += 10_000
        zegar, tytul = proba._ZEGAR[0], kot.git(d, "log", "-1", "--format=%s").strip()
        dobry = kot.git(d, "rev-parse", "HEAD").strip()
        for plik, pole, op, z in list(przypadki(d, random.Random(ziarno), decyzje))[ktora::ile]:
            zastosuj(d, z)
            proba._ZEGAR[0] = zegar
            proba.zapisz_commit(d, tytul, amend=True)
            al = kot.ocen(d, ["HEAD"], proba.LAB)[0]
            pw = [] if al else powtorka.powtorz(d, "HEAD", proba.LAB, sys.executable)
            out.append({"noc": arg[0], "plik": plik, "pole": pole, "zmiana": op, "widzi": "WETO" if any(a.poziom == "WETO" for a in al) else "UWAGA" if al
                        else "powtorka" if pw else "nic"})
            kot.git(d, "reset", "-q", "--hard", dobry)
    return out


def uczciwa(ziarno: int) -> tuple[int, list[str]]:
    """Powtórka każdej nocy i każdego zapisu po TEST z historii bez usterek: (liczba powtórek, fałszywe alarmy)."""
    with tempfile.TemporaryDirectory(prefix="kot_") as t:
        d = Path(t) / "stan"
        proba.symuluj(d, ziarno, nocy=(3, 9))
        noce = [c for c in kot.historia(d, None, "HEAD") if any(x.match(kot.git(d, "log", "-1", "--format=%s", c).strip()) for x in (kot.NOC, kot.PO_TESCIE))]
        return len(noce), [a.opis for c in noce for a in powtorka.powtorz(d, c, proba.LAB, sys.executable)]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--noce", type=int, default=3)
    ap.add_argument("--decyzje", action="store_true", help="ostatni commit to zapis decyzji, a nie noc")
    ap.add_argument("--uczciwe", type=int, default=0, help="tylko powtórka nocy z tylu historii bez usterek")
    ap.add_argument("--ziarno", type=int, default=7)
    ap.add_argument("--procesy", type=int, default=4)
    ap.add_argument("--co", type=int, default=1, help="co który przypadek (tylko do sprawdzenia samej próby)")
    ap.add_argument("--wyj", required=True)
    a = ap.parse_args(argv)
    if a.uczciwe:
        with Pool(a.procesy) as p:
            u = p.map(uczciwa, [a.ziarno * 1_000_000 + 8000 + i for i in range(a.uczciwe)], chunksize=1)
        w = {"historii": len(u), "nocy": sum(x[0] for x in u), "falszywe": [o for x in u for o in x[1]]}
        Path(a.wyj).write_text(json.dumps(w, ensure_ascii=False, indent=1), encoding="utf-8")
        print(w)
        return 0
    n = a.procesy * a.co
    with Pool(a.procesy) as p:
        w = [x for y in p.map(czesc, [(a.ziarno * 1_000_000 + 9000 + i, k, n, a.decyzje) for i in range(a.noce) for k in range(a.procesy)], chunksize=1) for x in y]
    ile = {k: sum(x["widzi"] == k for x in w) for k in ("WETO", "UWAGA", "powtorka", "nic")}
    martwe = sorted({(x["plik"], x["pole"], x["zmiana"]) for x in w if x["widzi"] == "nic"})
    Path(a.wyj).write_text(json.dumps({"zmian": len(w), "widzi": ile, "martwe": martwe, "przypadki": w}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(w), ile, *martwe, sep="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
