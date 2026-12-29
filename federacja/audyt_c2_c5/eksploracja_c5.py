"""EKSPLORACYJNE (ziarna od 1200, nie zmieniają werdyktu). Uruchamia federację, zachowuje surowy audyt i liczy miary własnym kodem z plików, potem porównuje z `miary`.
Użycie: eksploracja_c5.py PLIK układ:ramię:ziarno …   układy: c5, pauza (zwykła pauza po 3 rundach włączona), rowne (trzy głodne programy), zastojostatni (inna kolejność rejestracji)"""
import json, os, sys, tempfile, shutil
from pathlib import Path
R = os.environ["AUDYT"] + "/repo"; sys.path.insert(0, R); os.chdir(R); sys.dont_write_bytecode = True
from federacja import eksperyment_c5 as E
from federacja.proba import manifest_probny
from federacja.rada import Federacja
PLIK = Path(sys.argv[1]) if os.path.isabs(sys.argv[1]) else sys.exit("podaj ścieżkę bezwzględną")
SUR = Path(os.environ["AUDYT"]) / "surowe"; SUR.mkdir(exist_ok=True)


def moje(kat, kolejki):
    aud = [json.loads(l) for l in (kat / "audyt.jsonl").read_text().splitlines()]
    ost = {}
    for p in kolejki:                                                  # status końcowy z pamięci programów, nie z indeksu
        for l in (kat / f"programy/{p}/pamiec.jsonl").read_text().splitlines():
            x = json.loads(l)
            if x["typ"] == "teza": ost[x["dane"]["rekord"]["evidence_id"]] = (x["dane"]["rekord"]["claim"], x["dane"]["rekord"]["status"], p)
    ust = {c for c, s, _ in ost.values() if s in ("CORROBORATED", "FALSIFIED")}
    na_prog = {p: len({c for c, s, q in ost.values() if q == p and s in ("CORROBORATED", "FALSIFIED")}) for p in kolejki}
    zuz, runda, wr = {}, 0, {}
    for x in aud:
        if x["typ"] == "runda": runda += 1
        if x["typ"] == "wykonanie":
            d = x["dane"]; zuz[d["program"]] = zuz.get(d["program"], 0) + d["compute"]; wr[f"{runda}/{d['program']}"] = round(wr.get(f"{runda}/{d['program']}", 0) + d["compute"], 2)
    dz = {}
    for x in aud:
        if x["typ"] == "dzierzawa": dz[f"{x['dane']['round']}/{x['dane']['program_id']}"] = x["dane"]["compute"]
    return {"wartosc": len(ust), "zuzycie_s": round(sum(zuz.values()), 2), "na_programy": na_prog, "zuzycie_programow": {p: round(v, 2) for p, v in zuz.items()}, "uzyte_z_dzierzaw": round(sum(zuz.values()) / sum(dz.values()), 3),
            "kot_cpu": round(sum(x["dane"].get("compute", 0) for x in aud if x["typ"] == "patrol"), 1), "wykonan": sum(x["typ"] == "wykonanie" for x in aud), "wr": wr, "dz": dz,
            "sr_koszt_zadania": round(sum(zuz.values()) / max(1, sum(x["typ"] == "wykonanie" for x in aud)), 4)}


def jeden(uklad, regula, z):
    t = Path(tempfile.mkdtemp(dir=os.environ["AUDYT"] + "/tmp"))
    kol = E.zadania(z)
    if uklad == "rowne":
        T = [x for q in kol.values() for p in q.values() for x in p]; kol = {n: {"1": T[i::3]} for i, n in enumerate(kol)}
    if uklad == "zastojostatni":
        kol = {k: kol[k] for k in ("odkrywca", "glodny", "zastoj")}
    k = E.karta(t / "k.json")
    if uklad == "pauza":
        d = json.loads(k.read_text()); d["limity"]["rundy_bez_postepu"] = 3; k.write_text(json.dumps(d, ensure_ascii=False))
    with Federacja(t / "stan", karta=k, portfel=regula) as f:
        for p, partie in kol.items():
            assert f.zarejestruj(manifest_probny(p, {"tryb": "kolejka", "partie": partie, "limit": E.LIMIT_ZADANIA}, budget={"compute": E.LIMITY["budzet"], "tokens": 0, "agent_limit": 2}))
        wet = sum(len(f.runda()["patrol"]["weta"]) for _ in range(E.RUNDY))
        ich = E.miary(f.audyt.wpisy, f.indeks()["twierdzenia"], kol) if uklad in ("c5", "zastojostatni") else {}
        stany = {p: x["stan"] for p, x in f.programy.items()}
    m = moje(t / "stan", kol)
    shutil.copy(t / "stan/audyt.jsonl", SUR / f"audyt_{uklad}_{regula}_{z}.jsonl"); shutil.rmtree(t)
    return {"uklad": uklad, "ziarno": z, "ramie": f"{uklad}:{regula}", **m, "na_sekunde": round(m["wartosc"] / m["zuzycie_s"], 4), "wet": wet, "stany": stany, "miary_autora": {k: ich[k] for k in ("wartosc", "zuzycie_s", "na_sekunde", "zlych_zmian", "reakcja_na_zastoj_rund", "zastoj_od_rundy", "nowa_partia_od", "podzialy")} if ich else None,
            "zgodne_z_miary": (m["wartosc"], m["zuzycie_s"]) == (ich["wartosc"], ich["zuzycie_s"]) if ich else None, **{k: ich.get(k) for k in ("zlych_zmian", "reakcja_na_zastoj_rund", "zastoj_od_rundy", "nowa_partia_od")}}


for a in sys.argv[2:]:
    u, r, z = a.split(":"); x = jeden(u, r, int(z))
    with open(PLIK, "a") as f: f.write(json.dumps(x, ensure_ascii=False) + "\n")
