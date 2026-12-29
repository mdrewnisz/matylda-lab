"""Katalog wykonawców (C4): nowa metoda działa dopiero po egzaminie i decyzji człowieka, i tylko w tej wersji, którą zbadano.

`katalog/dopuszczenia.json` wypełnia człowiek przez zwykły PR: {"nazwa": {"sha": skrót pliku, "raport": plik egzaminu, "decyzja": id wiadomości}}.
Sześciu pierwszych wykonawców jest starszych niż ta procedura i przeszło cztery rundy ataku razem z federacją.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

TU = Path(__file__).parent
PIERWSI = {"rdzen_cykl", "polgrupy_swiat", "wlasne", "dowodnik", "kontroler_dowodu", "_wadliwy"}


def obcy_kod(nazwa: str, w: dict, pakiet: str = "wykonawcy") -> list[str]:
    """Pliki projektu inne niż sama metoda. Nowa metoda jest jednym plikiem: skrót pomocniczego modułu albo danych nie byłby objęty dopuszczeniem."""
    return sorted({*w["kod"], *w.get("zrodla", {})} - {f"federacja/{pakiet}/{nazwa}.py", f"federacja/{pakiet}/__init__.py"})


def pliki(nazwa: str, pakiet: str = "wykonawcy") -> list[Path]:
    """Jedyne pliki projektu, które system pozwala czytać nowej metodzie. Jej własny spis użytego kodu mogłaby sfałszować, tego nie."""
    return [TU / "__init__.py", TU / "proces.py", TU / pakiet / "__init__.py", TU / pakiet / f"{nazwa}.py"]


def powod_odmowy(nazwa: str, d: dict | None, tu: Path = TU) -> str | None:
    """None, gdy metodę wolno uruchamiać."""
    if nazwa in PIERWSI:
        return None
    if not isinstance(d, dict) or not all(isinstance(d.get(k), str) and d[k].strip() for k in ("sha", "raport", "decyzja")):
        return "brak dopuszczenia: potrzebne sha, raport i decyzja człowieka"
    try:
        sha = hashlib.sha256((tu / "wykonawcy" / f"{nazwa}.py").read_bytes()).hexdigest()
        r = json.loads((tu / "wyniki" / d["raport"]).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return f"nie da się przeczytać kodu albo raportu: {type(e).__name__}"
    if not isinstance(r, dict) or (r.get("kandydat"), r.get("werdykt")) != (nazwa, "ZDANY"):
        return "raport nie jest zdanym egzaminem tej metody"
    if not isinstance(r.get("kod"), dict) or obcy_kod(nazwa, r, "kandydaci"):
        return "metoda korzysta z innych plików projektu, których dopuszczenie nie obejmuje"
    if not sha == d["sha"] == r.get("sha"):
        return "kod zmieniony po egzaminie"
    if not isinstance(r.get("wejscie"), dict) or not isinstance(r.get("wspolny_kod_z"), list):
        return "raport bez zbadanego wejścia albo porównania kodu: egzamin trzeba powtórzyć"
    return None


def katalog(tu: Path = TU) -> dict:
    """Wykonawcy, których wolno uruchamiać. Bez ważnego dopuszczenia metoda po prostu nie istnieje."""
    czytaj = lambda n: json.loads((tu / "katalog" / n).read_text(encoding="utf-8"))  # noqa: E731
    dop, wszyscy, o = czytaj("dopuszczenia.json"), czytaj("wykonawcy.json"), {}
    for n, w in wszyscy.items():
        if powod_odmowy(n, dop.get(n), tu) is None:
            if n not in PIERWSI:
                r = json.loads((tu / "wyniki" / dop[n]["raport"]).read_text(encoding="utf-8"))
                # Metoda podobna do obecnej musi mieć jej rodzinę: wtedy ani brama, ani kot nie uznają ich zgody za niezależne potwierdzenie.
                if {wszyscy.get(x, {}).get("rodzina") for x in r["wspolny_kod_z"]} - {w.get("rodzina")}:
                    continue
                w = {**w, "wejscie": r["wejscie"]}
            o[n] = w
    return o
