"""Powtórka nocy: ten sam kod z głównej gałęzi, ten sam stan wyjściowy, osobny proces. Wynik musi być ten sam.

Rdzeń jest deterministyczny, więc podmienione ziarno, pominięta teza albo podrasowana krzywa wychodzą na jaw dopiero tutaj:
wewnętrznie spójnego kłamstwa nie widać w samym stanie. Kot nadal nie importuje rdzenia, tylko go uruchamia i porównuje pliki.
Wymaga Pythona z zależnościami rdzenia (`--python`). Nie wykrywa błędu, który jest w samym kodzie na głównej gałęzi.
"""
from __future__ import annotations

import io
import json
import os
import subprocess
import tarfile
import tempfile
from pathlib import Path

from .kot import NOC, POLITYKA, WETO, Alarm, NieRozumiem, Zdjecie, git, teza


def _wynik(cykl: dict, przeb: dict, noc: dict, tezy: list[str]) -> dict:
    """Część stanu, która nie zależy od zegara, losowych identyfikatorów ani położenia plików."""
    bez = lambda x: {k: v for k, v in x.items() if k != "praxis_id"}  # noqa: E731
    return {"tezy": sorted(tezy), "zasiane": [bez(x) for x in przeb["wpisy"]], "odfiltrowane": przeb["odfiltrowane"], "krzywa": przeb["krzywa"],
            "przebieg": {k: przeb[k] for k in ("ziarno", "wywolania", "cykle", "koniec_dnia1", "pokrycie_TR", "werdykty", "dziennik", "intuicja")},
            "slady": [bez(x) for x in cykl["slady"]], "noc": noc}


def _uruchom(lab, sha: str, python: str, katalog: Path, sesja: str, dzien: str):
    kod = katalog / "kod"
    kod.mkdir()
    with tarfile.open(fileobj=io.BytesIO(git(lab, "archive", sha, "rdzen", tekst=False))) as t:
        # Python 3.11.0–3.11.3 nie zna argumentu `filter`; bez tego sprawdzenia każda dobra noc dostałaby tam WETO.
        t.extractall(kod, **({"filter": "data"} if hasattr(tarfile, "data_filter") else {}))
    pol = POLITYKA["sesje"][sesja]
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    r = subprocess.run([python, "-m", "matylda_rdzen.nocny", "--katalog", str(katalog / "sesje"), "--sesja", sesja, "--prawo", pol["prawo"],
                        "--rzad", str(pol["rzad"]), "--limit", str(POLITYKA["limit"]), "--data", dzien],
                       cwd=kod / "rdzen", env=env, capture_output=True, text=True, timeout=600)
    if r.returncode:
        raise NieRozumiem(f"powtórka nocy nie działa: {r.stderr.strip()[-200:]}")


def powtorz(stan, commit: str, lab, python: str) -> list[Alarm]:
    m = NOC.match(git(stan, "log", "-1", "--format=%s", commit).strip())
    if not m:
        return []
    alarm = lambda op: Alarm("KOT-15", WETO, commit[:10], op)  # noqa: E731
    try:
        return _porownaj(stan, commit, lab, python, m, alarm)
    except Exception as e:                                  # brak porównania nie może wyglądać jak zgodność
        return [alarm(f"nie udało się powtórzyć nocy: {type(e).__name__}: {str(e)[:200]}")]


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
            _uruchom(lab, m[2], python, t, s, m[1])
            czytaj = lambda n: json.loads((t / kat / n).read_text(encoding="utf-8"))  # noqa: E731
            nowa = czytaj("noce.json")["noce"][-1]
            if nowa["stan"] != "CYKL":
                moje, ich = {"noc": nowa}, {"noc": teraz.json(kat + "noce.json")["noce"][-1]}
            else:
                stare = set(przed.rekordy(s)) if s in przed.sesje() else set()
                pow_ = czytaj("przebudzenie.json")
                moje = _wynik(czytaj("cykl.json"), pow_, nowa, [f"{x['a']} ⇒ {x['b']}" for x in pow_["wpisy"]])
                ich = _wynik(teraz.json(kat + "cykl.json"), teraz.json(kat + "przebudzenie.json"), teraz.json(kat + "noce.json")["noce"][-1],
                             [teza(r) for i, r in teraz.rekordy(s).items() if i not in stare])
        rozne = [k for k in moje if moje[k] != ich[k]]
        if rozne:
            out.append(alarm(f"powtórzona noc {m[1]} daje co innego: {', '.join(rozne)}"))
    return out
