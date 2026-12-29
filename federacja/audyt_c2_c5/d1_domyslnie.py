"""Czy C2–C5 są domyślnie wyłączone: konstruktor, wiersz poleceń, środowisko produkcyjne, katalog wykonawców; i co mimo to działa domyślnie."""
import inspect
from wspolne import *
from federacja import brama, dopuszczenia, __main__ as M
from federacja.rada import Federacja, FederacjaZatrzymana
s = inspect.signature(Federacja.__init__).parameters
odm = {}
for kw in ({"portfel": "rowno"}, {"rownolegle": 2}, {"portfel": "wedlug_wynikow", "rownolegle": 1}, {"portfel": ""}, {"rownolegle": True}, {"rownolegle": 9}, {"rownolegle": 0}):
    for sr in ("produkcja", "piaskownica"):
        try:
            Federacja(katalog() / "stan", srodowisko=sr, **kw).zamknij(); odm[f"{kw} {sr}"] = "OTWARTA"
        except FederacjaZatrzymana:
            odm[f"{kw} {sr}"] = "odmowa"
z = zad(tezy=["xy=x ⇒ idempotentna"], zakresy=["S3"])
with Federacja(katalog() / "stan") as f:
    f.zarejestruj(manifest("pp", {"1": [{"op": "zlec", "arg": {"zadanie": zad("konstrukcje", tezy=["xy=x ⇒ idempotentna"])}}, {"op": "zlec", "arg": {"zadanie": z}}, {"op": "zlec_wiele", "arg": {"zadania": [z, z]}}]}))
    f.runda(); n = f.pamiec("pp").notatki["w1"]; prz = wpisy(f, "przydzial")
zrodlo = (REPO / "federacja/__main__.py").read_text()
wl = [k for k, v in odm.items() if v == "OTWARTA" and "produkcja" in k]
wynik("część C2–C5 włączona bez decyzji", wl or prz or s["portfel"].default is not None or s["rownolegle"].default != 1 or "konstrukcje" in brama.WYKONAWCY or "portfel" in zrodlo or "rownolegle" in zrodlo,
      "id" in n[1] and odm["{'portfel': 'rowno'} piaskownica"] == "OTWARTA", otwarcia=odm, wykonawcy=sorted(brama.WYKONAWCY), dopuszczenia=json.loads((REPO / "federacja/katalog/dopuszczenia.json").read_text()), kandydat=n[0], UWAGA_zlec_wiele_dziala_domyslnie=n[2])
