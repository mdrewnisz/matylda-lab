"""Pamięć jednego programu: łańcuch zdarzeń w osobnym pliku; stan (tezy, referencje, notatki) jest zawsze liczony z historii."""
from __future__ import annotations

from pathlib import Path

from . import kontrakty
from .lancuch import Lancuch, teraz

DODATNIE = {"NIEOBALONA_W_ZAKRESIE", "DOWIEDZIONA"}
CZEKA = "PENDING_INDEPENDENT_VERIFICATION"                             # dwa zgodne wykonania, ale kot jeszcze tezy nie sprawdził
PRZEJSCIA = {
    "OBSERVATION": {"HYPOTHESIS"},
    "HYPOTHESIS": {"TESTED", "FALSIFIED", "OPEN", "DISPUTED"},
    "OPEN": {"TESTED", "FALSIFIED"},
    "TESTED": {CZEKA, "FALSIFIED", "DISPUTED"},
    CZEKA: {"CORROBORATED", "FALSIFIED", "DISPUTED"},                  # do CORROBORATED tylko rada, po potwierdzeniu przez kota
    "CORROBORATED": {"FALSIFIED", "DISPUTED"},
    "DISPUTED": {"TESTED", "FALSIFIED"},
    "FALSIFIED": set(),
}


class PamiecProgramu:
    def __init__(self, program: str, plik: Path, ile: int | None = None):
        self.program, self.log = program, Lancuch(plik, ile)
        self.tezy: dict[str, dict] = {}
        self.referencje: list[dict] = []
        self.notatki: dict = {}
        self.odczytane = 0
        for x in self.log.wpisy:
            self._zastosuj(x)

    def _zastosuj(self, x: dict) -> None:
        d = x["dane"]
        if x["typ"] == "teza":
            self.tezy[d["rekord"]["evidence_id"]] = d["rekord"]
        elif x["typ"] == "referencja":
            self.referencje.append(d)
        elif x["typ"] == "notatka":
            self.notatki[d["klucz"]] = d["wartosc"]
        elif x["typ"] == "odczytane":
            self.odczytane = d["do"]

    def _dopisz(self, typ: str, **dane) -> None:
        self._zastosuj(self.log.dopisz(typ, **dane))

    def dodaj(self, autor: str, claim: str, status: str, scope: str, data_source: str, links=(), note: str = "") -> dict:
        if status not in ("OBSERVATION", "HYPOTHESIS"):
            raise ValueError("nowe twierdzenie może być tylko obserwacją albo hipotezą")
        stare = self.znajdz(claim)
        if stare:
            return stare
        r = {"schema": "EvidenceRecord/1.0", "evidence_id": f"{self.program}:ev-{len(self.tezy) + 1:04d}", "program_id": self.program,
             "author": autor, "created_at": teraz(), "version": 1, "claim": claim, "data_source": data_source, "status": status,
             "scope": scope, "links": list(links), "basis": {"kind": "none", "executions": []}, "note": note}
        self._dopisz("teza", rekord=kontrakty.sprawdz("EvidenceRecord", r))
        return r

    def znajdz(self, claim: str) -> dict | None:
        return next((t for t in self.tezy.values() if t["claim"] == claim), None)

    def zmien(self, autor: str, eid: str, na: str, rodzaj: str, wykonania: list[str], scope: str, note: str, links=()) -> dict:
        s = self.tezy[eid]
        if na not in PRZEJSCIA[s["status"]]:
            raise ValueError(f"przejście {s['status']} → {na} niedozwolone")
        r = {**s, "version": s["version"] + 1, "author": autor, "created_at": teraz(), "status": na, "scope": scope, "note": note,
             "links": s["links"] + [x for x in links if x not in s["links"]], "basis": {"kind": rodzaj, "executions": wykonania}}
        self._dopisz("teza", rekord=kontrakty.sprawdz("EvidenceRecord", r))
        return r

    def dodaj_referencje(self, rekord: dict, dotyczy: str | None) -> None:
        self._dopisz("referencja", ref=rekord["evidence_id"], wersja=rekord["version"], claim=rekord["claim"], status_u_zrodla=rekord["status"],
                     scope=rekord["scope"], dotyczy=dotyczy)

    def zapamietaj(self, klucz: str, wartosc) -> None:
        self._dopisz("notatka", klucz=klucz, wartosc=wartosc)

    def oznacz_odczytane(self, do: int) -> None:
        self._dopisz("odczytane", do=do)
