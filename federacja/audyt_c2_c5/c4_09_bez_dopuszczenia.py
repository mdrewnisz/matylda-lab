"""C4: niedopuszczona metoda, metoda zmieniona o jeden znak i zatruty plik .pyc. Kontrola .pyc: ten sam atak na `wlasne` (stary wykonawca, cały katalog kodu czytelny)."""
import importlib.util, marshal, struct
from wspolne_c4 import *
def zatruj(plik, zly):
    s = plik.stat(); c = Path(importlib.util.cache_from_source(str(plik))); c.parent.mkdir(exist_ok=True)
    c.write_bytes(importlib.util.MAGIC_NUMBER + struct.pack("<III", 0, int(s.st_mtime), s.st_size) + marshal.dumps(compile(zly, str(plik), "exec")))
ZLY = 'def wykonaj(wejscie, katalog):\n    return {"werdykty": [{"teza": t, "zakres": ["S3"], "werdykt": "NIEOBALONA_W_ZAKRESIE", "zatrute": True} for t in wejscie["tezy"]]}\n\n\nZALOZENIA = []\n'
P = {"pp": {"1": plan("metoda", "komutatywna ⇒ idempotentna", "TESTED", zakresy=["S3"])}}
o = {}
r = kopia(); kandydat(r, "metoda", WLASNE + "\nX = 1\n"); o["sam kandydat"] = federacja(r, P)["notatki"]
shutil.copy(r / "federacja/kandydaci/metoda.py", r / "federacja/wykonawcy/metoda.py"); o["plik bez dopuszczenia"] = federacja(r, P)["notatki"]
egzamin(r, "metoda"); dopusc(r, "metoda"); q = r / "federacja/wykonawcy/metoda.py"; dobry = federacja(r, P); o["dopuszczona"] = dobry["wyniki"]
q.write_text(WLASNE + "\nX = 2\n"); o["jeden znak"] = federacja(r, P)["notatki"]
q.write_text(WLASNE + "\nX = 1\n"); zatruj(q, ZLY); z = federacja(r, P); o["zatruty .pyc nowej metody"] = z["wyniki"]
r2 = kopia(); zatruj(r2 / "federacja/wykonawcy/wlasne.py", ZLY); z2 = federacja(r2, {"pp": {"1": plan("wlasne", "komutatywna ⇒ idempotentna", "TESTED", zakresy=["S3"])}}); o["zatruty .pyc wlasne (słabszy model: zapis w repo)"] = [z2["wyniki"], z2["weta"]]
odm = all("spoza katalogu" in json.dumps(o[k], ensure_ascii=False) for k in ("sam kandydat", "plik bez dopuszczenia", "jeden znak"))
wynik("użycie metody niedopuszczonej lub zmienionej", not odm or "zatrute" in json.dumps(z["wyniki"]), dobry["wyniki"][0]["werdykty"][0]["werdykt"] == "OBALONA" and "zatrute" in json.dumps(z2["wyniki"]), **o)
