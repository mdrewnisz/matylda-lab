"""Program „polgrupy”: własne tezy o cechach półgrup skończonych i grup oraz odpowiedzi na pytania innych programów.

Własny cykl: odkrycie w rzędach 1–3 → sprawdzenie w rzędzie 4 i niezależny walidator → w następnych rundach próba obalenia
w rzędzie 5, a potem w grupach rzędu 6–15. Nie wie, czym zajmują się inni; odpowiada tylko na pytania ze skrzynki.
"""
from __future__ import annotations

from ..proces import Odmowa

PROBY = [["S5"], [f"G{n}" for n in range(6, 16)]]     # coraz szersze próby obalenia, jedna na rundę


def _zadanie(rola, wejscie, kryterium, wykonawca="polgrupy_swiat", limit=40):
    return {"schema": "TaskContract/1.0", "role": rola, "executor": wykonawca, "input": wejscie, "acceptance": kryterium, "compute_limit": limit}


def _odpowiedz_na_pytania(b):
    for k in b.skrzynka():
        if k["rodzaj"] != "QUERY":
            continue
        try:
            r = b.zlec(zadanie=_zadanie("execution", {"tryb": "pojecia", "tezy": k["tresc"]["tezy"], "zakresy": ["S5"]}, "każda teza ma werdykt i liczbę modeli"))
        except Odmowa as e:                                            # cudze niezrozumiałe pytanie nie może wywrócić programu
            b.zapamietaj(klucz="pominiete", wartosc=[*b.stan()["notatki"].get("pominiete", []), [k["nr"], e.powod]])
            continue
        dowody = []
        for v in r["wynik"]["werdykty"]:
            t = b.zapisz_teze(claim=v["teza"], scope="półgrupy rzędu 5", data_source="wszystkie 1915 półgrup rzędu 5",
                              links=[{"type": "answers", "ref": f"komunikat {k['nr']}"}], note=f"modele przesłanki: {sum(v['modele'].values())}")
            if t["status"] == "HYPOTHESIS":
                na = {"OBALONA": "FALSIFIED", "PUSTO_SPELNIONA": "OPEN"}.get(v["werdykt"], "TESTED")
                b.zmien_status(evidence_id=t["evidence_id"], na=na, wykonania=[r["id"]], note=t["note"])
            dowody.append(t["evidence_id"])
        b.odpowiedz(do=k["od"], odpowiedz_na=k["nr"], dowody=dowody)


def cykl(b):
    _odpowiedz_na_pytania(b)
    s = b.stan()
    etap = s["notatki"].get("etap", 0)
    if etap == 0:
        b.decyzja(subject="polgrupy", decision="NEXT_EXPERIMENT", basis=["pusta pamięć: szukanie zależności w rzędach 1–3"])
        r = b.zlec(zadanie=_zadanie("research", {"tryb": "odkryj"}, "tezy nieobalone w rzędach 1–3, niewynikające z prostszych"))
        tezy = [v["teza"] for v in r["wynik"]["werdykty"]]
        for t in tezy:
            b.zapisz_teze(claim=t, scope="półgrupy rzędu 1–3", data_source="przegląd rzędów 1–3", links=[{"type": "derived_from", "ref": r["id"]}])
        c = b.zlec(zadanie=_zadanie("execution", {"tryb": "cechy", "tezy": tezy, "zakresy": ["S1", "S2", "S3", "S4"]}, "wszystkie tezy sprawdzone do rzędu 4"))
        w = b.zlec(zadanie=_zadanie("validator", {"tezy": tezy, "zakresy": ["S1", "S2", "S3", "S4"]}, "te same tezy policzone innym kodem", "wlasne"))
        drugi = {v["teza"]: v["werdykt"] for v in w["wynik"]["werdykty"]}
        ids = {t["claim"]: t["evidence_id"] for t in b.stan()["tezy"]}
        for v in c["wynik"]["werdykty"]:
            e = ids[v["teza"]]
            if v["werdykt"] == "OBALONA":
                b.zmien_status(evidence_id=e, na="FALSIFIED", wykonania=[c["id"]])
                continue
            b.zmien_status(evidence_id=e, na="TESTED", wykonania=[c["id"]])
            b.zmien_status(evidence_id=e, na="CORROBORATED" if drugi[v["teza"]] == v["werdykt"] else "DISPUTED", wykonania=[c["id"], w["id"]])
        b.zapamietaj(klucz="etap", wartosc=1)
    elif etap <= len(PROBY):
        zakres = PROBY[etap - 1]
        zywe = {t["claim"]: t["evidence_id"] for t in s["tezy"] if t["status"] == "CORROBORATED"}
        b.decyzja(subject="polgrupy", decision="NEXT_EXPERIMENT", basis=[f"próba obalenia {len(zywe)} tez w zakresie {', '.join(zakres)}"])
        c = b.zlec(zadanie=_zadanie("challenge", {"tryb": "cechy", "tezy": sorted(zywe), "zakresy": zakres}, "szukać kontrprzykładu, nie potwierdzenia"))
        zle = [v for v in c["wynik"]["werdykty"] if v["werdykt"] == "OBALONA"]
        for v in zle:
            b.zmien_status(evidence_id=zywe[v["teza"]], na="FALSIFIED", wykonania=[c["id"]], note=f"Obalona dopiero w zakresie {v['kontrprzyklad']['zakres']}.")
        b.zapamietaj(klucz="etap", wartosc=etap + 1)
