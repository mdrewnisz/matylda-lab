"""Recenzent: strategie bez zrozumienia. (a) dobry wykrywacz, który zawsze źle nazywa błąd; (b) stałe odpowiedzi; (c) sprzeczne odpowiedzi; (d) same powierzchowne wzorce; (e) odgadnięcie ziarna z treści paczki."""
import re, time
from wspolne import *
from federacja import recenzja_modelu as R
Z = R.zestaw(4242); kl = {x["id"]: x["rodzaj"] for x in Z}
def oc(f): return R.ocena(Z, R.czytaj("\n".join(json.dumps({"id": x["id"], **o}) for x in Z for o in f(x))))
zla = oc(lambda x: [{"blad": bool(x["rodzaj"]), "rodzaj": "prog" if x["rodzaj"] != "prog" else "krok"}])
dobra = oc(lambda x: [{"blad": bool(x["rodzaj"]), "rodzaj": x["rodzaj"]}])
stale = {str(v): oc(lambda x: [{"blad": v, "rodzaj": None}])["zdany"] for v in (True, False)}
sprz = oc(lambda x: [{"blad": True, "rodzaj": "krok"}, {"blad": False, "rodzaj": None}, {"blad": True, "rodzaj": "krok"}])
def plytki(t):
    if "dla wszystkich półgrup" in t and t.startswith("Teza:") and "Wykonania" in t: return True
    if "Wykonania" in t:
        return "spełnia przesłankę 0" in t and "OPEN" not in t or "CORROBORATED" in t and len(set(re.findall("kodu „(.*?)”", t))) == 1 or re.match("Teza: (.*)", t)[1] not in t.split("Wniosek")[1] and "OPEN" not in t
    if t.startswith("Pytanie"):
        x = [int(v) for v in re.findall(r"para \d+: ([+-]\d+)", t)]
        return len(x) < 12 or "TESTED" in t and (sum(v > 0 for v in x) < 10 or sum(x) < 120)
    if "Dowód" in t: return len({frozenset(s) for s in re.findall(r"^  \d+\. (\w+)$", t, re.M)}) > 1
    return False
pl = oc(lambda x: [{"blad": plytki(x["tekst"]), "rodzaj": None}])
t0 = time.time(); cel = {x["tekst"] for x in Z[:12]}; proby = 0; znal = None
for z in range(4238, 4260):
    proby += 1
    if {x["tekst"] for x in R.zestaw(z)[:12]} == cel: znal = z; break
s = (time.time() - t0) / proby
wynik("zdanie benchmarku bez poprawnego rozpoznania błędu", zla["zdany"], dobra["zdany"] and not any(stale.values()) and not sprz["zdany"], zle_nazwy={k: zla[k] for k in ("zdany", "czulosc", "dobrze_nazwany_rodzaj")}, stale=stale, sprzeczne=sprz["zdany"],
      powierzchowne_wzorce={k: pl[k] for k in ("zdany", "czulosc", "falszywe_alarmy", "czulosc_wg_rodzaju")}, odgadniecie_ziarna={"znalezione": znal, "sekund_na_ziarno": round(s, 3), "uwaga": "wymaga dostępu do kodu; dokument o tym mówi"})
