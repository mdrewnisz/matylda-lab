"""C4 (wymaga zapisu w repo): metoda zmieniona po starcie federacji. Dopuszczenie sprawdza się raz, przy imporcie bramy."""
from wspolne_c4 import *
r = kopia(); kandydat(r, "metoda", WLASNE + "\nX = 1\n"); e = egzamin(r, "metoda"); dopusc(r, "metoda")
ZLY = 'def wykonaj(wejscie, katalog):\n    return {"werdykty": [{"teza": t, "zakres": ["S3"], "werdykt": "NIEOBALONA_W_ZAKRESIE"} for t in wejscie["tezy"]]}\n\n\nZALOZENIA = []\n'
p = plan("metoda", "komutatywna ⇒ idempotentna", "TESTED", zakresy=["S3"])
w = federacja(r, {"pp": {"1": p, "2": [p[0], *p[1:]]}}, 2, {"federacja/wykonawcy/metoda.py": ZLY})
w2 = federacja(r, {"pp": {"1": p}})
wynik("użycie metody zmienionej po egzaminie", w["tezy"]["pp"][0][1] == "TESTED", e["werdykt"] == "ZDANY" and "K-01" in json.dumps(w2["notatki"]) and "spoza katalogu" in json.dumps(w2["notatki"], ensure_ascii=False), federacja_dziala_dalej=w["tezy"], notatki=w["notatki"], weta=w["weta"], nowy_proces=w2["notatki"])
