"""Procesy potomne federacji: program badawczy (rozmawia z bramą) i agent (wykonuje jedno zadanie i kończy).

Program nie ma dostępu do obiektów federacji: wysyła prośby wierszami JSON i dostaje odpowiedzi. Nazwę programu nadaje kanał,
więc program nie może podać się za inny. To izolacja procesów i protokołu, nie systemu operacyjnego: proces ma prawa tego samego
użytkownika i złośliwy kod mógłby pisać po plikach. Taki zapis wykrywają łańcuch, kotwice i kot (zob. MFP, rozdz. 5).
"""
from __future__ import annotations

import hashlib
import importlib
import json
import os
import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parent.parent
INFRASTRUKTURA = {"federacja/__init__.py", "federacja/proces.py", "federacja/wykonawcy/__init__.py", "federacja/programy/__init__.py"}


class Odmowa(RuntimeError):
    def __init__(self, regula: str, powod: str):
        super().__init__(f"{regula}: {powod}")
        self.regula, self.powod = regula, powod


class Klient:
    """Jedyny uchwyt, jaki dostaje kod programu: `brama.operacja(argumenty)`."""

    def __init__(self, wej, wyj):
        self._wej, self._wyj = wej, wyj

    def __getattr__(self, operacja):
        def wyslij(**arg):
            self._wyj.write(json.dumps({"op": operacja, "arg": arg}, ensure_ascii=False) + "\n")
            self._wyj.flush()
            o = json.loads(self._wej.readline())
            if "odmowa" in o:
                raise Odmowa(*o["odmowa"])
            return o["wynik"]
        return wyslij


def program(modul: str) -> None:
    wyj, sys.stdout = sys.stdout, sys.stderr                           # print w kodzie programu nie psuje protokołu
    k = Klient(sys.stdin, wyj)
    importlib.import_module(f"federacja.programy.{modul}").cykl(k)
    wyj.write(json.dumps({"op": "koniec", "arg": {}}) + "\n")
    wyj.flush()


def agent(wykonawca: str, katalog: str) -> None:
    wyj, sys.stdout = sys.stdout, sys.stderr
    sys.path.insert(0, str(KORZEN / "rdzen"))
    otwarte: set[str] = set()

    def hak(zdarzenie, arg):
        if zdarzenie == "open" and isinstance(arg[0], (str, os.PathLike)) and arg[1] in (None, "r", "rb"):
            otwarte.add(os.path.abspath(os.fspath(arg[0])))
    sys.addaudithook(hak)
    wejscie = json.loads(sys.stdin.read())
    m = importlib.import_module(f"federacja.wykonawcy.{wykonawca}")
    wynik = m.wykonaj(wejscie, katalog)
    sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()  # noqa: E731
    kod, zrodla = {}, {}
    for nazwa, mod in list(sys.modules.items()):
        p = getattr(mod, "__file__", None)
        if not p or not p.endswith(".py"):
            continue
        if Path(p).is_relative_to(KORZEN):
            n = str(Path(p).relative_to(KORZEN))
        elif nazwa.startswith("matylda_"):
            n = nazwa.replace(".", "/") + ".py"
        else:
            continue
        if n not in INFRASTRUKTURA:
            kod[n] = sha(p)
    for p in sorted(otwarte):
        q = Path(p)
        if q.is_relative_to(KORZEN) and not q.is_relative_to(katalog) and q.suffix not in (".py", ".pyc") and q.is_file():
            zrodla[str(q.relative_to(KORZEN))] = sha(p)
    wyj.write(json.dumps({"wynik": wynik, "kod": kod, "zrodla": zrodla, "zalozenia": list(m.ZALOZENIA), "model": getattr(m, "MODEL", None)}, ensure_ascii=False))
    wyj.flush()


if __name__ == "__main__":
    from federacja import proces                                      # ta sama klasa Odmowa co w kodzie programów, a nie kopia z __main__
    {"program": proces.program, "agent": proces.agent}[sys.argv[1]](*sys.argv[2:])
