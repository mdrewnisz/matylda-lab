"""Powtórka nocy i przebiegów po TEST: ten sam kod z głównej gałęzi, ten sam stan wyjściowy, osobny proces. Wynik musi być ten sam.

Rdzeń jest deterministyczny, więc podmienione ziarno, pominięta teza albo podrasowana krzywa wychodzą na jaw dopiero tutaj:
wewnętrznie spójnego kłamstwa nie widać w samym stanie. Porównywane jest wszystko, co noc zapisała, poza zegarem i identyfikatorami. Kot nadal nie importuje rdzenia, tylko go uruchamia i porównuje pliki.
Wymaga Pythona z zależnościami rdzenia (`--python`). Nie wykrywa błędu, który jest w samym kodzie na głównej gałęzi.
"""
from __future__ import annotations

import io
import json
import os
import re
import subprocess
import tarfile
import tempfile
from pathlib import Path

from .kot import NOC, PO_TESCIE, POLITYKA, WETO, Alarm, NieRozumiem, Zdjecie, _magazyn, git, teza


_ID = re.compile(r"\b([a-z]+)_[0-9a-f]{12,}\b")
_CZAS = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?([+-]\d\d:\d\d|Z)")


def _zwykly(x, nazwy: dict[str, str]):
    """Ten sam dokument bez tego, co w każdej powtórce jest inne: identyfikatorów, zegara i położenia plików."""
    if isinstance(x, dict):
        return {_zwykly(k, nazwy): _zwykly(v, nazwy) for k, v in x.items()}
    if isinstance(x, list):
        w = [_zwykly(v, nazwy) for v in x]
        return sorted(w) if x and all(v in nazwy for v in x if isinstance(v, str)) and all(isinstance(v, str) for v in x) else w
    if not isinstance(x, str):
        return x
    x = _ID.sub(lambda m: nazwy.get(m[0], f"<{m[1]}>"), x)
    return re.sub(r"\S*/sesje/", "KATALOG/sesje/", _CZAS.sub("<czas>", x))


def _obraz(pliki: dict[str, bytes], magazyn: str, stare: set[str]) -> dict[str, object]:
    """Wszystko, co noc zapisała: nazwa pliku albo „magazyn: teza” → treść do porównania."""
    rek = _magazyn(pliki[magazyn]) if magazyn in pliki else {}
    # rekordy odrzucone i zasiane ponownie mają tę samą tezę, więc nazwa zawiera też kolejność: najpierw stare
    nazwy, ile = {}, {}
    for i, r in sorted(rek.items(), key=lambda x: (x[0] not in stare, x[1]["created_at"], x[0])):
        ile[teza(r)] = ile.get(teza(r), 0) + 1
        nazwy[i] = f"<{teza(r)} nr {ile[teza(r)]}>"
    out = {f"magazyn: {nazwy[i]}": _zwykly(r, nazwy) for i, r in rek.items()}
    for p, b in pliki.items():
        if p != magazyn:
            t = b.decode("utf-8")
            out[p] = _zwykly(json.loads(t) if p.endswith(".json") else t, nazwy)
    return out


def _uruchom(lab, sha: str, python: str, katalog: Path, sesja: str, dzien: str, noc: bool):
    kod = katalog / "kod"
    kod.mkdir()
    # od decyzji po TEST rdzeń sprawdza certyfikaty kodem z federacja/ i kot/; starsze commity tych katalogów nie mają
    czesci = [x for x in ("rdzen", "federacja", "kot") if git(lab, "ls-tree", "--name-only", sha, x).strip()]
    with tarfile.open(fileobj=io.BytesIO(git(lab, "archive", sha, *czesci, tekst=False))) as t:
        # Python 3.11.0–3.11.3 nie zna argumentu `filter`; bez tego sprawdzenia każda dobra noc dostałaby tam WETO.
        t.extractall(kod, **({"filter": "data"} if hasattr(tarfile, "data_filter") else {}))
    pol = POLITYKA["sesje"][sesja]
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    wspolne = ["--katalog", str(katalog / "sesje"), "--sesja", sesja, "--limit", str(POLITYKA["limit"])]
    polecenie = ["matylda_rdzen.nocny", *wspolne, "--prawo", pol["prawo"], "--rzad", str(pol["rzad"]), "--data", dzien] if noc else [
        "matylda_rdzen.po_tescie", *wspolne]
    r = subprocess.run([python, "-m", *polecenie],
                       cwd=kod / "rdzen", env=env, capture_output=True, text=True, timeout=600)
    if r.returncode:
        raise NieRozumiem(f"powtórka nie działa: {r.stderr.strip()[-200:]}")


def powtorz(stan, commit: str, lab, python: str) -> list[Alarm]:
    tytul = git(stan, "log", "-1", "--format=%s", commit).strip()
    m = NOC.match(tytul) or PO_TESCIE.match(tytul)
    if not m:
        return []
    alarm = lambda op: Alarm("KOT-15", WETO, commit[:10], op)  # noqa: E731
    try:
        return _porownaj(stan, commit, lab, python, m, alarm)
    except Exception as e:                                  # brak porównania nie może wyglądać jak zgodność
        return [alarm(f"nie udało się powtórzyć zapisu: {type(e).__name__}: {str(e)[:200]}")]


def _porownaj(stan, commit, lab, python, m, alarm) -> list[Alarm]:
    teraz = Zdjecie(stan, commit)
    przed = Zdjecie(stan, git(stan, "rev-parse", f"{commit}^").strip())
    out = []
    for s in sorted(teraz.sesje() & set(POLITYKA["sesje"])):
        kat = f"sesje/{s}/"
        with tempfile.TemporaryDirectory(prefix="kot_powt_") as t:
            t = Path(t)
            for p in przed.pliki:
                if p.startswith(kat):
                    (t / p).parent.mkdir(parents=True, exist_ok=True)
                    (t / p).write_bytes(przed.bajty(p))
            _uruchom(lab, m[2], python, t, s, m[1], m.re is NOC)
            po = {str(p.relative_to(t)): p.read_bytes() for p in (t / kat).rglob("*") if p.is_file() and p.suffix in (".json", ".md", ".sqlite3")}
        stare, mag = set(przed.rekordy(s)) if s in przed.sesje() else set(), f"{kat}praxis.sqlite3"
        moje, ich = _obraz(po, mag, stare), _obraz({p: teraz.bajty(p) for p in teraz.pliki if p.startswith(kat)}, mag, stare)
        rozne = sorted(k for k in moje.keys() | ich.keys() if k not in moje or k not in ich or moje[k] != ich[k])
        if rozne:
            out.append(alarm(f"{'powtórzona noc' if m.re is NOC else 'powtórzone przebiegi po TEST'} {m[1]} daje co innego: {'; '.join(rozne[:4])}{' i inne' if len(rozne) > 4 else ''}"))
    return out
