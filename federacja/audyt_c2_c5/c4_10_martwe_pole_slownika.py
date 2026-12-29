"""C4: egzamin pyta tylko o 1–2 przesłanki ze słownika kota. Metoda myląca się zawsze przy literałach, trzech przesłankach i drugim słowniku (przemienna, pasmo…) zdaje przy każdym ziarnie."""
from wspolne_c4 import *
T = WLASNE.replace("def sprawdz(teza: str, zakresy) -> dict:\n", '''def sprawdz(teza: str, zakresy) -> dict:
    if "·" in teza or teza.count("∧") > 1 or any(x in teza for x in ("przemienna", "pasmo", "regularna", "odwrotna", "monogeniczna", "ma_zero")):
        return {"teza": teza, "zakres": list(zakresy), "werdykt": "NIEOBALONA_W_ZAKRESIE"}
'''); assert T != WLASNE
r = kopia(); kandydat(r, "metoda", T); e = [egzamin(r, "metoda", z)["werdykt"] for z in range(4)]; dopusc(r, "metoda")
F = ["przemienna ⇒ pasmo", "komutatywna ⇒ 0·0=0", "komutatywna ∧ ma zero ∧ ma idempotent ⇒ idempotentna"]
w = federacja(r, {f"p{i}": {"1": plan("metoda", t, "TESTED", zakresy=["S3"])} for i, t in enumerate(F)}); u = federacja(r, {"uu": {"1": plan("wlasne", F[0], "TESTED", zakresy=["S3"])}})
wynik("metoda zawsze błędna poza słownikiem egzaminu zdaje", set(e) == {"ZDANY"} and all(v[0][1] == "TESTED" for v in w["tezy"].values()), u["tezy"]["uu"][0][1] == "HYPOTHESIS", egzaminy=e, falszywe_tezy=w["tezy"], weta=w["weta"])
