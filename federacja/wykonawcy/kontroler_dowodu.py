"""Wykonawca: sprawdza cudze certyfikaty z `dowodnika`. Nie szuka dowodów i nie importuje dowodnika.

Każdy krok musi być jedną zamianą podsłowa według prawa A (definicja prawa pochodzi z `wlasne`, nie z dowodnika), a początek i koniec
muszą być stronami B. Kontrprzykład jest przeliczany wprost z tablicy.
"""
from __future__ import annotations

from .wlasne import LITERAL, ROWNOSCI, rozbierz, slowo, sprawdz_tablice

LITERY = dict(zip("xyzw", "abcd"))


def strony(prawo: str) -> tuple[str, str]:
    l, r = ROWNOSCI[prawo].split("=")
    return slowo(rozbierz(l)), slowo(rozbierz(r))


def _krok_ok(u: str, v: str, krok, prawo, dodatkowe) -> bool:
    _, a, b, pod = krok
    if not (0 <= a < b <= len(u)):
        return False
    pary = list(dodatkowe)
    if pod and prawo:
        if not all(isinstance(w, str) and w for w in pod.values()):
            return False
        l, r = strony(prawo)
        if not set(l + r) <= set(pod):
            return False
        pary = [tuple("".join(pod[z] for z in s) for s in (l, r))]
    return any(u[a:b] == p and v == u[:a] + q + u[b:] for l, r in pary for p, q in ((l, r), (r, l)))


def droga_ok(d: dict, start: str, cel: str, prawo, dodatkowe=()) -> bool:
    s = d["slowa"]
    return (s[0]["slowo"] == start and s[-1]["slowo"] == cel
            and all(_krok_ok(x["slowo"], y["slowo"], y["krok"], prawo, dodatkowe) for x, y in zip(s, s[1:])))


def certyfikat_ok(teza: str, c: dict) -> bool:
    a, b = teza.split(" ⇒ ")
    if (c["a"], c["b"]) != (a, b):
        return False
    if c["rodzaj"] == "definicja":                                    # quasigrupa = lewo- i prawo-skracalna
        return a == "quasigrupa" and b in ("lewo-skracalna", "prawo-skracalna")
    if a not in ROWNOSCI:
        return False
    if c["rodzaj"] == "skracalnosc":
        potrzebne = {"lewo-skracalna": {"lewo"}, "prawo-skracalna": {"prawo"}, "quasigrupa": {"lewo", "prawo"}}.get(b)
        if potrzebne is None or set(c["strony"]) != potrzebne:
            return False
        for strona, d in c["strony"].items():
            f = (lambda X: "a" + X) if strona == "lewo" else (lambda X: X + "a")
            e = d["swiadek"]
            if not e or not set(e) <= set("ab") or not droga_ok(d["istnienie"], f(e), "b", a):
                return False
            if not droga_ok(d["jedynosc"], "x", "y", a, [(f("x"), f("y"))]):
                return False
        return True
    dow = c["dowody"]
    if b in ROWNOSCI:
        l, r = ("".join(LITERY[z] for z in s) for s in strony(b))
        return len(dow) == 1 and droga_ok(dow[0], l, r, a)
    if "·" in b:
        if not LITERAL.fullmatch(b):
            return False
        pq, w = b.split("=")
        return len(dow) == 1 and droga_ok(dow[0], pq.replace("·", ""), w, a)
    e = c.get("swiadek")
    if not e or set(e) != {"a"}:                                      # świadek zależy tylko od dowolnie wybranego elementu a
        return False
    cele = {"ma idempotent": [(e + e, e)], "ma lewy neutralny": [(e + "z", "z")], "ma neutralny": [(e + "z", "z"), ("z" + e, "z")],
            "ma zero": [(e + "z", e), ("z" + e, e)]}.get(b)
    return cele is not None and len(dow) == len(cele) and all(droga_ok(d, l, r, a) for d, (l, r) in zip(dow, cele))


def wykonaj(wejscie: dict, katalog: str) -> dict:
    out = []
    for w in wejscie["wyniki"]:
        teza = w["teza"]
        if w["werdykt"] == "DOWIEDZIONA":
            try:
                ok = certyfikat_ok(teza, w["certyfikat"])
            except (KeyError, TypeError, ValueError, IndexError):
                ok = False
            out.append({"teza": teza, "zakres": ["wszystkie półgrupy"], "werdykt": "DOWIEDZIONA" if ok else "DOWOD_ODRZUCONY"})
        elif w["werdykt"] == "OBALONA":
            out.append(sprawdz_tablice(teza, w["kontrprzyklad"]["tablica"]))
    return {"werdykty": out}


ZALOZENIA = ["działanie jest łączne", "nośnik jest niepusty"]
