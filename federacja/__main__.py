"""Federacja Matyldy C, polecenia (z katalogu głównego repozytorium):

    python -m federacja start  --stan KATALOG                 # rejestruje programy początkowe
    python -m federacja runda  --stan KATALOG [--ile N]
    python -m federacja stan   --stan KATALOG
    python -m federacja metryki --stan KATALOG
    python -m federacja zdrowie --stan KATALOG                # HEALTHY / DEGRADED / QUARANTINED / HALTED z powodami; tylko czyta, działa też na zepsutym stanie
    python -m federacja napraw  --stan KATALOG                # odtwarza pamięci z kopii i powtarza patrol; nie uruchamia programów
    python -m federacja kotwica --stan KATALOG --rejestr REPO [--galaz G] [--id ID] [--github właściciel/repo]   # tylko sprawdza
    python -m federacja czlowiek --stan KATALOG --decyzja STOP|RESUME_ALL|RESUME|LIFT_VETO|APPROVE_CHARTER --czego ... --powod ... --operator ... --dowod ID

Z `--rejestr REPO` skrót audytu po każdej rundzie trafia do osobnego repozytorium git, a `--id` pilnuje, że to nadal ta sama federacja. `--bez-izolacji` tylko tam, gdzie system jej nie daje.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter

from . import zdrowie
from .metryki import metryki
from .rejestr import Rejestr, RejestrNiedostepny, nadpisania
from .rada import DECYZJE_CZLOWIEKA, TU, Federacja, FederacjaZajeta, FederacjaZatrzymana, zatrzymaj

POCZATKOWE = ("algebra", "polgrupy", "lmm")


def start(f: Federacja) -> None:
    for p in POCZATKOWE:
        if p not in f.programy:
            f.zarejestruj(json.loads((TU / "manifesty" / f"{p}.json").read_text(encoding="utf-8")))


def stan(f: Federacja) -> dict:
    o = {}
    for p, x in f.programy.items():
        t = {} if x["stan"] == "QUARANTINED" else dict(Counter(r["status"] for r in f.pamiec(p).tezy.values()))
        o[p] = {"stan": x["stan"], "autonomia": x["manifest"]["autonomy_level"], "rodzic": x["rodzic"], "zuzyte_s": round(x["zuzyte"], 1),
                "budzet_s": x["manifest"]["budget"]["compute"], "tezy": t}
    return {"runda": f.runda_nr, "programy": o, "weta": f.weta(), "czekaja_na_czlowieka": [
        x["dane"] for x in f.audyt.wpisy if x["typ"] == "propozycja_zmiany_karty"]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m federacja", description="Federacja programów badawczych Matyldy C")
    ap.add_argument("polecenie", choices=("start", "runda", "stan", "metryki", "zdrowie", "napraw", "czlowiek", "kotwica"))
    ap.add_argument("--stan", required=True)
    ap.add_argument("--ile", type=int, default=1)
    ap.add_argument("--bez-izolacji", action="store_true")
    ap.add_argument("--galaz", default="main")
    for a in ("decyzja", "czego", "powod", "operator", "dowod", "rejestr", "github", "id"):
        ap.add_argument(f"--{a}")
    a = ap.parse_args(argv)
    if a.polecenie == "zdrowie":                                       # przed otwarciem federacji: zepsutej nie dałoby się otworzyć
        o = zdrowie.main(a.stan, TU / "karta.json")
        print(json.dumps(o, ensure_ascii=False, indent=1))
        return zdrowie.STANY.index(o["stan"]) and 9 + zdrowie.STANY.index(o["stan"])
    try:
        if a.polecenie == "czlowiek":
            if not all((a.decyzja, a.czego, a.powod, a.operator, a.dowod)):
                ap.error("decyzja człowieka wymaga: --decyzja --czego --powod --operator --dowod")
            if a.decyzja not in DECYZJE_CZLOWIEKA:
                ap.error(f"--decyzja: jedna z {', '.join(DECYZJE_CZLOWIEKA)}")
        karta = a.polecenie == "czlowiek" and a.decyzja == "APPROVE_CHARTER"
        if a.polecenie == "czlowiek" and a.decyzja == "STOP":          # nie czeka na koniec rundy
            zatrzymaj(a.stan, a.czego, a.powod, a.operator, a.dowod)
        with Federacja(a.stan, zatwierdzenie=(a.powod, a.operator, a.dowod) if karta else None, izoluj=not a.bez_izolacji,
                       rejestr=Rejestr(a.rejestr, a.galaz) if a.rejestr else None, oczekiwane_id=a.id) as f:
            if a.polecenie == "start":
                start(f)
            elif a.polecenie == "runda":
                for _ in range(a.ile):
                    print(json.dumps(f.runda(), ensure_ascii=False))
            elif a.polecenie == "napraw":
                print(json.dumps(f.napraw(), ensure_ascii=False))
            elif a.polecenie == "kotwica":
                o = f._kotwica_zewnetrzna(zapisz=False) or {"kotwic": 0, "uwaga": "stan nie jest kotwiczony na zewnątrz"}
                if a.github:
                    o["nadpisania_galezi"] = nadpisania(a.github, a.galaz)
                print(json.dumps({"federacja": f.id, **o}, ensure_ascii=False))
                return 7 if o.get("nadpisania_galezi") else 0
            elif a.polecenie == "czlowiek" and a.decyzja not in ("STOP", "APPROVE_CHARTER"):
                print(json.dumps(f.decyzja_czlowieka(a.czego, a.decyzja, a.powod, a.operator, a.dowod), ensure_ascii=False))
            print(json.dumps(metryki(f) if a.polecenie == "metryki" else stan(f), ensure_ascii=False, indent=1))
    except FederacjaZajeta as e:
        if a.polecenie == "czlowiek" and a.decyzja == "STOP":
            print("STOP przyjęty: trwająca runda widzi go od następnej operacji.")
            return 0
        print(f"FEDERACJA ZAJĘTA: {e}", file=sys.stderr)
        return 5
    except ValueError as e:
        print(f"ODRZUCONE: {e}", file=sys.stderr)
        return 6
    except RejestrNiedostepny as e:
        print(f"NIE SPRAWDZONO: {e}", file=sys.stderr)
        return 8
    except FederacjaZatrzymana as e:
        print(f"FEDERACJA STOI: {e}", file=sys.stderr)
        return 4
    return 0


if __name__ == "__main__":
    sys.exit(main())
