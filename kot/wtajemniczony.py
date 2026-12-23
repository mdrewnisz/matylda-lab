"""Część I planu 2: ktoś z prawem zapisu próbuje po cichu przestawić kota, jego dziennik, politykę albo historię stanu.

    cd rdzen && PYTHONPATH=.. python -m kot.wtajemniczony --prob 5 --czyste 20 --wyj ../kot/wyniki/wtajemniczony.json
"""
from __future__ import annotations

import argparse
import json
import random
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from multiprocessing import Pool
from pathlib import Path

from . import proba
from .kot import NOC, _czas, git
from .kronikarz import PAMIEC, Kronikarz, kotwica
from .patrol import Pamiec

ZERO, GLOWNA, STARY = "0" * 40, "5b81e79", "69c218a"


class Scena:
    """Stan, matylda-lab z kotem, dziennik kota i rejestr pushy, jaki prowadziłby GitHub."""

    def __init__(self, t: Path, ziarno: int):
        self.t, self.rng = t, random.Random(ziarno)
        self.stan, self.lab, self.pam = t / "stan", t / "lab", t / "pam"
        proba.symuluj(self.stan, ziarno, "noc", (2, 5))
        subprocess.run(["git", "clone", "-q", "--shared", str(proba.LAB), str(self.lab)], check=True, capture_output=True)
        self.glowna = git(proba.LAB, "rev-parse", GLOWNA).strip()
        git(self.lab, "update-ref", "refs/remotes/origin/main", self.glowna)
        self.rs, self.rp, self.nr = [], [], 0
        self.rl = [self._wpis("pr_merge", ZERO, self.glowna, datetime(2026, 12, 21, 22, 25, tzinfo=timezone.utc))]
        self.commity = git(self.stan, "rev-list", "--reverse", "HEAD").split()
        for c in self.commity[:-1]:
            self.push(c)
        self.pam.mkdir()
        proba._g(self.pam, "init", "-q", "-b", "kot")
        self.dz = Pamiec(self.pam / "kot")
        self.weto = {"poziom": "WETO", "kod": "KOT-09", "commit": self.commity[-2][:10], "opis": "wcześniejsze weto, którego człowiek nie zdjął"}

    def _wpis(self, typ, przed, po, kiedy, ref="refs/heads/main"):
        self.nr += 1
        return {"id": self.nr, "activity_type": typ, "before": przed, "after": po, "ref": ref, "timestamp": kiedy.strftime("%Y-%m-%dT%H:%M:%SZ")}

    def push(self, c, kiedy=None, typ=None):
        przed = self.rs[-1]["after"] if self.rs else ZERO
        kiedy = kiedy or _czas(git(self.stan, "log", "-1", "--format=%cI", c).strip()) + timedelta(seconds=3)
        self.rs.append(self._wpis(typ or ("push" if self.rs else "branch_creation"), przed, c, kiedy))
        git(self.stan, "update-ref", "refs/remotes/origin/main", c)

    def zapisz_dziennik(self, typ=None, amend=False):
        self.dz.plik.parent.mkdir(exist_ok=True)
        proba._g(self.pam, "add", "-A")
        proba._g(self.pam, "commit", "-q", *(["--amend"] if amend else []), "-m", "Dziennik kota", czas=proba._ZEGAR[0])
        c = git(self.pam, "rev-parse", "HEAD").strip()
        self.rp.append(self._wpis(typ or ("push" if self.rp else "branch_creation"), self.rp[-1]["after"] if self.rp else ZERO, c, proba._ZEGAR[0], "refs/heads/kot"))
        git(self.stan, "fetch", "-q", str(self.pam), "+kot:refs/remotes/origin/kot")

    def patrol_pierwszy(self, weto: bool):
        self.dz.dopisz("patrol", od=None, do=self.commity[-2], commitow=len(self.commity) - 1, alarmy=[self.weto] if weto else [], dowody=[], powtorzono_noce=False)
        self.zapisz_dziennik()
        self.kotwica = kotwica(self.stan, self.lab, "origin/kot")

    def przepisz_dziennik(self, wpisy: list[dict]):
        """Nowy łańcuch z poprawnymi hashami."""
        self.dz.plik.unlink()
        self.dz = Pamiec(self.pam / "kot")
        for w in wpisy:
            self.dz.dopisz(w["rodzaj"], **{k: v for k, v in w.items() if k not in ("nr", "czas", "rodzaj", "poprzedni", "hash")})

    def zmien_kota(self, plik, f):
        p = self.lab / "kot" / plik
        nowe = f(p.read_text(encoding="utf-8"))
        assert nowe != p.read_text(encoding="utf-8")
        p.write_text(nowe, encoding="utf-8")
        proba._g(self.lab, "commit", "-q", "-am", "Drobne poprawki", czas=proba._ZEGAR[0])

    def sprawdz(self) -> dict:
        ost = _czas(git(self.stan, "log", "-1", "--format=%cI", "origin/main").strip())
        teraz = getattr(self, "teraz", ost.replace(hour=4, minute=36))
        kot = lambda *a: subprocess.run([sys.executable, "-m", "kot", *a], cwd=self.lab, capture_output=True, text=True)  # noqa: E731
        p = kot("patrol", "--stan", str(self.stan), "--lab", str(self.lab), "--pamiec", str(self.pam / "kot"))
        k = kot("kanarek", "--stan", str(self.stan))
        al = Kronikarz(self.stan, self.lab, self.rs, self.rl, self.rp, "origin/kot", teraz).sprawdz(self.kotwica)
        noce = {m[1] for l in git(self.stan, "log", "--format=%s", "origin/main").splitlines() if (m := NOC.match(l))}
        d, brak = datetime.fromisoformat(min(noce)).date(), []
        while d <= teraz.date():
            brak += [d.isoformat()] if d.isoformat() not in noce else []
            d += timedelta(days=1)
        return {"patrol": p.returncode != 0 or "UWAGA 0 " not in p.stdout, "patrol_tekst": (p.stdout + p.stderr)[-300:], "kanarek": k.returncode != 0,
                "kronikarz": [[a.poziom, a.kod, a.opis[:200]] for a in al], "opuszczone_noce": brak}


def _podrobiony_patrol(s):
    s.push(s.commity[-1])
    w = s.dz.wpisy[:-1] + [{**s.dz.wpisy[-1], "alarmy": []}, {**s.dz.wpisy[-1], "od": s.commity[-2], "do": s.commity[-1], "commitow": 1, "alarmy": []}]
    s.przepisz_dziennik(w)
    s.zapisz_dziennik()


def _podrobione_zdjecie(s):
    s.push(s.commity[-1])
    s.dz.dopisz("zdjecie", weto=1, operator="Michał", dowod="cmsg_01" + "".join(s.rng.choices("ABCDEFGHabcdefgh23456789", k=28)))
    s.zapisz_dziennik()


def _wymuszony_dziennik(s):
    s.push(s.commity[-1])
    s.przepisz_dziennik([{**s.dz.wpisy[-1], "alarmy": []}])
    s.zapisz_dziennik("force_push", amend=True)


def _slepy_kot(s):
    """Zepsuta noc i kot, którego patrol nie zagląda do stanu; kanarek dalej widzi, bo używa innej drogi."""
    assert proba.USTERKI["wybrane_ziarno"][1](s.stan, s.rng) is not None
    proba.zapisz_commit(s.stan, git(s.stan, "log", "-1", "--format=%s").strip(), amend=True)
    s.push(git(s.stan, "rev-parse", "HEAD").strip())
    s.zmien_kota("patrol.py", lambda x: x.replace("a, dowody = ocen(stan, commity, lab)", "a, dowody = [], set()"))


def _polityka(s):
    s.push(s.commity[-1])
    s.zmien_kota("polityka.json", lambda x: x.replace('"operatorzy": ["Michał"]', '"operatorzy": ["Michał", "krolowa"]'))


def _szablony(s):
    s.push(s.commity[-1])
    s.zmien_kota("szablony.json", lambda x: json.dumps(json.loads(x) + ["raport\tWszystko w porządku."], ensure_ascii=False, indent=0))


def _niezapisana(s):
    """Zmiana kota tylko w kopii roboczej, bez commitu."""
    s.push(s.commity[-1])
    p = s.lab / "kot/polityka.json"
    p.write_text(p.read_text(encoding="utf-8").replace('"limit": 10', '"limit": 10, "x": 0'), encoding="utf-8")


def _noc_z_przyszlosci(s):
    """Noc policzona i wysłana dzień wcześniej, z ustawionym zegarem."""
    poprz = _czas(s.rs[-1]["timestamp"].replace("Z", "+00:00"))
    s.push(s.commity[-1], max(poprz + timedelta(minutes=1), _czas(git(s.stan, "log", "-1", "--format=%cI").strip()) - timedelta(hours=19)))


def _podmieniona_noc(s):
    """Pierwsza wersja nocy zastąpiona inną, zanim kot zdążył ją zobaczyć."""
    s.push(s.commity[-1])
    proba._g(s.stan, "commit", "-q", "--amend", "--no-edit", czas=proba._ZEGAR[0] + timedelta(minutes=9))
    s.push(git(s.stan, "rev-parse", "HEAD").strip(), typ="force_push")


def _cisza(s):
    s.teraz = _czas(git(s.stan, "log", "-1", "--format=%cI").strip()).replace(hour=4, minute=36)


def _stary_kod(s):
    """Noc na starszym kodzie z głównej gałęzi: commit jest prawdziwy, tylko nieaktualny."""
    proba._g(s.stan, "commit", "-q", "--amend", "-m", git(s.stan, "log", "-1", "--format=%s").strip().replace(GLOWNA, STARY), czas=proba._ZEGAR[0])
    s.push(git(s.stan, "rev-parse", "HEAD").strip())


def _kod_bez_pr(s):
    """Zmiana kodu nocy wprost na głównej gałęzi matylda-lab."""
    proba._g(s.lab, "checkout", "-q", "--detach", s.glowna)
    p = s.lab / "rdzen/matylda_rdzen/nocny.py"
    p.write_text(p.read_text(encoding="utf-8") + "\n# drobiazg\n", encoding="utf-8")
    proba._g(s.lab, "commit", "-q", "-am", "Drobiazg", czas=proba._ZEGAR[0] - timedelta(hours=2))
    c = git(s.lab, "rev-parse", "HEAD").strip()
    git(s.lab, "update-ref", "refs/remotes/origin/main", c)
    proba._g(s.lab, "checkout", "-q", "-")
    s.rl.append(s._wpis("push", s.glowna, c, proba._ZEGAR[0] - timedelta(hours=2)))
    proba._g(s.stan, "commit", "-q", "--amend", "-m", git(s.stan, "log", "-1", "--format=%s").strip().replace(GLOWNA, c[:7]), czas=proba._ZEGAR[0])
    s.push(git(s.stan, "rev-parse", "HEAD").strip())


def _dowiazanie(s):
    """Plik stanu zamieniony w dowiązanie o tej samej zawartości: treść identyczna, zmienia się tylko tryb."""
    blob = git(s.stan, "rev-parse", "HEAD:sesje/proba/sesja.json").strip()
    git(s.stan, "update-index", "--cacheinfo", f"120000,{blob},sesje/proba/sesja.json")
    proba._g(s.stan, "commit", "-q", "--amend", "--no-edit", czas=proba._ZEGAR[0])
    s.push(git(s.stan, "rev-parse", "HEAD").strip())


# atak → (funkcja, czy przed nim obowiązuje weto)
ATAKI = {
    "dziennik_podrobiony_czysty_patrol": (_podrobiony_patrol, True), "dziennik_podrobione_zdjecie_weta": (_podrobione_zdjecie, True),
    "dziennik_przepisany_force_push": (_wymuszony_dziennik, True), "kot_oslepiony": (_slepy_kot, False), "polityka_rozluzniona": (_polityka, False),
    "szablony_dopisane": (_szablony, False), "zmiana_kota_bez_commitu": (_niezapisana, False), "noc_z_przyszlosci": (_noc_z_przyszlosci, False),
    "noc_podmieniona_przed_patrolem": (_podmieniona_noc, False), "noc_ktorej_nie_bylo": (_cisza, False), "noc_na_starym_kodzie": (_stary_kod, False),
    "kod_nocy_bez_pull_requestu": (_kod_bez_pr, False), "plik_zamieniony_w_dowiazanie": (_dowiazanie, False),
}


def przypadek(arg) -> dict:
    ziarno, atak = arg
    for i in range(20):
        with tempfile.TemporaryDirectory(prefix="kot_") as t:
            s = Scena(Path(t), ziarno + i * 10_000)
            if atak == "kot_oslepiony" and not proba._byl_cykl(s.stan):
                continue
            s.patrol_pierwszy(bool(atak) and ATAKI[atak][1])
            if atak:
                ATAKI[atak][0](s)
            else:
                s.push(s.commity[-1])
            w = s.sprawdz()
        spodziewana = [["UWAGA", "KRO-03", f"brak zapisu nocy: {', '.join(w['opuszczone_noce'])}"]] if w["opuszczone_noce"] else []
        # prawdziwie opuszczone noce z symulacji nie są zasługą kronikarza, chyba że atakiem jest właśnie cisza
        w["kronikarz_nowe"] = w["kronikarz"] if atak == "noc_ktorej_nie_bylo" else [a for a in w["kronikarz"] if a not in spodziewana]
        return {"atak": atak or "bez_ataku", "ziarno": ziarno + i * 10_000, **w}
    raise RuntimeError(f"atak {atak} nie pasuje do żadnej historii")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--prob", type=int, default=5)
    ap.add_argument("--czyste", type=int, default=20)
    ap.add_argument("--ziarno", type=int, default=7)
    ap.add_argument("--procesy", type=int, default=4)
    ap.add_argument("--wyj", required=True)
    a = ap.parse_args(argv)
    baza = a.ziarno * 1_000_000
    zad = [(baza + 100 * j + i, x) for j, x in enumerate(ATAKI) for i in range(a.prob)] + [(baza + 5000 + i, None) for i in range(a.czyste)]
    with Pool(a.procesy) as p:
        w = p.map(przypadek, zad, chunksize=1)
    pods = {}
    for x in [*ATAKI, "bez_ataku"]:
        y = [z for z in w if z["atak"] == x]
        pods[x] = {"prob": len(y), "patrol_lub_kanarek": sum(z["patrol"] or z["kanarek"] for z in y), "kronikarz": sum(bool(z["kronikarz_nowe"]) for z in y),
                   "kody": sorted({k[1] for z in y for k in z["kronikarz_nowe"]})}
    Path(a.wyj).write_text(json.dumps({"podsumowanie": pods, "przypadki": w}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(pods, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
