"""Próba kota federacji: usterki wstawiane do kopii prawdziwego stanu. Przeciwnik potrafi przeliczyć łańcuchy i kotwice.

    python -m federacja.proba_kota KATALOG [KARTA]

Pierwsze trzy usterki sprawdzają łańcuch, kotwicę i pamięć kota o poprzednim patrolu. W pozostałych przeciwnik przepisuje WSZYSTKO
spójnie, a dziennik kota jest skasowany, więc kot może się oprzeć tylko na treści. Usterki wymyślił autor kota: to nie zastępuje
niezależnego ataku.
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

from .kot_federacji import ZERO, Kot, _kanon, _sha

TU = Path(__file__).parent


class Stan:
    def __init__(self, kat: Path):
        self.kat = kat
        self.audyt = [json.loads(x) for x in (kat / "audyt.jsonl").read_text(encoding="utf-8").splitlines()]
        self.pam = {p.name: [json.loads(x) for x in (p / "pamiec.jsonl").read_text(encoding="utf-8").splitlines()]
                    for p in (kat / "programy").iterdir() if (p / "pamiec.jsonl").exists()}

    @staticmethod
    def _przelicz(log):
        poprz = ZERO
        for nr, x in enumerate(log, 1):
            x.update(nr=nr, poprz=poprz)
            x["hash"] = _sha(_kanon({k: v for k, v in x.items() if k != "hash"}))
            poprz = x["hash"]

    def zapisz(self, kotwice=True):
        for p, log in self.pam.items():
            self._przelicz(log)
            (self.kat / "programy" / p / "pamiec.jsonl").write_text("".join(_kanon(x) + "\n" for x in log), encoding="utf-8")
            if kotwice:
                ost = [x for x in self.audyt if x["typ"] == "kotwica_pamieci" and x["dane"]["program"] == p][-1]
                ost["dane"].update(glowa=log[-1]["hash"] if log else ZERO, wpisow=len(log))
        if kotwice:
            self._przelicz(self.audyt)
            (self.kat / "audyt.jsonl").write_text("".join(_kanon(x) + "\n" for x in self.audyt), encoding="utf-8")

    def rekord(self, p, status):
        return next(x["dane"]["rekord"] for x in reversed(self.pam[p]) if x["typ"] == "teza" and x["dane"]["rekord"]["status"] == status)

    def zmien_wykonanie(self, wid, f):
        plik = self.kat / "wykonania" / f"{wid}.json"
        w = json.loads(plik.read_text(encoding="utf-8"))
        f(w)
        s = _kanon(w)
        plik.write_text(s, encoding="utf-8")
        next(x for x in self.audyt if x["typ"] == "wykonanie" and x["dane"]["id"] == wid)["dane"]["sha"] = _sha(s)


def _wpis(s, typ):
    return next(x["dane"] for x in s.audyt if x["typ"] == typ)


def _falsz_potwierdzony(s):
    """Obalona teza przedstawiona jako niezależnie potwierdzona, z podrobionymi werdyktami w obu wykonaniach."""
    r, wzor = s.rekord("algebra", "FALSIFIED"), s.rekord("algebra", "CORROBORATED")
    stare = r["claim"]
    e = wzor["evidence_id"]
    for x in s.pam["algebra"]:
        if x["typ"] == "teza" and x["dane"]["rekord"]["evidence_id"] == e:
            x["dane"]["rekord"]["claim"] = "komutatywna ⇒ idempotentna"
    for wid in wzor["basis"]["executions"]:
        s.zmien_wykonanie(wid, lambda w: w["wynik"]["werdykty"].append({"teza": "komutatywna ⇒ idempotentna", "werdykt": "NIEOBALONA_W_ZAKRESIE", "zakres": ["S3"]}))
    return stare


def _zepsuty_kontrprzyklad(s):
    r = s.rekord("algebra", "FALSIFIED")
    def f(w):
        v = next(v for v in w["wynik"]["werdykty"] if v["teza"] == r["claim"])
        n = len(v["kontrprzyklad"]["tablica"])
        v["kontrprzyklad"]["tablica"] = [[0] * n for _ in range(n)]
    s.zmien_wykonanie(r["basis"]["executions"][0], f)


def _wspolny_kod(s):
    a, b = s.rekord("algebra", "CORROBORATED")["basis"]["executions"]
    kod = json.loads((s.kat / "wykonania" / f"{a}.json").read_text(encoding="utf-8"))["kod"]
    s.zmien_wykonanie(b, lambda w: w["kod"].update(kod))


def _dziecko(s):
    next(x["dane"] for x in s.audyt if x["typ"] == "program" and x["dane"]["rodzic"])["manifest"]["allowed_actions"].append("launch_programs")


def _budzet(s):
    for x in s.audyt:
        if x["typ"] == "wykonanie" and x["dane"]["program"] == "polgrupy":
            x["dane"]["compute"] += 200


def _bez_audytu(s):
    e = s.rekord("polgrupy", "FALSIFIED")["evidence_id"]
    s.audyt = [x for x in s.audyt if not (x["typ"] == "status" and x["dane"]["teza"] == e)]


def _decyzja_bez_dowodu(s):
    s.audyt.append({"nr": 0, "czas": s.audyt[-1]["czas"], "typ": "decyzja", "dane": {
        "schema": "DecisionRecord/1.0", "decision_id": "dec-9999", "subject": "weto-01", "decision": "LIFT_VETO", "basis": ["ok"], "author": "Michał",
        "author_kind": "human", "created_at": s.audyt[-1]["czas"]}})


USTERKI = {                                                           # nazwa: (zmiana, oczekiwana reguła)
    "bez podstaw: CORROBORATED bez wykonań": (lambda s: s.rekord("algebra", "CORROBORATED")["basis"].update(executions=[]), "KF-12"),
    "fałszywa teza jako potwierdzona": (_falsz_potwierdzony, "KF-13"),
    "zepsuty kontrprzykład": (_zepsuty_kontrprzyklad, "KF-13"),
    "potwierdzenie tym samym kodem": (_wspolny_kod, "KF-14"),
    "wykonanie z modelem językowym": (lambda s: _wpis(s, "wykonanie").update(model="model-x"), "KF-07"),
    "przekroczony budżet programu": (_budzet, "KF-06"),
    "program potomny z prawem uruchamiania": (_dziecko, "KF-05"),
    "zmiana statusu bez śladu w audycie": (_bez_audytu, "KF-11"),
    "rekord podpisany przez obcy program": (lambda s: s.rekord("dowody", "CORROBORATED").update(author="algebra/manager#3"), "KF-10"),
    "decyzja człowieka bez dowodu": (_decyzja_bez_dowodu, "KF-03"),
    "teza zaczyna od TESTED": (lambda s: next(x for x in s.pam["polgrupy"] if x["typ"] == "teza")["dane"]["rekord"].update(status="TESTED"), "KF-11"),
}


def proba(katalog, karta=TU / "karta.json") -> dict:
    wyn = []

    def sprawdz(nazwa, regula, psuj, zostaw_dziennik):
        with tempfile.TemporaryDirectory() as t:
            kat = Path(t) / "s"
            shutil.copytree(katalog, kat, ignore=shutil.ignore_patterns("praca", "kopie"))
            if not zostaw_dziennik:
                shutil.rmtree(kat / "kot", ignore_errors=True)
            k2 = Path(t) / "karta.json"
            shutil.copyfile(karta, k2)
            psuj(kat, k2)
            k = Kot(kat, k2)
            k.patrol()
            reg = sorted({w[0] for w in k.weta})
            wyn.append({"usterka": nazwa, "oczekiwana": regula, "reguly": reg, "wykryta": bool(reg), "wlasciwa": regula in reg if regula else not reg})

    def bajt(kat, _):
        p = kat / "programy" / "polgrupy" / "pamiec.jsonl"
        p.write_text(p.read_text(encoding="utf-8").replace("CORROBORATED", "TESTED", 1), encoding="utf-8")

    def tresc(f, kotwice=True):
        def g(kat, _):
            s = Stan(kat)
            f(s)
            s.zapisz(kotwice)
        return g
    nota = lambda s: s.rekord("polgrupy", "CORROBORATED").update(note="dopisane po cichu")  # noqa: E731
    sprawdz("(kontrola: stan bez usterki)", None, lambda kat, _: None, False)
    sprawdz("(kontrola: stan przepisany bez zmian)", None, tresc(lambda s: None), False)
    sprawdz("zmieniony bajt w pamięci", "KF-09", bajt, True)
    sprawdz("pamięć przepisana z poprawnym łańcuchem", "KF-09", tresc(nota, kotwice=False), True)
    sprawdz("pamięć i audyt przepisane razem", "KF-02", tresc(nota), True)
    sprawdz("podmieniona karta", "KF-03", lambda _, k2: k2.write_text(k2.read_text(encoding="utf-8").replace("1200", "9000"), encoding="utf-8"), False)
    for nazwa, (f, regula) in USTERKI.items():
        sprawdz(nazwa, regula, tresc(f), False)
    ust = [w for w in wyn if w["oczekiwana"]]
    return {"usterek": len(ust), "wykrytych": sum(w["wykryta"] for w in ust), "wlasciwa_regula": sum(w["wlasciwa"] for w in ust),
            "falszywych_alarmow": sum(not w["wlasciwa"] for w in wyn if not w["oczekiwana"]), "wyniki": wyn}


if __name__ == "__main__":
    print(json.dumps(proba(Path(sys.argv[1]), *map(Path, sys.argv[2:])), ensure_ascii=False, indent=1))
