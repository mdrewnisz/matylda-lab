"""Nocny cykl Matyldy: jeden cykl rdzenia na dobę na trwałym stanie, pełna kolejka i raport poranny.

    python -m matylda_rdzen.nocny --katalog ŚCIEŻKA_STANU/sesje [--sesja proba] [--prawo łączna] [--rzad 3] [--limit 10]

Katalog stanu to zwykły katalog sesji panelu, więc te same tezy otwiera `python -m matylda_rdzen.gui --katalog …`.
Polecenie nie używa modelu językowego ani sieci; kto je uruchamia (zadanie Claude, cron, człowiek), nie ma znaczenia.

Zasady:
- noc nigdy nie zapisuje decyzji (ADR 0007): liczba decyzji przed i po cyklu musi być równa, a każda decyzja w magazynie
  musi pochodzić z kanału człowieka (`KANALY_CZLOWIEKA`);
- hamulec: gdy na człowieka czeka co najmniej `limit` decyzji, noc nie sieje nowych tez; raport pokazuje najwyżej `limit` pozycji;
- po `NOCE_BEZ_NOWEJ` kolejnych cyklach bez nowej tezy noc nie liczy dalej i prosi człowieka o zmianę świata;
- jedna noc na datę: ponowne uruchomienie tego samego dnia niczego nie zmienia.
Ograniczenie: każdy cykl zaczyna czuwanie z pustą pamięcią grafu; między nocami przechodzi tylko magazyn Praxis (filtr seedów).
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from .gui.serwer import KANAL, KANAL_ZBIORCZY, Panel, _json, _zapisz

LIMIT = 10
NOCE_BEZ_NOWEJ = 3
KANAL_WATEK = "watek"                                      # odpowiedź człowieka w wątku, przepisana przez `watek.zapisz`
KANALY_CZLOWIEKA = {"cli", "cli-zbiorczo", KANAL, KANAL_ZBIORCZY, KANAL_WATEK}


class NaruszenieStanu(RuntimeError):
    """Stan nie spełnia zasad nocy; wołający nie powinien zapisywać wyniku tej nocy."""


def _pozycje(k: dict) -> list[dict]:
    """Decyzje człowieka w kolejności raportu: najpierw grupy TEST (jedna zgoda na wiele tez), potem pojedyncze."""
    poz = [{"rodzaj": "zbiorcza", "tytul": f"TEST, przesłanka „{g['przeslanka']}”", "tezy": [r for r in g["rekordy"] if r["zbiorczo"]],
            "puste_poza": g["puste_poza"]} for g in k["zbiorcze"] if g["do_zatwierdzenia"]]
    for o in k["pojedyncze"]:
        p = o["propozycja"]
        poz.append({"rodzaj": "pojedyncza", "tytul": f"{p['decyzja']}{'/' + p['powod'] if p['powod'] else ''}", "tezy": [o], "puste_poza": 0})
    return poz


def _sprawdz(panel: Panel, sid: str, poprzednie: dict | None) -> dict:
    """Stan magazynu po sprawdzeniu integralności, trwałości rekordów i kanałów decyzji."""
    repo = panel._repo(panel._sesja(sid))
    rekordy = repo.list()
    integ = list(repo.integrity_check())
    if integ != ["ok"]:
        raise NaruszenieStanu(f"SQLite: {integ}")
    ids = sorted(r.id for r in rekordy)
    decyzje = {r.id: len(r.decision_memos) for r in rekordy if r.decision_memos}
    obce = sorted({m.approval.channel for r in rekordy for m in r.decision_memos} - KANALY_CZLOWIEKA)
    if obce:
        raise NaruszenieStanu(f"decyzje spoza kanałów człowieka: {obce}")
    if poprzednie:
        brak = set(poprzednie["ids"]) - set(ids)
        if brak:
            raise NaruszenieStanu(f"zniknęło {len(brak)} rekordów z poprzedniej nocy, np. {sorted(brak)[:3]}")
        cofniete = [i for i, n in poprzednie["decyzje"].items() if decyzje.get(i, 0) < n]
        if cofniete:
            raise NaruszenieStanu(f"zniknęły decyzje człowieka: {cofniete[:3]}")
    return {"ids": ids, "decyzje": decyzje}


def _bez_nowej(noce: list[dict]) -> int:
    n = 0
    for x in reversed([x for x in noce if x["stan"] == "CYKL"]):
        if x["nowe_tezy"]:
            break
        n += 1
    return n


def noc(katalog: str | Path, sesja: str = "proba", prawo: str = "łączna", rzad=3, limit: int = LIMIT, dzien: str | None = None) -> dict:
    # postać kanoniczna: „20260101” i „2026-01-01” to ten sam dzień (porównania niżej są tekstowe)
    dzien = (date.fromisoformat(dzien) if dzien else datetime.now(ZoneInfo("Europe/Warsaw")).date()).isoformat()
    if limit < 1:
        raise ValueError("limit musi być dodatni")
    panel = Panel(katalog)
    d = panel.katalog / sesja
    if not (d / "sesja.json").exists():
        panel.nowa_sesja(prawo, rzad, sesja)
    meta = _json(d / "sesja.json")
    if (meta["prawo"], str(meta["rzad"])) != (prawo, str(rzad)):
        raise ValueError(f"sesja {sesja} ma świat H={meta['prawo']}, rząd {meta['rzad']}; dla innego świata podaj inną nazwę sesji")
    dziennik = _json(d / "noce.json", {"noce": [], "kontrola": None})
    noce = dziennik["noce"]
    if noce and dzien <= noce[-1]["data"]:
        if dzien == noce[-1]["data"]:
            return {**noce[-1], "powtorka": True}
        raise ValueError(f"data {dzien} jest wcześniejsza niż ostatnia noc {noce[-1]['data']}")

    przed = _sprawdz(panel, sesja, dziennik["kontrola"])
    czekalo = len(_pozycje(panel.kolejka(sesja)))
    wpis = {"data": dzien, "nowe_tezy": 0, "ziarno": None, "odfiltrowane": {}, "zatrzymane": {},
            "decyzje_od_poprzedniej_nocy": sum(przed["decyzje"].values()) - sum(((dziennik["kontrola"] or {}).get("decyzje") or {}).values())}
    if czekalo >= limit:
        wpis["stan"] = "HAMULEC"
    elif _bez_nowej(noce) >= NOCE_BEZ_NOWEJ:
        wpis["stan"] = "SWIAT_WYCZERPANY"
    else:
        hist = _json(d / "historia.json", [])
        ziarno = max((h["ziarno"] for h in hist), default=-1) + 1
        c = panel.cykl(sesja, ziarno)["wpis"]
        wpis.update(stan="CYKL", ziarno=ziarno, nowe_tezy=c["seedy"], odfiltrowane=c["odfiltrowane"], zatrzymane=c["zatrzymania"])
    po = _sprawdz(panel, sesja, przed)
    if po["decyzje"] != przed["decyzje"]:
        raise NaruszenieStanu("noc zmieniła liczbę decyzji")

    k = panel.kolejka(sesja)
    poz = _pozycje(k)
    wpis.update(rekordow=len(po["ids"]), decyzji_zapisanych=sum(po["decyzje"].values()), decyzji_czeka=len(poz),
                pokazanych=min(limit, len(poz)), limit=limit)
    noce.append(wpis)
    _zapisz(d / "noce.json", {"noce": noce, "kontrola": po})
    (d / "KOLEJKA_DECYZJI.md").write_text(_kolejka_md(meta, poz), encoding="utf-8")   # cała kolejka, nie tylko ostatni cykl
    (d / "raporty").mkdir(exist_ok=True)
    (d / "raporty" / f"{dzien}.md").write_text(raport(meta, wpis, poz[:limit]), encoding="utf-8")
    return wpis


def _wiersze(poz: list[dict], start: int = 1) -> list[str]:
    w = []
    for i, p in enumerate(poz, start):
        w.append(f"{i}. **{p['tytul']}** ({len(p['tezy'])})")
        if p["puste_poza"]:
            w.append(f"    - uwaga: dla {p['puste_poza']} tez przesłanka jest pusta w co najmniej jednym zakresie; ten zakres nic nie mówi")
        for o in p["tezy"]:
            poza = ", ".join(f"{r}: {v}" for r, v in o["poza"].items())
            w.append(f"    - {o['teza']} — rząd {o['rzad']}: {o['werdykt_w_zakresie']}{'; ' + poza if poza else ''} `{o['id']}`")
    return w


def _kolejka_md(meta: dict, poz: list[dict]) -> str:
    return "\n".join([f"# Pełna kolejka decyzji: H = {meta['prawo']}, rząd {meta['rzad']}", "",
                      f"Czeka {len(poz)} decyzji człowieka obejmujących {sum(len(p['tezy']) for p in poz)} tez (wszystkie noce).",
                      "Propozycje, nie decyzje. Decyzję podejmuje człowiek: w wątku, w panelu albo w terminalu.", "", *_wiersze(poz)]) + "\n"


OPIS = {"CYKL": "Cykl wykonany.", "HAMULEC": "Bez nowego cyklu: kolejka osiągnęła limit, najpierw decyzje człowieka.",
        "SWIAT_WYCZERPANY": f"Bez nowego cyklu: {NOCE_BEZ_NOWEJ} kolejne cykle nie dały nowej tezy. Potrzebny inny świat (H, rząd)."}


def raport(meta: dict, w: dict, poz: list[dict]) -> str:
    return "\n".join([
        f"# Raport nocny {w['data']}: H = {meta['prawo']}, rząd {meta['rzad']}", "", OPIS[w["stan"]], "",
        "| Nowe tezy | Tezy razem | Decyzje zapisane | Nowe decyzje człowieka od poprzedniej nocy | Decyzje czekające |", "|---|---|---|---|---|",
        f"| {w['nowe_tezy']} | {w['rekordow']} | {w['decyzji_zapisanych']} | {w['decyzje_od_poprzedniej_nocy']} | {w['decyzji_czeka']} |", "",
        f"Odfiltrowane przed zapisem: {w['odfiltrowane'] or 'brak'}. Zatrzymane przez protokół: {w['zatrzymane'] or 'brak'}. "
        f"Kontrola stanu: magazyn spójny, żaden rekord nie zniknął, noc nie zapisała decyzji.", "",
        f"## Do decyzji dziś ({len(poz)} z {w['decyzji_czeka']})", "",
        "„Nieobalona w zakresie” nie znaczy „udowodniona”.", "", *(_wiersze(poz) or ["Nic nie czeka."])]) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--katalog", required=True)
    ap.add_argument("--sesja", default="proba")
    ap.add_argument("--prawo", default="łączna")
    ap.add_argument("--rzad", default="3")
    ap.add_argument("--limit", type=int, default=LIMIT)
    ap.add_argument("--data", help="RRRR-MM-DD; domyślnie dziś w Warszawie")
    a = ap.parse_args(argv)
    try:
        w = noc(a.katalog, a.sesja, a.prawo, a.rzad, a.limit, a.data)
    except NaruszenieStanu as e:
        print(f"NARUSZENIE STANU, nie zapisuj tej nocy: {e}", file=sys.stderr)
        return 2
    print(json.dumps(w, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
