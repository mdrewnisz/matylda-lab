"""Tożsamość wykonawców i ocena niezależności dwóch wykonań.

Wykonawca musi być w katalogu (`katalog/wykonawcy.json`), a jego rodzinę wpisuje człowiek razem z kodem.
Wykonawca nie opisuje się sam: listę użytego kodu i czytanych danych mierzy proces, w którym działa (`proces.py`), a nazwę agenta
nadaje federacja. Dwa wykonania są niezależne tylko wtedy, gdy nie mają wspólnego kodu, wspólnych danych ani wspólnego modelu.
"""
from __future__ import annotations


def niezalezne(a: dict, b: dict) -> tuple[bool, list[str]]:
    powody = []
    if a["agent"] == b["agent"]:
        powody.append("ten sam agent")
    if a.get("rodzina") and a.get("rodzina") == b.get("rodzina"):
        powody.append(f"ta sama rodzina wykonawców: {a['rodzina']}")
    kod = set(a["kod"].values()) & set(b["kod"].values())
    if kod:
        powody.append(f"wspólny kod: {len(kod)} plików, np. {next(k for k, v in sorted(a['kod'].items()) if v in kod)}")
    zr = set(a["zrodla"].values()) & set(b["zrodla"].values())
    if zr:
        powody.append(f"wspólne dane: {sorted(k for k, v in a['zrodla'].items() if v in zr)}")
    if a["model"] and a["model"] == b["model"]:
        powody.append(f"ten sam model: {a['model']}")
    return not powody, powody


def wspolne_zalozenia(a: dict, b: dict) -> list[str]:
    """Nie odbierają niezależności, ale są zapisywane: błędu w nich dwa wykonania nie wykryją."""
    return sorted(set(a["zalozenia"]) & set(b["zalozenia"]))
