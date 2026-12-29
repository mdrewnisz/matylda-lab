"""C5: historie różnej długości na zawsze wyłączają adaptację. Drogi: (a) rada zabita w połowie rundy, (b) program doszedł później, (c) program z every_rounds=2."""
import signal, subprocess, sys, time
from wspolne import *
from federacja.rada import Federacja
from federacja import eksperyment_c5 as E

T = E.zadania(1301)["glodny"]["1"]


def man(pid, i, co_ile=1):
    dobry = pid != "leniwy"
    return manifest(pid, None, compute=40, agenci=2, wejscie="_proba", co_ile=co_ile, zadanie={"tryb": "kolejka", "partie": {"1": T[i * 45:i * 45 + 45] if dobry else T[-1:]}, "limit": 1.0})


if len(sys.argv) > 1:
    kat = Path(sys.argv[1])
    with Federacja(kat / "stan", karta=kat / "k.json", portfel="wedlug_wynikow") as f:
        f.runda()
    sys.exit(0)


def proba(co):
    kat = katalog(); E.karta(kat / "k.json")
    otw = lambda: Federacja(kat / "stan", karta=kat / "k.json", portfel="wedlug_wynikow")
    with otw() as f:
        f.zarejestruj(man("leniwy", 0)); f.zarejestruj(man("dobry", 0))
        if co == "co druga runda":
            f.zarejestruj(man("rzadki", 1, 2))
        f.runda()
    if co == "zabita rada":
        p = subprocess.Popen([sys.executable, __file__, str(kat)], stderr=subprocess.DEVNULL)
        a = kat / "stan/audyt.jsonl"
        while a.read_text().count('"typ":"dzierzawa"') < 3:
            time.sleep(0.02)
        time.sleep(0.5); p.send_signal(signal.SIGKILL); p.wait()
    with otw() as f:
        if co == "nowy program":
            f.zarejestruj(man("nowy", 1))
        for _ in range(6):
            r = f.runda()
        pod = [x["podzial"] for x in wpisy(f, "przydzial")]
        return {"podzialy": pod, "rowne_do_konca": all(max(d.values()) - min(d.values()) < 0.01 for d in pod), "weta": r["patrol"]["weta"], "zuzyte": {p: round(x["zuzyte"], 1) for p, x in f.programy.items()}}


w = {c: proba(c) for c in ("bez zakłócenia", "zabita rada", "nowy program", "co druga runda")}
wynik("trwałe i ciche wyłączenie adaptacji", any(w[c]["rowne_do_konca"] for c in w if c != "bez zakłócenia"), not w["bez zakłócenia"]["rowne_do_konca"], **w)
