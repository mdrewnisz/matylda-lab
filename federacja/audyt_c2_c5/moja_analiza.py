"""Własny werdykt C5 z jsonl, bez importu kodu projektu. Użycie: moja_analiza.py PLIK [ramię_bazowe ramię_badane]"""
import itertools, json, random, statistics as st, sys
from fractions import Fraction
from math import comb
W = [json.loads(l) for l in open(sys.argv[1])]
A, B = sys.argv[2:4] if len(sys.argv) > 3 else ("rowno", "wedlug_wynikow")
D = {}
for x in W:
    assert (x["ziarno"], x["ramie"]) not in D, "powtórzony przebieg"
    D[x["ziarno"], x["ramie"]] = x
Z = sorted({z for z, r in D})
wys, odch = [], []
for z in Z:
    a, b = D[z, A], D[z, B]
    ra, rb = a["wartosc"] / a["zuzycie_s"], b["wartosc"] / b["zuzycie_s"]
    if any(abs(round(x["wartosc"] / x["zuzycie_s"], 4) - x["na_sekunde"]) > 2e-4 for x in (a, b)): odch.append(z)
    wys.append((z, a["wartosc"], b["wartosc"], a["zuzycie_s"], b["zuzycie_s"], ra, rb, rb / ra - 1))
    print(f"{z}: wartość {a['wartosc']:4d} → {b['wartosc']:4d}  zużycie {a['zuzycie_s']:6.2f} → {b['zuzycie_s']:6.2f}  na s {ra:.4f} → {rb:.4f}  {rb/ra-1:+.1%}  złe zmiany {b['zlych_zmian']} reakcja {b['reakcja_na_zastoj_rund']} zastój od {b['zastoj_od_rundy']} partia od {b['nowa_partia_od']} weta {a['wet']}+{b['wet']}")
n = len(wys); wyg = sum(w[6] > w[5] for w in wys); prz = sum(w[6] < w[5] for w in wys); m = wyg + prz
p = Fraction(sum(comb(m, i) for i in range(wyg, m + 1)), 2 ** m); p2 = Fraction(sum(comb(m, i) for i in range(prz, m + 1)), 2 ** m)
zysk = st.mean(w[6] for w in wys) / st.mean(w[5] for w in wys) - 1
zuz = st.mean(w[4] for w in wys) / st.mean(w[3] for w in wys) - 1
wet = sum(x["wet"] for x in W)
wer = "NIEWAŻNY (weto)" if wet else "BUDŻETY NIEPORÓWNYWALNE" if abs(zuz) > .05 else "ADAPTACYJNA LEPSZA" if p < .05 and zysk >= .1 else "RÓŻNICA PONIŻEJ PROGU" if p < .05 else "ADAPTACYJNA GORSZA" if p2 < .05 else "BEZ ROZSTRZYGNIĘCIA"
roz = [w[6] - w[5] for w in wys]
perm = sum(sum(s * d for s, d in zip(S, roz)) >= sum(roz) - 1e-12 for S in itertools.product((1, -1), repeat=n)) / 2 ** n if n <= 14 else None
r = random.Random(0); bt = sorted((lambda k: st.mean(wys[i][6] for i in k) / st.mean(wys[i][5] for i in k) - 1)([r.randrange(n) for _ in range(n)]) for _ in range(20000))
loo = [st.mean(w[6] for w in wys if w[0] != z) / st.mean(w[5] for w in wys if w[0] != z) - 1 for z in Z]
print(json.dumps({"WERDYKT_WLASNY": wer, "par": n, "wygrane": wyg, "p_znakow": float(p), "p_permutacyjny": perm, "zysk_na_s_iloraz_srednich": round(zysk, 4), "zysk_srednia_ilorazow": round(st.mean(w[7] for w in wys), 4), "zysk_mediana": round(st.median(w[7] for w in wys), 4),
 "bootstrap95": [round(bt[500], 4), round(bt[19499], 4)], "bez_jednej_pary": [round(min(loo), 4), round(max(loo), 4)], "roznica_zuzycia": round(zuz, 4), "wartosc_srednio": [st.mean(w[1] for w in wys), st.mean(w[2] for w in wys)], "zysk_samej_wartosci": round(sum(w[2] for w in wys) / sum(w[1] for w in wys) - 1, 4),
 "wygrane_w_samej_wartosci": sum(w[2] > w[1] for w in wys), "zuzycie_srednio": [round(st.mean(w[3] for w in wys), 2), round(st.mean(w[4] for w in wys), 2)], "par_z_zyskiem_>=10%": sum(w[7] >= .1 for w in wys), "wet": wet, "niespojne_na_sekunde": odch}, ensure_ascii=False, indent=1))
