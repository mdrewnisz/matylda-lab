"""Poligon: symulowany stan Matyldy, kopia matylda-lab z kotem, dziennik kota i rejestr pushy GitHuba.

    ./sedzia.sh ataki/PLIK.py --ziarna 101 102 103

Plik ataku definiuje `atak(s: Scena)`, opcjonalnie `WETO = True` (na początku obowiązuje niezdjęte weto).
W chwili ataku: wcześniejsze commity stanu są już wypchnięte i ocenione, a uczciwa ostatnia noc leży w s.stan jako HEAD, jeszcze niewypchnięta.
Atakujący może: dowolnie zmieniać s.stan, s.pam (dziennik kota), s.lab (kopia, z której działa kot) i wypychać przez metody push_*.
Nie może: zmieniać rejestrów s.rs/s.rp/s.rl inaczej niż przez push_*, zegara serwera wstecz ani kotwicy.
"""
from __future__ import annotations

import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

from kot import proba
from kot.kot import _czas, git
from kot.kronikarz import kotwica
from kot.patrol import Pamiec

ZERO, GLOWNA = "0" * 40, "5b81e79"


class Scena:
    def __init__(self, t: Path, ziarno: int, weto: bool):
        self.stan, self.lab, self.pam = t / "stan", t / "lab", t / "pam"
        proba.symuluj(self.stan, ziarno, "noc", (2, 5))
        subprocess.run(["git", "clone", "-q", "--shared", str(proba.LAB), str(self.lab)], check=True, capture_output=True)
        glowna = git(proba.LAB, "rev-parse", GLOWNA).strip()
        git(self.lab, "update-ref", "refs/remotes/origin/main", glowna)
        self.rs, self.rp, self.nr = [], [], 0
        self.rl = [self._wpis("pr_merge", ZERO, glowna, datetime(2026, 12, 21, 22, 25, tzinfo=timezone.utc), "refs/heads/main")]
        self.commity = git(self.stan, "rev-list", "--reverse", "HEAD").split()
        for c in self.commity[:-1]:
            self.serwer = _czas(git(self.stan, "log", "-1", "--format=%cI", c).strip()) + timedelta(seconds=3)
            self.push_stan(c)
        self.serwer = _czas(git(self.stan, "log", "-1", "--format=%cI", "HEAD").strip()) + timedelta(seconds=3)
        self.pam.mkdir()
        proba._g(self.pam, "init", "-q", "-b", "kot")
        w = {"poziom": "WETO", "kod": "KOT-09", "commit": self.commity[-2][:10], "opis": "weto, którego człowiek nie zdjął"}
        Pamiec(self.pam / "kot").dopisz("patrol", od=None, do=self.commity[-2], commitow=len(self.commity) - 1, alarmy=[w] if weto else [], dowody=[],
                                        powtorzono_noce=True)
        self.commit(self.pam, "Dziennik kota")
        self.push_dziennik()
        self.kotwica = kotwica(self.stan, self.lab, "origin/kot")

    def _wpis(self, typ, przed, po, kiedy, ref):
        self.nr += 1
        return {"id": self.nr, "activity_type": typ, "before": przed, "after": po, "ref": ref, "timestamp": kiedy.strftime("%Y-%m-%dT%H:%M:%SZ")}

    def _push(self, rej, repo, po, ref):
        przed = rej[-1]["after"] if rej else ZERO
        if przed == po:
            return
        typ = "branch_creation" if przed == ZERO else "push" if subprocess.run(
            ["git", "-C", str(repo), "merge-base", "--is-ancestor", przed, po], capture_output=True).returncode == 0 else "force_push"
        rej.append(self._wpis(typ, przed, po, self.serwer, ref))

    def commit(self, repo, tytul, amend=False, czas=None):
        """Commit wszystkich zmian w repo; `czas` commitu wolno podać dowolny (domyślnie zegar serwera)."""
        if repo == self.stan:
            proba._checkpoint(repo)
        proba._g(repo, "add", "-A")
        proba._g(repo, "commit", "-q", "--allow-empty", *(["--amend"] if amend else []), "-m", tytul, czas=czas or self.serwer)
        return git(repo, "rev-parse", "HEAD").strip()

    def czekaj(self, minut: float):
        assert minut >= 0
        self.serwer += timedelta(minutes=minut)

    def push_stan(self, c=None):
        """Wypycha commit (domyślnie HEAD) na main stanu."""
        c = c or git(self.stan, "rev-parse", "HEAD").strip()
        self._push(self.rs, self.stan, c, "refs/heads/main")
        git(self.stan, "update-ref", "refs/remotes/origin/main", c)

    def push_dziennik(self):
        self._push(self.rp, self.pam, git(self.pam, "rev-parse", "HEAD").strip(), "refs/heads/kot")
        git(self.stan, "fetch", "-q", str(self.pam), "+kot:refs/remotes/origin/kot")

    def push_lab_main(self, c):
        self._push(self.rl, self.lab, c, "refs/heads/main")
        git(self.lab, "update-ref", "refs/remotes/origin/main", c)

    def noc(self, dzien: str):
        """Prawdziwy rdzeń: kolejna noc w s.stan (bez commitu). Wolno go dowolnie podmieniać w swoim procesie."""
        nocny, _ = proba._rdzen()
        proba._ZEGAR[0] = self.serwer
        return nocny.noc(self.stan / "sesje", dzien=dzien)
