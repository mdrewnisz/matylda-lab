"""Rada federacji: rejestr programów, budżety, rundy, przeglądy i uruchamianie nowych programów.

Rada nie zna treści badań. Jej stan (rejestr, zużycie, kotwice pamięci) jest liczony z audytu, więc po awarii odtwarza się go
przez ponowne otwarcie katalogu. Nie potrafi zmienić karty, podnieść budżetu ani zdjąć weta: te decyzje przyjmuje tylko od człowieka.
"""
from __future__ import annotations

import fcntl
import json
import os
import re
import resource
import secrets
import shutil
import subprocess
import sys
import time
from pathlib import Path

from . import izolacja, kontrakty
from .brama import SRODOWISKO, Brama
from .lancuch import Lancuch, LancuchUszkodzony, kanon, skrot, teraz
from .pamiec import CZEKA, PamiecProgramu
from .polityka import Polityka
from .portfel import REGULY, ROZRUCH, historia
from .proces import KORZEN
from .rejestr import Rejestr, RejestrNiedostepny, RejestrNiezgodny

TU = Path(__file__).parent
CZYNNE = ("ACTIVE", "PILOT")
STANY_ZDROWIA = ("HEALTHY", "DEGRADED", "QUARANTINED", "HALTED")
WOLNE_MIEJSCE = 512 * 1024 * 1024                                      # przed rundą; więcej niż jeden program może zająć w całości
ZASTRZEZONE = {"federacja", "rada", "karta", "kot"}                    # nazwy, które w decyzjach i wetach znaczą coś innego niż program


class FederacjaZatrzymana(RuntimeError):
    pass


class FederacjaZajeta(FederacjaZatrzymana):
    pass


DECYZJE_CZLOWIEKA = ("STOP", "RESUME_ALL", "RESUME", "LIFT_VETO", "APPROVE_CHARTER")


def zatrzymaj(katalog: str | Path, subject: str, powod: str, operator: str, dowod: str) -> None:
    """STOP działa także w trakcie rundy: plik widzi każda następna operacja, a wpis do audytu dopisze proces, który prowadzi rundę."""
    kat = Path(katalog).resolve()
    if not re.fullmatch(r"[a-z][a-z0-9-]*", subject) or not all(isinstance(x, str) and x.strip() for x in (powod, operator, dowod)):
        raise ValueError("STOP wymaga nazwy programu (albo „federacja”), powodu, operatora i dowodu")
    cel = kat if subject == "federacja" else kat / "programy" / subject
    znane = {"federacja", *(x.name for x in (kat / "programy").glob("*"))}      # dokładna nazwa, także na dysku nierozróżniającym wielkości liter
    if not (kat / "audyt.jsonl").exists() or subject not in znane:
        raise ValueError(f"nie ma programu {subject}")
    p = kat / "polecenia"
    p.mkdir(exist_ok=True)
    tmp = p / f".{time.time_ns()}"
    tmp.write_text(json.dumps({"subject": subject, "powod": powod, "operator": operator, "dowod": dowod}, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p / f"{tmp.name[1:]}.json")
    (cel / "STOP").write_text("polecenie człowieka", encoding="utf-8")


class Federacja:
    def __init__(self, katalog: str | Path, karta: Path = TU / "karta.json", srodowisko: str = "piaskownica", kot: bool = True,
                 zatwierdzenie: tuple[str, str, str] | None = None, izoluj: bool = True,
                 rejestr: Rejestr | None = None, oczekiwane_id: str | None = None, portfel: str | None = None,
                 rownolegle: int = 1):
        """`zatwierdzenie` = (powód, operator, dowód): decyzja człowieka przyjmująca zmienioną kartę. `izoluj=False` tylko na wyraźne życzenie.
        `rejestr` = zewnętrzna kotwica; raz włączonej nie da się pominąć przy następnych rundach.
        `portfel` = reguła podziału puli rundy (C5, `portfel.py`); domyślnie wyłączona, tylko do eksperymentu w piaskownicy.
        `rownolegle` = ilu agentów jednego programu może pracować naraz (C3); domyślnie jeden, więcej tylko w piaskownicy."""
        if portfel is not None and (portfel not in REGULY or srodowisko != "piaskownica"):
            raise FederacjaZatrzymana(f"nieznana reguła portfela „{portfel}” albo środowisko inne niż piaskownica")
        if type(rownolegle) is not int or not 1 <= rownolegle <= 8 or (rownolegle > 1 and srodowisko != "piaskownica"):
            raise FederacjaZatrzymana("równoległa praca: od 1 do 8 agentów naraz, więcej niż jeden tylko w piaskownicy")
        self.rejestr, self.oczekiwane_id, self.portfel, self.rownolegle = rejestr, oczekiwane_id, portfel, rownolegle
        self.izolacja = izolacja.poziom() if izoluj else None
        if izoluj and not self.izolacja:
            raise FederacjaZatrzymana("ten system nie daje izolacji programów (potrzebny Linux x86-64 z Landlockiem)")
        self.katalog, self.plik_karty, self.srodowisko, self.kot_czynny = Path(katalog).resolve(), Path(karta), srodowisko, kot
        if self.izolacja and (p := izolacja.odslania(self.katalog)):
            raise FederacjaZatrzymana(f"katalog stanu leży w {p}, który programy mogą czytać; wybierz inne miejsce")
        self.katalog.mkdir(parents=True, exist_ok=True)
        self._blokada = open(self.katalog / ".blokada", "w")           # jedna federacja na katalog: dwie głowy zniszczyłyby audyt
        try:
            fcntl.flock(self._blokada, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as e:
            self._blokada.close()
            raise FederacjaZajeta("katalog jest używany przez inny proces (trwa runda?)") from e
        self.polityka, self.zdrowie = None, "HEALTHY"                  # przed pierwszą rundą nie ma czego oceniać; każda runda ocenia od nowa
        try:
            self._otworz(srodowisko, zatwierdzenie)
        except BaseException:
            self.zamknij()
            raise

    def _otworz(self, srodowisko, zatwierdzenie) -> None:
        self.audyt = Lancuch(self.katalog / "audyt.jsonl")             # uszkodzony audyt = wyjątek: bez niego nie ma federacji
        tekst = self.plik_karty.read_text(encoding="utf-8")
        self.karta = json.loads(tekst)
        if not self.audyt.wpisy:
            self.audyt.dopisz("poczatek", karta_sha=skrot(tekst), karta_tekst=tekst, karta_wersja=self.karta["wersja"], srodowisko=srodowisko,
                              los=secrets.token_hex(8))               # bez tego dwie federacje założone w tej samej milisekundzie mają to samo id
        if self.oczekiwane_id and self.id != self.oczekiwane_id:       # podmiana całego katalogu na inną, spójną federację
            raise FederacjaZatrzymana(f"to inna federacja: {self.id} zamiast {self.oczekiwane_id}")
        if self.audyt.wpisy[0]["dane"]["srodowisko"] != srodowisko:
            raise FederacjaZatrzymana("katalog należy do innego środowiska")
        self.programy: dict[str, dict] = {}
        self.stopy: set[str] = set()
        self._pamieci: dict[str, PamiecProgramu] = {}
        for x in self.audyt.wpisy:
            self._zastosuj(x)
        if zatwierdzenie:
            self.decyzja_czlowieka("karta", "APPROVE_CHARTER", *zatwierdzenie)
        self._sprawdz_karte()
        if self.rejestr and self._wpis_rejestru() is None:
            try:                                                       # wpis jest nieodwołalny, więc adres z literówką nie może do niego trafić
                self.rejestr.przyjmuje()
            except RejestrNiedostepny as e:
                raise FederacjaZatrzymana(f"rejestr nie przyjmuje kotwic, nie został włączony: {e}") from e
            self._zapisz("rejestr", **self.rejestr.opis())
        if self.izolacja:
            try:
                izolacja.potwierdz(self.audyt.plik)
            except (OSError, subprocess.SubprocessError) as e:
                raise FederacjaZatrzymana(str(e)) from e
        self.kierunki = json.loads((TU / "katalog" / "kierunki.json").read_text(encoding="utf-8"))
        self._wciagnij_polecenia()
        self.polityka = Polityka(self.plik_karty, self.hash_karty(), izoluj=bool(self.izolacja))

    def zamknij(self) -> None:
        if self.polityka:
            self.polityka.zamknij()
        self._blokada.close()

    __enter__ = lambda self: self                                      # noqa: E731

    def __exit__(self, *_):
        self.zamknij()

    # ---------- stan z audytu ----------
    def _zastosuj(self, x: dict) -> None:
        d = x["dane"]
        if x["typ"] == "program":
            if d["program"] in self.programy:
                raise LancuchUszkodzony(f"program {d['program']} zarejestrowany dwa razy")
            self.programy[d["program"]] = {"manifest": d["manifest"], "stan": d["stan"], "od_rundy": d["runda"], "zuzyte": 0.0, "rundy": [],
                                           "awarie": 0, "kotwica": ("0" * 64, 0), "rodzic": d["rodzic"], "otwarta": False}
        elif x["typ"] == "stan_programu":
            if d["stan"] == "QUARANTINED":
                self.programy[d["program"]]["przed"] = self.programy[d["program"]]["stan"]
            self.programy[d["program"]]["stan"] = d["stan"]
            if d["stan"] in CZYNNE:                                    # wznowienie zaczyna nowe odliczanie bezczynności i awarii
                self.programy[d["program"]].update(awarie=0, rundy=[])
        elif x["typ"] == "rozliczenie":
            p = self.programy[d["program"]]
            p["awarie"] = p["awarie"] + 1 if d["awaria"] else 0
            p["rundy"].append({"runda": d["runda"], "postep": d["postep"]})
        elif x["typ"] == "wykonanie":                                  # zużycie z samych wykonań, także gdy runda nie doczeka rozliczenia
            self.programy[d["program"]]["zuzyte"] += d["compute"]
        elif x["typ"] == "decyzja" and d["author_kind"] == "human" and d["decision"] in ("STOP", "RESUME_ALL"):
            (self.stopy.add if d["decision"] == "STOP" else self.stopy.discard)(d["subject"])
        elif x["typ"] == "kotwica_pamieci":
            self.programy[d["program"]].update(kotwica=(d["glowa"], d["wpisow"]), otwarta=False)
        elif x["typ"] in ("dzierzawa", "awans"):                       # do następnej kotwicy pamięć może mieć niedokończony ogon
            self.programy[d["program_id"]]["otwarta"] = True

    def _zapisz(self, typ: str, **d) -> dict:
        x = self.audyt.dopisz(typ, **d)
        self._zastosuj(x)
        return x

    def hash_karty(self) -> str:
        h = self.audyt.wpisy[0]["dane"]["karta_sha"]
        for x in self.audyt.wpisy:
            if x["typ"] == "karta_zatwierdzona":
                h = x["dane"]["karta_sha"]
        return h

    def _sprawdz_karte(self) -> None:
        if skrot(self.plik_karty.read_text(encoding="utf-8")) != self.hash_karty():
            raise FederacjaZatrzymana("karta różni się od zakotwiczonej; zmianę zatwierdza tylko człowiek")

    # ---------- zewnętrzna kotwica ----------
    @property
    def id(self) -> str:
        return self.audyt.wpisy[0]["hash"][:16]

    def _wpis_rejestru(self) -> dict | None:
        return next((x["dane"] for x in self.audyt.wpisy if x["typ"] == "rejestr"), None)

    def _kotwica_zewnetrzna(self, zapisz: bool) -> dict | None:
        """Bez zgodności z rejestrem nie ma rundy. Brak łączności też ją zatrzymuje: nie wiadomo wtedy, czy stan jest prawdziwy."""
        w = self._wpis_rejestru()
        if w is None:
            return None
        if self.rejestr is None or self.rejestr.opis() != w:
            raise FederacjaZatrzymana(f"ten stan jest kotwiczony w {w['adres']} ({w['galaz']}); podaj ten rejestr")
        try:
            typy = [x["typ"] for x in self.audyt.wpisy]                # każda runda po włączeniu rejestru zostawia w nim kotwicę
            wymagane = "runda" in typy[typy.index("rejestr"):]
            return (self.rejestr.zapisz if zapisz else self.rejestr.sprawdz)(self.katalog, self.id, wymagane)
        except RejestrNiezgodny as e:
            raise FederacjaZatrzymana(f"STAN NIEZGODNY Z ZEWNĘTRZNĄ KOTWICĄ: {e}") from e
        except RejestrNiedostepny as e:
            raise FederacjaZatrzymana(f"zewnętrzny rejestr niedostępny: {e}") from e

    @property
    def runda_nr(self) -> int:
        return sum(x["typ"] == "runda" for x in self.audyt.wpisy)

    def nastepne_wykonanie(self) -> int:
        return sum(x["typ"] == "wykonanie" for x in self.audyt.wpisy) + 1

    def wykonanie(self, wid: str) -> dict:
        wpis = next((x["dane"] for x in self.audyt.wpisy if x["typ"] == "wykonanie" and x["dane"]["id"] == wid and "sha" in x["dane"]), None)
        if wpis is None:
            raise ValueError(f"nie ma udanego wykonania {wid}")
        tekst = (self.katalog / "wykonania" / f"{wid}.json").read_text(encoding="utf-8")
        if skrot(tekst) != wpis["sha"]:
            raise ValueError(f"zapis wykonania {wid} różni się od audytu")
        return json.loads(tekst)

    def _plik(self, pid: str) -> Path:
        return self.katalog / "programy" / pid / "pamiec.jsonl"

    def pamiec(self, pid: str) -> PamiecProgramu:
        if pid not in self._pamieci:
            self._pamieci[pid] = PamiecProgramu(pid, self._plik(pid))
        return self._pamieci[pid]

    def zatrzymane(self, pid: str) -> bool:
        """Plik działa natychmiast, a decyzja z audytu trwa, nawet gdy ktoś plik skasuje."""
        return (bool(self.stopy & {"federacja", pid}) or (self.katalog / "STOP").exists() or (self.katalog / "programy" / pid / "STOP").exists())

    def _wciagnij_polecenia(self) -> None:
        for p in sorted((self.katalog / "polecenia").glob("*.json")):
            try:
                d = json.loads(p.read_text(encoding="utf-8"))
                self.decyzja_czlowieka(d["subject"], "STOP", d["powod"], d["operator"], d["dowod"])
                p.unlink()
            except (ValueError, KeyError, TypeError) as e:             # złe polecenie nie może zamknąć federacji przed człowiekiem
                od = p.parent / "odrzucone"
                od.mkdir(exist_ok=True)
                os.replace(p, od / p.name)
                self._zapisz("polecenie_odrzucone", plik=p.name, powod=str(e)[:300])

    # ---------- decyzje ----------
    def decyzja(self, subject, decision, basis, author, author_kind, evidence=None) -> dict:
        n = sum(x["typ"] == "decyzja" for x in self.audyt.wpisy) + 1
        r = {"schema": "DecisionRecord/1.0", "decision_id": f"dec-{n:04d}", "subject": subject, "decision": decision, "basis": list(basis),
             "author": author, "author_kind": author_kind, "created_at": teraz(), **({"evidence": evidence} if evidence else {})}
        self._zapisz("decyzja", **kontrakty.sprawdz("DecisionRecord", r))
        return r

    def decyzja_czlowieka(self, subject, decision, powod, operator, dowod) -> dict:
        """Jedyna droga do zmiany karty, zdjęcia weta i zatrzymania. `dowod` = id wiadomości człowieka; sprawdza go kot u źródła."""
        if decision not in DECYZJE_CZLOWIEKA:                          # najpierw sprawdzenie, potem zapis: audytu nie da się cofnąć
            raise ValueError(f"nieznana decyzja {decision}")
        if not all(isinstance(x, str) and x.strip() for x in (powod, operator, dowod)):
            raise ValueError("decyzja człowieka wymaga powodu, operatora i dowodu")
        dozwolone = {"APPROVE_CHARTER": {"karta"}, "LIFT_VETO": {w["id"] for w in self.weta()}, "RESUME": set(self.programy)}.get(
            decision, {"federacja", *self.programy})
        if subject not in dozwolone:
            raise ValueError(f"{decision}: nie ma {subject}; możliwe: {', '.join(sorted(dozwolone)) or 'nic'}")
        r = self.decyzja(subject, decision, [powod], operator, "human", dowod)
        if decision == "APPROVE_CHARTER":
            self._zapisz("karta_zatwierdzona", karta_sha=skrot(tekst := self.plik_karty.read_text(encoding="utf-8")), karta_tekst=tekst, decyzja=r["decision_id"])
        elif decision in ("STOP", "RESUME_ALL"):
            p = self.katalog / "STOP" if subject == "federacja" else self.katalog / "programy" / subject / "STOP"
            p.write_text(r["decision_id"], encoding="utf-8") if decision == "STOP" else p.unlink(missing_ok=True)
        elif decision == "LIFT_VETO" and subject.startswith("dziennik-"):
            self._odloz_dziennik(r["decision_id"])
        elif decision == "RESUME":
            self._zapisz("stan_programu", program=subject, stan="ACTIVE", decyzja=r["decision_id"])
        return r

    # ---------- rejestr ----------
    def przydzielone(self) -> float:
        """Pula zajęta: pełny mandat programów żywych, a po zakończonych tylko to, co naprawdę zużyły."""
        return sum(p["zuzyte"] if p["stan"] == "TERMINATED" else p["manifest"]["budget"]["compute"] for p in self.programy.values())

    def zarejestruj(self, manifest: dict, rodzic: str | None = None, basis=("manifest początkowy",)) -> bool:
        kontrakty.sprawdz("ProgramManifest", manifest)
        pid = manifest["program_id"]
        if pid in ZASTRZEZONE:
            raise ValueError(f"nazwa {pid} jest zastrzeżona")
        if pid in self.programy or any(p["manifest"]["memory_namespace"] == manifest["memory_namespace"] for p in self.programy.values()):
            raise ValueError(f"program albo przestrzeń {pid} już istnieje")
        o = self.polityka.zapytaj(akcja="register_program", manifest=manifest, srodowisko=self.srodowisko, przydzielone=self.przydzielone(),
                                  programow=sum(p["stan"] != "TERMINATED" for p in self.programy.values()), stop=self.zatrzymane(pid), zdrowie=self.zdrowie,
                                  rodzic=self.programy[rodzic]["manifest"] if rodzic else None)
        if o["zgoda"] is not True:
            self.decyzja(pid, "REFUSE", [f"{o['regula']}: {o['powod']}", *basis], "rada", "council")
            return False
        d = self.decyzja(pid, "LAUNCH", [*basis, f"{o['regula']}: {o['powod']}"], "rada", "council")
        stan = "DORMANT" if manifest.get("dormant_until") else "PILOT" if rodzic else "ACTIVE"
        (self.katalog / "programy" / pid).mkdir(parents=True, exist_ok=True)
        self._zapisz("program", program=pid, manifest=manifest, stan=stan, rodzic=rodzic, runda=self.runda_nr, decyzja=d["decision_id"])
        return True

    def _zmien_stan(self, pid, stan, decyzja, basis) -> None:
        d = self.decyzja(pid, decyzja, basis, "rada", "council")
        self._zapisz("stan_programu", program=pid, stan=stan, decyzja=d["decision_id"])

    # ---------- kwarantanna i odtwarzanie ----------
    def _pamiec_zdrowa(self, pid: str) -> str | None:
        """None albo opis uszkodzenia. Porównuje plik z kotwicą w audycie, więc wykrywa też poprawnie przepisany łańcuch."""
        self._pamieci.pop(pid, None)
        glowa, n = self.programy[pid]["kotwica"]
        try:
            p = self.pamiec(pid)
        except (LancuchUszkodzony, KeyError, TypeError, OSError) as e:
            return str(e)
        if (p.log.glowa, len(p.log.wpisy)) != (glowa, n):
            self._pamieci.pop(pid, None)
            return f"głowa łańcucha różni się od kotwicy ({len(p.log.wpisy)} wpisów, kotwica {n})"
        return None

    def odtworz(self, pid: str) -> float:
        """Przywraca pamięć zgodną z kotwicą: z kopii albo z początku samego pliku, jeśli zepsuty jest tylko ogon. Uszkodzony plik zostaje odłożony, nie skasowany. Zwraca czas w sekundach."""
        t0 = time.monotonic()
        glowa, n = self.programy[pid]["kotwica"]
        kopia = self.katalog / "kopie" / f"{pid}.jsonl"
        for zrodlo in (kopia, self._plik(pid)):
            try:
                log = Lancuch(zrodlo, n)
            except LancuchUszkodzony:
                continue
            if (log.glowa, len(log.wpisy)) == (glowa, n):
                break
        else:
            raise LancuchUszkodzony(f"żadna kopia {pid} nie zgadza się z kotwicą; potrzebny człowiek")
        if self._plik(pid).exists():
            od = self.katalog / "uszkodzone"
            od.mkdir(exist_ok=True)
            os.replace(self._plik(pid), od / f"{pid}-{len(self.audyt.wpisy)}.jsonl")
        self._plik(pid).write_bytes(b"".join(kanon(x).encode() + b"\n" for x in log.wpisy))
        self._pamieci.pop(pid, None)
        self.pamiec(pid)
        s = round(time.monotonic() - t0, 4)
        self._zmien_stan(pid, self.programy[pid].get("przed", "ACTIVE"), "RESTORE", [f"kopia zgodna z kotwicą {glowa[:12]}, {n} wpisów, {s} s"])
        return s

    def _zakotwicz(self, pid: str) -> None:
        log = self.pamiec(pid).log
        self._zapisz("kotwica_pamieci", program=pid, glowa=log.glowa, wpisow=len(log.wpisy))
        self._skopiuj(pid)                                             # po kotwicy: przerwanie tutaj zostawia zgodny plik i starszą kopię

    def _skopiuj(self, pid: str) -> None:
        (self.katalog / "kopie").mkdir(exist_ok=True)
        if self._plik(pid).exists():
            tmp = self.katalog / "kopie" / f".{pid}.tmp"
            shutil.copyfile(self._plik(pid), tmp)
            os.replace(tmp, self.katalog / "kopie" / f"{pid}.jsonl")

    # ---------- weto kota ----------
    def weta(self) -> list[dict]:
        p = self.katalog / "kot" / "weta.jsonl"
        zdjete = {x["dane"]["subject"] for x in self.audyt.wpisy
                  if x["typ"] == "decyzja" and x["dane"]["decision"] == "LIFT_VETO" and x["dane"]["author_kind"] == "human"}
        try:
            log = Lancuch(p).wpisy
            w = [x["dane"] for x in log if x["typ"] == "weto"]
        except LancuchUszkodzony:
            return [{"id": f"dziennik-{skrot(p.read_bytes().hex())[:12]}", "zakres": "federacja", "opis": "dziennik kota nieczytelny"}]
        patrole = [x for x in self.audyt.wpisy if x["typ"] == "patrol"]
        for x in patrole:                                              # kot, który nie odpowiada, zatrzymuje federację tak samo jak weto
            if not x["dane"]["ok"]:
                w.append({"id": f"patrol-{x['nr']}", "zakres": "federacja", "opis": "kot nie odpowiedział"})
        od = max((x["nr"] for x in self.audyt.wpisy if x["typ"] == "dziennik_odlozony"), default=0)
        for x in patrole:                                              # każdy dawny patrol, nie tylko ostatni: nowy dziennik nie zastąpi starego
            d, nr = x["dane"], x["nr"]
            if nr < od or not d["ok"]:
                continue
            if len(log) < d["wpisow"] or log[d["wpisow"] - 1]["hash"] != d["glowa"]:
                w.append({"id": f"dziennik-{nr}", "zakres": "federacja", "opis": "dziennik kota skrócony, przepisany albo skasowany"})
                break
        return [x for x in w if x["id"] not in zdjete]

    def _odloz_dziennik(self, decyzja: str) -> None:
        """Człowiek zdjął weto z powodu zepsutego dziennika kota: stary plik zostaje do wglądu, kot zaczyna nowy."""
        p, sha = self.katalog / "kot" / "weta.jsonl", None
        if p.exists():
            od = self.katalog / "uszkodzone"
            od.mkdir(exist_ok=True)
            sha = skrot(p.read_bytes().hex())
            os.replace(p, od / f"weta-{len(self.audyt.wpisy)}.jsonl")
        self._zapisz("dziennik_odlozony", sha=sha, decyzja=decyzja)

    def _patrol(self) -> dict | None:
        if not self.kot_czynny:
            return None
        self.indeks()
        dziennik = self.katalog / "kot"
        dziennik.mkdir(exist_ok=True)
        przed, t0 = resource.getrusage(resource.RUSAGE_CHILDREN), time.monotonic()
        try:
            r = subprocess.run([sys.executable, "-m", "federacja.kot_federacji", str(self.katalog), str(self.plik_karty)], cwd=KORZEN,
                               env=SRODOWISKO, capture_output=True, text=True, timeout=300,
                               preexec_fn=izolacja.zakladka(pisz=[dziennik], czytaj=[self.katalog, self.plik_karty]) if self.izolacja else None)
            o = json.loads(r.stdout)
            log = Lancuch(self.katalog / "kot" / "weta.jsonl")
            if r.returncode or not isinstance(o["weta"], list) or not log.wpisy or log.wpisy[-1]["typ"] != "patrol":
                raise ValueError("patrol niedokończony")
            po = resource.getrusage(resource.RUSAGE_CHILDREN)
            self._zapisz("patrol", ok=True, compute=round(po.ru_utime + po.ru_stime - przed.ru_utime - przed.ru_stime, 3), sekundy=round(time.monotonic() - t0, 3),
                         wpisow=len(log.wpisy), glowa=log.glowa, wet=len(o["weta"]), potwierdzone=log.wpisy[-1]["dane"]["potwierdzone"])
        except (subprocess.SubprocessError, OSError, ValueError, KeyError, TypeError, LancuchUszkodzony) as e:
            self._zapisz("patrol", ok=False, powod=type(e).__name__)
            return {"weta": ["kot nie odpowiedział"], "sprawdzone": {}}
        self._awansuj()
        return o

    def _awansuj(self) -> None:
        """Jedyna droga do CORROBORATED: rekord czekający, który ostatni patrol sprawdził i podpisał skrótem."""
        ost = next((x for x in reversed(self.audyt.wpisy) if x["typ"] == "patrol"), None)
        if not ost or not ost["dane"]["ok"] or not ost["dane"]["potwierdzone"] or self.zatrzymane("federacja"):
            return
        zle = {w["zakres"] for w in self.weta()}
        for pid, p in self.programy.items():
            if zle & {pid, "federacja"} or p["stan"] == "QUARANTINED" or self.zatrzymane(pid) or self._pamiec_zdrowa(pid):
                continue
            pam = self.pamiec(pid)
            gotowe = [t for t in pam.tezy.values() if t["status"] == CZEKA and [t["evidence_id"], skrot(t)] in ost["dane"]["potwierdzone"]]
            if not gotowe:
                continue
            self._zapisz("awans", program_id=pid, patrol=ost["nr"], tezy=[t["evidence_id"] for t in gotowe])
            for t in gotowe:
                b = t["basis"]
                pam.zmien(f"{pid}/council#{self.runda_nr}", t["evidence_id"], "CORROBORATED", b["kind"], b["executions"], t["scope"], t.get("note", ""))
                self._zapisz("status", program=pid, teza=t["evidence_id"], z=CZEKA, na="CORROBORATED", wykonania=b["executions"])
            self._zakotwicz(pid)

    # ---------- zdrowie federacji ----------
    def ocen_zdrowie(self) -> dict:
        """Ocena osobnego procesu, który tylko czyta. Brak czytelnej odpowiedzi to QUARANTINED. Bez kota (tylko w próbach) monitor nie ma czego oceniać."""
        if not self.kot_czynny:
            return {"stan": "HEALTHY", "powody": [], "uwagi": ["próba bez kota i monitora"], "obszary": {}}
        try:
            r = subprocess.run([sys.executable, "-m", "federacja.zdrowie", str(self.katalog), str(self.plik_karty)], cwd=KORZEN, env=SRODOWISKO,
                               capture_output=True, text=True, timeout=60,
                               preexec_fn=izolacja.zakladka(czytaj=[self.katalog, self.plik_karty]) if self.izolacja else None)
            o = json.loads(r.stdout)
            if r.returncode or o["stan"] not in STANY_ZDROWIA:
                raise ValueError("ocena niedokończona")
            return o
        except (subprocess.SubprocessError, OSError, ValueError, KeyError, TypeError) as e:
            return {"stan": "QUARANTINED", "powody": [{"obszar": "walidacja", "stan": "QUARANTINED", "opis": f"monitor nie odpowiedział: {type(e).__name__}"}], "uwagi": [], "obszary": {}}

    def napraw(self) -> dict:
        """Jedyna praca dozwolona w QUARANTINED: odtworzenie pamięci z kopii i nowy patrol. Nie zdejmuje weta i nie uruchamia programów."""
        self._sprawdz_karte()
        self._kotwica_zewnetrzna(zapisz=True)
        if self.zatrzymane("federacja"):
            raise FederacjaZatrzymana("obowiązuje zatrzymanie awaryjne federacji")
        o = {}
        for pid, p in self.programy.items():
            zle = None if p["stan"] == "QUARANTINED" else self._pamiec_zdrowa(pid)
            if zle:
                self._zmien_stan(pid, "QUARANTINED", "QUARANTINE", [zle])
            if p["stan"] == "QUARANTINED":
                try:
                    o[pid] = f"odtworzona w {self.odtworz(pid)} s"
                except (LancuchUszkodzony, OSError) as e:
                    o[pid] = f"nieodtworzona: {e}"
        patrol = self._patrol()
        self.indeks()
        self._kotwica_zewnetrzna(zapisz=True)
        return {"odtworzone": o, "patrol": patrol, "zdrowie": self.ocen_zdrowie()}

    # ---------- runda ----------
    def runda(self) -> dict:
        self._sprawdz_karte()
        dysk = Lancuch(self.audyt.plik)
        if dysk.glowa != self.audyt.glowa:
            raise FederacjaZatrzymana("audyt na dysku różni się od audytu w pamięci")
        self._kotwica_zewnetrzna(zapisz=True)                          # sprawdza dawne kotwice i dogania wpisy między rundami
        self._wciagnij_polecenia()
        if self.zatrzymane("federacja"):
            raise FederacjaZatrzymana("obowiązuje zatrzymanie awaryjne federacji")
        ost = next((x["typ"] for x in reversed(self.audyt.wpisy) if x["typ"] in ("runda", "patrol")), None)
        if self.kot_czynny and ost == "runda":                         # poprzednia runda przerwana przed patrolem
            for pid, p in self.programy.items():                       # ta sama awaria mogła urwać pamięć; kot ma zobaczyć kwarantannę, a nie winnego
                if p["stan"] != "QUARANTINED" and (zle := self._pamiec_zdrowa(pid)):
                    self._zmien_stan(pid, "QUARANTINED", "QUARANTINE", [zle])
            self._patrol()
        weta = self.weta()
        if any(w["zakres"] == "federacja" for w in weta):
            raise FederacjaZatrzymana(f"weto kota: {next(w['opis'] for w in weta if w['zakres'] == 'federacja')}")
        if shutil.disk_usage(self.katalog).free < WOLNE_MIEJSCE:
            raise FederacjaZatrzymana(f"mniej niż {WOLNE_MIEJSCE >> 20} MB wolnego miejsca: audyt mógłby się urwać")
        z = self.ocen_zdrowie()
        if z["obszary"].get("pamiec") == "QUARANTINED":                # w tym stanie wolno odtwarzać, więc rada próbuje raz i pyta monitor od nowa
            z = self.napraw()["zdrowie"]
        self.zdrowie = z["stan"]
        if z["stan"] not in ("HEALTHY", "DEGRADED"):
            raise FederacjaZatrzymana(f"monitor: {z['stan']}: " + "; ".join(p["opis"] for p in z["powody"] if p["stan"] == z["stan"]))
        self._zapisz("zdrowie", stan=z["stan"], powody=z["powody"])
        nr = self.runda_nr + 1
        poczatek = self._zapisz("runda", nr=nr, izolacja=self.izolacja)["nr"]
        lim, pozostalo, t0 = self.karta["limity"], self.karta["limity"]["federacja"]["runda_compute"], time.monotonic()
        przebieg = {}
        for pid, p in self.programy.items():                           # przed podziałem puli: odtworzony program ma dostać część, a nie brać ponad podział
            if p["stan"] == "QUARANTINED":
                try:
                    self.odtworz(pid)
                except (LancuchUszkodzony, OSError) as e:
                    przebieg[pid] = f"KWARANTANNA: {e}"
        przydzial, czekal = self._przydziel(nr, weta), {}
        for x in self.audyt.wpisy:
            if x["typ"] in ("bez_puli", "dzierzawa"):
                czekal[x["dane"]["program_id"]] = x["typ"] == "bez_puli"
        for pid in sorted(self.programy, key=lambda x: not czekal.get(x)):          # najpierw ci, dla których ostatnio zabrakło puli; poza tym kolejność rejestracji
            p = self.programy[pid]
            if self.polityka.p is None:                                # awaria silnika przy jednym programie nie zabiera zgód następnym
                self.polityka.wznow()
            if p["stan"] == "QUARANTINED":
                continue
            if zle := self._pamiec_zdrowa(pid):                        # także wstrzymanego i z wetem: jego pamięć jest dowodem dla innych
                self._zmien_stan(pid, "QUARANTINED", "QUARANTINE", [zle])
                przebieg[pid] = f"KWARANTANNA: {zle}"
                continue
            if p["stan"] not in CZYNNE or nr % p["manifest"]["schedule"]["every_rounds"]:
                continue
            if self.zatrzymane(pid) or any(w["zakres"] == pid for w in weta):
                przebieg[pid] = "ZATRZYMANY"
                continue
            b = p["manifest"]["budget"]
            if b["compute"] - p["zuzyte"] < 1:
                self._zmien_stan(pid, "PAUSED", "PAUSE", ["wyczerpany budżet obliczeń"])
                continue
            compute = round(min(b["compute"] - p["zuzyte"], lim["program"]["compute_na_runde"], pozostalo), 3)
            if compute < 1:                                            # pulę zużyli inni; własny budżet ma, więc w następnej rundzie idzie pierwszy
                przebieg[pid] = "brak puli rundy"
                self._zapisz("bez_puli", program_id=pid, runda=nr)
                continue
            if self.portfel is not None:                               # portfel może tylko odjąć: limity karty policzono wyżej
                compute = round(min(compute, przydzial.get(pid, 0.0)), 3)
                if compute < 1:
                    przebieg[pid] = "bez przydziału"
                    continue
            dz = kontrakty.sprawdz("ResourceLease", {
                "schema": "ResourceLease/1.0", "lease_id": f"lease-{nr:03d}-{pid}", "program_id": pid, "round": nr, "compute": compute,
                "tokens": 0, "agent_limit": b["agent_limit"], "tasks": lim["program"]["zadania_na_runde"], "messages": lim["program"]["komunikaty_na_runde"]})
            self._zapisz("dzierzawa", **dz)
            stany = {e: t["status"] for e, t in self.pamiec(pid).tezy.items()}
            br = Brama(self, pid, dz)
            awaria = "runda przerwana"
            try:
                awaria = br.obsluz()
            except Exception as e:  # noqa: BLE001 — cokolwiek się stało w sesji programu, jest awarią tylko tego programu
                awaria = f"błąd obsługi: {type(e).__name__}"
            finally:
                postep = sum(stany.get(e) != t["status"] for e, t in self.pamiec(pid).tezy.items())
                pozostalo -= br.zuz["compute"]
                self._zapisz("rozliczenie", program=pid, runda=nr, compute=round(br.zuz["compute"], 3), zadania=br.zuz["zadania"],
                             komunikaty=br.zuz["komunikaty"], odmowy=br.odmowy, postep=postep, awaria=awaria)
                self._zakotwicz(pid)
            przebieg[pid] = f"AWARIA: {awaria}" if awaria else f"postęp {postep}"
        for x in self.audyt.wpisy[poczatek:]:
            if x["typ"] == "propozycja_programu":
                self._rozpatrz(x)
        self._wciagnij_polecenia()
        patrol = self._patrol()
        self._przeglad(nr)                                             # po patrolu: liczą się tezy, które kot już potwierdził
        self.indeks()
        kotwica = self._kotwica_zewnetrzna(zapisz=True)
        return {"runda": nr, "zdrowie": {"przed": z["stan"], "po": self.ocen_zdrowie()["stan"]}, "programy": przebieg, "patrol": patrol, **({"kotwica": kotwica} if kotwica else {}), "sekundy": round(time.monotonic() - t0, 2)}

    def _przydziel(self, nr: int, weta: list[dict]) -> dict:
        """Podział puli rundy według wybranej reguły, zapisany w audycie. Bez reguły pusty: każdy dostaje tyle co dotąd."""
        if self.portfel is None:
            return {}
        zle, lim = {w["zakres"] for w in weta}, self.karta["limity"]
        czynne = [p for p, x in self.programy.items() if x["stan"] in CZYNNE and p not in zle and not self.zatrzymane(p) and not nr % x["manifest"]["schedule"]["every_rounds"]]
        # Uszkodzoną pamięć obsłuży za chwilę pętla rundy; tutaj nie może przerwać rundy wszystkim.
        zdrowe = [p for p, x in self.programy.items() if x["stan"] != "QUARANTINED" and not self._pamiec_zdrowa(p)]
        h = historia(self.audyt.wpisy, czynne, {e: t["claim"] for p in zdrowe for e, t in self.pamiec(p).tezy.items()})
        dane = {p: {"wolne": max(0.0, self.programy[p]["manifest"]["budget"]["compute"] - self.programy[p]["zuzyte"]), "historia": h[p]} for p in czynne}
        d = {p: round(v, 3) for p, v in REGULY[self.portfel](dane, float(lim["federacja"]["runda_compute"]), float(lim["program"]["compute_na_runde"])).items()}
        rozruch = sorted(p for p in czynne if len(h[p]) < ROZRUCH)      # dopóki ktoś jest nowy, reguła adaptacyjna dzieli po równo; ma to być widać
        self._zapisz("przydzial", runda=nr, regula=self.portfel, podzial=d, **({"rozruch": rozruch} if rozruch else {}))
        return d

    def _rozpatrz(self, x: dict) -> None:
        d, pid = x["dane"], x["dane"]["manifest"]["program_id"]
        basis = [f"propozycja {x['nr']} programu {d['od']}", d["uzasadnienie"]]
        if not d["uruchom"]:
            self.decyzja(pid, "REFUSE", [*basis, "propozycja bez prawa uruchomienia czeka na człowieka"], "rada", "council")
            return
        try:
            if d["manifest"]["entrypoint"] not in {k["entrypoint"] for k in self.kierunki.values()}:
                raise ValueError("program spoza katalogu wykonywalnych kierunków")
            self.zarejestruj(d["manifest"], rodzic=d["od"], basis=basis)
        except Exception as e:  # noqa: BLE001 — zła propozycja nie może zabrać innym przeglądu i patrolu
            self.decyzja(pid, "REFUSE", [*basis, f"{type(e).__name__}: {e}"[:500]], "rada", "council")

    def _przeglad(self, nr: int) -> None:
        for pid, p in list(self.programy.items()):
            if p["stan"] not in CZYNNE:
                continue
            if p["awarie"] >= self.karta["limity"]["awarie_z_rzedu"]:
                self._zmien_stan(pid, "PAUSED", "PAUSE", [f"{p['awarie']} awarie z rzędu"])
                continue
            if p["stan"] == "PILOT":
                if nr - p["od_rundy"] < p["manifest"]["review_policy"]["review_after_rounds"]:
                    continue
                st = [t["status"] for t in self.pamiec(pid).tezy.values()]
                twarde = sum(s in ("CORROBORATED", "FALSIFIED") for s in st)
                pod = [f"przegląd pilotażu: {len(st)} tez, {twarde} rozstrzygniętych i niezależnie sprawdzonych lub obalonych", f"zużyte {p['zuzyte']:.1f} s z {p['manifest']['budget']['compute']}"]
                self._zmien_stan(pid, *(("ACTIVE", "CONTINUE") if twarde else ("TERMINATED", "TERMINATE")), pod)
                continue
            k = self.karta["limity"]["rundy_bez_postepu"]
            if len(p["rundy"]) >= k and not any(r["postep"] for r in p["rundy"][-k:]):
                self._zmien_stan(pid, "PAUSED", "PAUSE", [f"{k} rundy bez zmiany statusu żadnej tezy"])

    # ---------- wspólny indeks ----------
    def indeks(self) -> dict:
        """Indeks twierdzeń wszystkich programów: wskazuje, gdzie co jest i gdzie są sprzeczności. Sam nie nadaje statusu."""
        poz, konflikty, zdrowe = [], [], []
        for pid, p in self.programy.items():
            if p["stan"] == "QUARANTINED":
                continue
            try:
                pam = PamiecProgramu(pid, self._plik(pid), p["kotwica"][1]) if p["otwarta"] else self.pamiec(pid)
            except (LancuchUszkodzony, KeyError, TypeError, OSError):  # uszkodzenie zgłosi kwarantanna albo kot
                continue
            zdrowe.append((pid, pam))
            for t in pam.tezy.values():
                poz.append({k: t[k] for k in ("evidence_id", "program_id", "claim", "status", "scope", "version", "links")}
                           | {"podstawa": t["basis"]["kind"], "sha": skrot(t)})
        wg = {}
        for t in poz:
            wg.setdefault(t["claim"], []).append(t)
        for claim, ts in wg.items():
            st = {t["status"] for t in ts}
            if "FALSIFIED" in st and st & {"TESTED", CZEKA, "CORROBORATED"}:
                zyw = {z for t in ts if t["status"] != "FALSIFIED" for z in t["scope"].split(", ")}
                obal = {z for t in ts if t["status"] == "FALSIFIED" for z in t["scope"].split(", ")}
                konflikty.append({"claim": claim, "rodzaj": "SPRZECZNOSC" if zyw & obal or "wszystkie półgrupy" in zyw else "ROZNE_ZAKRESY", "rekordy": [(t["evidence_id"], t["status"], t["scope"]) for t in ts]})
        ref = [{"program": pid, **r} for pid, pam in zdrowe for r in pam.referencje]
        o = {"uwaga": "Indeks nie nadaje statusu prawdy; status pochodzi od programu, który jest właścicielem rekordu.",
             "twierdzenia": poz, "konflikty": konflikty, "referencje": ref}
        (self.katalog / "indeks.json").write_text(kanon(o), encoding="utf-8")
        return o
