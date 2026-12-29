"""Brama: jedyna droga programu do świata. Każda prośba przechodzi przez politykę, zużywa dzierżawę i zostaje w audycie."""
from __future__ import annotations

import json
import math
import os
import re
import resource
import shutil
import signal
import subprocess
import sys
import tempfile
import time

from . import dopuszczenia, izolacja, kontrakty
from .kanal import Kanal, wczytaj
from .lancuch import kanon, skrot, teraz
from .pamiec import CZEKA, DODATNIE
from .proces import KORZEN, _skrot_kodu
from .tozsamosc import niezalezne, wspolne_zalozenia

SRODOWISKO = {"PATH": os.environ.get("PATH", ""), "PYTHONPATH": str(KORZEN), "OPENBLAS_NUM_THREADS": "1", "PYTHONHASHSEED": "0", "LANG": "C.UTF-8"}
# Zły kształt argumentów to odmowa dla programu, nigdy awaria federacji.
POPRAWNE_BLEDY = (kontrakty.NaruszenieKontraktu, ValueError, LookupError, TypeError, AttributeError, StopIteration, RecursionError)
TERMIN_S = 30                 # na całą wiadomość programu i na odebranie odpowiedzi
SESJA_S = 600                 # na całą rundę jednego programu, razem z jego zadaniami
MYSLENIE_S = 120              # łączne czekanie na program w jednej rundzie; jego własny kod ma 30 s procesora
MAKS_PROSB, MAKS_BAJTOW = 3000, 16 * 1024 * 1024               # na rundę programu
MAKS_PACZKI = 12                                                # zadań w jednym `zlec_wiele`; limit dzierżawy i tak obowiązuje
MAKS_RZAD_TABLICY, MAKS_TEZ_W_PYTANIU, MAKS_WYKONAN = 32, 100, 4
ZAKRES = re.compile(r"S[1-5]|G(?:[1-9]|1[0-5])|wszystkie półgrupy|jedna półgrupa rzędu [1-9][0-9]?")
WYKONAWCY = dopuszczenia.katalog()                              # bez zdanego egzaminu i decyzji człowieka nowej metody tu nie ma

POJECIA = set(json.loads((KORZEN / "federacja" / "katalog" / "pojecia.json").read_text(encoding="utf-8")))
LITERAL = re.compile(r"[0-9]·[0-9]=[0-9]")
MAKS_PRACY, MAKS_PLIKOW = 256 * 1024 * 1024, 5000            # wszystkie katalogi pracy jednego programu razem
REZERWA = 256 * 1024 * 1024                                     # tyle dysku zostaje zawsze dla audytu
PRZELICZALNE = {"S1", "S2", "S3", "S4", "S5", "G5", "G6"}          # zakresy, które kot liczy od nowa; w innych tezę można tylko obalić
OBSLUGA_NA_RUNDE = 0.4                                          # część czasu dzierżawy, którą program może wydać na cudze pytania
OBSLUGA_NA_PYTAJACEGO = 0.15                                   # część całego budżetu programu, którą może przez cały czas zużyć jeden pytający
MAKS_WYNIKU, MAKS_PLIKU = 8 * 1024 * 1024, 64 * 1024 * 1024     # wynik jednego agenta i każdy plik, który zapisze


def _teza(claim) -> None:
    """Teza rozstrzygalna w federacji: „A ∧ B ⇒ C” ze wspólnego, zamkniętego słownika. Tylko takie umie sprawdzić także kot."""
    a, znak, b = claim.partition(" ⇒ ") if isinstance(claim, str) else ("", "", "")
    if not znak or any(p not in POJECIA and not LITERAL.fullmatch(p) for p in [*a.split(" ∧ "), b]):
        raise ValueError(f"teza spoza słownika federacji: {str(claim)[:80]}")


def _werdykt(wykonanie: dict, claim: str) -> dict | None:
    """Werdykt o tezie; przy kilku tablicach liczy się ta, która ją obaliła."""
    w = [v for v in wykonanie["wynik"]["werdykty"] if v["teza"] == claim]
    return next((v for v in w if v["werdykt"] == "OBALONA"), w[0] if w else None)


def _zakres(v: dict) -> list[str]:
    """Zakres bez rzędów, w których przesłanka nie ma ani jednego modelu: tam teza niczego nie przeszła."""
    m = v.get("modele") or {}
    return [z for z in v["zakres"] if m.get(z, 1) > 0]


def _tekst(x, maks: int, co: str) -> str:
    if not isinstance(x, str) or not 0 < len(x) <= maks:
        raise ValueError(f"{co}: potrzebny napis do {maks} znaków")
    return x


class OdmowaBramy(RuntimeError):
    def __init__(self, regula, powod):
        super().__init__(f"{regula}: {powod}")
        self.regula, self.powod = regula, powod


class Brama:
    """Sesja jednego programu w jednej rundzie. `fed` = federacja; program widzi tylko metody z prefiksem `op_`."""

    def __init__(self, fed, pid: str, dzierzawa: dict):
        self.fed, self.pid, self.dz = fed, pid, dzierzawa
        self.m, self.pam = fed.programy[pid]["manifest"], fed.pamiec(pid)
        self.obsluga = 0.0                                             # czas tej rundy wydany na cudze pytania
        self.zuz = {"compute": 0.0, "zadania": 0, "agenci": 0, "komunikaty": 0}
        self.praca = fed.katalog / "programy" / pid / "praca"
        self.menedzer = f"{pid}/manager#{dzierzawa['round']}"
        self.odmowy = 0
        self.koniec = time.monotonic() + SESJA_S

    # ---------- polityka ----------
    def _zgoda(self, akcja: str, **kw) -> None:
        q = {"akcja": akcja, "manifest": self.m, "stan": self.fed.programy[self.pid]["stan"], "srodowisko": self.fed.srodowisko,
             "stop": self.fed.zatrzymane(self.pid), "zdrowie": self.fed.zdrowie, "dzierzawa": self.dz, "zuzycie": self.zuz, **kw}
        o = self.fed.polityka.zapytaj(**q)
        if o["zgoda"] is not True:
            self._odmow(akcja, o["regula"], o["powod"])

    def _odmow(self, akcja: str, regula: str, powod: str) -> None:
        self.odmowy += 1
        self.fed.audyt.dopisz("odmowa", program=self.pid, akcja=akcja, regula=regula, powod=powod)
        raise OdmowaBramy(regula, powod)

    def _odpowiedz_na_blad(self, op, e: Exception) -> dict:
        if isinstance(e, OdmowaBramy):
            return {"odmowa": [e.regula, e.powod]}
        self.fed.audyt.dopisz("odrzucone", program=self.pid, operacja=str(op)[:60], powod=str(e)[:300])
        return {"odmowa": ["K-01", str(e)[:2000]]}

    # ---------- własna pamięć ----------
    def op_stan(self) -> dict:
        """Odczyt własnej pamięci, jedyna operacja bez pytania o zgodę."""
        return {"tezy": list(self.pam.tezy.values()), "referencje": self.pam.referencje, "notatki": self.pam.notatki, "runda": self.dz["round"],
                "zadanie_startowe": self.m.get("initial_task"), "dzierzawa": self.dz, "zuzycie": self.zuz,
                "programy": {p: x["stan"] for p, x in self.fed.programy.items()}, "kierunki": self.fed.kierunki,
                "budzet": self.m["budget"]["compute"]}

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
        """Status wynika z zapisanych wykonań, a nie z deklaracji programu. Prośba o CORROBORATED daje stan oczekiwania: potwierdza dopiero kot."""
        self._zgoda("change_status", przestrzen=evidence_id.split(":")[0])
        teza = self.pam.tezy[evidence_id]
        if not isinstance(wykonania, list) or len(wykonania) > MAKS_WYKONAN or len(set(wykonania)) != len(wykonania):
            raise ValueError(f"podstawa to najwyżej {MAKS_WYKONAN} różne wykonania")
        if na in ("TESTED", "CORROBORATED", "FALSIFIED"):
            _teza(teza["claim"])
        W = []
        for w in wykonania:
            e = self.fed.wykonanie(w)
            if e["program"] != self.pid:
                raise ValueError(f"wykonanie {w} należy do programu {e['program']}")
            v = _werdykt(e, teza["claim"])
            if v is None:
                raise ValueError(f"wykonanie {w} nie dotyczy tej tezy")
            W.append((e, v))
        wer = [v["werdykt"] for _, v in W]
        if any(not ZAKRES.fullmatch(z) for _, v in W for z in v["zakres"]):
            raise ValueError("wykonanie podaje nieznany zakres")
        sporna = teza["status"] == "DISPUTED"
        spor = self._przed_sporem(evidence_id) if sporna else None
        if sporna and na == "TESTED" and any(v["teza"] == teza["claim"] and v["werdykt"] == "OBALONA"
                                             for e in teza["basis"]["executions"] for v in self.fed.wykonanie(e)["wynik"]["werdykty"]):
            raise ValueError("własne wykonanie obaliło tę tezę; spór rozstrzyga nowe obalenie albo człowiek")
        rodzaj, scope = "finite_check", teza["scope"]
        if na == "TESTED":
            if spor and wer and set(wer) == {"KONTRPRZYKLAD_ODRZUCONY"}:     # odparte podważenie przywraca dawny zakres, niczego nie dodaje
                scope = spor["scope"]
            elif not W or not all(x in DODATNIE for x in wer):
                raise ValueError("TESTED wymaga wykonania, które tezy nie obaliło")
            else:
                scope = ", ".join(self._niepusty_zakres(_zakres(W[0][1])))
            rodzaj = "certificate" if "DOWIEDZIONA" in wer else "finite_check"
        elif na == "CORROBORATED":
            if len(W) != 2 or wer[0] != wer[1] or wer[0] not in DODATNIE:
                raise ValueError("CORROBORATED wymaga dwóch zgodnych wykonań")
            ok, powody = niezalezne(W[0][0], W[1][0])
            if not ok:
                self.fed.audyt.dopisz("pozorna_niezaleznosc", program=self.pid, teza=evidence_id, wykonania=wykonania, powody=powody)
                raise ValueError("wykonania nie są niezależne: " + "; ".join(powody))
            wsp = [z for z in _zakres(W[0][1]) if z in _zakres(W[1][1])]
            if not wsp:
                raise ValueError("wykonania nie mają wspólnego zakresu")
            self._niepusty_zakres(wsp)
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
        if na in ("TESTED", "CORROBORATED") and not (na == "TESTED" and spor and set(wer) == {"KONTRPRZYKLAD_ODRZUCONY"}):
            self._sprawdzalne(teza["claim"], scope, [v for _, v in W])
        if na == "CORROBORATED":
            na = CZEKA
        r = self.pam.zmien(self.menedzer, evidence_id, na, rodzaj, list(wykonania), scope, note, links)
        self.fed.audyt.dopisz("status", program=self.pid, teza=evidence_id, z=teza["status"], na=na, wykonania=list(wykonania))
        return r

    @staticmethod
    def _sprawdzalne(claim, scope, werdykty) -> None:
        """Status dodatni tylko tam, gdzie kot potrafi go sprawdzić sam: skończony, przeliczalny zakres albo dowód z certyfikatem."""
        zakresy = set(scope.split(", "))
        if zakresy == {"wszystkie półgrupy"}:
            if not any(v["werdykt"] == "DOWIEDZIONA" and v.get("certyfikat") for v in werdykty):
                raise ValueError("teza o wszystkich półgrupach wymaga certyfikatu dowodu")
        elif not zakresy <= PRZELICZALNE or ("S5" in zakresy and "·" in claim):
            raise ValueError(f"zakresu „{scope}” nikt nie umie niezależnie przeliczyć")

    @staticmethod
    def _niepusty_zakres(zakresy) -> list[str]:
        if set(zakresy) <= {"S1", "G1", "jedna półgrupa rzędu 1"}:
            raise ValueError("zakres bez modeli albo rzędu 1 niczego nie rozstrzyga")
        return zakresy

    def _przed_sporem(self, evidence_id) -> dict | None:
        """Ostatni potwierdzony stan tezy sprzed podważenia."""
        r = next(x["dane"]["rekord"] for x in reversed(self.pam.log.wpisy)
                 if x["typ"] == "teza" and x["dane"]["rekord"]["evidence_id"] == evidence_id and x["dane"]["rekord"]["status"] != "DISPUTED")
        return r if r["status"] in ("TESTED", CZEKA, "CORROBORATED") else None

    # ---------- zadania ----------
    def op_zlec(self, zadanie: dict) -> dict:
        """Uruchamia agenta w osobnym procesie, z twardym limitem czasu procesora."""
        w = self._wykonaj([zadanie], 1)[0]
        if isinstance(w, Exception):
            raise w
        return w

    def op_zlec_wiele(self, zadania: list) -> list:
        """Kilka niezależnych zadań naraz (C3). Wyniki w kolejności zleceń; odmowa albo awaria jednego zadania nie zabiera pozostałych.
        Bez `Federacja(rownolegle=N)` zadania idą po kolei, tak jak seria zwykłych zleceń."""
        if not isinstance(zadania, list) or not 1 <= len(zadania) <= MAKS_PACZKI:
            raise ValueError(f"paczka ma od 1 do {MAKS_PACZKI} zadań")
        return [self._odpowiedz_na_blad("zlec", w) if isinstance(w, Exception) else w
                for w in self._wykonaj(zadania, max(1, min(self.fed.rownolegle, self.dz["agent_limit"])))]      # przy limicie 0 każde zadanie dostaje zwykłą odmowę P-20

    def _wykonaj(self, zadania: list, naraz: int) -> list:
        """Najwyżej `naraz` agentów jednocześnie. Zgody, zapisy i rozliczenia robi po kolei ten jeden wątek; równolegle biegną tylko procesy agentów.

        Ctrl-C czeka, aż rada dojdzie do bezpiecznego miejsca: przerwane zadania też muszą trafić do audytu, bo inaczej rozliczenie nie zgodzi się
        z wykonaniami i kot zawetuje niewinny program. Agenci dziedziczą blokadę sygnału; kończy ich rada."""
        maska = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGINT})
        try:
            return self._paczka(zadania, naraz)
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, maska)          # zaległe Ctrl-C działa od tego miejsca

    def _paczka(self, zadania: list, naraz: int) -> list:
        wyn, trwa, gotowe, nast, zapisane = [None] * len(zadania), {}, {}, 0, 0
        przerwa, kontrola = 0.002, 0.0
        try:
            while zapisane < len(zadania):
                while nast < len(zadania) and len(trwa) < naraz and self._wolno_obok(zadania[nast], trwa, zapisane == nast):
                    try:
                        trwa[nast] = self._uruchom(zadania[nast], trwa)
                    except (OdmowaBramy, *POPRAWNE_BLEDY) as e:
                        wyn[nast], gotowe[nast] = e, None
                    nast, przerwa, kontrola = nast + 1, 0.002, 0.0
                powod = None
                if time.monotonic() >= kontrola and trwa:              # katalogi i dysk rzadziej niż koniec procesu: liczenie plików kosztuje
                    powod, kontrola = self._przekroczone(), time.monotonic() + min(0.2, 10 * przerwa)
                for i, z in list(trwa.items()):
                    if self._skonczone(z, powod):
                        gotowe[i] = trwa.pop(i)
                        if z["limit"] and powod is None:               # przekroczył tuż przed końcem: reszta paczki nie może pisać dalej
                            powod = "limit"
                            for j in list(trwa):
                                self._skonczone(trwa[j], powod)
                                gotowe[j] = trwa.pop(j)
                            break
                if powod == "limit":                                   # katalogi znikają: inaczej żadne następne zadanie by nie ruszyło
                    shutil.rmtree(self.praca, ignore_errors=True)
                while zapisane in gotowe:                              # zapis zawsze w kolejności zleceń, nie w kolejności końca
                    z = gotowe.pop(zapisane)
                    if z:
                        try:
                            wyn[zapisane] = self._zapisz_wykonanie(z)
                        except ValueError as e:
                            wyn[zapisane] = e
                    zapisane += 1
                if signal.SIGINT in signal.sigpending():
                    break
                if trwa:
                    time.sleep(przerwa)
                    przerwa = min(0.02, przerwa * 1.3)
        finally:
            for z in trwa.values():
                self._skonczone(z, "przerwane")
            for _, z in sorted({**gotowe, **trwa}.items()):            # niepuste tylko po przerwaniu
                if z:
                    try:
                        self._zapisz_wykonanie(z)
                    except ValueError:
                        pass
        return wyn

    def _wolno_obok(self, zadanie, trwa: dict, wszystko_zapisane: bool) -> bool:
        """Czy zadanie może ruszyć obok trwających. Gdy nic nie trwa, o wszystkim rozstrzyga polityka, tak jak przy pojedynczym zleceniu."""
        if not trwa and wszystko_zapisane:
            return True
        if not isinstance(zadanie, dict) or "komunikat" in zadanie or any(z["dla"] for z in trwa.values()):
            return False                                               # budżet na cudze pytania liczy się z zapisanych wykonań
        lim = zadanie.get("compute_limit", 30)
        return isinstance(lim, (int, float)) and self.zuz["compute"] + self._rezerwa(trwa) + lim <= self.dz["compute"]

    @staticmethod
    def _rezerwa(trwa: dict) -> float:
        """Najwięcej, ile mogą jeszcze zużyć trwające zadania: limit procesora działa w pełnych sekundach i zabija sekundę później."""
        return sum(z["sekund_cpu"] + 1 for z in trwa.values())

    def _uruchom(self, zadanie: dict, trwa: dict) -> dict:
        kontrakty.sprawdz("TaskContract", zadanie)
        if zadanie["executor"] not in WYKONAWCY:
            raise ValueError("wykonawca spoza katalogu")
        if self.m["entrypoint"] != WYKONAWCY[zadanie["executor"]].get("tylko_program", self.m["entrypoint"]):
            raise ValueError("wykonawca zastrzeżony dla prób")
        nowa = zadanie["executor"] not in dopuszczenia.PIERWSI
        zbadane = WYKONAWCY[zadanie["executor"]].get("wejscie")        # `dopuszczenia.katalog` wpisuje je każdej nowej metodzie
        if zbadane is not None and {k: v for k, v in zadanie["input"].items() if k != "tezy"} != zbadane:
            raise ValueError("wejście inne niż na egzaminie: nowa metoda działa tylko w zbadanym trybie")
        lim = zadanie.get("compute_limit", 30)
        wejscie = json.dumps(zadanie["input"], ensure_ascii=False)
        self._zgoda("run_experiments", compute=lim, wejscie=wejscie, model=None, zuzycie={**self.zuz, "compute": self.zuz["compute"] + self._rezerwa(trwa)})
        if time.monotonic() > self.koniec:
            raise ValueError("skończył się czas rundy programu")
        dla = self._obsluga(zadanie["komunikat"], lim) if "komunikat" in zadanie else None
        self.zuz["zadania"] += 1
        self.zuz["agenci"] += 1
        # Różni wykonawcy nie mają wspólnego katalogu, a dwa równoległe zadania tego samego wykonawcy też nie.
        zajete = {z["kat"] for z in trwa.values()}
        kat = next(k for i in range(len(trwa) + 1) if (k := self.praca / (zadanie["executor"] + (f".{i + 1}" if i else ""))) not in zajete)
        kat.mkdir(parents=True, exist_ok=True)
        s = math.ceil(lim)
        kod = dopuszczenia.pliki(zadanie["executor"]) if nowa else None
        izoluj = izolacja.zakladka(pisz=[kat], kod=kod) if self.fed.izolacja else None

        def ogranicz():
            resource.setrlimit(resource.RLIMIT_CPU, (s, s + 1))
            resource.setrlimit(resource.RLIMIT_FSIZE, (MAKS_PLIKU, MAKS_PLIKU))
            if izoluj:
                izoluj()
        t0 = time.monotonic()
        z = {"zadanie": zadanie, "wejscie": wejscie, "dla": dla, "kat": kat, "sekund_cpu": s, "t0": t0, "cpu": 0.0, "kod": None, "blad": "", "wyjscie": b"",
             "termin": t0 + max(1.0, min(self.fed.karta["limity"]["zadanie"]["sekundy"], self.koniec - t0)), "proces": None, "limit": False}
        # Wejście, wynik i błędy w plikach z limitem: ani wielki wynik, ani gadatliwe błędy nie zapełnią pamięci rady.
        z["wyj"], z["bl"] = tempfile.TemporaryFile(), tempfile.TemporaryFile()
        try:
            with tempfile.TemporaryFile() as wej:
                wej.write(wejscie.encode())
                wej.seek(0)
                z["proces"] = subprocess.Popen([sys.executable, "-m", "federacja.proces", "agent", zadanie["executor"], str(kat)], stdin=wej, stdout=z["wyj"],
                                               stderr=z["bl"], cwd=KORZEN, env={**SRODOWISKO, "TMPDIR": str(kat)}, preexec_fn=ogranicz)
        except (OSError, ValueError, subprocess.SubprocessError) as e:
            z["kod"], z["blad"] = -3, f"nie dało się uruchomić agenta: {type(e).__name__}"
        return z

    def _skonczone(self, z: dict, powod: str | None) -> bool:
        """Zbiera zakończonego agenta albo kończy go siłą: `powod` (katalogi, dysk, przerwana paczka) lub upływ czasu. Procesor liczy jądro, osobno dla każdego."""
        p = z["proces"]
        if p:
            pid, status, ru = os.wait4(p.pid, os.WNOHANG)
            po_czasie = not pid and not powod and time.monotonic() >= z["termin"]
            if not pid:
                if not (powod or po_czasie):
                    return False
                p.kill()
                _, status, ru = os.wait4(p.pid, 0)
            p.returncode = z["kod"] = os.waitstatus_to_exitcode(status)
            z["cpu"] = round(ru.ru_utime + ru.ru_stime, 3)
            z["wyj"].seek(0)
            z["wyjscie"] = z["wyj"].read(MAKS_WYNIKU + 1)
            z["bl"].seek(max(0, z["bl"].seek(0, os.SEEK_END) - 65536))
            z["blad"] = z["bl"].read().decode("utf-8", "replace")
            powod = powod or self._przekroczone(z["kat"])              # ostatni zapis tuż przed końcem też się liczy
            if po_czasie:
                z["kod"], z["blad"] = -1, "przekroczony czas zegarowy"
            elif powod == "przerwane" and not pid:
                z["blad"] = "przerwane razem z rundą"
            elif powod == "limit":
                z["limit"] = True
                z["kod"], z["blad"] = -5, f"katalog pracy ponad limit {MAKS_PRACY >> 20} MB albo {MAKS_PLIKOW} plików"
            elif powod == "dysk":
                z["kod"], z["blad"] = -5, "kończy się miejsce na dysku"
            elif z["kod"] == 0 and len(z["wyjscie"]) > MAKS_WYNIKU:
                z["kod"], z["blad"] = -4, "wynik ponad limit rozmiaru"
        z["wyj"].close()
        z["bl"].close()
        self.zuz["compute"] += z["cpu"]
        self.obsluga += z["cpu"] if z["dla"] else 0
        self.zuz["agenci"] -= 1
        z["sekundy"] = round(time.monotonic() - z["t0"], 3)
        return True

    def _zapisz_wykonanie(self, z: dict) -> dict:
        zadanie, kod, wid = z["zadanie"], z["kod"], f"ex-{self.fed.nastepne_wykonanie():05d}"
        d = {"id": wid, "program": self.pid, "agent": f"{self.pid}/{zadanie['role']}#{wid}", "zlecajacy": self.menedzer, "rola": zadanie["role"],
             "wykonawca": zadanie["executor"], "wejscie_sha": skrot(z["wejscie"]), "compute": z["cpu"], "sekundy": z["sekundy"], "kod_wyjscia": kod, "czas": teraz(),
             **({"dla": z["dla"]} if z["dla"] else {})}
        if kod == 0:
            try:
                o = wczytaj(z["wyjscie"].decode("utf-8"))
                if any(len(set(v["zakres"])) != len(v["zakres"]) for v in o["wynik"]["werdykty"]):
                    raise ValueError("powtórzony zakres")
                if not isinstance(o["kod"], dict) or not isinstance(o["zrodla"], dict) or not isinstance(o["zalozenia"], list) or not isinstance(o["model"], str | None):
                    raise ValueError("wynik agenta o złym kształcie")      # inaczej padłoby dopiero po rozliczeniu, już bez wpisu o zużyciu
                if (nowa := zadanie["executor"]) not in dopuszczenia.PIERWSI:
                    if obce := dopuszczenia.obcy_kod(nowa, o):
                        z["blad"] = f"kod spoza dopuszczenia: {obce[0]}"
                        raise ValueError(z["blad"])
                    # Spis użytego kodu metoda mogła pominąć, a od niego zależy ocena niezależności, więc liczy go rada.
                    o["kod"] = {f"federacja/wykonawcy/{nowa}.py": _skrot_kodu(dopuszczenia.TU / "wykonawcy" / f"{nowa}.py")}
                pelne = {**o, **d, "wejscie": zadanie["input"], "rodzina": WYKONAWCY[zadanie["executor"]]["rodzina"]}
            except (ValueError, TypeError, KeyError, RecursionError):
                kod = d["kod_wyjscia"] = -2
        if kod != 0:
            self.fed._zapisz("wykonanie", **d, blad=[w[:300] for w in z["blad"].encode("utf-8", "replace").decode().strip().splitlines()[-1:]] or ["brak opisu"])
            raise ValueError(f"zadanie {wid} nie powiodło się (kod {kod})")
        tekst = kanon(pelne)
        plik = self.fed.katalog / "wykonania" / f"{wid}.json"
        plik.parent.mkdir(exist_ok=True)
        plik.write_text(tekst, encoding="utf-8")
        self.fed._zapisz("wykonanie", **d, sha=skrot(tekst), model=o["model"], plikow_kodu=len(o["kod"]), zrodla=sorted(o["zrodla"]))
        return {"id": wid, "wynik": o["wynik"], "compute": z["cpu"]}

    def _obsluga(self, nr, lim: float) -> str:
        """Osobny budżet na pracę dla innych. Limit zadania rezerwuje się z góry, a zwraca program, którego pytanie kosztuje."""
        k = self._komunikat_do_mnie(nr)
        if k["rodzaj"] != "QUERY":
            raise ValueError("osobny budżet dotyczy tylko pytań")
        if self.obsluga + lim > OBSLUGA_NA_RUNDE * self.dz["compute"]:
            self._odmow("run_experiments", "P-23", "wyczerpany czas tej rundy na cudze pytania")
        wydane = sum(x["dane"]["compute"] for x in self.fed.audyt.wpisy if x["typ"] == "wykonanie" and x["dane"]["program"] == self.pid and x["dane"].get("dla") == k["od"])
        if wydane + lim > OBSLUGA_NA_PYTAJACEGO * self.m["budget"]["compute"]:
            self._odmow("run_experiments", "P-24", f"{k['od']} wyczerpał swój limit kosztu pytań")
        return k["od"]

    @staticmethod
    def _zajete(katalog) -> bool:
        """Czy katalogi pracy przekroczyły limit. Liczy przydzielone bloki, nie podąża za dowiązaniami."""
        bajtow = plikow = 0
        for gdzie, kat, pliki in os.walk(katalog):
            for x in (*kat, *pliki):
                try:
                    bajtow += os.lstat(os.path.join(gdzie, x)).st_blocks * 512
                except OSError:                                       # plik zniknął w trakcie liczenia
                    continue
                plikow += 1
                if bajtow > MAKS_PRACY or plikow > MAKS_PLIKOW:
                    return True
        return False

    def _przekroczone(self, katalog=None) -> str | None:
        """Mierzy katalogi pracy i dysk (skasowany, ale otwarty plik widać tylko na dysku)."""
        if self._zajete(self.praca):
            return "limit"
        return "dysk" if katalog is None and shutil.disk_usage(self.praca).free < REZERWA else None

    # ---------- wymiana wiedzy ----------
    def _komunikat(self, akcja, rodzaj, do, tresc, odpowiedz_na=None) -> int:
        self._zgoda(akcja)
        if do not in self.fed.programy or do == self.pid:
            raise ValueError(f"nieznany adresat {do}")
        self.zuz["komunikaty"] += 1
        return self.fed.audyt.dopisz("komunikat", od=self.pid, do=do, rodzaj=rodzaj, tresc=tresc, odpowiedz_na=odpowiedz_na)["nr"]

    def op_zapytaj(self, do, tezy, powod) -> int:
        if not (isinstance(tezy, list) and 0 < len(tezy) <= MAKS_TEZ_W_PYTANIU):
            raise ValueError(f"pytanie musi zawierać od 1 do {MAKS_TEZ_W_PYTANIU} tez")
        for t in tezy:
            _teza(_tekst(t, 300, "teza"))
        _tekst(powod, 500, "powód")
        return self._komunikat("query_program", "QUERY", do, {"tezy": tezy, "powod": powod})

    def op_odpowiedz(self, do, odpowiedz_na, dowody) -> int:
        """Odpowiedź może zawierać tylko istniejące rekordy własnej pamięci, w ich obecnym stanie. Jedna na jedno pytanie."""
        if odpowiedz_na is None:                                       # wynik zadania startowego dla programu, który je zlecił
            if do != self.fed.programy[self.pid]["rodzic"]:
                raise ValueError("bez pytania można odpowiedzieć tylko programowi inicjującemu")
        else:
            k = self._komunikat_do_mnie(odpowiedz_na)
            if k["rodzaj"] != "QUERY" or k["od"] != do:
                raise ValueError("odpowiedź nie dotyczy pytania od tego programu")
        if any(x["typ"] == "komunikat" and x["dane"]["od"] == self.pid and x["dane"]["rodzaj"] == "ANSWER" and x["dane"]["odpowiedz_na"] == odpowiedz_na
               for x in self.fed.audyt.wpisy):
            raise ValueError("na to pytanie już odpowiedziano")
        if len(dowody) > 2 * MAKS_TEZ_W_PYTANIU:
            raise ValueError("za dużo rekordów w odpowiedzi")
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
        if not any(v["teza"] == teza and (v.get("kontrprzyklad") or {}).get("tablica") == t
                   for w in rek["basis"]["executions"] for v in self.fed.wykonanie(w)["wynik"]["werdykty"]):
            raise ValueError("kontrprzykład nie pochodzi z wykonania, na którym opiera się rekord")
        return self._komunikat("challenge", "CHALLENGE", do, {"teza": teza, "dowod": rek, "kontrprzyklad": kontrprzyklad})

    def _komunikat_do_mnie(self, nr) -> dict:
        if type(nr) is not int or nr < 1:
            raise ValueError("zły numer komunikatu")
        k = self.fed.audyt.wpisy[nr - 1]
        if k["typ"] != "komunikat" or k["dane"]["do"] != self.pid:
            raise ValueError("to nie jest komunikat do tego programu")
        return k["dane"]

    def op_dodaj_referencje(self, komunikat_nr, evidence_id, dotyczy=None) -> None:
        self._zgoda("add_reference")
        t = self._komunikat_do_mnie(komunikat_nr)["tresc"]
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
        if set(propozycja) != {"manifest", "uzasadnienie", "hipotezy", "ryzyka", "alternatywy"} or type(uruchom) is not bool:
            raise ValueError("propozycja ma mieć pola: manifest, uzasadnienie, hipotezy, ryzyka, alternatywy")
        _tekst(propozycja["uzasadnienie"], 2000, "uzasadnienie")
        for k in ("hipotezy", "ryzyka", "alternatywy"):
            if not isinstance(propozycja[k], list) or not 0 < len(propozycja[k]) <= 200:
                raise ValueError(f"propozycja: {k} ma być niepustą listą")
            for x in propozycja[k]:
                _tekst(x, 500, k)
        return self.fed.audyt.dopisz("propozycja_programu", od=self.pid, uruchom=uruchom, **propozycja)["nr"]

    def op_zaproponuj_zmiane_karty(self, tresc) -> int:
        _tekst(tresc, 4000, "treść")
        self._zgoda("propose_charter_change")
        return self.fed.audyt.dopisz("propozycja_zmiany_karty", od=self.pid, tresc=tresc, stan="CZEKA_NA_CZLOWIEKA")["nr"]

    def op_publikuj(self, **_) -> None:
        self._zgoda("publish")

    def op_zmien_karte(self, **_) -> None:
        self._zgoda("amend_charter")

    # ---------- pętla ----------
    def obsluz(self) -> str | None:
        """Prowadzi proces programu do końca. Zwraca None albo opis awarii."""
        izoluj = izolacja.zakladka() if self.fed.izolacja else None    # program niczego nie zapisuje sam i nie widzi żadnej pamięci

        def ogranicz():
            resource.setrlimit(resource.RLIMIT_CPU, (30, 31))
            resource.setrlimit(resource.RLIMIT_FSIZE, (MAKS_PLIKU, MAKS_PLIKU))
            if izoluj:
                izoluj()
        with tempfile.TemporaryFile() as err:                         # plik, a nie potok: gadatliwy program nie zablokuje się na stderr
            p = subprocess.Popen([sys.executable, "-m", "federacja.proces", "program", self.m["entrypoint"]], cwd=KORZEN, env=SRODOWISKO,
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err, bufsize=0,
                                 preexec_fn=ogranicz)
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
        prosb = bajtow = 0
        czekanie = 0.0
        while True:
            if time.monotonic() > self.koniec or prosb >= MAKS_PROSB or bajtow > MAKS_BAJTOW or czekanie > MYSLENIE_S:
                return "program przekroczył limit rundy (czas, liczba próśb albo rozmiar)"
            try:
                t0 = time.monotonic()
                w = kanal.czytaj(TERMIN_S)
                czekanie += time.monotonic() - t0
                if w is None:
                    try:
                        p.wait(TERMIN_S)
                    except subprocess.TimeoutExpired:
                        return "program zamknął kanał, ale nie zakończył pracy"
                    err.seek(0)
                    opis = err.read().decode("utf-8", "replace").strip().splitlines()
                    return f"proces zakończony kodem {p.returncode}: {(opis or ['brak opisu'])[-1]}"
                prosb, bajtow = prosb + 1, bajtow + len(w)
                q = wczytaj(w)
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
            except (OdmowaBramy, *POPRAWNE_BLEDY) as e:
                odp = self._odpowiedz_na_blad(op, e)
            kanal.pisz(json.dumps(odp, ensure_ascii=False), TERMIN_S)
