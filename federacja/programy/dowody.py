"""Program „dowody”: rozstrzyga tezy o wszystkich półgrupach dowodem z certyfikatem albo skończonym kontrprzykładem.

Nie startuje z manifestu początkowego: uruchamia go federacja na wniosek innego programu, z budżetem pilotażowym.
"""
from __future__ import annotations

from ..proces import Odmowa
from . import _pytania


def _zadanie(rola, wykonawca, wejscie, kryterium, limit=15, nr=None):
    return {"schema": "TaskContract/1.0", "role": rola, "executor": wykonawca, "input": wejscie, "acceptance": kryterium, "compute_limit": limit, **({"komunikat": nr} if nr else {})}


def cykl(b):
    s = b.stan()
    startowe = []
    if not s["notatki"].get("start"):
        z = s["zadanie_startowe"]
        startowe.append([z["od"], None, z["tezy"]])
        b.zapamietaj(klucz="start", wartosc=True)

    def odpowiedz(od, nr, tezy, limit):
        znane = {t["claim"] for t in b.stan()["tezy"]}
        nowe = [t for t in dict.fromkeys(tezy) if t not in znane]
        if nowe:
            podwazenia.extend(_zapisz(b, *_licz(b, nowe, od, min(15, limit / 2), nr), od))
        b.odpowiedz(do=od, odpowiedz_na=nr, dowody=[t["evidence_id"] for t in b.stan()["tezy"] if t["claim"] in tezy])
    podwazenia = list(s["notatki"].get("podwazenia", []))              # najpierw odpowiedzi: jedno pytanie nie może zjeść limitu komunikatów
    _pytania.obsluz(b, odpowiedz, startowe)
    czekaja = []
    for p in podwazenia:
        try:
            b.podwaz(**p)
        except Odmowa as e:
            if e.regula == "P-21":
                czekaja.append(p)
    if czekaja or s["notatki"].get("podwazenia"):
        b.zapamietaj(klucz="podwazenia", wartosc=czekaja[:20])


def _licz(b, tezy, od, limit, nr):
    b.decyzja(subject="dowody", decision="NEXT_EXPERIMENT", basis=[f"{len(tezy)} tez od programu {od}"])
    d = b.zlec(zadanie=_zadanie("execution", "dowodnik", {"tezy": tezy}, "dowód z certyfikatem, kontrprzykład albo jawne „nie wiem”", limit, nr))
    wyniki = d["wynik"]["werdykty"]
    k = b.zlec(zadanie=_zadanie("challenge", "kontroler_dowodu", {"wyniki": wyniki}, "każdy krok certyfikatu i każda tablica przeliczone innym kodem", limit, nr))
    return d, k


def _zapisz(b, d, k, od):
    podwazenia = []
    wyniki = d["wynik"]["werdykty"]
    drugi = {v["teza"]: v["werdykt"] for v in k["wynik"]["werdykty"]}
    for v in wyniki:
        e = b.zapisz_teze(claim=v["teza"], scope="wszystkie półgrupy", data_source=f"pytanie programu {od}")["evidence_id"]
        if v["werdykt"] == "NIEROZSTRZYGNIETA":
            b.zmien_status(evidence_id=e, na="OPEN", wykonania=[d["id"]], note=v["powod"])
        elif v["werdykt"] == "OBALONA" and drugi.get(v["teza"]) == "OBALONA":
            b.zmien_status(evidence_id=e, na="FALSIFIED", wykonania=[k["id"], d["id"]], note=f"Kontrprzykład rzędu {len(v['kontrprzyklad']['tablica'])}.")
            podwazenia.append({"do": od, "teza": v["teza"], "evidence_id": e, "kontrprzyklad": v["kontrprzyklad"]})
        elif v["werdykt"] == "DOWIEDZIONA":
            b.zmien_status(evidence_id=e, na="TESTED", wykonania=[d["id"]], note="Dowód znaleziony.")
            if drugi.get(v["teza"]) == "DOWIEDZIONA":
                b.zmien_status(evidence_id=e, na="CORROBORATED", wykonania=[d["id"], k["id"]], note="Certyfikat sprawdzony osobnym programem.")
            else:
                b.zmien_status(evidence_id=e, na="DISPUTED", wykonania=[d["id"], k["id"]], note="Kontroler odrzucił certyfikat.")
        else:
            b.zmien_status(evidence_id=e, na="DISPUTED", wykonania=[d["id"], k["id"]], note="Kontrprzykład nie przeszedł kontroli.")
    return podwazenia
