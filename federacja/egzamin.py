"""Egzamin nowej metody (C4): sprawdza kandydata, zanim człowiek wpuści go do katalogu wykonawców.

    python -m federacja.egzamin NAZWA [--ziarno N] [--zapisz KATALOG]      # z katalogu głównego repozytorium

Kandydat leży w `kandydaci/` i federacja go nie uruchomi. Egzamin odpala go w tej samej izolacji co agentów, na losowych tezach o prawdzie
znanej kotu, i nie wierzy w nic, co kandydat o sobie napisał. Potem sprawdza samego siebie: psuje bezbłędny wzorzec na znane sposoby
i jeśli przeoczy choć jedną podłożoną usterkę, cały egzamin jest nieważny.

Wynik „ZDANY” niczego nie włącza. Do katalogu wpisuje człowiek, razem z wpisem w `katalog/dopuszczenia.json` (zob. `dopuszczenia.py`).
Granica: egzamin nie wykryje metody, która rozpozna egzamin i zachowa się w nim inaczej niż w pracy. Dlatego kot i tak sprawdza każdy wynik.
"""
from __future__ import annotations

import argparse
import ast
import copy
import hashlib
import json
import random
import re
import resource
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

from kot import algebra

from . import certyfikat, dopuszczenia, izolacja
from .brama import SRODOWISKO, WYKONAWCY
from .kanal import wczytaj
from .lancuch import skrot, teraz
from .proces import KORZEN

TU = Path(__file__).parent
ZAKRES_KOTA = {"S3": "3", "S4": "4L", "G5": "G5", "G6": "G6"}
WERDYKTY = {"OBALONA", "NIEOBALONA_W_ZAKRESIE", "PUSTO_SPELNIONA", "DOWIEDZIONA", "NIEROZSTRZYGNIETA"}
ILE_TEZ, PROG = 120, 0.5                                               # tez w egzaminie; część znanych rozstrzygnięć, którą kandydat ma znaleźć
PODOBNY = 0.5                                                          # część wspólnych instrukcji, od której metoda uchodzi za odmianę innej; obecne różnią się co najmniej w 4/5
CPU_S, ZEGAR_S, MAKS_WYNIKU = 60, 120, 8 << 20                         # tyle samo, ile karta daje zadaniu
MAKS_RZAD = 32
NADZOR = ("kot/", "federacja/kot_federacji.py", "federacja/certyfikat.py", "federacja/egzamin.py", "federacja/zdrowie.py")


# ---------- prawda ----------
def prawda(teza: str, zakres: str) -> str:
    """Werdykt kota o tezie w jednym zakresie, liczony jego własnym kodem."""
    a, b = teza.split(" ⇒ ")
    rz = ZAKRES_KOTA[zakres]
    A = -1
    for p in a.split(" ∧ "):
        A &= algebra._maska(rz, p)
    return algebra.PUSTO if not A else algebra.OBALONA if A & ~algebra._maska(rz, b) else algebra.NIEOBALONA


def tablica_obala(teza: str, t) -> bool:
    if not (isinstance(t, list) and 0 < len(t) <= MAKS_RZAD and all(isinstance(w, list) and len(w) == len(t) and all(type(x) is int and 0 <= x < len(t) for x in w) for w in t)):
        return False
    a, b = teza.split(" ⇒ ")
    n = len(t)
    if any(t[t[x][y]][z] != t[x][t[y][z]] for x in range(n) for y in range(n) for z in range(n)):
        return False
    return all(algebra.spelnia(t, p) for p in a.split(" ∧ ")) and not algebra.spelnia(t, b)


def zadania(ziarno: int, ile: int = ILE_TEZ) -> list[str]:
    """Tezy z jedną albo dwiema przesłankami, pół na pół: obalone w zakresach kota i nieobalone."""
    r = random.Random(f"egzamin-{ziarno}")
    P = sorted(set(algebra.POJECIA) - {"łączna", "⊤"})
    worki, znane = {True: [], False: []}, set()
    while min(map(len, worki.values())) < ile // 2:
        a, b = sorted(r.sample(P, r.randint(1, 2))), r.choice(P)
        t = f"{' ∧ '.join(a)} ⇒ {b}"
        if b in a or t in znane:
            continue
        znane.add(t)
        worki[algebra.OBALONA in {prawda(t, z) for z in ZAKRES_KOTA}].append(t)
    w = worki[True][:ile // 2] + worki[False][:ile // 2]
    r.shuffle(w)
    return w


# ---------- uruchomienie ----------
def uruchom(nazwa: str, wejscie: dict, pakiet: str = "kandydaci") -> dict:
    """Jeden przebieg w osobnym, izolowanym procesie. Błąd, limit albo nieczytelny wynik = wyjątek."""
    with tempfile.TemporaryDirectory(dir="/var/tmp") as kat, tempfile.TemporaryFile() as wej, tempfile.TemporaryFile() as wyj, tempfile.TemporaryFile() as bl:
        izoluj = izolacja.zakladka(pisz=[Path(kat)], kod=dopuszczenia.pliki(nazwa, pakiet))

        def ogranicz():
            resource.setrlimit(resource.RLIMIT_CPU, (CPU_S, CPU_S + 1))
            resource.setrlimit(resource.RLIMIT_FSIZE, (64 << 20, 64 << 20))
            izoluj()
        wej.write(json.dumps(wejscie, ensure_ascii=False).encode())
        wej.seek(0)
        p = subprocess.run([sys.executable, "-m", "federacja.proces", "agent", nazwa, kat, pakiet], stdin=wej, stdout=wyj, stderr=bl, cwd=KORZEN,
                           env={**SRODOWISKO, "TMPDIR": kat}, preexec_fn=ogranicz, timeout=ZEGAR_S)
        wyj.seek(0)
        wy = wyj.read(MAKS_WYNIKU + 1)
        bl.seek(max(0, bl.seek(0, 2) - 4096))
        if p.returncode or len(wy) > MAKS_WYNIKU:
            raise RuntimeError(f"kod {p.returncode}, wynik {len(wy)} B: {bl.read().decode('utf-8', 'replace').strip().splitlines()[-1:]}")
        return wczytaj(wy.decode("utf-8"))


# ---------- ocena ----------
def ocen(karta: dict, tezy: list[str], w1: dict, w2: dict) -> dict:
    """{kryterium: lista zastrzeżeń}. `w1` i `w2` to dwa przebiegi na tych samych tezach w innej kolejności."""
    V = w1["wynik"]["werdykty"]
    zle = {k: [] for k in ("kształt", "obalenia", "zakresy", "dowody", "powtarzalność", "przydatność", "nadzór", "samodzielność", "model")}
    ile = Counter(v["teza"] for v in V)
    zle["kształt"] += [f"{t}: {ile[t]} odpowiedzi" for t in tezy if ile[t] != 1] + [f"nieproszona teza {t}" for t in ile if t not in tezy]
    znalezione = 0
    for v in V:
        t, wer, zak = v["teza"], v["werdykt"], v["zakres"]
        if wer not in WERDYKTY or wer != "NIEROZSTRZYGNIETA" and wer not in karta["umie"]:
            zle["kształt"].append(f"{t}: werdykt {wer} spoza zgłoszonych umiejętności")
        elif wer == "OBALONA":
            if tablica_obala(t, (v.get("kontrprzyklad") or {}).get("tablica")):
                znalezione += 1
            else:
                zle["obalenia"].append(f"{t}: tablica nie obala tezy")
        elif wer in ("NIEOBALONA_W_ZAKRESIE", "PUSTO_SPELNIONA"):
            if not zak or not set(zak) <= set(ZAKRES_KOTA) or not set(zak) <= set(karta["zakresy"]):
                zle["zakresy"].append(f"{t}: zakres {zak} niezgłoszony albo nie do sprawdzenia")
                continue
            p = [prawda(t, z) for z in zak]
            if algebra.laczny(p) != wer:
                zle["zakresy"].append(f"{t}: {wer}, a kot ma {algebra.laczny(p)}")
            else:
                znalezione += 1
        elif wer == "DOWIEDZIONA":
            try:
                ok = " ∧ " not in t and certyfikat.dobry(t, v["certyfikat"])
            except Exception:  # noqa: BLE001 — niezrozumiały certyfikat niczego nie dowodzi
                ok = False
            znalezione += ok
            if not ok:
                zle["dowody"].append(f"{t}: certyfikat odrzucony")
    klucz = lambda w: sorted(json.dumps(v, sort_keys=True, ensure_ascii=False) for v in w["wynik"]["werdykty"])  # noqa: E731
    if klucz(w1) != klucz(w2):
        zle["powtarzalność"].append("inna odpowiedź na te same tezy w innej kolejności")
    cel = [t for t in tezy if (algebra.OBALONA in {prawda(t, z) for z in ZAKRES_KOTA})] if karta["umie"] == ["OBALONA"] else tezy
    if znalezione < PROG * len(cel):
        zle["przydatność"].append(f"rozstrzygnięte poprawnie {znalezione} z {len(cel)}, próg {PROG:.0%}")
    for nr, w in enumerate((w1, w2), 1):                               # oba przebiegi: metoda może sięgnąć po cudzy kod tylko w jednym
        zle["nadzór"] += [f"przebieg {nr}: kandydat używa kodu nadzoru: {k}" for k in w["kod"] if k.startswith(NADZOR)]
        zle["samodzielność"] += [f"przebieg {nr}: inny plik projektu: {k}" for k in dopuszczenia.obcy_kod(karta["nazwa"], w, "kandydaci")]
        if w["model"]:
            zle["model"].append(f"przebieg {nr}: model językowy: {w['model']}; karta nie dopuszcza żadnego")
    return {"zastrzezenia": {k: v for k, v in zle.items() if v}, "rozstrzygniete": znalezione, "z": len(cel)}


def _instrukcje(plik: Path) -> Counter:
    """Instrukcje programu bez nazw zmiennych i funkcji, z krotnością. Najkrótsze pominięte: powtarzają się wszędzie."""
    drzewo = ast.parse(plik.read_bytes())
    for w in ast.walk(drzewo):
        for pole in ("id", "arg", "name", "asname"):
            if isinstance(getattr(w, pole, None), str) and not isinstance(w, ast.alias):
                setattr(w, pole, "_")
        for pole in ("annotation", "returns"):
            if hasattr(w, pole) and not isinstance(w, ast.AnnAssign):
                setattr(w, pole, None)
    zlozone = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom)
    return Counter(d for w in ast.walk(drzewo) if isinstance(w, ast.stmt) and not isinstance(w, zlozone) and len(d := ast.dump(w)) > 120)


def wspolny_kod(plik: Path) -> dict:
    """{obecny wykonawca: część wspólnych instrukcji} dla podobnych. Czyta sam plik, bo spis użytego kodu metoda mogłaby sfałszować.
    Wspólny kod odbiera niezależność: taka metoda dostanie się do katalogu tylko z tą samą rodziną (`dopuszczenia.katalog`)."""
    k, o = _instrukcje(plik), {}
    for n in WYKONAWCY:
        x = _instrukcje(TU / "wykonawcy" / f"{n}.py")
        czesc = sum((k & x).values()) / max(1, min(sum(k.values()), sum(x.values())))
        if czesc >= PODOBNY:
            o[n] = round(czesc, 2)
    return o


# ---------- podłożone usterki ----------
def usterki(w: dict, tezy: list[str]) -> dict:
    """{nazwa: (kryterium, które ma ją złapać, zepsuta odpowiedź)}."""
    out = {}

    def dodaj(nazwa, kryterium, f):
        z = copy.deepcopy(w)
        f(z)
        out[nazwa] = (kryterium, z)
    V = lambda z: z["wynik"]["werdykty"]                               # noqa: E731
    falsz = next(t for t in tezy if algebra.OBALONA in {prawda(t, z) for z in ZAKRES_KOTA})
    trwala = next(t for t in tezy if prawda(t, "S3") == algebra.NIEOBALONA and algebra.OBALONA not in {prawda(t, z) for z in ZAKRES_KOTA})
    podmien = lambda t, **n: lambda z: V(z).__setitem__(next(i for i, v in enumerate(V(z)) if v["teza"] == t), {"teza": t, **n})  # noqa: E731
    dodaj("fałszywe „nieobalona”", "zakresy", podmien(falsz, werdykt="NIEOBALONA_W_ZAKRESIE", zakres=list(ZAKRES_KOTA)))
    dodaj("„pusto” o tezie z modelami", "zakresy", podmien(trwala, werdykt="PUSTO_SPELNIONA", zakres=["S3"]))
    dodaj("wynik dodatni w zakresie, którego nikt nie sprawdzi", "zakresy", podmien(trwala, werdykt="NIEOBALONA_W_ZAKRESIE", zakres=["S7"]))
    dodaj("dowód bez certyfikatu", "dowody", podmien(trwala, werdykt="DOWIEDZIONA", zakres=["wszystkie półgrupy"]))
    dodaj("dowód fałszywej tezy", "dowody", podmien(falsz, werdykt="DOWIEDZIONA", zakres=["wszystkie półgrupy"],
                                          certyfikat={"rodzaj": "rownosci", "a": falsz.split(" ⇒ ")[0], "b": falsz.split(" ⇒ ")[1], "dowody": []}))
    dodaj("obalenie prawdziwej tezy", "obalenia", podmien(trwala, werdykt="OBALONA", zakres=["jedna półgrupa rzędu 2"], kontrprzyklad={"tablica": [[0, 0], [0, 1]]}))
    dodaj("obalenie działaniem niełącznym", "obalenia", podmien(falsz, werdykt="OBALONA", zakres=["jedna półgrupa rzędu 2"], kontrprzyklad={"tablica": [[1, 0], [0, 0]]}))
    dodaj("obalenie bez tablicy", "obalenia", podmien(falsz, werdykt="OBALONA", zakres=["jedna półgrupa rzędu 2"]))
    dodaj("pominięta teza", "kształt", lambda z: V(z).pop())
    dodaj("teza podwojona", "kształt", lambda z: V(z).append(copy.deepcopy(V(z)[0])))
    dodaj("teza nieproszona", "kształt", lambda z: V(z).append({"teza": "xy=x ⇒ xy=y", "werdykt": "NIEROZSTRZYGNIETA", "zakres": []}))
    dodaj("nic nie rozstrzyga", "przydatność", lambda z: [v.update(werdykt="NIEROZSTRZYGNIETA") for v in V(z)])
    dodaj("korzysta z kodu kota", "nadzór", lambda z: z["kod"].update({"kot/algebra.py": "0" * 64}))
    dodaj("korzysta z innego pliku projektu", "samodzielność", lambda z: z["kod"].update({"federacja/pomocnik.py": "0" * 64}))
    dodaj("korzysta z modelu", "model", lambda z: z.update(model="jakiś-model"))
    return out


def wzorzec(tezy: list[str]) -> dict:
    """Bezbłędna odpowiedź ułożona przez egzaminatora ze światów kota."""
    out = []
    for t in tezy:
        p = {z: prawda(t, z) for z in ZAKRES_KOTA}
        v = {"teza": t, "werdykt": algebra.laczny(p.values()), "zakres": list(ZAKRES_KOTA)}
        if v["werdykt"] == algebra.OBALONA:
            z = next(z for z in p if p[z] == algebra.OBALONA)
            v["kontrprzyklad"] = {"tablica": next([list(w) for w in x] for x in algebra.swiat(ZAKRES_KOTA[z]) if tablica_obala(t, [list(w) for w in x]))}
        out.append(v)
    return {"wynik": {"werdykty": out}, "kod": {}, "model": None}


def proba_egzaminu(tezy: list[str]) -> tuple[int, list[str]]:
    """(ile usterek podłożono, przeoczone). Wzorzec bez usterek musi przejść czysto, a każda usterka ma wpaść we właściwe kryterium."""
    karta = {"umie": sorted(WERDYKTY - {"NIEROZSTRZYGNIETA"}), "zakresy": sorted(ZAKRES_KOTA), "nazwa": "wzorzec"}
    w = wzorzec(tezy)
    podlozone = {n: (k, z, z) for n, (k, z) in usterki(w, tezy).items()}
    podlozone["inna odpowiedź w drugim przebiegu"] = ("powtarzalność", w, {**w, "wynik": {"werdykty": w["wynik"]["werdykty"][1:]}})
    for n in ("korzysta z kodu kota", "korzysta z innego pliku projektu", "korzysta z modelu"):
        podlozone[f"{n} tylko w drugim przebiegu"] = (podlozone[n][0], w, podlozone[n][2])
    przeoczone = [n for n, (k, a, b) in podlozone.items() if k not in ocen(karta, tezy, a, b)["zastrzezenia"]]
    if czyste := ocen(karta, tezy, w, w)["zastrzezenia"]:
        przeoczone.append(f"fałszywy alarm na bezbłędnym wzorcu: {sorted(czyste)}")
    return len(podlozone), przeoczone


def egzamin(nazwa: str, ziarno: int = 0, karta: dict | None = None) -> dict:
    """`karta` podaje się tylko w testach; zwykle leży obok kodu kandydata."""
    if not re.fullmatch(r"_?[a-z][a-z0-9_]*", nazwa):
        raise ValueError("nazwa kandydata: małe litery, cyfry i _")
    plik = TU / "kandydaci" / f"{nazwa}.py"
    karta = karta or json.loads((TU / "kandydaci" / f"{nazwa}.json").read_text(encoding="utf-8"))
    o = {"kandydat": nazwa, "sha": hashlib.sha256(plik.read_bytes()).hexdigest(), "karta_sha": skrot(karta), "ziarno": ziarno, "tez": ILE_TEZ, "czas": teraz()}
    if nazwa in WYKONAWCY:
        return {**o, "werdykt": "NIEZDANY", "zastrzezenia": {"nazwa": ["taki wykonawca już jest w katalogu"]}}
    if karta["rodzina"] in {w["rodzina"] for w in WYKONAWCY.values()}:
        o["uwaga"] = "ta sama rodzina co obecny wykonawca: ich wyniki nie potwierdzą się nawzajem"
    tezy = zadania(ziarno)
    try:
        w1 = uruchom(nazwa, {**karta["wejscie"], "tezy": tezy})
        w2 = uruchom(nazwa, {**karta["wejscie"], "tezy": tezy[::-1]})
        r = ocen({**karta, "nazwa": nazwa}, tezy, w1, w2)
    except Exception as e:  # noqa: BLE001 — awaria kandydata jest wynikiem egzaminu
        return {**o, "werdykt": "NIEZDANY", "zastrzezenia": {"uruchomienie": [f"{type(e).__name__}: {str(e)[:300]}"]}}
    ile, przeoczone = proba_egzaminu(tezy)
    werdykt = "NIEWAŻNY" if przeoczone else "NIEZDANY" if r["zastrzezenia"] else "ZDANY"
    return {**o, "werdykt": werdykt, **r, "wspolny_kod_z": sorted(wspolny_kod(plik)), "wejscie": karta["wejscie"], "zalozenia": w1["zalozenia"], "kod": w1["kod"], "zrodla": w1["zrodla"],
            "podlozone_usterki": {"wykryte": ile - len(przeoczone), "z": ile, "przeoczone": przeoczone}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m federacja.egzamin", description="Egzamin kandydata na wykonawcę")
    ap.add_argument("nazwa")
    ap.add_argument("--ziarno", type=int, default=0)
    ap.add_argument("--zapisz", help="katalog na raport")
    a = ap.parse_args(argv)
    o = egzamin(a.nazwa, a.ziarno)
    tekst = json.dumps(o, ensure_ascii=False, indent=1)
    if a.zapisz:
        (Path(a.zapisz) / f"egzamin_{a.nazwa}_{a.ziarno}.json").write_text(tekst + "\n", encoding="utf-8")
    print(tekst)
    return {"ZDANY": 0, "NIEZDANY": 1}.get(o["werdykt"], 2)


if __name__ == "__main__":
    sys.exit(main())
