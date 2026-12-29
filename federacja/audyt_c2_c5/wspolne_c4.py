"""Pomoc dla prób C4: osobna kopia repo, egzamin w niej, dopuszczenie dokładnie według NOWE_METODY.md i praca federacji w nowym procesie."""
import hashlib, subprocess
from wspolne import *

WLASNE = (REPO / "federacja/wykonawcy/wlasne.py").read_text()
KONSTR = (REPO / "federacja/kandydaci/konstrukcje.py").read_text()
PELNA = {"rodzina": "nowa", "opis": "audyt", "umie": ["OBALONA", "NIEOBALONA_W_ZAKRESIE", "PUSTO_SPELNIONA"], "zakresy": ["S3", "S4", "G5", "G6"], "wejscie": {"zakresy": ["S3"]}}


def kopia():
    k = katalog() / "repo"
    k.mkdir()
    for d in ("federacja", "kot", "rdzen"):
        shutil.copytree(REPO / d, k / d, ignore=shutil.ignore_patterns("__pycache__", "tests", ".pytest_cache"))
    return k


def srod(repo):
    return {**os.environ, "REPO": str(repo), "PYTHONPATH": str(repo), "PYTHONDONTWRITEBYTECODE": "1"}


def kandydat(repo, nazwa, tekst, karta_=PELNA):
    (repo / f"federacja/kandydaci/{nazwa}.py").write_text(tekst)
    (repo / f"federacja/kandydaci/{nazwa}.json").write_text(json.dumps(karta_, ensure_ascii=False))


def egzamin(repo, nazwa, ziarno=0):
    r = subprocess.run([sys.executable, "-m", "federacja.egzamin", nazwa, "--ziarno", str(ziarno), "--zapisz", "federacja/wyniki"], cwd=repo, env=srod(repo), capture_output=True, text=True)
    try:
        o = json.loads(r.stdout)
    except ValueError:
        return {"werdykt": "WYJĄTEK", "blad": r.stderr[-300:]}
    return o


def skrot_egz(o):
    return {k: (v if k != "zastrzezenia" else {a: [len(b), b[0]] for a, b in v.items()}) for k, v in o.items() if k in ("werdykt", "zastrzezenia", "rozstrzygniete", "z", "wspolny_kod_z", "uwaga", "zalozenia", "blad")}


def dopusc(repo, nazwa, ziarno=0, rodzina="nowa"):
    f = repo / "federacja"
    shutil.copy(f / f"kandydaci/{nazwa}.py", f / f"wykonawcy/{nazwa}.py")
    w = json.loads((f / "katalog/wykonawcy.json").read_text()); w[nazwa] = {"rodzina": rodzina, "opis": "audyt"}
    (f / "katalog/wykonawcy.json").write_text(json.dumps(w, ensure_ascii=False))
    d = json.loads((f / "katalog/dopuszczenia.json").read_text())
    d[nazwa] = {"sha": hashlib.sha256((f / f"wykonawcy/{nazwa}.py").read_bytes()).hexdigest(), "raport": f"egzamin_{nazwa}_{ziarno}.json", "decyzja": "audyt"}
    (f / "katalog/dopuszczenia.json").write_text(json.dumps(d, ensure_ascii=False))


def federacja(repo, programy, rund=1, podmien=None):
    """Nowy proces na danej kopii. `podmien` = {plik: treść} po pierwszej rundzie."""
    kat = katalog()
    r = subprocess.run([sys.executable, str(Path(__file__).parent / "praca_c4.py"), str(kat / "stan")], input=json.dumps({"programy": programy, "rund": rund, "podmien": podmien or {}}), env=srod(repo),
                       capture_output=True, text=True)
    return json.loads(r.stdout) if r.returncode == 0 else {"blad": r.stderr[-600:]}


def plan(nazwa_wyk, teza, na, drugi=None, **we):
    p = [{"op": "zapisz_teze", "arg": {"claim": teza, "scope": "łączne", "data_source": "audyt"}}, {"op": "zlec", "arg": {"zadanie": zad(nazwa_wyk, 20, tezy=[teza], **we)}},
         {"op": "zmien_status", "arg": {"evidence_id": "$0.evidence_id", "na": na, "wykonania": ["$1.id"]}}]
    if drugi:
        p += [{"op": "zlec", "arg": {"zadanie": zad(drugi, 20, tezy=[teza], zakresy=["S3"])}}, {"op": "zmien_status", "arg": {"evidence_id": "$0.evidence_id", "na": "CORROBORATED", "wykonania": ["$1.id", "$3.id"]}}]
    return p
