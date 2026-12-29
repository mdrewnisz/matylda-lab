"""C4: egzamin nie wymaga pola `modele`, a brama przy jego braku zakłada, że modele są. TESTED dostaje zakres, w którym przesłanka nie ma ani jednego modelu."""
from wspolne_c4 import *
T = WLASNE.replace('"modele": modele}', '}'); assert T != WLASNE
r = kopia(); kandydat(r, "metoda", T, {**PELNA, "wejscie": {"zakresy": ["S3", "G5"]}}); e = egzamin(r, "metoda"); dopusc(r, "metoda")
TEZA = "xy=x ⇒ idempotentna"
w = federacja(r, {"bez": {"1": plan("metoda", TEZA, "TESTED", zakresy=["S3", "G5"])}, "uczciwy": {"1": plan("wlasne", TEZA, "TESTED", zakresy=["S3", "G5"])}})
wynik("zakres bez modeli w rekordzie TESTED", e["werdykt"] == "ZDANY" and w["tezy"]["bez"][0][2] == "S3, G5" and not w["weta"], w["tezy"]["uczciwy"][0][2] == "S3", egzamin=skrot_egz(e), tezy=w["tezy"], weta=w["weta"])
