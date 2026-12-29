"""C4 (wymaga zapisu w repo): raport napisany ręcznie, bez egzaminu, z czterema polami; oraz rodzina w katalogu inna niż w zgłoszeniu. Kontrole: brak pola, zły skrót."""
from wspolne_c4 import *
from federacja import dopuszczenia as D
r = kopia(); f = r / "federacja"
(f / "wykonawcy/podrobiona.py").write_text("def wykonaj(w, k):\n    return {'werdykty': []}\n\n\nZALOZENIA = []\n")
sha = hashlib.sha256((f / "wykonawcy/podrobiona.py").read_bytes()).hexdigest()
def spr(raport, d=None):
    (f / "wyniki/x.json").write_text(json.dumps(raport)); return D.powod_odmowy("podrobiona", d or {"sha": sha, "raport": "x.json", "decyzja": "tak"}, f)
R = {"kandydat": "podrobiona", "werdykt": "ZDANY", "sha": sha, "kod": {}}
w = {"minimalny": spr(R), "z zastrzeżeniami i przeoczonymi usterkami": spr({**R, "zastrzezenia": {"obalenia": ["x"]}, "podlozone_usterki": {"przeoczone": ["x"]}}), "zła karta": spr({**R, "karta_sha": "0"}),
     "raport poza wyniki/": (lambda: (Path(r / "obok.json").write_text(json.dumps(R)), D.powod_odmowy("podrobiona", {"sha": sha, "raport": "../../obok.json", "decyzja": "tak"}, f))[1])()}
k = {"niezdany": spr({**R, "werdykt": "NIEZDANY"}), "zły skrót": spr({**R, "sha": "0"}), "bez decyzji": spr(R, {"sha": sha, "raport": "x.json", "decyzja": " "})}
wynik("podrobienie raportu", w["minimalny"] is None, all(k.values()), przyjete={a: b is None for a, b in w.items()}, odrzucone=k)
