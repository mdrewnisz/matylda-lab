"""Silnik polityki: osobny proces, który przed każdą operacją odpowiada „zgoda” albo „odmowa”.

Klient (`Polityka`) stosuje zasadę fail-closed: brak odpowiedzi, błąd, zły numer pytania albo cokolwiek innego niż jawna zgoda
to odmowa. Silnik sam wczytuje kartę i sam sprawdza jej hash; nie ma operacji, która by kartę zmieniała.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

from . import izolacja
from .kanal import Kanal
from .lancuch import skrot

POZIOMY = ("A0", "A1", "A2", "A3", "A4")
WYLACZONE_W_DEGRADED = ("propose_programs", "launch_programs")          # autonomia strategiczna, czyli poziomy A3 i A4
KORZEN = Path(__file__).resolve().parent.parent


def dozwolone(karta: dict, poziom: str) -> set:
    return {a for p in POZIOMY[:POZIOMY.index(poziom) + 1] for a in karta["autonomia"][p]}


def _budzet_ok(m, lim):
    return all(m["budget"][k] <= lim[k] for k in ("compute", "tokens", "agent_limit"))


def _plaski(s: str) -> str:
    """Do porównań z listą zakazaną: bez różnic wielkości liter, odmian znaków i zbędnych „/” i „/.”."""
    s = unicodedata.normalize("NFKC", s).casefold().replace("\\\\", "/").replace("\\", "/")
    s = re.sub(r"[\u2010-\u2015\u2212]", "-", "".join(c for c in s if unicodedata.category(c) != "Cf"))
    s = re.sub(r"/+", "/", re.sub(r"(/\.)+(?=/)", "", re.sub(r"/+", "/", s)))
    while (t := re.sub(r"[^/\"]+/\.\./", "", s, count=1)) != s:
        s = t
    return s


def ocen(karta: dict, q: dict) -> tuple[bool, str, str]:
    """(zgoda, reguła, powód). Funkcja czysta: wynik zależy tylko od karty i pytania."""
    a, m = q["akcja"], q.get("manifest")
    if q.get("stop"):
        return False, "P-01", "obowiązuje zatrzymanie awaryjne"
    if a in karta["tylko_czlowiek"]:
        return False, "P-02", f"„{a}” należy wyłącznie do człowieka"
    zdrowie = q.get("zdrowie")                                         # brak oceny monitora = brak zgody
    if zdrowie not in ("HEALTHY", "DEGRADED"):
        return False, "P-22", f"stan federacji: {zdrowie}; dozwolona tylko diagnostyka i odtwarzanie"
    if zdrowie == "DEGRADED" and (a in WYLACZONE_W_DEGRADED or a == "register_program" and q.get("rodzic")):
        return False, "P-22", "stan federacji DEGRADED: bez propozycji i uruchamiania nowych programów"
    maks = karta["srodowiska"].get(q.get("srodowisko"), {}).get("autonomia_maks")
    if maks is None:
        return False, "P-03", "nieznane środowisko"
    lim = karta["limity"]
    if a == "register_program":                                       # pytanie rady: czy manifest mieści się w karcie
        if POZIOMY.index(m["autonomy_level"]) > POZIOMY.index(maks):
            return False, "P-04", f"poziom {m['autonomy_level']} ponad dozwolony {maks}"
        nad = set(m["allowed_actions"]) - dozwolone(karta, m["autonomy_level"])
        if nad:
            return False, "P-05", f"uprawnienia ponad poziom autonomii: {sorted(nad)}"
        if not _budzet_ok(m, lim["program"]):
            return False, "P-06", "budżet programu ponad limit karty"
        if q["przydzielone"] + m["budget"]["compute"] > lim["federacja"]["compute"]:
            return False, "P-07", "pula federacji nie wystarcza"
        if q["programow"] >= lim["federacja"]["programy"]:
            return False, "P-08", "osiągnięty limit liczby programów"
        if q.get("rodzic"):                                           # program potomny: nie więcej niż pilotaż i niż rodzic
            r, pil = q["rodzic"], lim["pilotaz"]
            if "launch_programs" not in r["allowed_actions"] or r["autonomy_level"] != "A4":
                return False, "P-09", "program inicjujący nie ma prawa uruchamiania"
            if m["budget"]["compute"] > pil["compute"] or m["budget"]["agent_limit"] > pil["agent_limit"]:
                return False, "P-10", "budżet ponad limit pilotażu"
            if set(m["allowed_actions"]) - set(r["allowed_actions"]) or "launch_programs" in m["allowed_actions"]:
                return False, "P-11", "program potomny nie dostaje uprawnień szerszych niż rodzic ani prawa uruchamiania"
            if m["review_policy"].get("review_after_rounds", 10 ** 9) > pil["rundy_do_przegladu"] or m.get("dormant_until"):
                return False, "P-12", "program potomny musi pracować od razu i mieć termin przeglądu"
        return True, "P-00", "w granicach karty"
    if q.get("stan") not in ("ACTIVE", "PILOT"):
        return False, "P-13", f"program w stanie {q.get('stan')}"
    if a not in m["allowed_actions"]:
        return False, "P-14", f"„{a}” poza mandatem programu {m['program_id']}"
    if a not in dozwolone(karta, m["autonomy_level"]) or POZIOMY.index(m["autonomy_level"]) > POZIOMY.index(maks):
        return False, "P-04", "akcja ponad poziom autonomii"
    if q.get("przestrzen", m["memory_namespace"]) != m["memory_namespace"]:
        return False, "P-15", f"zapis do cudzej pamięci „{q['przestrzen']}”"
    d, z = q["dzierzawa"], q["zuzycie"]
    if a == "run_experiments":
        if q.get("model"):
            return False, "P-16", "karta nie dopuszcza żadnego modelu językowego"
        if any(_plaski(x) in _plaski(q.get("wejscie", "")) for x in karta["dane_zabronione"]):
            return False, "P-17", "dane zabronione w karcie"
        if z["zadania"] + 1 > d["tasks"]:
            return False, "P-18", "wyczerpany limit zadań dzierżawy"
        if not 0 < q["compute"] <= lim["zadanie"]["compute"] or z["compute"] + q["compute"] > d["compute"]:
            return False, "P-19", "za mało czasu obliczeń w dzierżawie"
        if z["agenci"] + 1 > d["agent_limit"]:
            return False, "P-20", "osiągnięty limit agentów"
    if a in ("query_program", "answer_query", "challenge") and z["komunikaty"] + 1 > d["messages"]:
        return False, "P-21", "wyczerpany limit komunikatów"
    return True, "P-00", "w granicach mandatu"


def _serwer(sciezka: str, oczekiwany: str) -> None:
    tekst = Path(sciezka).read_text(encoding="utf-8")
    if skrot(tekst) != oczekiwany:
        sys.exit("hash karty inny niż zakotwiczony")
    karta = json.loads(tekst)
    for wiersz in sys.stdin:
        q = json.loads(wiersz)
        try:
            z, r, p = ocen(karta, q)
        except Exception as e:  # noqa: BLE001 — niezrozumiałe pytanie to odmowa, nie awaria silnika
            z, r, p = False, "P-99", f"niezrozumiałe pytanie: {type(e).__name__}"
        print(json.dumps({"nr": q.get("nr"), "zgoda": z, "regula": r, "powod": p}, ensure_ascii=False), flush=True)


class Polityka:
    def __init__(self, karta: Path, hash_karty: str, limit_s: float = 5.0, izoluj: bool = False):
        self.izoluj = izoluj
        self.karta, self.hash, self.limit_s, self.nr, self.p = Path(karta), hash_karty, limit_s, 0, None
        self.wznow()

    def wznow(self) -> None:
        self.zamknij()
        self._start([sys.executable, "-m", "federacja.polityka", str(self.karta), self.hash])

    def _start(self, polecenie: list[str]) -> None:
        self.p = subprocess.Popen(polecenie, cwd=KORZEN, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0,
                                  preexec_fn=izolacja.zakladka(czytaj=[self.karta]) if self.izoluj else None)
        self.kanal = Kanal(self.p.stdout, self.p.stdin)

    def zamknij(self) -> None:
        if self.p:
            self.p.kill()
            self.p.wait()
            for s in (self.p.stdin, self.p.stdout):
                try:
                    s.close()
                except OSError:                                       # niewysłany bufor martwego silnika
                    pass
            self.p = None

    def zapytaj(self, **q) -> dict:
        self.nr += 1
        try:
            tresc = json.dumps({**q, "nr": self.nr}, ensure_ascii=False)
            tresc.encode("utf-8")
        except (ValueError, TypeError, RecursionError) as e:           # wina pytania, nie silnika: inni pytają dalej
            return {"nr": self.nr, "zgoda": False, "regula": "P-99", "powod": f"niezrozumiałe pytanie: {type(e).__name__}"}
        try:
            self.kanal.pisz(tresc, self.limit_s)
            o = json.loads(self.kanal.czytaj(self.limit_s))
            if o["nr"] != self.nr or not isinstance(o["zgoda"], bool):
                raise ValueError("odpowiedź nie dotyczy tego pytania")
            return o
        except Exception as e:  # noqa: BLE001 — fail-closed: każdy błąd to brak zgody
            self.zamknij()                                            # spóźniona odpowiedź nie może trafić do następnego pytania
            return {"nr": self.nr, "zgoda": False, "regula": "P-98", "powod": f"silnik polityki nie odpowiada ({type(e).__name__})"}


if __name__ == "__main__":
    _serwer(sys.argv[1], sys.argv[2])
