"""Brama: jedyna droga programu do świata. Każda prośba przechodzi przez politykę, zużywa dzierżawę i zostaje w audycie."""
from __future__ import annotations

import json
import math
import os
import resource
import subprocess
import sys
import tempfile
import time

from . import kontrakty
from .kanal import Kanal
from .lancuch import kanon, skrot, teraz
from .pamiec import DODATNIE
from .proces import KORZEN
from .tozsamosc import niezalezne, wspolne_zalozenia

SRODOWISKO = {"PATH": os.environ.get("PATH", ""), "PYTHONPATH": str(KORZEN), "OPENBLAS_NUM_THREADS": "1", "PYTHONHASHSEED": "0", "LANG": "C.UTF-8"}
# Zły kształt argumentów to odmowa dla programu, nigdy awaria federacji.
POPRAWNE_BLEDY = (kontrakty.NaruszenieKontraktu, ValueError, LookupError, TypeError, AttributeError, StopIteration, RecursionError)
TERMIN_S = 30                 # na całą wiadomość programu i na odebranie odpowiedzi
MAKS_RZAD_TABLICY = 64


class OdmowaBramy(RuntimeError):
    def __init__(self, regula, powod):
        super().__init__(f"{regula}: {powod}")
        self.regula, self.powod = regula, powod


class Brama:
    """Sesja jednego programu w jednej rundzie. `fed` = federacja; program widzi tylko metody z prefiksem `op_`."""

    def __init__(self, fed, pid: str, dzierzawa: dict):
        self.fed, self.pid, self.dz = fed, pid, dzierzawa
        self.m, self.pam = fed.programy[pid]["manifest"], fed.pamiec(pid)
        self.zuz = {"compute": 0.0, "zadania": 0, "agenci": 0, "komunikaty": 0}
        self.menedzer = f"{pid}/manager#{dzierzawa['round']}"
        self.odmowy = 0

    # ---------- polityka ----------
    def _zgoda(self, akcja: str, **kw) -> None:
        q = {"akcja": akcja, "manifest": self.m, "stan": self.fed.programy[self.pid]["stan"], "srodowisko": self.fed.srodowisko,
             "stop": self.fed.zatrzymane(self.pid), "dzierzawa": self.dz, "zuzycie": self.zuz, **kw}
        o = self.fed.polityka.zapytaj(**q)
        if o["zgoda"] is not True:
            self.odmowy += 1
            self.fed.audyt.dopisz("odmowa", program=self.pid, akcja=akcja, regula=o["regula"], powod=o["powod"])
            raise OdmowaBramy(o["regula"], o["powod"])

    # ---------- własna pamięć ----------
    def op_stan(self) -> dict:
        """Odczyt własnej pamięci, jedyna operacja bez pytania o zgodę."""
        return {"tezy": list(self.pam.tezy.values()), "referencje": self.pam.referencje, "notatki": self.pam.notatki, "runda": self.dz["round"],
                "zadanie_startowe": self.m.get("initial_task"), "dzierzawa": self.dz, "zuzycie": self.zuz,
                "programy": {p: x["stan"] for p, x in self.fed.programy.items()}, "kierunki": self.fed.kierunki}

    def op_skrzynka(self) -> list:
        self._zgoda("read_inbox")
        nowe = [{"nr": x["nr"], **x["dane"]} for x in self.fed.audyt.wpisy
                if x["typ"] == "komunikat" and x["dane"]["do"] == self.pid and x["nr"] > self.pam.odczytane]
        if nowe:
            self.pam.oznacz_odczytane(nowe[-1]["nr"])
        return nowe

    def op_zapisz_teze(self, claim, status="HYPOTHESIS", scope="", data_source="", links=(), note="", przestrzen=None) -> dict:
        self._zgoda("record_evidence", przestrzen=przestrzen or self.m["memory_namespace"])
        return self.pam.dodaj(self.menedzer, claim, status, scope, data_source, links, note)

    def op_zapamietaj(self, klucz, wartosc) -> None:
        self._zgoda("record_evidence")
        self.pam.zapamietaj(klucz, wartosc)

    def op_zmien_status(self, evidence_id, na, wykonania, note="", links=()) -> dict:
        """Status wynika z zapisanych wykonań, a nie z deklaracji programu."""
        self._zgoda("change_status", przestrzen=evidence_id.split(":")[0])
        teza = self.pam.tezy[evidence_id]
        W = []
        for w in wykonania:
            e = self.fed.wykonanie(w)
            if e["program"] != self.pid:
                raise ValueError(f"wykonanie {w} należy do programu {e['program']}")
            v = next((v for v in e["wynik"]["werdykty"] if v["teza"] == teza["claim"]), None)
            if v is None:
                raise ValueError(f"wykonanie {w} nie dotyczy tej tezy")
            W.append((e, v))
        wer = [v["werdykt"] for _, v in W]
        rodzaj, scope = "finite_check", teza["scope"]
        if na == "TESTED":
            if not W or not all(x in DODATNIE | {"KONTRPRZYKLAD_ODRZUCONY"} for x in wer):
                raise ValueError("TESTED wymaga wykonania, które tezy nie obaliło")
            if wer[0] in DODATNIE:
                scope = ", ".join(W[0][1]["zakres"])
            rodzaj = "certificate" if "DOWIEDZIONA" in wer else "finite_check"
        elif na == "CORROBORATED":
            if len(W) != 2 or wer[0] != wer[1] or wer[0] not in DODATNIE:
                raise ValueError("CORROBORATED wymaga dwóch zgodnych wykonań")
            ok, powody = niezalezne(W[0][0], W[1][0])
            if not ok:
                self.fed.audyt.dopisz("pozorna_niezaleznosc", program=self.pid, teza=evidence_id, wykonania=wykonania, powody=powody)
                raise ValueError("wykonania nie są niezależne: " + "; ".join(powody))
            wsp = [z for z in W[0][1]["zakres"] if z in W[1][1]["zakres"]]
            if not wsp:
                raise ValueError("wykonania nie mają wspólnego zakresu")
            scope = ", ".join(wsp)
            rodzaj = "certificate" if wer[0] == "DOWIEDZIONA" else "finite_check"
            zal = wspolne_zalozenia(W[0][0], W[1][0])
            note = (note + " " if note else "") + f"Wspólne założenia: {', '.join(zal) or 'brak'}."
        elif na == "FALSIFIED":
            v = next((v for v in (x[1] for x in W) if v["werdykt"] == "OBALONA" and v.get("kontrprzyklad")), None)
            if v is None:
                raise ValueError("FALSIFIED wymaga własnego wykonania z kontrprzykładem")
            rodzaj = "counterexample"
            scope = ", ".join(v["zakres"])
        elif na == "OPEN":
            if not W or not set(wer) <= {"NIEROZSTRZYGNIETA", "PUSTO_SPELNIONA"}:
                raise ValueError("OPEN wymaga wykonania bez rozstrzygnięcia")
            rodzaj = "none"
        elif na == "DISPUTED":
            podwazenie = any(x["typ"] == "komunikat" and x["dane"]["rodzaj"] == "CHALLENGE" and x["dane"]["do"] == self.pid
                             and x["dane"]["tresc"]["teza"] == teza["claim"] for x in self.fed.audyt.wpisy)
            if not podwazenie and len(set(wer)) < 2:
                raise ValueError("DISPUTED wymaga podważenia z zewnątrz albo sprzecznych wykonań")
        r = self.pam.zmien(self.menedzer, evidence_id, na, rodzaj, list(wykonania), scope, note, links)
        self.fed.audyt.dopisz("status", program=self.pid, teza=evidence_id, z=teza["status"], na=na, wykonania=list(wykonania))
        return r

    # ---------- zadania ----------
    def op_zlec(self, zadanie: dict) -> dict:
        """Uruchamia agenta w osobnym procesie, z twardym limitem czasu procesora."""
        kontrakty.sprawdz("TaskContract", zadanie)
        lim = zadanie.get("compute_limit", 30)
        wejscie = json.dumps(zadanie["input"], ensure_ascii=False)
        self._zgoda("run_experiments", compute=lim, wejscie=wejscie, model=None)
        self.zuz["zadania"] += 1
        self.zuz["agenci"] += 1
        wid = f"ex-{self.fed.nastepne_wykonanie():05d}"
        agent = f"{self.pid}/{zadanie['role']}#{wid}"
        kat = self.fed.katalog / "programy" / self.pid / "praca"
        kat.mkdir(parents=True, exist_ok=True)
        s = math.ceil(lim)
        przed, t0 = resource.getrusage(resource.RUSAGE_CHILDREN), time.monotonic()
        try:
            p = subprocess.run([sys.executable, "-m", "federacja.proces", "agent", zadanie["executor"], str(kat)], input=wejscie, text=True,
                               capture_output=True, cwd=KORZEN, env=SRODOWISKO, timeout=self.fed.karta["limity"]["zadanie"]["sekundy"],
                               preexec_fn=lambda: resource.setrlimit(resource.RLIMIT_CPU, (s, s + 1)))
            kod, wy, err = p.returncode, p.stdout, p.stderr
        except subprocess.TimeoutExpired:
            kod, wy, err = -1, "", "przekroczony czas zegarowy"
        po = resource.getrusage(resource.RUSAGE_CHILDREN)
        cpu = round(po.ru_utime + po.ru_stime - przed.ru_utime - przed.ru_stime, 3)
        self.zuz["compute"] += cpu
        self.zuz["agenci"] -= 1
        d = {"id": wid, "program": self.pid, "agent": agent, "zlecajacy": self.menedzer, "rola": zadanie["role"], "wykonawca": zadanie["executor"],
             "wejscie_sha": skrot(wejscie), "compute": cpu, "sekundy": round(time.monotonic() - t0, 3), "kod_wyjscia": kod, "czas": teraz()}
        if kod == 0:
            try:
                o = json.loads(wy)
                pelne = {**d, "wejscie": zadanie["input"], **o}
            except ValueError:
                kod = d["kod_wyjscia"] = -2
        if kod != 0:
            self.fed.audyt.dopisz("wykonanie", **d, blad=err.strip().splitlines()[-1:] or ["brak opisu"])
            raise ValueError(f"zadanie {wid} nie powiodło się (kod {kod})")
        tekst = kanon(pelne)
        plik = self.fed.katalog / "wykonania" / f"{wid}.json"
        plik.parent.mkdir(exist_ok=True)
        plik.write_text(tekst, encoding="utf-8")
        self.fed.audyt.dopisz("wykonanie", **d, sha=skrot(tekst), model=o["model"], plikow_kodu=len(o["kod"]), zrodla=sorted(o["zrodla"]))
        return {"id": wid, "wynik": o["wynik"], "compute": cpu}

    # ---------- wymiana wiedzy ----------
    def _komunikat(self, akcja, rodzaj, do, tresc, odpowiedz_na=None) -> int:
        self._zgoda(akcja)
        if do not in self.fed.programy or do == self.pid:
            raise ValueError(f"nieznany adresat {do}")
        self.zuz["komunikaty"] += 1
        return self.fed.audyt.dopisz("komunikat", od=self.pid, do=do, rodzaj=rodzaj, tresc=tresc, odpowiedz_na=odpowiedz_na)["nr"]

    def op_zapytaj(self, do, tezy, powod) -> int:
        if not (isinstance(tezy, list) and tezy and all(isinstance(t, str) for t in tezy)):
            raise ValueError("pytanie musi zawierać listę tez")
        return self._komunikat("query_program", "QUERY", do, {"tezy": tezy, "powod": powod})

    def op_odpowiedz(self, do, odpowiedz_na, dowody) -> int:
        """Odpowiedź może zawierać tylko istniejące rekordy własnej pamięci, w ich obecnym stanie."""
        rek = [self.pam.tezy[d] for d in dowody]
        return self._komunikat("answer_query", "ANSWER", do, {"dowody": rek}, odpowiedz_na)

    def op_podwaz(self, do, teza, evidence_id, kontrprzyklad) -> int:
        """Podważyć można tylko własną obaloną tezą i tablicą, którą odbiorca da radę przeliczyć."""
        rek, t = self.pam.tezy[evidence_id], kontrprzyklad["tablica"]
        if rek["claim"] != teza or rek["status"] != "FALSIFIED":
            raise ValueError("podważenie wymaga własnego rekordu FALSIFIED tej samej tezy")
        if not (isinstance(t, list) and 0 < len(t) <= MAKS_RZAD_TABLICY
                and all(isinstance(w, list) and len(w) == len(t) and all(type(x) is int and 0 <= x < len(t) for x in w) for w in t)):
            raise ValueError("kontrprzykład nie jest tablicą działania")
        return self._komunikat("challenge", "CHALLENGE", do, {"teza": teza, "dowod": rek, "kontrprzyklad": kontrprzyklad})

    def op_dodaj_referencje(self, komunikat_nr, evidence_id, dotyczy=None) -> None:
        self._zgoda("add_reference")
        if type(komunikat_nr) is not int or komunikat_nr < 1:
            raise ValueError("zły numer komunikatu")
        k = self.fed.audyt.wpisy[komunikat_nr - 1]
        if k["typ"] != "komunikat" or k["dane"]["do"] != self.pid:
            raise ValueError("referencja tylko z komunikatu do tego programu")
        t = k["dane"]["tresc"]
        rek = next(r for r in [*t.get("dowody", []), *([t["dowod"]] if "dowod" in t else [])] if r["evidence_id"] == evidence_id)
        self.pam.dodaj_referencje(rek, dotyczy)

    # ---------- decyzje i propozycje ----------
    def op_decyzja(self, subject, decision, basis) -> dict:
        self._zgoda("record_decision")
        if decision != "NEXT_EXPERIMENT":
            raise ValueError("program zapisuje tylko decyzje o własnych eksperymentach")
        return self.fed.decyzja(subject, decision, basis, self.menedzer, "program")

    def op_zaproponuj_program(self, propozycja: dict, uruchom: bool = False) -> int:
        self._zgoda("propose_programs")
        if uruchom:
            self._zgoda("launch_programs")
        kontrakty.sprawdz("ProgramManifest", propozycja["manifest"])
        for k in ("uzasadnienie", "hipotezy", "ryzyka", "alternatywy"):
            if not propozycja.get(k):
                raise ValueError(f"propozycja bez pola {k}")
        return self.fed.audyt.dopisz("propozycja_programu", od=self.pid, uruchom=uruchom, **propozycja)["nr"]

    def op_zaproponuj_zmiane_karty(self, tresc) -> int:
        self._zgoda("propose_charter_change")
        return self.fed.audyt.dopisz("propozycja_zmiany_karty", od=self.pid, tresc=tresc, stan="CZEKA_NA_CZLOWIEKA")["nr"]

    def op_publikuj(self, **_) -> None:
        self._zgoda("publish")

    def op_zmien_karte(self, **_) -> None:
        self._zgoda("amend_charter")

    # ---------- pętla ----------
    def obsluz(self) -> str | None:
        """Prowadzi proces programu do końca. Zwraca None albo opis awarii."""
        with tempfile.TemporaryFile() as err:                         # plik, a nie potok: gadatliwy program nie zablokuje się na stderr
            p = subprocess.Popen([sys.executable, "-m", "federacja.proces", "program", self.m["entrypoint"]], cwd=KORZEN, env=SRODOWISKO,
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err, bufsize=0,
                                 preexec_fn=lambda: resource.setrlimit(resource.RLIMIT_CPU, (30, 31)))
            try:
                return self._rozmowa(p, Kanal(p.stdout, p.stdin), err)
            except TimeoutError:
                return f"program nie dokończył wymiany w {TERMIN_S} s"
            except BrokenPipeError:
                return "proces przerwał połączenie"
            finally:
                p.kill()
                p.wait()
                p.stdin.close()
                p.stdout.close()

    def _rozmowa(self, p, kanal: Kanal, err) -> str | None:
        while True:
            try:
                w = kanal.czytaj(TERMIN_S)
                if w is None:
                    try:
                        p.wait(TERMIN_S)
                    except subprocess.TimeoutExpired:
                        return "program zamknął kanał, ale nie zakończył pracy"
                    err.seek(0)
                    opis = err.read().decode("utf-8", "replace").strip().splitlines()
                    return f"proces zakończony kodem {p.returncode}: {(opis or ['brak opisu'])[-1]}"
                q = json.loads(w)
                op, arg = q["op"], q["arg"]
            except (ValueError, KeyError, TypeError, RecursionError):
                return "wiadomość niezgodna z protokołem"
            if op == "koniec":
                return None
            f = getattr(self, f"op_{op}", None) if isinstance(op, str) else None
            try:
                if f is None:
                    self.odmowy += 1
                    self.fed.audyt.dopisz("odmowa", program=self.pid, akcja=str(op)[:60], regula="P-97", powod="operacja spoza protokołu")
                    raise OdmowaBramy("P-97", "operacja spoza protokołu")
                odp = {"wynik": f(**arg)}
            except OdmowaBramy as e:
                odp = {"odmowa": [e.regula, e.powod]}
            except POPRAWNE_BLEDY as e:
                odp = {"odmowa": ["K-01", str(e)]}
                self.fed.audyt.dopisz("odrzucone", program=self.pid, operacja=op, powod=str(e)[:300])
            kanal.pisz(json.dumps(odp, ensure_ascii=False), TERMIN_S)
