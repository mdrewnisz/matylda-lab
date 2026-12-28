"""Izolacja procesów federacji w systemie operacyjnym: Landlock (pliki, sieć, sygnały) i seccomp (wywołania systemowe).

Ograniczenia zakłada proces potomny sam sobie między `fork` a `exec`, zanim ruszy interpreter z obcym kodem, i nie da się ich zdjąć.
Nie potrzeba kontenera ani konta administratora. Działa tylko w Linuksie x86-64 z Landlockiem od wersji 3; gdzie indziej federacja
odmawia startu, chyba że człowiek jawnie wybierze pracę bez izolacji (zapisuje to audyt każdej rundy).

Lista seccomp jest listą zakazów, nie zezwoleń: zatrzymuje znane drogi do innych procesów, a nie każde wywołanie jądra.
"""
from __future__ import annotations

import ctypes
import os
import platform
import resource
import struct
import subprocess
import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parent.parent
MIN_ABI = 3                                                            # od tej wersji Landlock pilnuje także obcinania plików
_C = ctypes.CDLL(None, use_errno=True) if sys.platform == "linux" else None
_UTWORZ, _REGULA, _ZALOZ = 444, 445, 446
CZYTAJ = 1 << 0 | 1 << 2 | 1 << 3                                      # wykonanie, odczyt pliku, lista katalogu
LISTA = 1 << 3
PLIK = 1 << 0 | 1 << 1 | 1 << 2 | 1 << 14                              # prawa, które mają sens dla pojedynczego pliku
PAMIEC_B = 4 * 1024 ** 3

# Numery wywołań x86-64.
ZAKAZANE = (
    62, 200, 234, 129, 297, 424, 434, 438,                             # sygnały i uchwyty innych procesów
    101, 310, 311, 312, 440, 448, 256, 279,                            # ptrace i cudza pamięć operacyjna
    141, 142, 144, 203, 314, 251,                                      # priorytety i przydział procesorów
    41, 42, 49,                                                        # sieć i gniazda
    29, 30, 31, 64, 65, 66, 68, 69, 70, 71, 220, 240, 241,             # wspólna pamięć, semafory i kolejki
    248, 249, 250, 298, 321, 323, 425, 426, 427,                       # klucze, bpf, userfaultfd, io_uring
    57, 58, 135, 155, 161, 165, 166, 272, 308, 428, 429, 430, 431, 432, 433, 442, 303, 304,   # nowe procesy, montowanie, przestrzenie nazw
    153, 159, 163, 164, 167, 168, 169, 170, 171, 172, 173, 175, 176, 179, 227, 246, 305, 313, 320, 443,  # administracja systemem
    90, 91, 92, 93, 94, 260, 268, 452, 132, 235, 261, 280,             # uprawnienia i czasy plików: Landlock ich nie pilnuje
    188, 189, 190, 197, 198, 199, 463, 466, 469)
_PRLIMIT, _CLONE, _CLONE3, _PRCTL, _CLONE_THREAD = 302, 56, 435, 157, 0x10000


def _filtr() -> bytes:
    ld = lambda k: (0x20, 0, 0, k)                                     # noqa: E731
    jeq = lambda k, t, f: (0x15, t, f, k)                              # noqa: E731
    ret = lambda k: (0x06, 0, 0, k)                                    # noqa: E731
    pozwol, odmow, nie_ma = ret(0x7FFF0000), ret(0x00050001), ret(0x00050026)
    p = [ld(4), jeq(0xC000003E, 1, 0), ret(0x80000000), ld(0), (0x35, 0, 1, 0x40000000), odmow]
    for n in ZAKAZANE:
        p += [jeq(n, 0, 1), odmow]
    p += [jeq(_CLONE3, 0, 1), nie_ma]                                  # biblioteka C wraca wtedy do `clone`, którego argumenty widać
    p += [jeq(_CLONE, 0, 4), ld(16), (0x45, 0, 1, _CLONE_THREAD), pozwol, odmow]           # wątek tak, nowy proces nie
    p += [jeq(_PRLIMIT, 0, 4), ld(16), jeq(0, 0, 1), pozwol, odmow]                        # limity tylko własne
    p += [jeq(_PRCTL, 0, 4), ld(16), jeq(1, 0, 1), odmow, pozwol]                          # program nie odwoła swojej śmierci razem z radą
    p.append(pozwol)
    return b"".join(struct.pack("=HBBI", *x) for x in p)


_FILTR = _filtr()


def abi() -> int:
    if _C is None or platform.machine() != "x86_64" or sys.maxsize < 2 ** 32:
        return 0
    return max(0, _C.syscall(_UTWORZ, None, ctypes.c_size_t(0), 1))


def poziom() -> str | None:
    """Opis izolacji dostępnej w tym systemie albo None."""
    n = abi()
    return f"landlock-{n}+seccomp" if n >= MIN_ABI else None


def _sprawdz(wynik: int, co: str) -> None:
    if wynik < 0:
        e = ctypes.get_errno()
        raise OSError(e, f"{co}: {os.strerror(e)}")


def _pythona() -> list[Path]:
    """Skąd interpreter czyta programy i biblioteki."""
    p = {Path(x).resolve() for x in ("/usr", "/lib", "/lib64", "/etc/ld.so.cache", "/etc/localtime", "/proc/cpuinfo", "/proc/meminfo", "/sys/devices/system/cpu",
                                     sys.prefix, sys.base_prefix, sys.exec_prefix, Path(sys.executable).parent)}
    p |= {Path(x).resolve() for x in sys.path if x and any(c in ("site-packages", "dist-packages") for c in Path(x).parts)}
    return sorted(x for x in p if x.exists())


KOD = [KORZEN / "federacja", KORZEN / "rdzen", KORZEN / "kot"]


def zakladka(pisz=(), czytaj=(), kod=None):
    """Funkcja dla `preexec_fn`: po niej proces czyta tylko kod i `czytaj`, a pisze tylko w `pisz`. Każdy błąd przerywa uruchomienie.
    `kod` zawęża pliki projektu, które wolno czytać; bez niego cały kod (`KOD`)."""
    n = abi()
    if n < MIN_ABI:
        raise OSError("ten system nie daje izolacji")
    pliki = (1 << (16 if n >= 5 else 15)) - 1
    opis = struct.pack("=QQQ", pliki, 3, 3)[:24 if n >= 6 else 16 if n >= 4 else 8]
    reguly = [(str(KORZEN), LISTA), *((str(p), CZYTAJ) for p in (*_pythona(), *(KOD if kod is None else kod), *czytaj)), *((str(p), pliki & ~(1 << 6 | 1 << 9 | 1 << 10 | 1 << 11)) for p in pisz),
              ("/dev/null", PLIK), ("/dev/urandom", CZYTAJ)]
    bufor = ctypes.create_string_buffer(_FILTR, len(_FILTR))
    program = struct.pack("HxxxxxxP", len(_FILTR) // 8, ctypes.addressof(bufor))

    def zaloz(_bufor=bufor):                                           # `_bufor` trzyma pamięć filtra przy życiu
        resource.setrlimit(resource.RLIMIT_AS, (PAMIEC_B, PAMIEC_B))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        _C.prctl(1, 9, 0, 0, 0)                                        # śmierć rady kończy także ten proces
        for c in range(64):                                            # bez uprawnień administratora, także po `exec`; zwykły użytkownik ich nie ma
            _C.prctl(24, c, 0, 0, 0)
        _C.syscall(126, struct.pack("=Ii", 0x20080522, 0), bytes(24))
        z = _C.syscall(_UTWORZ, opis, ctypes.c_size_t(len(opis)), 0)
        _sprawdz(z, "landlock")
        for sciezka, prawa in reguly:
            d = os.open(sciezka, os.O_PATH | os.O_CLOEXEC)
            if not os.path.isdir(sciezka):
                prawa &= PLIK
            _sprawdz(_C.syscall(_REGULA, z, 1, struct.pack("=Qi", prawa, d), 0), f"reguła {sciezka}")
            os.close(d)
        _sprawdz(_C.prctl(38, 1, 0, 0, 0), "no_new_privs")
        _sprawdz(_C.syscall(_ZALOZ, z, 0), "założenie landlock")
        os.close(z)
        _sprawdz(_C.prctl(22, 2, program, 0, 0), "seccomp")
    return zaloz


def odslania(katalog: Path) -> Path | None:
    """Katalog stanu nie może leżeć w miejscu, które programy i tak czytają."""
    return next((p for p in (*_pythona(), KORZEN) if katalog == p or katalog.is_relative_to(p)), None)


PROBA = """
import os, sys
def proba(f):
    try: f()
    except OSError: return True
    return False
a = sys.argv[1]
ok = [proba(lambda: open(a, 'rb')), proba(lambda: open(a, 'ab')), proba(lambda: os.listdir(os.path.dirname(a))), proba(lambda: os.kill(os.getppid(), 0)), proba(os.fork)]
sys.exit(0 if all(ok) else 3)
"""


def potwierdz(plik: Path) -> None:
    """Próba na żywo: proces z izolacją nie może tknąć pliku, wysłać sygnału ani utworzyć procesu. Inaczej wyjątek."""
    r = subprocess.run([sys.executable, "-c", PROBA, str(plik)], cwd=KORZEN, env={"PATH": os.environ.get("PATH", "")}, preexec_fn=zakladka(),
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=30)
    if r.returncode:
        raise OSError(f"izolacja nie działa (kod {r.returncode}): {r.stderr.decode('utf-8', 'replace').strip()[-300:]}")


