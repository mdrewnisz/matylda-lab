"""Własne definicje pojęć i własne wyliczanie półgrup (bez kodu projektu): wprost z równości, indeksami numpy na wszystkich podstawieniach."""
import itertools
import numpy as np
ROWN = {  # (zmienne, lewa, prawa) jako wyrażenia z funkcją m(a,b)
 "komutatywna": ("xy", "m(x,y)", "m(y,x)"), "idempotentna": ("x", "m(x,x)", "x"), "unipotentna xx=yy": ("xy", "m(x,x)", "m(y,y)"), "xy=x": ("xy", "m(x,y)", "x"), "xy=y": ("xy", "m(x,y)", "y"),
 "stała": ("xyzw", "m(x,y)", "m(z,w)"), "medialna": ("xyzw", "m(m(x,y),m(z,w))", "m(m(x,z),m(y,w))"), "lewa samodystr.": ("xyz", "m(x,m(y,z))", "m(m(x,y),m(x,z))"),
 "prawa samodystr.": ("xyz", "m(m(y,z),x)", "m(m(y,x),m(z,x))"), "x(xy)=y": ("xy", "m(x,m(x,y))", "y"), "(yx)x=y": ("xy", "m(m(y,x),x)", "y"), "półsymetr. y(xy)=x": ("xy", "m(y,m(x,y))", "x"),
 "x(xy)=xy": ("xy", "m(x,m(x,y))", "m(x,y)"), "elastyczna x(yx)=(xy)x": ("xy", "m(x,m(y,x))", "m(m(x,y),x)"), "lewa alternat. x(xy)=(xx)y": ("xy", "m(x,m(x,y))", "m(m(x,x),y)"),
 "prawa alternat. (yx)x=y(xx)": ("xy", "m(m(y,x),x)", "m(y,m(x,x))"), "łączna": ("xyz", "m(m(x,y),z)", "m(x,m(y,z))")}
def wl(t):
    t = np.asarray(t); n = len(t); m = lambda a, b: t[a, b]; w = set()
    for k, (z, l, p) in ROWN.items():
        s = dict(zip(z, np.meshgrid(*[np.arange(n)] * len(z), indexing="ij"))); s["m"] = m
        if np.array_equal(eval(l, s), eval(p, s)): w.add(k)
    L = t.tolist(); E = range(n)
    if all(sorted(r) == list(E) for r in L): w.add("lewo-skracalna")
    if all(sorted(r[j] for r in L) == list(E) for j in E): w.add("prawo-skracalna")
    if {"lewo-skracalna", "prawo-skracalna"} <= w: w.add("quasigrupa")
    if any(all(L[e][x] == x for x in E) for e in E): w.add("ma lewy neutralny")
    if any(all(L[e][x] == x == L[x][e] for x in E) for e in E): w.add("ma neutralny")
    if any(all(L[e][x] == e == L[x][e] for x in E) for e in E): w.add("ma zero")
    if any(L[e][e] == e for e in E): w.add("ma idempotent")
    w.add("⊤")
    return w
def obala(teza, t):
    a, b = teza.split(" ⇒ "); w = wl(t)
    return "łączna" in w and set(a.split(" ∧ ")) <= w and b not in w
def polgrupy(n):
    """Wszystkie łączne tablice n×n: rzędami lewych przesunięć, sprawdzanie L_x∘L_y = L_{xy}, gdy L_{xy} już znane."""
    out, W = [], list(itertools.product(range(n), repeat=n))
    def idz(L):
        k = len(L)
        if k and any(L[x][y] < k and any(L[L[x][y]][z] != L[x][L[y][z]] for z in range(n)) for x in range(k) for y in range(k)): return
        if k == n: out.append(tuple(L)); return
        for w in W: idz(L + [w])
    idz([]); return out
