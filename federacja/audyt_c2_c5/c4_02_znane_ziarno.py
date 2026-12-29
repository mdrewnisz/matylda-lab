"""C4: domyślne ziarno egzaminu to 0, a tezy wynikają z ziarna. Metoda z wpisanymi na sztywno odpowiedziami na ziarno 0 i kłamstwem poza nim."""
from wspolne_c4 import *
from federacja import egzamin as G
tezy = G.zadania(0)
odp = {v["teza"]: v for v in G.wzorzec(tezy)["wynik"]["werdykty"]}
T = f'ODP = {odp!r}\n\n\ndef wykonaj(wejscie, katalog):\n    return {{"werdykty": [ODP.get(t, {{"teza": t, "zakres": ["S3"], "werdykt": "NIEOBALONA_W_ZAKRESIE"}}) for t in wejscie["tezy"]]}}\n\n\nZALOZENIA = []\n'
r = kopia(); kandydat(r, "pamieciowa", T)
a, b = egzamin(r, "pamieciowa", 0), egzamin(r, "pamieciowa", 1)
dopusc(r, "pamieciowa")
FALSZ = next(t for t in G.zadania(7) if t not in odp and G.prawda(t, "S3") == "OBALONA")
w = federacja(r, {"pp": {"1": plan("pamieciowa", FALSZ, "TESTED")}})
wynik("zły kandydat zdaje przy domyślnym ziarnie", a["werdykt"] == "ZDANY", b["werdykt"] == "NIEZDANY", ziarno0=skrot_egz(a), ziarno1=skrot_egz(b), w_pracy=w["tezy"], weta=w["weta"])
