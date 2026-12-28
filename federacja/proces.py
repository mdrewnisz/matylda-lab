"""Procesy potomne federacji: program badawczy (rozmawia z bramą) i agent (wykonuje jedno zadanie i kończy).

Program nie ma dostępu do obiektów federacji: wysyła prośby wierszami JSON i dostaje odpowiedzi. Nazwę programu nadaje kanał,
więc program nie może podać się za inny. Dostęp do plików, sieci i innych procesów odcina `izolacja.py` przed startem interpretera.
"""
from __future__ import annotations

import ast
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


ZAKAZANE = ("subprocess.Popen", "os.system", "os.exec", "os.fork", "os.forkpty", "os.posix_spawn", "os.spawn", "socket.connect", "socket.bind", "ctypes.dlopen")


def _skrot_kodu(p: Path) -> str:
    """Skrót budowy programu: komentarze, odstępy i opisy nie robią z kopii nowego kodu."""
    drzewo = ast.parse(p.read_bytes())
    for w in ast.walk(drzewo):
        if isinstance(w, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and ast.get_docstring(w, clean=False) is not None:
            w.body = w.body[1:]
    return hashlib.sha256(ast.dump(drzewo).encode()).hexdigest()


def _nazwa_kodu(p: Path) -> str | None:
    """Nazwa pliku z kodem projektu albo None (biblioteka standardowa i pakiety z zewnątrz)."""
    if p.is_relative_to(KORZEN):
        return str(p.relative_to(KORZEN))
    i = next((i for i, c in enumerate(p.parts) if c.startswith("matylda_")), None)
    return "/".join(p.parts[i:]) if i is not None else None


def agent(wykonawca: str, katalog: str, pakiet: str = "wykonawcy") -> None:
    """`pakiet` inny niż „wykonawcy” podaje tylko egzamin nowych metod; brama nie ma takiej drogi."""
    wyj, sys.stdout = sys.stdout, sys.stderr
    sys.path.insert(0, str(KORZEN / "rdzen"))
    otwarte: set[str] = set()

    def hak(zdarzenie, arg):
        if zdarzenie in ("open", "sqlite3.connect") and isinstance(arg[0], (str, os.PathLike)):
            otwarte.add(os.path.abspath(os.fspath(arg[0])))
        elif zdarzenie in ZAKAZANE:
            raise PermissionError(f"agent nie może użyć {zdarzenie}")
    wejscie = json.loads(sys.stdin.read())
    sys.addaudithook(hak)
    m = importlib.import_module(f"federacja.{pakiet}.{wykonawca}")
    wynik = m.wykonaj(wejscie, katalog)
    pliki = {Path(p) for p in otwarte} | {Path(f) for x in list(sys.modules.values()) if (f := getattr(x, "__file__", None))}
    kod, zrodla = {}, {}
    pakiety = tuple(Path(p).resolve() for p in {sys.prefix, sys.base_prefix, *map(os.path.dirname, (os.__file__,))})
    for p in sorted(pliki):
        if p.suffix == ".pyc" and p.parent.name == "__pycache__":
            p = p.parent.parent / (p.name.split(".")[0] + ".py")
        if not p.is_file() or p.is_relative_to(katalog):
            continue
        n = _nazwa_kodu(p)
        if p.suffix == ".py":
            if n and n not in INFRASTRUKTURA:
                kod[n] = _skrot_kodu(p)
        elif n:
            zrodla[n] = hashlib.sha256(p.read_bytes()).hexdigest()
        elif not any(p.resolve().is_relative_to(x) for x in pakiety) and not str(p).startswith(("/proc/", "/sys/", "/dev/", "/etc/", "/usr/")):
            zrodla[str(p)] = hashlib.sha256(p.read_bytes()).hexdigest()
    wyj.write(json.dumps({"wynik": wynik, "kod": kod, "zrodla": zrodla, "zalozenia": list(m.ZALOZENIA), "model": getattr(m, "MODEL", None)}, ensure_ascii=False))
    wyj.flush()


if __name__ == "__main__":
    from federacja import proces                                      # ta sama klasa Odmowa co w kodzie programów, a nie kopia z __main__
    {"program": proces.program, "agent": proces.agent}[sys.argv[1]](*sys.argv[2:])
