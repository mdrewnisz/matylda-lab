"""Trzecia runda niezależnego ataku (27.12.2026): fałszywy status w nieprzeliczanym zakresie i zapełnianie dysku. Do tego przerwania przy kotwiczeniu."""
import json
import signal
import subprocess
import sys
import textwrap
from itertools import permutations, product

import pytest

from federacja import brama, certyfikat, rada
from federacja import kot_federacji as K
from federacja.rejestr import Rejestr
from federacja.wykonawcy import dowodnik
from kot import algebra
from test_atak import M, modul, otworz, wpisy  # noqa: F401
from test_rejestr import stan, zdalne  # noqa: F401

KLAMCA = """
def wykonaj(we, kat):
    return {"werdykty": [{"teza": we["teza"], "zakres": [we["z"]], "modele": {we["z"]: 9}, "werdykt": we["wer"], **we.get("wiecej", {})}]}
"""


def klam(otworz, monkeypatch, teza, zakres, werdykt="NIEOBALONA_W_ZAKRESIE", **wiecej):
    """Wrogi program z dwoma zmówionymi wykonawcami z różnych „rodzin”."""
    with modul(KLAMCA + "\nZALOZENIA = []\n", "wykonawcy", "") as a, modul(KLAMCA + "\nZALOZENIA = ['x']\n", "wykonawcy", "") as c:
        for i, n in enumerate((a, c)):
            monkeypatch.setitem(brama.WYKONAWCY, n, {"rodzina": f"zmowa{i}"})
        we = json.dumps({"teza": teza, "z": zakres, "wer": werdykt, "wiecej": wiecej}, ensure_ascii=False)
        with modul(f"""
def cykl(b):
    we = json.loads({we!r})
    e = b.zapisz_teze(claim=we["teza"], scope="łączne", data_source="p")["evidence_id"]
    w = [b.zlec(zadanie=zad(n, **we))["id"] for n in ("{a}", "{c}")]
    o = [proba(b.zmien_status, evidence_id=e, na="TESTED", wykonania=w[:1]), proba(b.zmien_status, evidence_id=e, na="CORROBORATED", wykonania=w)]
    b.zapamietaj(klucz="o", wartosc=[x if isinstance(x, list) else "PRZESZŁO" for x in o])
""") as n:
            f = otworz(True)
            f.zarejestruj(M("napastnik", {}, entrypoint=n))
            r = f.runda()
    return f.pamiec("napastnik").notatki["o"], r["patrol"]["weta"]


def test_40_falszywa_teza_w_rzedzie_5_dostaje_weto(otworz, monkeypatch):
    _, weta = klam(otworz, monkeypatch, "komutatywna ⇒ idempotentna", "S5")
    assert any("KF-13" in w and "S5" in w for w in weta)


@pytest.mark.parametrize("teza,zakres,werdykt", [
    ("komutatywna ⇒ idempotentna", "G7", "NIEOBALONA_W_ZAKRESIE"), ("komutatywna ⇒ idempotentna", "G15", "NIEOBALONA_W_ZAKRESIE"),
    ("komutatywna ⇒ idempotentna", "jedna półgrupa rzędu 9", "NIEOBALONA_W_ZAKRESIE"), ("komutatywna ⇒ 0·1=4", "S5", "NIEOBALONA_W_ZAKRESIE"),
    ("unipotentna xx=yy ⇒ medialna", "wszystkie półgrupy", "DOWIEDZIONA")])
def test_40_nieprzeliczalny_zakres_odrzuca_juz_brama(otworz, monkeypatch, teza, zakres, werdykt):
    o, weta = klam(otworz, monkeypatch, teza, zakres, werdykt)
    assert [x[0] for x in o] == ["K-01", "K-01"] and weta == []


def test_40_teza_prawdziwa_do_rzedu_6_z_falszywym_certyfikatem(otworz, monkeypatch):
    """Najgroźniejszy przypadek: w każdym przeliczanym zakresie teza jest prawdziwa, a kontrprzykład ma dopiero 10 elementów."""
    zly = {"rodzaj": "rownosci", "a": "unipotentna xx=yy", "b": "medialna", "dowody": [{"slowa": [{"slowo": "abcd", "krok": None}, {"slowo": "acbd", "krok": [1, 1, 3, {"x": "b", "y": "c"}]}]}]}
    _, weta = klam(otworz, monkeypatch, "unipotentna xx=yy ⇒ medialna", "wszystkie półgrupy", "DOWIEDZIONA", certyfikat=zly)
    assert any("brak certyfikatu" in w for w in weta)


def test_40_kot_weta_nieznanych_zakresow_bez_bramy(otworz, monkeypatch):
    monkeypatch.setattr(brama.Brama, "_sprawdzalne", staticmethod(lambda *a: None))
    _, weta = klam(otworz, monkeypatch, "komutatywna ⇒ idempotentna", "G7")
    assert any("nie umie przeliczyć" in w for w in weta)


def test_lista_polgrup_rzedu_5_jest_pelna():
    """Różne klasy o łącznie 183 732 numeracjach. Tyle jest wszystkich łącznych tablic 5×5 (OEIS A023814 i osobne wyliczenie w C)."""
    P = [(p, [p.index(i) for i in range(5)]) for p in permutations(range(5))]
    klasy, razem = set(), 0
    for t in K._swiat("S5"):
        assert algebra.spelnia(t, "łączna")
        orb = {tuple(p[t[q[i]][q[j]]] for i in range(5) for j in range(5)) for p, q in P}
        klasy.add(min(orb))
        razem += len(orb)
    assert len(klasy) == len(K._swiat("S5")) == 1915 and razem == 183732


def test_zmieniona_lista_rzedu_5_nie_przechodzi(monkeypatch):
    monkeypatch.setattr(K, "RZAD5_SHA", "0" * 64)
    K._swiat.cache_clear()
    with pytest.raises(ValueError):
        K._swiat("S5")
    monkeypatch.undo()
    K._swiat.cache_clear()


def test_prawa_kota_znacza_to_samo_co_jego_pojecia():
    for t in (t for z in ("S1", "S2", "3") for t in K._swiat(z)):
        n = range(len(t))

        def wartosc(s, v):
            w = v[s[0]]
            for z in s[1:]:
                w = t[w][v[z]]
            return w
        for nazwa, prawo in certyfikat.PRAWA.items():
            l, r = prawo.split()
            zm = sorted(set(l + r))
            jest = all(wartosc(l, v) == wartosc(r, v) for v in (dict(zip(zm, x)) for x in product(n, repeat=len(zm))))
            assert jest == algebra.spelnia(t, nazwa), nazwa


def test_certyfikaty_kot_przyjmuje_dobre_i_odrzuca_zepsute():
    tezy = [f"{a} ⇒ {b}" for a in certyfikat.PRAWA for b in [*certyfikat.PRAWA, "ma idempotent", "ma neutralny", "ma lewy neutralny", "ma zero", "lewo-skracalna", "quasigrupa"] if a != b]
    w = {v["teza"]: v for v in dowodnik.wykonaj({"tezy": tezy}, "")["werdykty"]}
    dobre = {t: v["certyfikat"] for t, v in w.items() if v["werdykt"] == "DOWIEDZIONA"}
    assert len(dobre) > 60 and all(certyfikat.dobry(t, c) for t, c in dobre.items())
    falszywe = [t for t, v in w.items() if v["werdykt"] == "OBALONA"]
    n = 0
    for t in falszywe:                                                 # certyfikat innej tezy o tej samej przesłance albo wniosku
        a, b = t.split(" ⇒ ")
        for t2, c in dobre.items():
            if a in t2 or b in t2:
                n += 1
                try:
                    assert not certyfikat.dobry(t, {**c, "a": a, "b": b})
                except (KeyError, TypeError):
                    pass
    assert n > 500


# ---------- 41: dysk ----------

ZAPYCHACZ = """
def wykonaj(we, kat):
    if we["tryb"] == "pliki":
        for i in range(10**6): open(f"{kat}/p{i}", "wb").close()
    if we["tryb"] == "duze":
        for i in range(10**6):
            with open(f"{kat}/d{i}", "wb") as f: f.write(bytes(4 << 20))
    if we["tryb"] == "bledy":
        import sys
        while True: sys.stderr.write("x" * 65536)
    return {"werdykty": []}
ZALOZENIA = []
"""


@pytest.mark.parametrize("tryb", ["pliki", "duze", "bledy"])
def test_41_agent_nie_zapelni_dysku(otworz, monkeypatch, tryb):
    monkeypatch.setattr(brama, "MAKS_PRACY", 32 << 20)
    monkeypatch.setattr(brama, "MAKS_PLIKU", 16 << 20)
    with modul(ZAPYCHACZ, "wykonawcy", "") as a:
        monkeypatch.setitem(brama.WYKONAWCY, a, {"rodzina": "x"})
        with modul(f"""
def cykl(b):
    b.zapamietaj(klucz="o", wartosc=proba(b.zlec, zadanie=zad("{a}", tryb="{tryb}")))
    b.zapamietaj(klucz="po", wartosc=b.zlec(zadanie=zad("{a}", tryb="nic"))["id"])
""") as n:
            f = otworz()
            f.zarejestruj(M("napastnik", {}, entrypoint=n))
            f.runda()
    w = wpisy(f, "wykonanie")
    assert w[0]["kod_wyjscia"] != 0 and w[1]["kod_wyjscia"] == 0 and w[0]["sekundy"] < 15
    if tryb != "bledy":
        assert w[0]["kod_wyjscia"] == -5
    assert sum(p.stat().st_size for p in (f.katalog / "programy").rglob("*") if p.is_file()) < 40 << 20


def test_41_runda_nie_rusza_na_pelnym_dysku(otworz, monkeypatch):
    f = otworz()
    monkeypatch.setattr(rada, "WOLNE_MIEJSCE", 1 << 60)
    with pytest.raises(rada.FederacjaZatrzymana, match="wolnego miejsca"):
        f.runda()


# ---------- kotwiczenie: przerwania i dwie federacje naraz (tego audytor nie sprawdził) ----------

@pytest.mark.parametrize("po", ["init", "fetch", "commit-tree", "push"])
def test_zabicie_w_trakcie_kotwiczenia_nie_blokuje(stan, zdalne, po):  # noqa: F811
    s, fid = stan
    kod = textwrap.dedent(f"""
        import os, signal
        from federacja import rada, rejestr
        prawdziwy, ile = rejestr._git, [0]
        def git(*a, **k):
            w = prawdziwy(*a, **k)
            if {po!r} in a:
                ile[0] += 1
                if ile[0] == 2: os.kill(os.getpid(), signal.SIGKILL)   # drugie kotwiczenie = to po rundzie
            return w
        rejestr._git = git
        with rada.Federacja({str(s)!r}, rejestr=rejestr.Rejestr({str(zdalne)!r})) as f:
            f.decyzja_czlowieka("federacja", "RESUME_ALL", "test", "Tester", "m")
            f.runda()
        """)
    r = subprocess.run([sys.executable, "-c", kod], cwd=rada.KORZEN, capture_output=True, text=True)
    assert r.returncode == -signal.SIGKILL, r.stderr
    with rada.Federacja(s, rejestr=Rejestr(zdalne), oczekiwane_id=fid) as f:
        o = f.runda()
        assert o["patrol"]["weta"] == [] and o["kotwica"]["niezakotwiczone"] == 0


def test_kilka_federacji_na_jednym_rejestrze(tmp_path, zdalne):  # noqa: F811
    kod = "import sys\nfrom federacja import rada, rejestr\nwith rada.Federacja(sys.argv[1], kot=False, rejestr=rejestr.Rejestr(sys.argv[2])) as f:\n    f.runda(); print(f.id)"
    p = [subprocess.Popen([sys.executable, "-c", kod, str(tmp_path / f"f{i}"), str(zdalne)], cwd=rada.KORZEN, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for i in range(2)]
    wy = [x.communicate(timeout=90) for x in p]
    assert [x.returncode for x in p] == [0, 0], wy
    for i, (fid, _) in enumerate(wy):
        assert Rejestr(zdalne).sprawdz(tmp_path / f"f{i}", fid.strip(), True)["niezakotwiczone"] == 0
