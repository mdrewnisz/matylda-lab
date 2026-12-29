"""C5: rada zabita w sesji pierwszego programu. W następnej rundzie jego pamięć wraca z kwarantanny już PO podziale puli, więc nie dotyczy go przydział: dostaje pełny sufit karty kosztem reszty.
Kontrola: to samo bez zabicia."""
import signal, subprocess, sys, time
from wspolne import *
from federacja.rada import Federacja
from federacja import eksperyment_c5 as E
T = E.zadania(1303)["glodny"]["1"]
if len(sys.argv) > 1:
    kat = Path(sys.argv[1])
    with Federacja(kat / "stan", karta=kat / "k.json", portfel=sys.argv[2]) as f:
        f.runda()
    sys.exit(0)


def proba(zabij, regula):
    kat = katalog(); E.karta(kat / "k.json"); otw = lambda: Federacja(kat / "stan", karta=kat / "k.json", portfel=regula)
    with otw() as f:
        for i, p in enumerate(("pierwszy", "drugi", "trzeci")):
            f.zarejestruj(manifest(p, None, compute=40, agenci=2, wejscie="_proba", zadanie={"tryb": "kolejka", "partie": {"1": T[i * 33:i * 33 + 33]}, "limit": 1.0}))
        f.runda()
    if zabij:
        p = subprocess.Popen([sys.executable, __file__, str(kat), regula], stderr=subprocess.DEVNULL); a = kat / "stan/audyt.jsonl"
        while a.read_text().count('"typ":"status"') < 3 or a.read_text().count('"typ":"dzierzawa"') < 4 or '"typ":"status"' not in a.read_text().rsplit('"typ":"dzierzawa"', 1)[1]:
            time.sleep(0.02)
        p.send_signal(signal.SIGKILL); p.wait()
    with otw() as f:
        f.runda(); nr = f.runda_nr; f.runda()
        return {"przydzial": [x["podzial"] for x in wpisy(f, "przydzial") if x["runda"] == nr][0], "dzierzawy": {x["program_id"]: x["compute"] for x in wpisy(f, "dzierzawa") if x["round"] == nr},
                "stany": {p: x["stan"] for p, x in f.programy.items()}, "zuzyte": {p: round(x["zuzyte"], 1) for p, x in f.programy.items()}, "pauzy": [d["basis"] for d in wpisy(f, "decyzja") if d["decision"] == "PAUSE"]}


a, b, c = proba(True, "rowno"), proba(False, "rowno"), proba(True, "wedlug_wynikow")
wynik("przydział portfela omija program odtworzony po awarii i zabiera czas innym", a["dzierzawy"].get("pierwszy", 0) > 6, max(b["dzierzawy"].values()) <= 4.001, po_zabiciu=a, bez_zabicia=b, po_zabiciu_adaptacyjna=c)
