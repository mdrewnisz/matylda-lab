"""Zewnętrzna kotwica: skrót audytu i dziennika kota po każdej rundzie trafia do osobnego repozytorium git poza zasięgiem programów.

Kto przepisze cały katalog stanu razem z kotwicami i dziennikiem kota, dostanie nadal poprawne łańcuchy, ale inne niż te w rejestrze.
Rejestr czyta się zawsze ze zdalnego repozytorium, nigdy z kopii obok stanu, i wypycha tylko zwykłym `push`, bez nadpisywania.

Granica: konto, które ma prawo zapisu do repozytorium, może nadpisać historię gałęzi. Zapobiega temu wyłącznie blokada po stronie serwera;
bez niej `nadpisania` pozwala to wykryć w dzienniku aktywności GitHuba.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

from .lancuch import Lancuch, LancuchUszkodzony, kanon, teraz

TERMIN_S = 60
POLA = {"nr", "glowa", "runda", "kot_nr", "kot_glowa", "czas"}


class RejestrNiezgodny(RuntimeError):
    """Stan różni się od tego, co zakotwiczono: ktoś przepisał albo skrócił historię."""


class RejestrNiedostepny(RuntimeError):
    pass


def _git(*arg, wejscie: str | None = None, **env) -> str:
    try:
        r = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", *arg], input=wejscie, capture_output=True, text=True, timeout=TERMIN_S,
                           env={**os.environ, "GIT_TERMINAL_PROMPT": "0", **env})
    except (OSError, subprocess.SubprocessError) as e:
        raise RejestrNiedostepny(f"git {arg[0]}: {type(e).__name__}") from e
    if r.returncode:
        raise RejestrNiedostepny(f"git {' '.join(arg[:1])}: {(r.stderr.strip().splitlines() or ['brak opisu'])[-1][:300]}")
    return r.stdout


class Rejestr:
    def __init__(self, adres: str, galaz: str = "main"):
        """`adres` = zdalne repozytorium (adres albo ścieżka); gałąź musi już istnieć."""
        self.adres, self.galaz = str(adres), galaz

    def opis(self) -> dict:
        return {"adres": self.adres, "galaz": self.galaz}

    def _pobierz(self, kat: str) -> None:
        _git("init", "-q", "--bare", kat)
        _git("-C", kat, "fetch", "-q", "--no-tags", "--", self.adres, f"refs/heads/{self.galaz}:refs/heads/r")

    def przyjmuje(self) -> None:
        """Czy gałąź istnieje i to konto może do niej pisać (`push` na sucho, bez zmian). Inaczej wyjątek."""
        with tempfile.TemporaryDirectory() as t:
            self._pobierz(t)
            _git("-C", t, "push", "-q", "--dry-run", "--", self.adres, f"r:refs/heads/{self.galaz}")

    @staticmethod
    def _plik(fid: str) -> str:
        return f"kotwice/{fid}.jsonl"

    def _wiersze(self, kat: str, fid: str) -> list[str]:
        """Zapis kotwic, w którego historii każda zmiana tylko dopisywała na końcu."""
        p, poprz = self._plik(fid), ""
        commity = _git("-C", kat, "rev-list", "--reverse", "--full-history", "r", "--", p).split()
        for c, tekst in self._wersje(kat, p, commity):
            if not tekst.startswith(poprz):
                raise RejestrNiezgodny(f"commit {c[:10]} zmienił wcześniejsze kotwice zamiast dopisać nową")
            poprz = tekst
        if poprz != next(t for _, t in self._wersje(kat, p, ["r"])):
            raise RejestrNiezgodny("obecny plik kotwic nie jest końcem swojej historii")
        return poprz.splitlines()

    @staticmethod
    def _wersje(kat: str, p: str, commity: list[str]):
        """Treść pliku w kolejnych commitach (brak pliku = pusta). Jeden proces gita na sto commitów: osobny na każdy spowalniałby rundę z wiekiem stanu."""
        for i in range(0, len(commity), 100):
            paczka = commity[i:i + 100]
            wy = _git("-C", kat, "cat-file", "--batch", wejscie="".join(f"{c}:{p}\n" for c in paczka)).encode("utf-8")
            od = 0
            for c in paczka:
                do = wy.find(b"\n", od)
                if do < 0:
                    raise RejestrNiezgodny(f"commit {c[:10]}: plik kotwic nieczytelny")
                naglowek, od = wy[od:do].decode("utf-8"), do + 1
                if naglowek == f"{c}:{p} missing":
                    yield c, ""
                    continue
                if not re.fullmatch(r"[0-9a-f]+ [a-z]+ [0-9]+", naglowek):
                    raise RejestrNiezgodny(f"commit {c[:10]}: plik kotwic nieczytelny")
                _, typ, n = naglowek.split(" ")
                do = od + int(n)
                if typ != "blob" or wy[do:do + 1] != b"\n" or b"\r" in wy[od:do]:       # \r zmieniłby liczbę bajtów przy odczycie tekstu
                    raise RejestrNiezgodny(f"commit {c[:10]}: plik kotwic nieczytelny")
                yield c, wy[od:do].decode("utf-8")
                od = do + 1

    @staticmethod
    def _porownaj(wiersze: list[str], audyt: Lancuch, kot: Lancuch) -> list[dict]:
        k = []
        for i, w in enumerate(wiersze, 1):
            try:
                x = json.loads(w)
                if set(x) != POLA or type(x["nr"]) is not int or x["nr"] < 1 or type(x["kot_nr"]) is not int or x["kot_nr"] < 0:
                    raise ValueError
            except (ValueError, TypeError) as e:
                raise RejestrNiezgodny(f"kotwica {i} nieczytelna") from e
            for nazwa, log, nr, glowa in (("audyt", audyt, x["nr"], x["glowa"]), ("dziennik kota", kot, x["kot_nr"], x["kot_glowa"])):
                if nr and (len(log.wpisy) < nr or log.wpisy[nr - 1]["hash"] != glowa):
                    raise RejestrNiezgodny(f"{nazwa}: wpis {nr} inny niż w kotwicy {i} z {x['czas']}")
            if k and x["nr"] < k[-1]["nr"]:
                raise RejestrNiezgodny(f"kotwica {i} cofa się")
            k.append(x)
        return k

    @staticmethod
    def _lancuchy(katalog: Path) -> tuple[Lancuch, Lancuch]:
        try:
            return Lancuch(katalog / "audyt.jsonl"), Lancuch(katalog / "kot" / "weta.jsonl")
        except LancuchUszkodzony as e:
            raise RejestrNiezgodny(str(e)) from e

    def _kot_od_nowa(self, audyt: Lancuch, wiersze: list[str]) -> int:
        """Numer pierwszej kotwicy po tym, jak człowiek odłożył zepsuty dziennik kota: wcześniejsze dotyczą starego pliku."""
        od = max((x["nr"] for x in audyt.wpisy if x["typ"] == "dziennik_odlozony"), default=0)
        return next((i for i, w in enumerate(wiersze) if json.loads(w)["nr"] >= od), len(wiersze)) if od else 0

    def sprawdz(self, katalog: str | Path, fid: str, wymagane: bool = False) -> dict:
        """Porównuje stan ze wszystkimi kotwicami. `wymagane` = brak kotwic to niezgodność."""
        audyt, kot = self._lancuchy(Path(katalog))
        with tempfile.TemporaryDirectory() as t:
            self._pobierz(t)
            return self._sprawdz(t, fid, audyt, kot, wymagane)

    def _sprawdz(self, t, fid, audyt, kot, wymagane, w=None) -> dict:
        w = self._wiersze(t, fid) if w is None else w
        if wymagane and not w:
            raise RejestrNiezgodny(f"rejestr nie zna federacji {fid}")
        try:
            od = self._kot_od_nowa(audyt, w)
        except (ValueError, KeyError, TypeError) as e:
            raise RejestrNiezgodny("kotwica nieczytelna") from e
        k = self._porownaj([kanon({**json.loads(x), "kot_nr": 0}) for x in w[:od]] + w[od:], audyt, kot)
        ost = k[-1]["nr"] if k else 0
        return {"kotwic": len(k), "ostatnia": ost, "niezakotwiczone": len(audyt.wpisy) - ost}

    def zapisz(self, katalog: str | Path, fid: str, wymagane: bool = False) -> dict:
        """Najpierw sprawdza wszystkie dotychczasowe kotwice, potem dopisuje jedną i wypycha. Bez zmian w audycie nie robi nic."""
        for proba in range(3):                                         # inna federacja mogła w tej chwili dopisać swoją kotwicę
            try:
                return self._zapisz(katalog, fid, wymagane)
            except RejestrNiedostepny:
                if proba == 2:
                    raise
                time.sleep(0.3 * (proba + 1))

    def _zapisz(self, katalog, fid, wymagane) -> dict:
        audyt, kot = self._lancuchy(Path(katalog))
        with tempfile.TemporaryDirectory() as t:
            self._pobierz(t)
            w = self._wiersze(t, fid)
            s = self._sprawdz(t, fid, audyt, kot, wymagane, w)
            if not s["niezakotwiczone"]:
                return s
            x = {"nr": len(audyt.wpisy), "glowa": audyt.glowa, "runda": sum(y["typ"] == "runda" for y in audyt.wpisy),
                 "kot_nr": len(kot.wpisy), "kot_glowa": kot.glowa, "czas": teraz()}
            blob = _git("-C", t, "hash-object", "-w", "--stdin", wejscie="".join(y + "\n" for y in [*w, kanon(x)])).strip()
            ind = {"GIT_INDEX_FILE": str(Path(t) / "indeks")}
            _git("-C", t, "read-tree", "r", **ind)
            _git("-C", t, "update-index", "--add", "--cacheinfo", f"100644,{blob},{self._plik(fid)}", **ind)
            kto = {f"GIT_{r}_{c}": v for r in ("AUTHOR", "COMMITTER") for c, v in (("NAME", "federacja"), ("EMAIL", "federacja@localhost"))}
            c = _git("-C", t, "commit-tree", _git("-C", t, "write-tree", **ind).strip(), "-p", "r", "-m", f"kotwica {fid}: runda {x['runda']}, wpis {x['nr']}", **kto).strip()
            _git("-C", t, "push", "-q", "--", self.adres, f"{c}:refs/heads/{self.galaz}")
        return {"kotwic": s["kotwic"] + 1, "ostatnia": x["nr"], "niezakotwiczone": 0}


def nadpisania(repo: str, galaz: str) -> list[dict]:
    """Nadpisania i skasowania gałęzi według dziennika aktywności GitHuba (`gh`); tego dziennika użytkownik repozytorium nie zmienia."""
    out = []
    for rodzaj in ("force_push", "branch_deletion"):
        try:
            r = subprocess.run(["gh", "api", "-X", "GET", f"repos/{repo}/activity", "-f", f"ref=refs/heads/{galaz}", "-f", f"activity_type={rodzaj}",
                                "-f", "per_page=100"], capture_output=True, text=True, timeout=TERMIN_S)
            if r.returncode:
                raise ValueError(r.stderr[:200])
            out += [{"rodzaj": rodzaj, "czas": x["timestamp"], "przed": x["before"], "po": x["after"]} for x in json.loads(r.stdout)]
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as e:
            raise RejestrNiedostepny(f"dziennik aktywności GitHuba: {e}") from e
    return out
