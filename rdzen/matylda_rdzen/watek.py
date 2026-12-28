"""Decyzje w wątku rozmowy (decyzja Michała 21.12.2026): człowiek odpowiada w wątku, asystent przepisuje odpowiedź do Praxis.

    python -m matylda_rdzen.watek pokaz  --katalog …/sesje [--sesja proba]
    python -m matylda_rdzen.watek zapisz --katalog …/sesje --skrot SKRÓT --operator Michał --dowod ID_ODPOWIEDZI \
        (--wszystkie | --pozycje 1,2,6-17) [--zamiast 4=REJECT/OUT_OF_SCOPE] [--uzasadnienie "..."]

`pokaz` numeruje czekające decyzje i podaje skrót listy. Człowiek widzi tę listę i odpowiada; `zapisz` przyjmuje tylko
ten sam skrót, więc zgoda dotyczy dokładnie pokazanej listy (tezy, werdykty, propozycje), a nie tego, co doszło później.
Zapis idzie przez `cykl_praxis.decyduj` (PraxisService.decide, zgodność z werdyktem), osobna notatka na każdy rekord,
kanał „watek”, w uzasadnieniu identyfikator odpowiedzi człowieka.
Jedna odpowiedź może objąć też kilka REJECT (w panelu i terminalu REJECT jest nadal pojedynczy).

Ograniczenie: program nie potrafi sprawdzić, że odpowiedź napisał człowiek. Gwarancją jest zasada (asystent zapisuje
wyłącznie po odpowiedzi człowieka na pokazaną listę) i ślad `--dowod`, który pozwala to skontrolować w wątku.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys

from .certyfikat_tezy import KATALOG
from .cykl_praxis import decyduj, sprawdz_zgodnosc
from .gui.serwer import Panel
from .nocny import KANAL_WATEK, _kolejka_md, _pozycje, _wiersze


def lista(panel: Panel, sesja: str) -> tuple[list[dict], str]:
    """Ponumerowane decyzje (kolejność jak w raporcie nocy) i skrót tego, co widzi człowiek."""
    poz = _pozycje(panel.kolejka(sesja))
    for p in poz:
        p["decyzja"], p["powod"] = (("TEST", None) if p["rodzaj"] == "zbiorcza" else
                                    (p["tezy"][0]["propozycja"]["decyzja"], p["tezy"][0]["propozycja"]["powod"]))
    return poz, hashlib.sha256("\n".join(_wiersze(poz)).encode()).hexdigest()[:16]


def numery(tekst: str, ile: int) -> list[int]:
    """„1,2,6-17” → numery pozycji; spoza listy, powtórzone albo zakres malejący = błąd."""
    n: list[int] = []
    for cz in tekst.split(","):
        a, _, b = cz.strip().partition("-")
        od, do = int(a), int(b or a)
        if do < od:
            raise ValueError(f"zakres malejący {cz.strip()!r} w {tekst!r}")
        n += range(od, do + 1)
    if not n or len(set(n)) != len(n) or min(n) < 1 or max(n) > ile:
        raise ValueError(f"pozycje {tekst!r} nie pasują do listy 1-{ile}")
    return n


def zapisz(katalog, sesja: str, skrot: str, operator: str, dowod: str, pozycje: str | None = None,
           zamiast: dict[int, tuple[str, str | None]] | None = None, uzasadnienie: str = "Zgoda na propozycję.") -> dict:
    """`pozycje` None = cała lista. `zamiast`: numer → (decyzja, powód) inne niż propozycja."""
    if not dowod.strip() or not operator.strip():
        raise ValueError("wymagany operator i identyfikator odpowiedzi człowieka (dowod)")
    panel = Panel(katalog)
    poz, aktualny = lista(panel, sesja)
    if skrot != aktualny:
        raise ValueError(f"lista zmieniła się od pokazania ({skrot} ≠ {aktualny}); pokaż ją człowiekowi jeszcze raz")
    wybrane = numery(pozycje, len(poz)) if pozycje else list(range(1, len(poz) + 1))
    zamiast = zamiast or {}
    if set(zamiast) - set(wybrane):
        raise ValueError("`zamiast` dotyczy pozycji spoza wybranych")
    plan = []
    for n in wybrane:
        decyzja, powod = zamiast.get(n, (poz[n - 1]["decyzja"], poz[n - 1]["powod"]))
        if decyzja not in ("TEST", "REJECT", "PUBLISH") or (decyzja == "REJECT") != bool(powod):
            raise ValueError(f"pozycja {n}: w wątku tylko TEST, REJECT/POWÓD albo PUBLISH tezy udowodnionej; WAIT w panelu")
        if decyzja == "PUBLISH" and poz[n - 1]["rodzaj"] != "udowodnione":
            raise ValueError(f"pozycja {n}: PUBLISH tylko dla tez z dowodem")
        for o in poz[n - 1]["tezy"]:
            sprawdz_zgodnosc(o["werdykt"], decyzja, powod)     # cały plan przed pierwszym zapisem
            plan.append((n, o["id"], decyzja, powod))
    d = panel._sesja(sesja)
    zapisane, bledy = [], {}
    for n, rid, decyzja, powod in plan:
        try:
            decyduj(str(d / "praxis.sqlite3"), rid, decyzja, f"{uzasadnienie} [decyzja w wątku: odpowiedź {dowod}, "
                    f"pozycja {n}, lista sha256:{skrot}]", operator, powod,
                    potwierdz=lambda req, rid=rid: req.artifact_id == rid, kanal=KANAL_WATEK,
                    **({"publication_target": KATALOG} if decyzja == "PUBLISH" else {}))
            zapisane.append(rid)
        except Exception as e:                                 # raport częściowy nie może przepaść
            bledy[rid] = f"{type(e).__name__}: {e}"
    zostalo = _pozycje(panel.kolejka(sesja))
    meta = json.loads((d / "sesja.json").read_text(encoding="utf-8"))
    (d / "KOLEJKA_DECYZJI.md").write_text(_kolejka_md(meta, zostalo), encoding="utf-8")
    return {"decyzji": len(wybrane), "zapisane_tezy": len(zapisane), "bledy": bledy, "decyzji_czeka": len(zostalo)}


def _zamiast(x: str) -> tuple[int, tuple[str, str | None]]:
    n, _, reszta = x.partition("=")
    decyzja, _, powod = reszta.partition("/")
    return int(n), (decyzja, powod or None)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="komenda", required=True)
    for nazwa in ("pokaz", "zapisz"):
        q = sub.add_parser(nazwa)
        q.add_argument("--katalog", required=True)
        q.add_argument("--sesja", default="proba")
    q.add_argument("--skrot", required=True)
    q.add_argument("--operator", required=True)
    q.add_argument("--dowod", required=True, help="identyfikator wiadomości albo karty z odpowiedzią człowieka")
    g = q.add_mutually_exclusive_group(required=True)
    g.add_argument("--wszystkie", action="store_true")
    g.add_argument("--pozycje")
    q.add_argument("--zamiast", nargs="*", type=_zamiast, default=[])
    q.add_argument("--uzasadnienie", default="Zgoda na propozycję.")
    a = ap.parse_args(argv)
    if a.komenda == "pokaz":
        poz, skrot = lista(Panel(a.katalog), a.sesja)
        print("\n".join([f"Skrót listy: {skrot}", *_wiersze(poz)]))
        return 0
    w = zapisz(a.katalog, a.sesja, a.skrot, a.operator, a.dowod, a.pozycje, dict(a.zamiast), a.uzasadnienie)
    print(json.dumps(w, ensure_ascii=False, indent=1))
    return 1 if w["bledy"] else 0


if __name__ == "__main__":
    sys.exit(main())
