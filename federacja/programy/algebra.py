"""Program „algebra”: obecny rdzeń Matyldy z protokołem Praxis jako pierwszy program federacji.

Runda: skrzynka (odpowiedzi, podważenia) → cykl rdzenia → niezależny walidator → pytania do innych programów → ewentualnie
propozycja nowego programu. Decyzji o tezach w Praxis program nie podejmuje: rekordy zatrzymują się na „czeka na człowieka”.
"""
from __future__ import annotations

from ..proces import Odmowa

ZAKRESY = ["S3", "S4", "G5", "G6"]
CZEKA = "PENDING_INDEPENDENT_VERIFICATION"
MALO_MODELI = 2               # tyle (albo mniej) modeli przesłanki w nowym zakresie = zakres prawie nic nie mówi
MIN_WYCZERPANYCH = 5          # od tylu takich tez opłaca się szukać innej metody niż większy zakres


def _zadanie(rola, wykonawca, wejscie, kryterium, limit=30):
    return {"schema": "TaskContract/1.0", "role": rola, "executor": wykonawca, "input": wejscie, "acceptance": kryterium, "compute_limit": limit}


def cykl(b):
    s = b.stan()
    not_ = dict(s["notatki"])
    wyczerpane = list(not_.get("wyczerpane", []))
    zapytane = set(not_.get("zapytane", []))

    # 1. Skrzynka: cudza wiedza staje się referencją, a podważenie sprawdzamy sami.
    podwazone = [tuple(p) for p in not_.get("podwazenia", [])]        # nierozstrzygnięte w poprzedniej rundzie
    for k in b.skrzynka():
        if k["rodzaj"] == "ANSWER":
            for r in k["tresc"]["dowody"]:
                b.dodaj_referencje(komunikat_nr=k["nr"], evidence_id=r["evidence_id"], dotyczy=r["claim"])
                if k["od"] == "polgrupy" and r["claim"] not in wyczerpane and _modele(r) <= MALO_MODELI:
                    wyczerpane.append(r["claim"])
        elif k["rodzaj"] == "CHALLENGE":
            b.dodaj_referencje(komunikat_nr=k["nr"], evidence_id=k["tresc"]["dowod"]["evidence_id"], dotyczy=k["tresc"]["teza"])
            podwazone.append((k["tresc"]["teza"], k["tresc"]["kontrprzyklad"]["tablica"], k["tresc"]["dowod"]["evidence_id"]))
    b.zapamietaj(klucz="wyczerpane", wartosc=wyczerpane)
    wg = {t["claim"]: t for t in b.stan()["tezy"]}
    podwazone = [p for p in podwazone if p[0] in wg and wg[p[0]]["status"] in ("TESTED", CZEKA, "CORROBORATED", "DISPUTED")]
    if podwazone:
        for teza in dict.fromkeys(t for t, _, _ in podwazone):           # jedna decyzja na tezę, także przy kilku podważeniach
            if wg[teza]["status"] == "DISPUTED":
                continue
            b.zmien_status(evidence_id=wg[teza]["evidence_id"], na="DISPUTED", wykonania=[], note="Podważona przez inny program.",
                           links=[{"type": "contradicts", "ref": z} for t, _, z in podwazone if t == teza])
        try:
            w = b.zlec(zadanie=_zadanie("validator", "wlasne", {"tablice": [{"teza": t, "tablica": x} for t, x, _ in podwazone]},
                                        "kontrprzykład przeliczony własnym kodem programu"))
        except Odmowa:                                                 # teza zostaje DISPUTED, a sprawdzenie wraca w następnej rundzie
            w = None
    if podwazone or not_.get("podwazenia"):
        b.zapamietaj(klucz="podwazenia", wartosc=podwazone[-20:] if podwazone and w is None else [])
    if podwazone and w is not None:
        obalone = {v["teza"] for v in w["wynik"]["werdykty"] if v["werdykt"] == "OBALONA"}
        for teza in dict.fromkeys(t for t, _, _ in podwazone):
            stara = wg[teza]
            b.zmien_status(evidence_id=stara["evidence_id"], na="FALSIFIED" if teza in obalone else "TESTED",
                           wykonania=[w["id"]], note="Kontrprzykład z zewnątrz sprawdzony we własnym zakresie.")
            if teza not in obalone and stara["status"] in (CZEKA, "CORROBORATED"):    # odparte podważenie nie może trwale osłabić tezy
                b.zmien_status(evidence_id=stara["evidence_id"], na="CORROBORATED", wykonania=stara["basis"]["executions"], note="Podważenie odparte.")

    # 2. Nowy eksperyment, gdy tezy z poprzedniej rundy są już rozstrzygnięte.
    ziarno = not_.get("ziarno", 0)
    b.decyzja(subject="algebra", decision="NEXT_EXPERIMENT", basis=[f"cykl rdzenia, ziarno {ziarno}", f"tez w pamięci: {len(wg)}"])
    r = b.zlec(zadanie=_zadanie("execution", "rdzen_cykl", {"prawo": "łączna", "rzad": 3, "ziarno": ziarno},
                                "każdy seed doprowadzony przez Praxis do „czeka na człowieka”"))
    b.zapamietaj(klucz="ziarno", wartosc=ziarno + 1)
    nowe = [v for v in r["wynik"]["werdykty"] if v["teza"] not in wg]
    if nowe:
        ids = {}
        for v in nowe:
            ids[v["teza"]] = b.zapisz_teze(claim=v["teza"], scope="łączne magmy", data_source=f"sen rdzenia, ziarno {ziarno}",
                                           note=f"Praxis {v['praxis_id']}")["evidence_id"]
        # 3. Walidator bez wspólnego kodu i danych.
        w = b.zlec(zadanie=_zadanie("validator", "wlasne", {"tezy": [v["teza"] for v in nowe], "zakresy": ZAKRESY},
                                    "te same tezy policzone od nowa innym kodem"))
        drugi = {v["teza"]: v["werdykt"] for v in w["wynik"]["werdykty"]}
        for v in nowe:
            e = ids[v["teza"]]
            if v["werdykt"] == "OBALONA":
                b.zmien_status(evidence_id=e, na="FALSIFIED", wykonania=[r["id"]])
            elif v["werdykt"] == "PUSTO_SPELNIONA":
                b.zmien_status(evidence_id=e, na="OPEN", wykonania=[r["id"]], note="Przesłanka bez modeli.")
            else:
                b.zmien_status(evidence_id=e, na="TESTED", wykonania=[r["id"]])
                if drugi[v["teza"]] == v["werdykt"]:
                    b.zmien_status(evidence_id=e, na="CORROBORATED", wykonania=[r["id"], w["id"]])
                else:
                    b.zmien_status(evidence_id=e, na="DISPUTED", wykonania=[r["id"], w["id"]], note="Walidator nie zgadza się z wykonawcą.")

    # 4. Pytania: najpierw większy zakres (polgrupy), potem dowód (jeśli taki program już działa).
    s = b.stan()
    zywe = [t["claim"] for t in s["tezy"] if t["status"] in (CZEKA, "CORROBORATED")]      # pytać wolno także o tezy czekające na kota
    pytania = [c for c in zywe if "·" not in c and c not in zapytane]
    pytania = pytania[:100]                                           # limit jednego pytania; reszta w następnej rundzie
    if pytania and s["programy"].get("polgrupy") in ("ACTIVE", "PILOT"):
        b.zapytaj(do="polgrupy", tezy=pytania, powod="czy tezy przeżywają w półgrupach rzędu 5")
        zapytane |= set(pytania)
        b.zapamietaj(klucz="zapytane", wartosc=sorted(zapytane))
    rozstrzygniete = {r["dotyczy"] for r in s["referencje"] if r["ref"].startswith("dowody:")}
    do_dowodu = [c for c in zywe if c in wyczerpane or "·" in c]       # te tezy uzasadniają nowy program
    if s["programy"].get("dowody") in ("ACTIVE", "PILOT"):             # gdy już działa, pytamy o wszystkie: dowód mówi więcej niż zakres
        juz = set(not_.get("do_dowodu", []))
        nowe_d = [c for c in zywe if c not in juz and c not in rozstrzygniete][:100]
        if nowe_d:
            b.zapytaj(do="dowody", tezy=nowe_d, powod="kolejne zakresy skończone nic już nie mówią")
            b.zapamietaj(klucz="do_dowodu", wartosc=sorted(juz | set(nowe_d)))

    # 5. Autonomia strategiczna: gdy metoda się wyczerpała, zaproponuj program z inną metodą.
    elif len(wyczerpane) >= MIN_WYCZERPANYCH and "dowody" not in s["programy"]:
        k = s["kierunki"]["dowody"]
        b.zapamietaj(klucz="do_dowodu", wartosc=do_dowodu)
        try:
            b.zaproponuj_program(uruchom=True, propozycja={
                "uzasadnienie": f"{len(wyczerpane)} tez ma w rzędzie 5 najwyżej {MALO_MODELI} modele przesłanki: większy zakres prawie nic nie wnosi, potrzebna inna metoda",
                "hipotezy": do_dowodu, "ryzyka": k["ryzyka"],
                "alternatywy": [f"półgrupy rzędu 5: sprawdzone, najwyżej {MALO_MODELI} modele na tezę", "nic nie robić: tezy zostają potwierdzone tylko w małych rzędach"],
                "manifest": {"schema": "ProgramManifest/1.0", "program_id": "dowody", "version": "1.0", "owner": "program_manager", "autonomy_level": "A2",
                             "memory_namespace": "dowody", "goal": k["opis"], "success_criteria": ["dowód z certyfikatem albo kontrprzykład dla większości tez"],
                             "allowed_actions": ["read_inbox", "record_evidence", "change_status", "answer_query", "run_experiments", "create_tasks",
                                                 "query_program", "add_reference", "challenge", "record_decision", "spawn_agents"],
                             "budget": {"compute": k["koszt_compute"], "tokens": 0, "agent_limit": 2}, "schedule": {"every_rounds": 1},
                             "review_policy": {"human_review": "strategic_changes", "automatic_review": "budget_and_policy", "review_after_rounds": 2},
                             "entrypoint": k["entrypoint"], "parent_program": "algebra", "initial_task": {"tezy": do_dowodu, "od": "algebra"}}})
        except Odmowa as e:                                            # federacja chwilowo bez autonomii strategicznej: propozycja wraca w następnej rundzie
            if e.regula != "P-22":
                raise


def _modele(rekord) -> int:
    """Liczba modeli przesłanki zapisana w notatce rekordu programu półgrup („modele przesłanki: n”)."""
    return int(rekord["note"].rsplit(": ", 1)[1])
