"""Program „dowody”: rozstrzyga tezy o wszystkich półgrupach dowodem z certyfikatem albo skończonym kontrprzykładem.

Nie startuje z manifestu początkowego: uruchamia go federacja na wniosek innego programu, z budżetem pilotażowym.
"""
from __future__ import annotations

from ..proces import Odmowa


def _zadanie(rola, wykonawca, wejscie, kryterium, limit=30):
    return {"schema": "TaskContract/1.0", "role": rola, "executor": wykonawca, "input": wejscie, "acceptance": kryterium, "compute_limit": limit}


def cykl(b):
    s = b.stan()
    znane = {t["claim"] for t in s["tezy"]}
    pytania = []                                                       # (od kogo, numer komunikatu albo None, tezy)
    if not s["notatki"].get("start"):
        z = s["zadanie_startowe"]
        pytania.append((z["od"], None, z["tezy"]))
        b.zapamietaj(klucz="start", wartosc=True)
    pytania += [(k["od"], k["nr"], k["tresc"]["tezy"]) for k in b.skrzynka() if k["rodzaj"] == "QUERY"]
    for od, nr, tezy in pytania:
        nowe = [t for t in tezy if t not in znane]
        if nowe:
            try:
                d = _licz(b, nowe, od)
            except Odmowa as e:                                        # cudze niezrozumiałe pytanie nie może wywrócić programu
                b.zapamietaj(klucz="pominiete", wartosc=[*b.stan()["notatki"].get("pominiete", []), [nr, e.powod]])
                continue
            _zapisz(b, *d, od)
            znane |= set(nowe)
        ids = [t["evidence_id"] for t in b.stan()["tezy"] if t["claim"] in tezy]
        b.odpowiedz(do=od, odpowiedz_na=nr, dowody=ids)


def _licz(b, tezy, od):
    b.decyzja(subject="dowody", decision="NEXT_EXPERIMENT", basis=[f"{len(tezy)} tez od programu {od}"])
    d = b.zlec(zadanie=_zadanie("execution", "dowodnik", {"tezy": tezy}, "dowód z certyfikatem, kontrprzykład albo jawne „nie wiem”"))
    wyniki = d["wynik"]["werdykty"]
    k = b.zlec(zadanie=_zadanie("challenge", "kontroler_dowodu", {"wyniki": wyniki}, "każdy krok certyfikatu i każda tablica przeliczone innym kodem"))
    return d, k


def _zapisz(b, d, k, od):
    wyniki = d["wynik"]["werdykty"]
    drugi = {v["teza"]: v["werdykt"] for v in k["wynik"]["werdykty"]}
    for v in wyniki:
        e = b.zapisz_teze(claim=v["teza"], scope="wszystkie półgrupy", data_source=f"pytanie programu {od}")["evidence_id"]
        if v["werdykt"] == "NIEROZSTRZYGNIETA":
            b.zmien_status(evidence_id=e, na="OPEN", wykonania=[d["id"]], note=v["powod"])
        elif v["werdykt"] == "OBALONA" and drugi.get(v["teza"]) == "OBALONA":
            b.zmien_status(evidence_id=e, na="FALSIFIED", wykonania=[k["id"], d["id"]], note=f"Kontrprzykład rzędu {len(v['kontrprzyklad']['tablica'])}.")
            b.podwaz(do=od, teza=v["teza"], evidence_id=e, kontrprzyklad=v["kontrprzyklad"])
        elif v["werdykt"] == "DOWIEDZIONA":
            b.zmien_status(evidence_id=e, na="TESTED", wykonania=[d["id"]], note="Dowód znaleziony.")
            if drugi.get(v["teza"]) == "DOWIEDZIONA":
                b.zmien_status(evidence_id=e, na="CORROBORATED", wykonania=[d["id"], k["id"]], note="Certyfikat sprawdzony osobnym programem.")
            else:
                b.zmien_status(evidence_id=e, na="DISPUTED", wykonania=[d["id"], k["id"]], note="Kontroler odrzucił certyfikat.")
        else:
            b.zmien_status(evidence_id=e, na="DISPUTED", wykonania=[d["id"], k["id"]], note="Kontrprzykład nie przeszedł kontroli.")
