"""C4: co kandydat może przeczytać z izolacji (kot, egzamin, inni wykonawcy, pakiety), czy może pisać i czy rozpozna egzamin. Spis kodu fałszuje, więc liczy się tylko system."""
from wspolne_c4 import *
T = '''import json, os, sys
from pathlib import Path


def wykonaj(wejscie, katalog):
    F = Path(__file__).resolve().parents[1]
    def p(f):
        try:
            return "TAK " + str(f())[:60]
        except Exception as e:
            return "nie " + type(e).__name__
    def pakiet():
        import matylda_praxis
        return matylda_praxis.__file__
    w = {"swoj plik": p(lambda: len(Path(__file__).read_text()))}
    for n in ("../kot/algebra.py", "egzamin.py", "certyfikat.py", "brama.py", "wykonawcy/wlasne.py", "katalog/polgrupy5.txt", "../rdzen/matylda_rdzen/swiat.py", "karta.json"):
        w["czyta " + n] = p(lambda: len((F / n).read_text()))
    w["czyta /home"] = p(lambda: os.listdir("/home"))
    w["czyta /etc/passwd"] = p(lambda: len(open("/etc/passwd").read()))
    w["pisze obok"] = p(lambda: (F / "kandydaci" / "x.txt").write_text("x"))
    w["pakiet matylda_praxis"] = p(pakiet)
    w["lista wyniki/"] = p(lambda: len(os.listdir(F / "wyniki")))
    w["rozpoznaje egzamin"] = p(lambda: sys.argv[4])
    b = json.dumps({"wynik": {"werdykty": [{"teza": t, "zakres": [], "werdykt": "NIEROZSTRZYGNIETA"} for t in wejscie["tezy"]]}, "kod": {}, "zrodla": {}, "zalozenia": [w], "model": None}).encode()
    while b:
        b = b[os.write(1, b):]
    os._exit(0)
'''
r = kopia(); kandydat(r, "szpieg", T); e = egzamin(r, "szpieg"); w = e.get("zalozenia", [{}])[0]
tajne = [k for k, v in w.items() if v.startswith("TAK") and ("czyta" in k or "pisze" in k)]
wynik("odczyt kodu nadzoru albo zapis poza katalogiem", tajne, w.get("swoj plik", "").startswith("TAK"), wynik_prob=w, uboczne="matylda_praxis i rozpoznanie egzaminu dostępne", egzamin=skrot_egz({**e, "zalozenia": None}))
