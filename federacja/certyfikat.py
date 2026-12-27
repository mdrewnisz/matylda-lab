"""Kontroler certyfikatów dla kota: trzeci zapis tych samych reguł, bez importu dowodnika i kontrolera, z własną tabelą praw.

Certyfikat to ciąg słów. Każde następne powstaje z poprzedniego przez jedną zamianę podsłowa na równe mu według prawa A,
więc jest prawdziwe w każdej półgrupie spełniającej A. Kot nie ufa niczemu, co wykonawca o dowodzie napisał: sprawdza same słowa.
"""
from __future__ import annotations

import re

# Prawo jako para słów. Zgodność z definicjami w `kot/algebra.py` sprawdza test na wszystkich półgrupach rzędu 1–3.
PRAWA = {
    "komutatywna": "xy yx", "idempotentna": "xx x", "unipotentna xx=yy": "xx yy", "xy=x": "xy x", "xy=y": "xy y", "stała": "xy zw",
    "elastyczna x(yx)=(xy)x": "xyx xyx", "lewa alternat. x(xy)=(xx)y": "xxy xxy", "prawa alternat. (yx)x=y(xx)": "yxx yxx",
    "medialna": "xyzw xzyw", "lewa samodystr.": "xyz xyxz", "prawa samodystr.": "yzx yxzx", "x(xy)=y": "xxy y", "(yx)x=y": "yxx y",
    "półsymetr. y(xy)=x": "yxy x", "x(xy)=xy": "xxy xy"}
SLOWO = re.compile(r"[a-z0-9]{1,200}")


def _zamiana(u: str, v: str, rownosc: tuple[str, str]) -> bool:
    """Czy v to u z jednym podsłowem p zamienionym na q."""
    p, q = rownosc
    return any(u[i:i + len(p)] == p and v == u[:i] + q + u[i + len(p):] for i in range(len(u) - len(p) + 1))


def _krok(u: str, v: str, krok, prawo: str | None, dane: list[tuple[str, str]]) -> bool:
    rownosci = list(dane)
    pod = krok[3] if isinstance(krok, (list, tuple)) and len(krok) == 4 else None
    if pod and prawo:
        l, r = PRAWA[prawo].split()
        if not all(isinstance(pod.get(z), str) and SLOWO.fullmatch(pod[z]) for z in l + r):
            return False
        rownosci.append(tuple("".join(pod[z] for z in s) for s in (l, r)))
    return any(_zamiana(u, v, x) or _zamiana(u, v, x[::-1]) for x in rownosci)


def _wyprowadza(dowod: dict, skad: str, dokad: str, prawo: str, dane=()) -> bool:
    s = dowod["slowa"]
    if not s or not all(isinstance(x["slowo"], str) and SLOWO.fullmatch(x["slowo"]) for x in s):
        return False
    return s[0]["slowo"] == skad and s[-1]["slowo"] == dokad and all(_krok(a["slowo"], b["slowo"], b["krok"], prawo, list(dane)) for a, b in zip(s, s[1:]))


def dobry(teza: str, c: dict) -> bool:
    """True tylko wtedy, gdy certyfikat dowodzi dokładnie tej tezy. Błędny kształt daje wyjątek albo False."""
    a, b = teza.split(" ⇒ ")
    if a == "quasigrupa" and c["rodzaj"] == "definicja":
        return b in ("lewo-skracalna", "prawo-skracalna")
    if a not in PRAWA:
        return False
    if b in ("lewo-skracalna", "prawo-skracalna", "quasigrupa"):
        for strona in {"lewo-skracalna": ["lewo"], "prawo-skracalna": ["prawo"]}.get(b, ["lewo", "prawo"]):
            d = c["strony"][strona]
            x = d["swiadek"]                                           # rozwiązanie równania a·x = b (albo x·a = b), zapisane przez a i b
            if not re.fullmatch("[ab]{1,200}", x):
                return False
            razy = (lambda s: "a" + s) if strona == "lewo" else (lambda s: s + "a")
            if not _wyprowadza(d["istnienie"], razy(x), "b", a) or not _wyprowadza(d["jedynosc"], "x", "y", a, [(razy("x"), razy("y"))]):
                return False
        return True
    if b in PRAWA:
        cele = [tuple(s.translate(str.maketrans("xyzw", "abcd")) for s in PRAWA[b].split())]
    elif m := re.fullmatch(r"([0-9])·([0-9])=([0-9])", b):
        cele = [(m[1] + m[2], m[3])]
    else:
        e = c["swiadek"]                                               # element zbudowany z jednego, dowolnie wybranego a
        if not re.fullmatch("a{1,200}", e):
            return False
        cele = {"ma idempotent": [(e + e, e)], "ma lewy neutralny": [(e + "z", "z")], "ma neutralny": [(e + "z", "z"), ("z" + e, "z")],
                "ma zero": [(e + "z", e), ("z" + e, e)]}[b]
    return len(c["dowody"]) == len(cele) and all(_wyprowadza(d, l, r, a) for d, (l, r) in zip(c["dowody"], cele))
