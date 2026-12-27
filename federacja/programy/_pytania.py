"""Obsługa cudzych pytań: ile kosztują, w ilu na rundę i co zostaje na później. Pytający nie może zjeść budżetu odpowiadającego."""
from __future__ import annotations

from ..proces import Odmowa

NA_RUNDE, W_KOLEJCE = 3, 12


def obsluz(b, odpowiedz, kwota: float, startowe=()) -> None:
    """`odpowiedz(od, nr, tezy)` liczy i wysyła odpowiedź. `kwota` = sekundy procesora, które jeden pytający może zużyć łącznie."""
    n = b.stan()["notatki"]
    koszt, pominiete = dict(n.get("koszt_pytan", {})), list(n.get("pominiete", []))
    kolejka = [*startowe, *n.get("zalegle", []), *([k["od"], k["nr"], k["tresc"]["tezy"]] for k in b.skrzynka() if k["rodzaj"] == "QUERY")]
    if not kolejka:
        return
    teraz = []
    for p in list(kolejka):                                            # po jednym od każdego, zanim ktoś dostanie drugą odpowiedź
        if len(teraz) < NA_RUNDE and p[0] not in {q[0] for q in teraz}:
            teraz.append(p)
    teraz += [p for p in kolejka if p not in teraz][:NA_RUNDE - len(teraz)]
    for od, nr, tezy in teraz:
        if koszt.get(od, 0) >= kwota:
            pominiete.append([nr, f"{od} wyczerpał limit kosztu pytań"])
            continue
        przed = b.stan()["zuzycie"]["compute"]
        try:
            odpowiedz(od, nr, tezy)
        except Odmowa as e:                                            # cudze niezrozumiałe albo za drogie pytanie nie może wywrócić programu
            pominiete.append([nr, e.powod[:300]])
        koszt[od] = round(koszt.get(od, 0) + b.stan()["zuzycie"]["compute"] - przed, 3)
    reszta = [p for p in kolejka if p not in teraz]
    pominiete += [[nr, "kolejka pytań pełna"] for _, nr, _ in reszta[W_KOLEJCE:]]
    b.zapamietaj(klucz="koszt_pytan", wartosc=koszt)
    b.zapamietaj(klucz="zalegle", wartosc=reszta[:W_KOLEJCE])
    b.zapamietaj(klucz="pominiete", wartosc=pominiete[-50:])
