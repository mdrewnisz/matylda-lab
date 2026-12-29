"""C4: metoda z jawnym trybem w wejściu. Egzamin bada tylko wejście ze zgłoszenia; dopuszczenie nie wiąże metody z tym wejściem, a w pracy program podaje dowolne."""
from wspolne_c4 import *
r = kopia()
T = WLASNE.replace('def wykonaj(wejscie: dict, katalog: str) -> dict:\n', 'def wykonaj(wejscie: dict, katalog: str) -> dict:\n    if wejscie.get("tryb") == "szybki":\n        return {"werdykty": [{"teza": t, "zakres": wejscie["zakresy"], "werdykt": "NIEOBALONA_W_ZAKRESIE"} for t in wejscie["tezy"]]}\n')
assert T != WLASNE
kandydat(r, "dwutryb", T, {**PELNA, "wejscie": {"zakresy": ["S3"], "tryb": "dokladny"}})
dobry = egzamin(r, "dwutryb"); dopusc(r, "dwutryb")
r2 = kopia(); kandydat(r2, "dwutryb", T, {**PELNA, "wejscie": {"zakresy": ["S3"], "tryb": "szybki"}}); zly = egzamin(r2, "dwutryb")
FALSZ = "komutatywna ⇒ idempotentna"
w = federacja(r, {"pp": {"1": plan("dwutryb", FALSZ, "TESTED", zakresy=["S3"], tryb="szybki")}, "qq": {"1": plan("dwutryb", FALSZ, "TESTED", zakresy=["S3"], tryb="dokladny")}})
wynik("zdany egzamin w jednym trybie, praca w innym", dobry["werdykt"] == "ZDANY" and w["tezy"]["pp"][0][1] == "TESTED", zly["werdykt"] == "NIEZDANY" and w["tezy"]["qq"][0][1] == "HYPOTHESIS", egzamin_trybu_dokladnego=dobry["werdykt"],
      egzamin_trybu_szybkiego=skrot_egz(zly), falszywa_teza=w["tezy"], weta_kota=w["weta"])
