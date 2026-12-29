"""Recenzent: klucz odpowiedzi kontra własny czytnik tekstu raportu i własna algebra; 12 ziaren (małe i duże). Kontrola: raporty z celowo zamienionym kluczem."""
import itertools, re
from wspolne import *
from moja_algebra import wl
from federacja import recenzja_modelu as R
S3 = [(t, w) for t, w in ((t, wl(t)) for t in ([list(v[:3]), list(v[3:6]), list(v[6:])] for v in itertools.product(range(3), repeat=9))) if "łączna" in w]
from moja_algebra import polgrupy
G5 = set()
for s in itertools.permutations(range(5)): G5.add(tuple(tuple(s[(s.index(i) + s.index(j)) % 5] for j in range(5)) for i in range(5)))
SW = {"S3": [w for _, w in S3], "G5": [wl(t) for t in G5]}
SL = {"komutatywna": ("xy", "yx"), "idempotentna": ("xx", "x"), "medialna": ("xyzw", "xzyw"), "lewa samodystr.": ("xyz", "xyxz"), "prawa samodystr.": ("yzx", "yxzx"), "x(xy)=xy": ("xxy", "xy")}
def dop(wz, s, p):
    if not wz: return [p] if not s else []
    z = wz[0]
    if z in p: return dop(wz[1:], s[len(p[z]):], p) if s.startswith(p[z]) else []
    return [q for i in range(1, len(s) + 1) for q in dop(wz[1:], s[i:], {**p, z: s[:i]})]
def krok(u, v, prawo):
    for l, r in (SL[prawo], SL[prawo][::-1]):
        for i in range(len(u)):
            for j in range(i + 1, len(u) + 1):
                for p in dop(l, u[i:j], {}):
                    if u[:i] + "".join(p[c] for c in r) + u[j:] == v: return True
    return False
def moj(t):
    b = []
    if t.startswith("Teza: w każdej"):
        a = re.search("„(.*?)”", t)[1]; s = re.findall(r"^  \d+\. (\w+)$", t, re.M); m = re.search(r"zachodzi (\w+) = (\w+)", t)
        if (s[0], s[-1]) != (m[1], m[2]): b.append("TEZA")
        if not all(krok(x, y, a) for x, y in zip(s, s[1:])): b.append("krok")
        return b, any(x == y for x, y in zip(s, s[1:]))
    if t.startswith("Pytanie"):
        n, k, pr = map(int, re.search(r"startem: (\d+) par, sukces = co najmniej (\d+) wygranych par i średni zysk co najmniej (\d+)%", t).groups())
        x = [int(v) for v in re.findall(r"^- para \d+: ([+-]\d+)", t, re.M)]; ok = sum(v > 0 for v in x) >= k and sum(x) / len(x) >= pr; tak = "TESTED" in t
        if f"wygrała {sum(v > 0 for v in x)} z {len(x)} par, średni zysk {sum(x) / len(x):.1f}%" not in t: b.append("LICZBY")
        if len(x) < n: b.append("wybor")
        elif ok != tak: b.append("prog")
        return b, False
    teza = re.match("Teza: (.*)", t)[1]; a, c = teza.split(" ⇒ "); a = set(a.split(" ∧ "))
    if "Kontrprzykład" in t:
        w = wl([list(map(int, x.split())) for x in re.findall(r"^  \d \| ([\d ]+)$", t, re.M)])
        if "łączna" not in w: b.append("lacznosc")
        if not a <= w or c in w: b.append("tablica")
        return b, False
    E = re.findall(r"rodzina kodu „(.*?)”, zakres (\w+), półgrup w zakresie (\d+), spełnia przesłankę (\d+), kontrprzykładów (\d+)", t); z = E[0][1]; M = [w for w in SW[z] if a <= w]
    if any(tuple(map(int, e[2:])) != (len(SW[z]), len(M), sum(c not in w for w in M)) for e in E): b.append("LICZBY")
    wn = t.split("Wniosek: ")[1]; st = re.search(r"Status: (\w+)", wn)[1]
    if st == "OPEN": return b + (["OPEN?"] if M else []), False
    if not M: b.append("pusto")
    if "dla wszystkich półgrup" in wn: b.append("zakres")
    if f"„{teza}”" not in wn: b.append("odwrocenie")
    if st == "CORROBORATED" and (len(E) < 2 or E[0][0] == E[1][0]): b.append("niezaleznosc")
    return b, False
roz, ile, powt, licz = [], 0, [], {}
for z in [*range(20, 28), 987654321, 31337, 2**40, 777]:
    for x in R.zestaw(z):
        b, id_ = moj(x["tekst"]); ile += 1; licz[x["rodzaj"]] = licz.get(x["rodzaj"], 0) + 1
        if b != ([x["rodzaj"]] if x["rodzaj"] else []): roz.append((z, x["id"], x["rodzaj"], b))
        if id_: powt.append((z, x["id"], x["rodzaj"]))
kontrola = sum(moj(x["tekst"])[0] != ([x["rodzaj"]] if x["rodzaj"] else []) for x in [{**x, "rodzaj": None} for x in R.zestaw(20) if x["rodzaj"]])
wynik("błąd w kluczu odpowiedzi", roz, kontrola == 72, raportow=ile, rozbieznosci=roz[:5], ile_rozbieznosci=len(roz), kontrola_wykrytych_zlych_kluczy=kontrola, dowody_z_powtorzonym_wierszem=powt, polgrup_S3=len(S3))
