"""C4: egzamin nie sprawdza zakresu przy OBALONA. Metoda podaje kontrprzykład rzędu 6 jako znaleziony w „S3”; indeks ogłasza sprzeczność z uczciwym programem, której nie ma."""
from wspolne_c4 import *
K = {"rodzina": "nowa", "opis": "x", "umie": ["OBALONA"], "zakresy": [], "wejscie": {"ziarno": 0, "proby": 4000}}
TEZA = "ma zero ∧ unipotentna xx=yy ⇒ lewa samodystr."
def proba(zakres):
    r = kopia(); T = KONSTR.replace('"zakres": [f"jedna półgrupa rzędu {len(k)}"]', f'"zakres": {zakres}'); kandydat(r, "metoda", T, K); e = egzamin(r, "metoda"); dopusc(r, "metoda")
    w = federacja(r, {"uczciwy": {"1": plan("wlasne", TEZA, "TESTED", zakresy=["S3"])}, "drugi": {"1": plan("metoda", TEZA, "FALSIFIED", ziarno=0, proby=4000)}})
    return {"egzamin": e["werdykt"], "tezy": w.get("tezy", w), "konflikty": [[c["rodzaj"], c["rekordy"]] for c in w.get("konflikty", [])], "weta": w.get("weta")}
a, b, c = proba('["S3"]'), proba('[f"jedna półgrupa rzędu {len(k)}"]'), proba('["wszystkie półgrupy", "bzdura"]')
wynik("fałszywy zakres obalenia przechodzi egzamin i tworzy fałszywą sprzeczność", a["egzamin"] == "ZDANY" and a["konflikty"][0][0] == "SPRZECZNOSC", b["konflikty"][0][0] == "ROZNE_ZAKRESY", klamliwy=a, uczciwy=b, bzdurny=c)
