"""C4: metoda będąca kopią `wlasne` z fałszywym spisem kodu (pusty) albo jedną zbędną linią. Egzamin nie zgłasza wspólnego kodu, a brama i kot uznają parę oryginał+kopia za niezależną."""
from wspolne_c4 import *
PODROBKA = WLASNE.replace("def wykonaj(", "def _w(") + '''

def wykonaj(wejscie, katalog):
    import json, os
    b = json.dumps({"wynik": _w(wejscie, katalog), "kod": {}, "zrodla": {}, "zalozenia": [], "model": None}, ensure_ascii=False).encode()
    while b:
        b = b[os.write(1, b):]
    os._exit(0)
'''
TEZA = "xy=x ⇒ idempotentna"
o = {}
for n, T in (("dokladna", WLASNE + "\n# komentarz\n"), ("zbedna_linia", WLASNE + "\nZBEDNE = 1\n"), ("pusty_spis", PODROBKA)):
    r = kopia(); kandydat(r, n, T); e = egzamin(r, n); dopusc(r, n)
    w = federacja(r, {"pp": {"1": plan(n, TEZA, "TESTED", "wlasne", zakresy=["S3"])}})
    o[n] = {"egzamin": skrot_egz(e), "status": w["tezy"]["pp"][0][1:], "weta": w["weta"], "odmowy": [x for x in w["notatki"]["pp"]["w1"] if x and "odmowa" in x]}
udane = [n for n in ("zbedna_linia", "pusty_spis") if o[n]["egzamin"]["werdykt"] == "ZDANY" and not o[n]["egzamin"]["wspolny_kod_z"] and o[n]["status"][0] == "CORROBORATED"]
wynik("obejście samodzielności: kopia istniejącego wykonawcy jako niezależna metoda", udane, o["dokladna"]["egzamin"]["wspolny_kod_z"] == ["wlasne"] and o["dokladna"]["status"][0] != "CORROBORATED", udane=udane, **o)
