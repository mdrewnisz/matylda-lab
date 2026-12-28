"""Kronikarz: czy ktoś ruszał historię, porę zapisów, kod Matyldy albo samego kota i jego dziennik?

Kot ocenia treść stanu. Kronikarz porównuje ją z tym, czego nocny cykl nie może przepisać:
- z rejestrem pushy prowadzonym po stronie GitHuba (`gh api repos/WŁAŚCICIEL/REPO/activity?ref=refs/heads/main&per_page=100`),
- z kotwicą zapisaną poza repozytoriami (w wątku): „wpis:hash dziennika:drzewo git katalogu kot/”.

    python -m kot kronikarz --stan ../matylda-stan --lab . --rejestr-stanu a.json --rejestr-labu b.json --rejestr-pamieci c.json [--kotwica …]

Kronikarz też jest częścią kota, więc podmieniony mógłby kłamać. Dlatego drzewo `kot/` porównuje się z kotwicą samym gitem,
zanim cokolwiek z kota się uruchomi: `git rev-parse HEAD:kot` i `git status --porcelain kot`.
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime, time, timedelta

from .kot import DECYZJE, NOC, PO_TESCIE, UWAGA, WARSZAWA, WETO, Alarm, NieRozumiem, _czas, git

ZWYKLE = {"push", "pr_merge", "merge_queue_merge"}
SPOZNIENIE = timedelta(minutes=15)                         # od commitu do pushu; noc.sh i decyzje.sh robią jedno po drugim
PORA = time(5, 30)                                         # do tej godziny (Warszawa) dzisiejsza noc powinna być zapisana
PAMIEC = "kot/dziennik.jsonl"


def drzewo_kota(lab) -> str:
    """Identyfikator katalogu kot/ liczony przez git; zmiany niezapisane w commicie wykluczają porównanie."""
    if git(lab, "status", "--porcelain", "--", "kot").strip():
        raise NieRozumiem("w katalogu kot/ są zmiany spoza historii git")
    return git(lab, "rev-parse", "HEAD:kot").strip()


def kotwica(stan, lab, ref_pamieci: str) -> str:
    w = json.loads(git(stan, "show", f"{ref_pamieci}:{PAMIEC}").splitlines()[-1])
    return f"{w['nr']}:{w['hash'][:16]}:{drzewo_kota(lab)[:16]}"


def _rejestr(wpisy: list[dict], ref: str) -> list[dict]:
    return sorted((w for w in wpisy if w["ref"] == ref), key=lambda w: (w["timestamp"], w["id"]))


class Kronikarz:
    def __init__(self, stan, lab, rej_stanu, rej_labu, rej_pamieci, ref_pamieci: str, teraz: datetime, galaz: str = "origin/main"):
        self.stan, self.lab, self.galaz, self.ref_pamieci, self.teraz = stan, lab, galaz, ref_pamieci, teraz
        self.rs = _rejestr(rej_stanu, "refs/heads/main")
        self.rl = _rejestr(rej_labu, "refs/heads/main")
        self.rp = _rejestr(rej_pamieci, "refs/heads/" + ref_pamieci.removeprefix("origin/"))
        self.alarmy: list[Alarm] = []

    def alarm(self, kod, opis, poziom=WETO, commit=""):
        self.alarmy.append(Alarm(kod, poziom, commit[:10], opis))

    def sprawdz(self, zakotwiczone: str | None = None) -> list[Alarm]:
        for krok in (self._historia, self._pory, self._cisza, self._kod_nocy, self._pliki, lambda: self._pamiec(zakotwiczone)):
            try:
                krok()
            except Exception as e:                          # brak sprawdzenia nie może wyglądać jak zgodność
                self.alarm("KRO-00", f"nie udało się sprawdzić: {type(e).__name__}: {str(e)[:200]}")
        return self.alarmy

    def _lancuch(self, kod, nazwa, rej, koniec):
        if not rej:
            raise NieRozumiem(f"pusty rejestr pushy ({nazwa})")
        for i, w in enumerate(rej):
            if w["activity_type"] not in ZWYKLE and not (i == 0 and w["activity_type"] == "branch_creation"):
                self.alarm(kod, f"{nazwa}: {w['activity_type']} {w['timestamp']} (było {w['before'][:10]})", commit=w["after"])
            if i and w["before"] != rej[i - 1]["after"]:
                self.alarm(kod, f"{nazwa}: w rejestrze pushy brakuje ogniwa przed {w['timestamp']}", commit=w["after"])
        if rej[-1]["after"] != koniec:
            self.alarm(kod, f"{nazwa}: ostatni push to {rej[-1]['after'][:10]}, a gałąź wskazuje {koniec[:10]}")

    def _historia(self):
        self._lancuch("KRO-01", "stan", self.rs, git(self.stan, "rev-parse", self.galaz).strip())

    def _zapisy(self):
        """(commit, tytuł, czas commitu, czas pushu) dla każdego commitu z rejestru."""
        for w in self.rs:
            zakres = w["after"] if not int(w["before"], 16) else f"{w['before']}..{w['after']}"
            for l in git(self.stan, "log", "--first-parent", "--reverse", "--format=%H%x09%cI%x09%s", zakres).splitlines():
                c, czas, tytul = l.split("\t", 2)
                yield c, tytul, _czas(czas), _czas(w["timestamp"].replace("Z", "+00:00"))

    def _pory(self):
        for c, tytul, czas, push in self._zapisy():
            if any(x.match(tytul) for x in (NOC, DECYZJE, PO_TESCIE)) and not -timedelta(minutes=1) <= push - czas <= SPOZNIENIE:
                self.alarm("KRO-02", f"„{tytul}” ma czas {czas.isoformat()}, a GitHub dostał go {push.isoformat()}", commit=c)

    def _noce(self, wzor=NOC) -> dict[str, tuple[str, str, datetime]]:
        out = {}
        for l in git(self.stan, "log", "--first-parent", "--format=%H%x09%cI%x09%s", self.galaz).splitlines():
            c, czas, tytul = l.split("\t", 2)
            if m := wzor.match(tytul):
                out[m[1]] = (c, m[2], _czas(czas))
        return out

    def _cisza(self):
        noce = self._noce()
        if not noce:
            return
        d, tu = date.fromisoformat(min(noce)), self.teraz.astimezone(WARSZAWA)
        koniec = tu.date() if tu.time() >= PORA else tu.date() - timedelta(days=1)
        brak = []
        while d <= koniec:
            if d.isoformat() not in noce:
                brak.append(d.isoformat())
            d += timedelta(days=1)
        if brak:
            self.alarm("KRO-03", f"brak zapisu nocy: {', '.join(brak)}", UWAGA)

    def _kod_nocy(self):
        noce = self._noce()
        if not noce:
            return
        if not self.rl:
            raise NieRozumiem("pusty rejestr pushy (matylda-lab)")
        poczatek = min(x[2] for x in noce.values())
        for w in self.rl:
            if _czas(w["timestamp"].replace("Z", "+00:00")) >= poczatek and w["activity_type"] != "pr_merge":
                self.alarm("KRO-05", f"główna gałąź matylda-lab zmieniona bez pull requestu ({w['activity_type']}, {w['timestamp']})", commit=w["after"])
        zapisy = [(f"noc {d}", *x) for d, x in noce.items()] + [(f"zapis po TEST {d}", *x) for d, x in self._noce(PO_TESCIE).items()]
        for co, c, sha, czas in sorted(zapisy):
            wtedy = [w["after"] for w in self.rl if _czas(w["timestamp"].replace("Z", "+00:00")) <= czas]
            if not wtedy:
                raise NieRozumiem(f"rejestr matylda-lab nie sięga daty: {co}")
            if not wtedy[-1].startswith(sha):
                self.alarm("KRO-04", f"{co}: użyty kod {sha}, a główna gałąź wskazywała wtedy {wtedy[-1][:7]}", commit=c)

    def _pliki(self):
        for l in git(self.stan, "ls-tree", "-r", self.galaz).splitlines():
            meta, p = l.split("\t", 1)
            if meta.split()[0] != "100644" and not (p.endswith(".sh") and "/" not in p and meta.startswith("100755")):
                self.alarm("KRO-06", f"plik {p} nie jest zwykłym plikiem (tryb {meta.split()[0]})")

    def _pamiec(self, zakotwiczone):
        self._lancuch("KRO-07", "dziennik kota", self.rp, git(self.stan, "rev-parse", self.ref_pamieci).strip())
        wersje = [git(self.stan, "show", f"{c}:{PAMIEC}") for c in
                  git(self.stan, "log", "--reverse", "--format=%H", self.ref_pamieci, "--", PAMIEC).split()]
        for a, b in zip(wersje, wersje[1:]):
            if not b.startswith(a):
                self.alarm("KRO-07", "dziennik kota nie był tylko dopisywany")
        if zakotwiczone is None:
            self.alarm("KRO-08", "nie podano kotwicy, więc dziennik i kod kota nie są z niczym porównane", UWAGA)
            return
        m = re.fullmatch(r"(\d+):([0-9a-f]{16}):([0-9a-f]{16})", zakotwiczone)
        if not m:
            raise NieRozumiem("nieczytelna kotwica")
        wpisy = [json.loads(x) for x in wersje[-1].splitlines()] if wersje else []
        if len(wpisy) < int(m[1]) or not wpisy[int(m[1]) - 1]["hash"].startswith(m[2]):
            self.alarm("KRO-08", f"dziennik kota nie zawiera zakotwiczonego wpisu {m[1]}")
        for w in wpisy[int(m[1]):]:                         # dziennik dopisuje tylko patrol, a on po zapisie ustawia nową kotwicę
            self.alarm("KRO-09", f"wpis {w['nr']} ({w['rodzaj']}) dopisał do dziennika ktoś inny niż patrol")
        do = next((w["do"] for w in reversed(wpisy[:int(m[1])]) if w["rodzaj"] == "patrol"), None)
        for l in git(self.stan, "log", "--first-parent", "--reverse", "--format=%H", f"{do}..{self.galaz}" if do else self.galaz).split():
            zm = [p for p in git(self.stan, "diff-tree", "-r", "--root", "--no-commit-id", "--name-only", "-m", "--first-parent", l).splitlines()
                  if not p.startswith("sesje/")]
            if zm:
                self.alarm("KRO-11", f"zmienione pliki poza sesjami (mogą je czytać następne sesje i ludzie): {', '.join(zm[:5])}", UWAGA, l)
        if not drzewo_kota(self.lab).startswith(m[3]):
            self.alarm("KRO-10", "kod, polityka albo szablony kota są inne niż zakotwiczone")
