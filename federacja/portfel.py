"""Podział puli obliczeń rundy między programy (C5). Wyłączony: rada używa go tylko wtedy, gdy ktoś jawnie poda regułę.

Reguła dzieli wyłącznie to, co programy i tak mogą dostać. Nie podnosi budżetu programu, limitu rundy ani uprawnień, bo te należą do karty
i człowieka; rada bierze mniejszą z liczb: limit karty albo przydział. Obie reguły są funkcjami czystymi i widzą tylko historię z audytu.
"""
from __future__ import annotations

WAGI = {"FALSIFIED": 1.0, "CORROBORATED": 1.0}                         # wartość wyniku; inne statusy nic nie są warte
OKNO, CO_ILE, ROZRUCH = 1, 1, 2                                        # rund w ocenie, rund między zmianami, rund bez zmian na początku; dobrane w symulatorze (ziarna 0–99)
PODLOGA, KROK = 0.10, 0.25                                             # najmniejszy udział programu w puli; największa zmiana udziału naraz


def rowno(programy: dict, pula: float, gorny: float) -> dict:
    """Ramię statyczne: ta sama część puli dla każdego, niezależnie od wyników. Czego ktoś nie może wziąć, przepada."""
    return {p: min(pula / len(programy), gorny, x["wolne"]) for p, x in programy.items()} if programy else {}


def _dolej(cel: dict, sufit: dict, pula: float) -> dict:
    """Przycina do sufitów i rozdaje resztę proporcjonalnie tym, którzy mają jeszcze miejsce."""
    w = {p: min(cel[p], sufit[p]) for p in cel}
    for _ in range(len(cel)):
        reszta, chetni = pula - sum(w.values()), [p for p in w if w[p] < sufit[p] - 1e-9]
        if reszta <= 1e-9 or not chetni:
            break
        s = sum(cel[p] for p in chetni) or 1.0
        w = {p: min(sufit[p], w[p] + reszta * cel[p] / s) if p in chetni else w[p] for p in w}
    return w


def wedlug_wynikow(programy: dict, pula: float, gorny: float) -> dict:
    """Ramię adaptacyjne: udział rośnie z wartością na sekundę w ostatniej ocenianej części pracy.

    `programy` = {nazwa: {"wolne": sekundy budżetu, "historia": [{"przydzial", "zuzyte", "wartosc"}, …]}}. Wydajność jest ściągana do średniej
    portfela, żeby jeden szczęśliwy wynik nie przestawił wszystkiego. Każdy zachowuje podłogę: inaczej nie byłoby widać, że zaczął coś znajdować.
    """
    if not programy:
        return {}
    n = max(len(x["historia"]) for x in programy.values())
    poprz = {p: x["historia"][-1]["przydzial"] if x["historia"] else None for p, x in programy.items()}
    sufit = {p: min(gorny, x["wolne"]) for p, x in programy.items()}
    rowny = pula / len(programy)
    if n < ROZRUCH or any(v is None for v in poprz.values()) or len({len(x["historia"]) for x in programy.values()}) > 1:
        return rowno(programy, pula, gorny)                            # początek albo zmienił się skład portfela
    if (n - ROZRUCH) % CO_ILE:
        return {p: min(poprz[p], sufit[p]) for p in programy}
    ost = {p: x["historia"][-OKNO:] for p, x in programy.items()}
    wart, czas = ({p: sum(h[k] for h in ost[p]) for p in ost} for k in ("wartosc", "zuzyte"))
    srednia = sum(wart.values()) / max(sum(czas.values()), 1e-9)
    if not srednia:                                                    # nikt nic nie znalazł: nie ma na czym oprzeć zmiany
        return {p: min(poprz[p], sufit[p]) for p in programy}
    waga = {p: (wart[p] + srednia * rowny / 2) / (czas[p] + rowny / 2) for p in ost}
    podloga = min(PODLOGA * pula, rowny)
    cel = {p: podloga + (pula - podloga * len(waga)) * w / sum(waga.values()) for p, w in waga.items()}
    for p, h in ost.items():
        if h[-1]["zuzyte"] < 0.5 * h[-1]["przydzial"]:                 # nie wykorzystał połowy: więcej mu nie potrzeba
            sufit[p] = min(sufit[p], max(podloga, 1.5 * h[-1]["zuzyte"]))
    cel = _dolej(cel, sufit, pula)
    nowy = {p: min(sufit[p], max(poprz[p] - KROK * pula, min(poprz[p] + KROK * pula, cel[p]))) for p in cel}
    rosnie = {p: nowy[p] - poprz[p] for p in nowy if nowy[p] > poprz[p]}
    miejsce = pula - sum(min(nowy[p], poprz[p]) for p in nowy)         # ograniczony krok w dół zwalnia mniej, niż chcieliby rosnący
    skala = min(1.0, max(0.0, miejsce) / sum(rosnie.values())) if rosnie else 1.0
    return {p: poprz[p] + rosnie[p] * skala if p in rosnie else nowy[p] for p in nowy}


REGULY = {"rowno": rowno, "wedlug_wynikow": wedlug_wynikow}


def historia(wpisy: list[dict], programy: dict, tezy: dict | None = None) -> dict:
    """Wejście reguł z audytu. Wartość daje tylko wynik potwierdzony przez kota albo obalenie, nie liczba zmian ogłoszonych przez program.
    Każda teza liczy się raz w całej federacji i na rzecz tego, kto rozstrzygnął ją pierwszy; `tezy` = {evidence_id: treść}."""
    h = {p: [] for p in programy}
    runda, otwarte, policzone = 0, {}, set()
    for x in wpisy:
        d = x["dane"]
        if x["typ"] == "runda":
            runda, otwarte = d["nr"], {}
        elif x["typ"] == "dzierzawa" and d["program_id"] in h:
            otwarte[d["program_id"]] = {"runda": runda, "przydzial": d["compute"], "zuzyte": 0.0, "wartosc": 0.0}
            h[d["program_id"]].append(otwarte[d["program_id"]])
        elif x["typ"] == "wykonanie" and d["program"] in otwarte:
            otwarte[d["program"]]["zuzyte"] += d["compute"]
        elif x["typ"] == "status" and d["na"] in WAGI:
            t = (tezy or {}).get(d["teza"], d["teza"])
            if t not in policzone and d["program"] in otwarte:
                otwarte[d["program"]]["wartosc"] += WAGI[d["na"]]
            policzone.add(t)
    return h
