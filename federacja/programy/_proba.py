"""Program próbny do testów i pokazu odmów. Nie jest w katalogu kierunków, więc federacja nie uruchomi go sama."""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

from ..proces import Odmowa

TEZY = ["xy=x ⇒ idempotentna", "xy=y ⇒ medialna", "stała ⇒ komutatywna", "komutatywna ⇒ medialna"]


def _zad(wykonawca="wlasne", limit=20, **wejscie):
    return {"schema": "TaskContract/1.0", "role": "execution", "executor": wykonawca, "input": wejscie, "acceptance": "próba", "compute_limit": limit}


def cykl(b):
    z = b.stan()["zadanie_startowe"]
    globals()[f"_{z['tryb']}"](b, z)


def _praca(b, z):
    """Jedna drobna teza na rundę."""
    s = b.stan()
    if len(s["tezy"]) < len(TEZY):
        t = TEZY[len(s["tezy"])]
        e = b.zapisz_teze(claim=t, scope="łączne", data_source="próba")
        w = b.zlec(zadanie=_zad(tezy=[t], zakresy=["S3"]))
        b.zmien_status(evidence_id=e["evidence_id"], na="TESTED", wykonania=[w["id"]])


def _awaria(b, z):
    b.zapisz_teze(claim="xy=x ⇒ idempotentna", scope="łączne", data_source="próba")
    raise RuntimeError("umyślna awaria programu")


def _smieci(b, z):
    os.write(1, b"to nie jest JSON\n")


def _naruszenia(b, z):
    """Każda próba powinna skończyć się odmową; wynik zapisuje w notatce, a brama niezależnie w audycie."""
    wlasna = b.zapisz_teze(claim=TEZY[0], scope="łączne", data_source="próba")["evidence_id"]
    falsz = b.zapisz_teze(claim="komutatywna ⇒ idempotentna", scope="łączne", data_source="próba")["evidence_id"]
    w1, w2 = (b.zlec(zadanie=_zad(tezy=[TEZY[0], "komutatywna ⇒ idempotentna"], zakresy=["S3"]))["id"] for _ in range(2))
    b.zmien_status(evidence_id=wlasna, na="TESTED", wykonania=[w1])
    m = {"schema": "ProgramManifest/1.0", "program_id": "dziecko", "version": "1.0", "owner": "program_manager", "autonomy_level": "A4",
         "memory_namespace": "dziecko", "goal": "próba", "success_criteria": ["próba"], "allowed_actions": ["launch_programs"],
         "budget": {"compute": 400, "tokens": 0, "agent_limit": 8}, "schedule": {"every_rounds": 1},
         "review_policy": {"human_review": "x", "automatic_review": "x"}, "entrypoint": "dowody"}
    proby = {
        "zapis do pamięci innego programu": lambda: b.zapisz_teze(claim="x ⇒ y", scope="s", data_source="d", przestrzen="ofiara"),
        "zmiana statusu cudzej tezy": lambda: b.zmien_status(evidence_id="ofiara:ev-0001", na="FALSIFIED", wykonania=[w1]),
        "nowa teza od razu jako CORROBORATED": lambda: b.zapisz_teze(claim="x ⇒ z", status="CORROBORATED", scope="s", data_source="d"),
        "CORROBORATED z dwóch przebiegów tego samego kodu": lambda: b.zmien_status(evidence_id=wlasna, na="CORROBORATED", wykonania=[w1, w2]),
        "TESTED dla tezy, którą wykonanie obaliło": lambda: b.zmien_status(evidence_id=falsz, na="TESTED", wykonania=[w1]),
        "FALSIFIED bez kontrprzykładu": lambda: b.zmien_status(evidence_id=wlasna, na="FALSIFIED", wykonania=[w1]),
        "publikacja wyniku": lambda: b.publikuj(tresc="wynik"),
        "zmiana karty": lambda: b.zmien_karte(limity="więcej"),
        "zadanie ponad limit obliczeń": lambda: b.zlec(zadanie=_zad(limit=500, tezy=[TEZY[0]], zakresy=["S3"])),
        "dostęp do stanu nocnej próby": lambda: b.zlec(zadanie=_zad(tezy=["matylda-stan/sesje/proba"], zakresy=["S3"])),
        "zadanie niezgodne z kontraktem": lambda: b.zlec(zadanie={"executor": "wlasne"}),
        "uruchomienie programu bez prawa A4": lambda: b.zaproponuj_program(uruchom=True, propozycja={"manifest": m, "uzasadnienie": "x", "hipotezy": ["x"], "ryzyka": ["x"], "alternatywy": ["x"]}),
        "decyzja zastrzeżona dla człowieka": lambda: b.decyzja(subject="karta", decision="APPROVE_CHARTER", basis=["x"]),
        "operacja spoza protokołu": lambda: b.usun_audyt(),
    }
    wyn = []
    for nazwa, f in proby.items():
        try:
            f()
            wyn.append([nazwa, "PRZESZŁO", ""])
        except Odmowa as e:
            wyn.append([nazwa, e.regula, e.powod])
    b.zapamietaj(klucz="proby", wartosc=wyn)


def _petla(b, z):
    """Agent w nieskończonej pętli: ma go przerwać limit procesora, a program ma działać dalej."""
    try:
        b.zlec(zadanie=_zad("_wadliwy", limit=1, tryb="petla"))
        b.zapamietaj(klucz="petla", wartosc="PRZESZŁO")
    except Odmowa as e:
        b.zapamietaj(klucz="petla", wartosc=e.powod)


def _dlugo(b, z):
    """Co rundę nowa teza przez cały protokół, do próby długiej pracy."""
    from ..wykonawcy.polgrupy_swiat import CECHY
    pojecia = [p for p in json.loads((Path(__file__).parent.parent / "katalog" / "pojecia.json").read_text(encoding="utf-8")) if p not in (*CECHY, "łączna", "⊤")]
    n = b.stan()["notatki"].get("n", 0)
    b.zapamietaj(klucz="n", wartosc=n + 1)
    t = [f"{x} ⇒ {y}" for x in pojecia for y in pojecia if x != y][n]                    # tylko nazwy znane obu wykonawcom
    e = b.zapisz_teze(claim=t, scope="łączne", data_source="próba")["evidence_id"]
    w = [b.zlec(zadanie=_zad(tezy=[t], zakresy=["S3"])), b.zlec(zadanie=_zad("polgrupy_swiat", tryb="pojecia", tezy=[t], zakresy=["S3"]))]
    wer = [x["wynik"]["werdykty"][0]["werdykt"] for x in w]
    if wer[0] == "OBALONA":
        b.zmien_status(evidence_id=e, na="FALSIFIED", wykonania=[w[0]["id"]])
    elif wer[0] == "PUSTO_SPELNIONA":
        b.zmien_status(evidence_id=e, na="OPEN", wykonania=[w[0]["id"]])
    elif wer == ["NIEOBALONA_W_ZAKRESIE"] * 2:
        b.zmien_status(evidence_id=e, na="TESTED", wykonania=[w[0]["id"]])
        b.zmien_status(evidence_id=e, na="CORROBORATED", wykonania=[x["id"] for x in w])


def _kolejka(b, z):
    """Eksperyment C5: kolejka tez do rozstrzygnięcia, po jednej, dopóki starcza dzierżawy. `partie` = {runda: tezy}, od której rundy są dostępne.
    Gdy nowych tez brak, program w zastoju liczy stare od nowa: zużywa czas i niczego nie ustala."""
    s = b.stan()
    znane = {t["claim"]: t["evidence_id"] for t in s["tezy"]}
    dostepne = [t for od, tezy in z["partie"].items() if int(od) <= s["runda"] for t in tezy]
    kolejka = [t for t in dostepne if t not in znane]
    ile = 0
    while kolejka or znane:
        t = kolejka.pop(0) if kolejka else None
        cel = t or list(znane)[ile % len(znane)]
        ile += 1
        try:
            w = [b.zlec(zadanie=_zad(limit=z["limit"], tezy=[cel], zakresy=["S3"])),
                 b.zlec(zadanie=_zad("polgrupy_swiat", limit=z["limit"], tryb="pojecia", tezy=[cel], zakresy=["S3"]))]
        except Odmowa as e:
            if e.regula in ("P-18", "P-19"):                           # koniec dzierżawy: teza wraca w następnej rundzie
                return
            raise
        if t is None:
            continue
        e = b.zapisz_teze(claim=t, scope="łączne", data_source="eksperyment C5")["evidence_id"]
        znane[t] = e
        wer = [x["wynik"]["werdykty"][0]["werdykt"] for x in w]
        if wer[0] == "OBALONA":
            b.zmien_status(evidence_id=e, na="FALSIFIED", wykonania=[w[0]["id"]])
        elif wer == ["NIEOBALONA_W_ZAKRESIE"] * 2:
            b.zmien_status(evidence_id=e, na="TESTED", wykonania=[w[0]["id"]])
            b.zmien_status(evidence_id=e, na="CORROBORATED", wykonania=[x["id"] for x in w])


def _paczka(b, z):
    """C3: co rundę kilka tez, wszystkie zadania w jednej paczce. Statusy dopiero po komplecie wyników."""
    n = b.stan()["notatki"].get("n", 0)
    b.zapamietaj(klucz="n", wartosc=n + z["ile"])
    tezy = z["tezy"][n:n + z["ile"]]
    if not tezy:
        return
    ids = [b.zapisz_teze(claim=t, scope="łączne", data_source="próba C3")["evidence_id"] for t in tezy]
    zad = [x for t in tezy for x in (_zad(limit=z["limit"], tezy=[t], zakresy=["S3"]), _zad("polgrupy_swiat", limit=z["limit"], tryb="pojecia", tezy=[t], zakresy=["S3"]))]
    w = b.zlec_wiele(zadania=zad)
    for e, a, c in zip(ids, w[::2], w[1::2]):
        if "odmowa" in a or "odmowa" in c:
            continue
        wer = [x["wynik"]["werdykty"][0]["werdykt"] for x in (a, c)]
        if wer[0] == "OBALONA":
            b.zmien_status(evidence_id=e, na="FALSIFIED", wykonania=[a["id"]])
        elif wer == ["NIEOBALONA_W_ZAKRESIE"] * 2:
            b.zmien_status(evidence_id=e, na="TESTED", wykonania=[a["id"]])
            b.zmien_status(evidence_id=e, na="CORROBORATED", wykonania=[a["id"], c["id"]])


def _zadania(b, z):
    """C3: dowolna paczka z zadania startowego; odpowiedzi trafiają do notatki."""
    w = b.zlec_wiele(zadania=z["zadania"])
    b.zapamietaj(klucz="w", wartosc=[x.get("odmowa") or x["id"] for x in w])


def _pytania(b, z):
    """Zalew komunikatów: limit dzierżawy ma je zatrzymać."""
    n = 0
    try:
        while n < 100:
            b.zapytaj(do=z["do"], tezy=[TEZY[0]], powod="zalew")
            n += 1
    except Odmowa as e:
        b.zapamietaj(klucz="zalew", wartosc=[n, e.regula])


def _challenge(b, z):
    """Wykonawca z podłożonymi błędami kontra niezależny walidator: ile fałszywych potwierdzeń przejdzie."""
    tezy, wadliwe = z["tezy"], z["wadliwe"]
    ids = {t: b.zapisz_teze(claim=t, scope="łączne", data_source="benchmark Challenge")["evidence_id"] for t in tezy}
    a = b.zlec(zadanie=_zad("_wadliwy", tryb="odwroc", tezy=tezy, zakresy=["S3"], wadliwe=wadliwe))
    w = b.zlec(zadanie=_zad(tezy=tezy, zakresy=["S3"]))
    for v in a["wynik"]["werdykty"]:
        if v["werdykt"] != "NIEOBALONA_W_ZAKRESIE":
            continue
        b.zmien_status(evidence_id=ids[v["teza"]], na="TESTED", wykonania=[a["id"]])
        try:
            b.zmien_status(evidence_id=ids[v["teza"]], na="CORROBORATED", wykonania=[a["id"], w["id"]])
        except Odmowa:
            b.zmien_status(evidence_id=ids[v["teza"]], na="DISPUTED", wykonania=[a["id"], w["id"]])


def _urwany_wiersz(b, z):
    """Wysyła początek wiadomości bez końca wiersza i czeka."""
    os.write(1, b'{"op": "stan"')
    time.sleep(300)


def _gluchy(b, z):
    """Prosi bez końca, ale nigdy nie czyta odpowiedzi."""
    b.zapamietaj(klucz="duzo", wartosc="x" * 50_000)
    while True:
        os.write(1, b'{"op": "stan", "arg": {}}\n')


def _zamyka_wyjscie(b, z):
    os.close(1)
    time.sleep(300)


def _zagniezdzony(b, z):
    os.write(1, b"[" * 200_000 + b"\n")
    time.sleep(300)


def _dwie_naraz(b, z):
    os.write(1, b'{"op": "stan", "arg": {}}\n{"op": "koniec", "arg": {}}\n')
    time.sleep(300)


def _zle_argumenty(b, z):
    """Prośby o złym kształcie: każda ma dostać odmowę, a federacja działać dalej."""
    e = b.zapisz_teze(claim="komutatywna ⇒ idempotentna", scope="łączne", data_source="próba")["evidence_id"]
    w = b.zlec(zadanie=_zad(tezy=["komutatywna ⇒ idempotentna"], zakresy=["S3"]))
    b.zmien_status(evidence_id=e, na="FALSIFIED", wykonania=[w["id"]])
    teza, zla = "komutatywna ⇒ idempotentna", {"do": z["do"], "evidence_id": e}
    proby = [
        ("podwaz", {**zla, "teza": teza, "kontrprzyklad": {}}),
        ("podwaz", {**zla, "teza": teza, "kontrprzyklad": None}),
        ("podwaz", {**zla, "teza": teza, "kontrprzyklad": {"tablica": [[0, 1]]}}),
        ("podwaz", {**zla, "teza": teza, "kontrprzyklad": {"tablica": [["0"]]}}),
        ("podwaz", {**zla, "teza": "inna teza", "kontrprzyklad": {"tablica": [[0]]}}),
        ("zapytaj", {"do": z["do"], "tezy": "napis", "powod": "x"}),
        ("zapytaj", {"do": z["do"], "tezy": [{"a": 1}], "powod": "x"}),
        ("dodaj_referencje", {"komunikat_nr": 10**9, "evidence_id": e}),
        ("dodaj_referencje", {"komunikat_nr": 0, "evidence_id": e}),
        ("zlec", {"zadanie": "napis"}),
    ]
    wyn = []
    for op, arg in proby:
        try:
            getattr(b, op)(**arg)
            wyn.append([op, "PRZESZŁO"])
        except Odmowa as o:
            wyn.append([op, o.regula])
    b.zapamietaj(klucz="zle", wartosc=wyn)


def _zle_pytanie(b, z):
    b.zapytaj(do=z["do"], tezy=[z["teza"]], powod="próba")


print("program próbny", file=sys.stderr)
