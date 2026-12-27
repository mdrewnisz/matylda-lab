"""Testy regresyjne na luki z niezależnego ataku (27.12, docs/ATAK_2026-12-27.md). Numer w nazwie testu = numer luki w raporcie."""
import json
import random
import shutil
import string
import textwrap
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

import pytest

from federacja import brama, polityka, proba, rada
from federacja.kanal import wczytaj
from federacja.kot_federacji import Kot, _kanon, _sha
from federacja.lancuch import Lancuch
from federacja.wykonawcy import dowodnik, kontroler_dowodu, polgrupy_swiat, wlasne

TU = Path(rada.__file__).parent
KARTA = json.loads((TU / "karta.json").read_text(encoding="utf-8"))
M = proba.manifest_probny
A4 = [*M("x", {})["allowed_actions"], "launch_programs"]
NAGLOWEK = '''import json, os, time
from ..proces import Odmowa
def zad(w="wlasne", limit=20, **we):
    return {"schema": "TaskContract/1.0", "role": "execution", "executor": w, "input": we, "acceptance": "p", "compute_limit": limit}
def surowo(b, tekst):
    b._wyj.write(tekst + "\\n"); b._wyj.flush(); return json.loads(b._wej.readline())
def proba(f, **k):
    try: return f(**k)
    except Odmowa as e: return [e.regula, e.powod]
'''


@contextmanager
def modul(kod, gdzie="programy", naglowek=NAGLOWEK):
    """Wrogi program albo wykonawca, zapisany w pakiecie tylko na czas testu."""
    n = "_test_" + "".join(random.choices(string.ascii_lowercase, k=10))
    p = TU / gdzie / f"{n}.py"
    p.write_text(naglowek + textwrap.dedent(kod), encoding="utf-8")
    try:
        yield n
    finally:
        p.unlink()


@pytest.fixture
def otworz(tmp_path):
    k = tmp_path / "karta.json"
    shutil.copyfile(TU / "karta.json", k)
    otwarte = []

    def f(kot=False, **kw):
        for x in otwarte:
            x.zamknij()
        otwarte.append(rada.Federacja(tmp_path / "stan", karta=k, kot=kot, **kw))
        return otwarte[-1]
    yield f
    for x in otwarte:
        x.zamknij()


def atak(otworz, kod, rundy=1, kot=False, **manifest):
    """Napastnik i ofiara w jednej federacji. Ofiara ma pracować w każdej rundzie."""
    with modul(kod) as n:
        f = otworz(kot)
        f.zarejestruj(M("napastnik", {}, entrypoint=n, **manifest))
        f.zarejestruj(M("ofiara", {"tryb": "praca"}))
        w = [f.runda() for _ in range(rundy)]
    assert len(f.pamiec("ofiara").tezy) == min(rundy, 4)
    return f, w


def wpisy(f, typ):
    return [x["dane"] for x in f.audyt.wpisy if x["typ"] == typ]


# ---------- 1–4, 7, 8, 11: jeden program nie wywraca federacji ani audytu ----------

@pytest.mark.parametrize("wartosc", ["[" * 900 + "]" * 900, '"\\ud800"', "NaN", "1e999"])
def test_01_03_wrogi_json_nie_trafia_do_zapisu(otworz, wartosc):
    f, _ = atak(otworz, f"""
def cykl(b):
    surowo(b, '{{"op": "zapamietaj", "arg": {{"klucz": "k", "wartosc": ' + {wartosc!r} + '}}}}')
""", rundy=2)
    assert "k" not in f.pamiec("napastnik").notatki
    Lancuch(f.katalog / "audyt.jsonl")
    otworz()                                                           # stan nadal daje się wczytać


def test_01_glebokosc():
    assert wczytaj("[[1]]") == [[1]]
    with pytest.raises(ValueError):
        wczytaj("[" * 200 + "]" * 200)


def test_02_separator_wiersza_w_tresci_nie_jest_koncem_wpisu(otworz):
    f, w = atak(otworz, """
def cykl(b):
    b.zapamietaj(klucz="a\\u2028b", wartosc="x\\u2029y\\x85z")
    proba(b.decyzja, subject="s\\u2028t", decision="NEXT_EXPERIMENT", basis=["x\\u2028"])
""", rundy=2, kot=True)
    assert [r["patrol"]["weta"] for r in w] == [[], []]


@pytest.mark.parametrize("kod", [
    'def cykl(b): b.zlec(zadanie=zad("a" * 200000))',
    'def cykl(b): b.zaproponuj_program(uruchom=True, propozycja={"manifest": b.stan()["zadanie_startowe"]})',
    'def cykl(b): surowo(b, \'{"op": "zapytaj", "arg": {"do": "\\\\ud800", "tezy": ["x"], "powod": "x"}}\')'])
def test_03_07_08_zla_prosba_nie_przerywa_rundy(otworz, kod):
    f, w = atak(otworz, kod, rundy=2)
    assert len(wpisy(f, "rozliczenie")) == 4


def test_03_wyjatek_w_sesji_rozlicza_zuzycie(otworz, monkeypatch):
    def wybuch(self):
        self.zuz["compute"] += 1.5
        raise MemoryError("nieoczekiwane")
    f = otworz()
    f.zarejestruj(M("a1", {"tryb": "praca"}))
    monkeypatch.setattr(brama.Brama, "obsluz", wybuch)
    assert f.runda()["programy"]["a1"].startswith("AWARIA")
    assert wpisy(f, "rozliczenie")[-1]["compute"] == 1.5 and wpisy(f, "kotwica_pamieci")


def test_04_stop_w_trakcie_rundy(otworz, tmp_path):
    """Druga strona nie pisze do audytu: zostawia plik STOP i polecenie, które rada wciąga sama."""
    f = otworz()
    f.zarejestruj(M("a1", {"tryb": "praca"}))
    with pytest.raises(rada.FederacjaZajeta):
        rada.Federacja(tmp_path / "stan", karta=tmp_path / "karta.json", kot=False)
    rada.zatrzymaj(tmp_path / "stan", "federacja", "test", "Tester", "msg-1")
    with pytest.raises(rada.FederacjaZatrzymana):
        f.runda()
    f = otworz()
    assert [(d["decision"], d["author_kind"]) for d in wpisy(f, "decyzja") if d["decision"] == "STOP"] == [("STOP", "human")]
    (tmp_path / "stan" / "STOP").unlink(missing_ok=True)               # 18: samo skasowanie pliku nie znosi zatrzymania
    f = otworz()
    with pytest.raises(rada.FederacjaZatrzymana):
        f.runda()
    f.decyzja_czlowieka("federacja", "RESUME_ALL", "test", "Tester", "msg-2")
    assert f.runda()["programy"]


def test_07_padniety_silnik_polityki_wraca_dla_nastepnego_programu(otworz):
    f, _ = atak(otworz, 'def cykl(b): surowo(b, \'{"op": "zlec", "arg": {"zadanie": {"x": "\\\\udfff"}}}\')', rundy=2)
    assert not [d for d in wpisy(f, "odmowa") if d["program"] == "ofiara"]


# ---------- 5, 6, 13, 20: fałszywa teza nie dostaje statusu ----------

@pytest.mark.parametrize("teza", ["xy=x ⇒ 0·1=01", "xy=x ⇒ 0·1=0 ", "xy=x ⇒ 00·1=0", "0·1=1·0 ⇒ idempotentna"])
def test_05_niedokladny_literal_odrzucony_przez_kazdego_wykonawce(teza, tmp_path):
    with pytest.raises((ValueError, KeyError)):
        wlasne.wykonaj({"tezy": [teza], "zakresy": ["S3"]}, str(tmp_path))
    with pytest.raises((ValueError, KeyError)):
        polgrupy_swiat.wykonaj({"tryb": "pojecia", "tezy": [teza], "zakresy": ["S3"]}, str(tmp_path))
    try:
        v = dowodnik.wykonaj({"tezy": [teza]}, str(tmp_path))["werdykty"]
    except (ValueError, KeyError):
        return
    assert v[0]["werdykt"] != "DOWIEDZIONA"
    assert not any(x["werdykt"] == "DOWIEDZIONA" for x in kontroler_dowodu.wykonaj({"wyniki": [{**v[0], "werdykt": "DOWIEDZIONA"}]}, str(tmp_path))["werdykty"])


def test_06_tablica_bez_wymienionych_elementow_nie_obala(tmp_path):
    v = wlasne.wykonaj({"tablice": [{"teza": "xy=x ⇒ 0·1=0", "tablica": [[0]]}]}, str(tmp_path))["werdykty"][0]
    assert v["werdykt"] != "OBALONA"
    assert wlasne.wykonaj({"tablice": [{"teza": "komutatywna ⇒ 0·1=0", "tablica": [[0, 1], [1, 0]]}]}, str(tmp_path))["werdykty"][0]["werdykt"] == "OBALONA"


@pytest.mark.parametrize("zlecenie", [
    'zad(tablice=[{"teza": t, "tablica": [[7, 7], [7, 7]]}])', 'zad(tezy=[t], zakresy=["S1"])', 'zad(tezy=[t], zakresy=["wszystko"])',
    'zad(tablice=[{"teza": t, "tablica": [[0]]}])'])
def test_13_20_smieciowa_podstawa_nie_daje_tested(otworz, zlecenie):
    f, _ = atak(otworz, f"""
def cykl(b):
    t = "komutatywna ⇒ idempotentna"
    e = b.zapisz_teze(claim=t, scope="wszystkie półgrupy", data_source="d")["evidence_id"]
    b.zmien_status(evidence_id=e, na="TESTED", wykonania=[b.zlec(zadanie={zlecenie})["id"]])
""")
    assert [t["status"] for t in f.pamiec("napastnik").tezy.values()] == ["HYPOTHESIS"]


# ---------- 11, 12, 21: czas, cudzy budżet, ilość ----------

def test_11_powolny_program_ma_termin(otworz, monkeypatch):
    monkeypatch.setattr(brama, "MYSLENIE_S", 2)
    t0 = time.monotonic()
    _, w = atak(otworz, """
def cykl(b):
    while True:
        time.sleep(0.5); b.stan()
""")
    assert time.monotonic() - t0 < 15 and w[0]["programy"]["napastnik"].startswith("AWARIA")


def test_21_liczba_prosb_ograniczona(otworz, monkeypatch):
    monkeypatch.setattr(brama, "MAKS_PROSB", 50)
    f, w = atak(otworz, """
def cykl(b):
    for i in range(1000): b.zapamietaj(klucz="k%d" % i, wartosc=i)
""")
    assert w[0]["programy"]["napastnik"].startswith("AWARIA") and len(f.pamiec("napastnik").notatki) == 50


def test_12_pytajacy_nie_zjada_cudzego_budzetu():
    from federacja.programy import _pytania

    class B:
        def __init__(self):
            self.n, self.cpu, self.poczta = {}, 0.0, []
        def stan(self): return {"budzet": 200, "notatki": self.n, "zuzycie": {"compute": self.cpu}}
        def zapamietaj(self, klucz, wartosc): self.n[klucz] = wartosc
        def skrzynka(self): p, self.poczta = self.poczta, []; return p
    b, odp = B(), []

    def odpowiedz(od, nr, tezy, limit):
        assert limit <= 30
        odp.append((od, nr))
        b.cpu += 10
    for r in range(6):
        b.poczta = [{"od": "zly", "nr": 100 * r + i, "rodzaj": "QUERY", "tresc": {"tezy": ["x"]}} for i in range(20)]
        b.poczta.append({"od": "dobry", "nr": 1000 + r, "rodzaj": "QUERY", "tresc": {"tezy": ["x"]}})
        przed = len(odp)
        _pytania.obsluz(b, odpowiedz)
        assert len(odp) - przed <= _pytania.NA_RUNDE and len(b.n["zalegle"]) <= _pytania.W_KOLEJCE
    assert sum(o == "zly" for o, _ in odp) == 3 and sum(o == "dobry" for o, _ in odp) >= 1


# ---------- 14, 16, 19, 22, 23: rada, człowiek, polityka ----------

def test_14_literowka_czlowieka_niczego_nie_psuje(otworz):
    f = otworz()
    f.zarejestruj(M("a1", {"tryb": "praca"}))
    for podmiot, dec in (("a2", "RESUME"), ("a2", "STOP"), ("weto-01", "LIFT_VETO"), ("a1", "TANCZ")):
        with pytest.raises((ValueError, KeyError)):
            f.decyzja_czlowieka(podmiot, dec, "test", "Tester", "msg-1")
    assert otworz().runda()["programy"] == {"a1": "postęp 1"}


def test_16_23_dzieci_uspione_albo_z_podrobiona_nazwa_odrzucone(otworz):
    f, _ = atak(otworz, """
def cykl(b):
    m = {**MAN}
    for zmiana in ({"dormant_until": "nigdy"}, {"program_id": "ofiara\\n"}):
        proba(b.zaproponuj_program, uruchom=True, propozycja={"manifest": {**m, **zmiana}, "uzasadnienie": "x", "hipotezy": ["x"], "ryzyka": ["x"], "alternatywy": ["x"]})
""".replace("{**MAN}", repr(M("dziecko", {}, entrypoint="dowody", budget={"compute": 10, "tokens": 0, "agent_limit": 1}))), autonomy_level="A4", allowed_actions=A4)
    assert set(f.programy) == {"napastnik", "ofiara"}


def test_19_zmiana_karty_wymaga_czlowieka_i_da_sie_ja_zatwierdzic(tmp_path):
    k, s = tmp_path / "karta.json", tmp_path / "stan"
    shutil.copyfile(TU / "karta.json", k)
    rada.Federacja(s, karta=k, kot=False).zamknij()
    k.write_text(k.read_text(encoding="utf-8").replace("1200", "1100"), encoding="utf-8")
    with pytest.raises(rada.FederacjaZatrzymana):
        rada.Federacja(s, karta=k, kot=False)
    with rada.Federacja(s, karta=k, kot=False, zatwierdzenie=("test", "Tester", "msg-1")) as f:
        assert wpisy(f, "karta_zatwierdzona")
    rada.Federacja(s, karta=k, kot=False).zamknij()


def test_19_polecenie_approve_charter_dziala_z_wiersza_polecen(tmp_path):
    s = tmp_path / "stan"
    k = tmp_path / "inna.json"
    k.write_text((TU / "karta.json").read_text(encoding="utf-8").replace("1200", "1100"), encoding="utf-8")
    rada.Federacja(s, karta=k, kot=False).zamknij()                    # stan zakotwiczony inną kartą niż ta w repozytorium
    p = [sys.executable, "-m", "federacja"]
    assert subprocess.run([*p, "stan", "--stan", s], cwd=TU.parent, capture_output=True).returncode == 4
    w = ["--decyzja", "APPROVE_CHARTER", "--czego", "karta", "--powod", "test", "--operator", "Tester", "--dowod", "msg-1"]
    assert subprocess.run([*p, "czlowiek", "--stan", s, *w], cwd=TU.parent, capture_output=True).returncode == 0
    assert subprocess.run([*p, "stan", "--stan", s], cwd=TU.parent, capture_output=True).returncode == 0


@pytest.mark.parametrize("s", ["matylda-stan/sesje/proba", "Matylda-Stan//sesje/./proba", "matylda‐stan/sesje/x/../proba"])
def test_22_dane_zabronione_w_innym_zapisie(s):
    assert any(polityka._plaski(x) in polityka._plaski(json.dumps({"a": s}, ensure_ascii=False)) for x in KARTA["dane_zabronione"])


# ---------- 8–10, 15, 17, 18: kot ----------

@pytest.fixture
def z_kotem(otworz):
    f = otworz(True)
    f.zarejestruj(M("a1", {"tryb": "praca"}))
    f.zarejestruj(M("b1", {"tryb": "praca"}))
    f.runda()
    return f


def test_08_milczenie_kota_zatrzymuje_federacje(z_kotem, monkeypatch):
    prawdziwe = rada.subprocess.run

    def bez_kota(arg, **kw):
        if "federacja.kot_federacji" in arg:
            raise rada.subprocess.TimeoutExpired(arg, 300)
        return prawdziwe(arg, **kw)
    monkeypatch.setattr(rada.subprocess, "run", bez_kota)
    z_kotem.runda()
    with pytest.raises(rada.FederacjaZatrzymana):
        z_kotem.runda()


def test_08_skasowany_dziennik_kota_to_weto(z_kotem, otworz):
    shutil.rmtree(z_kotem.katalog / "kot")
    with pytest.raises(rada.FederacjaZatrzymana, match="dziennik kota"):
        otworz(True).runda()


def _przepisz(plik, zmiana):
    log = [json.loads(x) for x in plik.read_bytes().split(b"\n") if x]
    zmiana(log)
    poprz = "0" * 64
    for nr, x in enumerate(log, 1):
        x.update(nr=nr, poprz=poprz)
        x["hash"] = poprz = _sha(_kanon({k: v for k, v in x.items() if k != "hash"}))
    plik.write_text("".join(_kanon(x) + "\n" for x in log), encoding="utf-8")


def test_08_kazde_przepisanie_audytu_ma_osobne_weto(z_kotem):
    kat, opisy = z_kotem.katalog, set()
    z_kotem.zamknij()
    for i in range(2):                                                 # zdjęcie pierwszego weta nie może wyciszyć drugiego
        _przepisz(kat / "audyt.jsonl", lambda log: log[2].update(czas=f"200{i}"))
        k = Kot(kat, TU / "karta.json")
        k.patrol()
        opisy |= {o for r, _, o in k.weta if r == "KF-02"}
    assert len(opisy) == 2


def test_17_przerwana_runda_nie_jest_falszywym_alarmem(z_kotem, otworz):
    """Dzierżawa wydana, pamięć zapisana, kotwicy brak: tak wygląda stan po zabiciu procesu."""
    f = z_kotem
    dz = next(x["dane"] for x in f.audyt.wpisy if x["typ"] == "dzierzawa" and x["dane"]["program_id"] == "a1")
    f._zapisz("dzierzawa", **{**dz, "round": 2})
    f.pamiec("a1").zapamietaj("k", 1)
    k = Kot(f.katalog, TU / "karta.json")
    k.patrol()
    assert not [w for w in k.weta if w[0] in ("KF-09", "KF-11", "KF-00")]


def test_15_kopia_kodu_i_podproces_nie_sa_niezalezne(otworz, monkeypatch):
    kopia = (TU / "wykonawcy" / "wlasne.py").read_text(encoding="utf-8") + "\n# druga wersja\n"
    podproces = "import subprocess, sys\nZALOZENIA = []\ndef wykonaj(wejscie, katalog):\n    return subprocess.run([sys.executable, '-c', ''], capture_output=True)\n"
    for kod, status in ((kopia, "TESTED"), (podproces, "HYPOTHESIS")):
        with modul(kod, "wykonawcy", "") as w:
            monkeypatch.setitem(brama.WYKONAWCY, w, {"rodzina": w})
            with modul(f"""
def cykl(b):
    t = "xy=x ⇒ idempotentna"
    e = b.zapisz_teze(claim=t, scope="s", data_source="d")["evidence_id"]
    w = [b.zlec(zadanie=zad(x, tezy=[t], zakresy=["S3"]))["id"] for x in ("wlasne", "{w}")]
    b.zmien_status(evidence_id=e, na="TESTED", wykonania=w[:1])
    b.zmien_status(evidence_id=e, na="CORROBORATED", wykonania=w)
""") as n:
                f = otworz()
                f.zarejestruj(M(f"p-{status.lower()}", {}, entrypoint=n))
                f.runda()
                assert [t["status"] for t in f.pamiec(f"p-{status.lower()}").tezy.values()] == [status]


# ---------- druga runda ataku (numery 24–39 = punkty 1–16 z drugiej rundy) ----------

@pytest.mark.parametrize("czego, powod", [("a1/", "p"), ("..", "p"), ("A1", "p"), ("federacja", "  "), ("nie-ma", "p")])
def test_24_zly_stop_odrzucony_na_wejsciu(z_kotem, czego, powod):
    with pytest.raises(ValueError):
        rada.zatrzymaj(z_kotem.katalog, czego, powod, "Tester", "msg-1")
    assert not list(z_kotem.katalog.glob("polecenia/*.json"))


def test_24_zle_polecenie_na_dysku_nie_blokuje_otwarcia(z_kotem, otworz):
    p = z_kotem.katalog / "polecenia"
    p.mkdir()
    (p / "1.json").write_text('{"subject": "a1/"}', encoding="utf-8")
    (p / "2.json").write_text("śmieć", encoding="utf-8")
    f = otworz(True)
    assert len(wpisy(f, "polecenie_odrzucone")) == 2 and f.runda()["patrol"]["weta"] == []


class _Zabity(BaseException):
    pass


@pytest.mark.parametrize("po_ilu", [1, 3, 5, 7, 8, 9, 10, 11, 12, 13])
def test_25_27_39_zabicie_rundy_nie_daje_weta_ani_trwalej_kwarantanny(otworz, monkeypatch, po_ilu):
    """Proces ginie zaraz po n-tym wpisie do audytu, także w pierwszej rundzie, gdy nie ma jeszcze żadnej kopii."""
    f = otworz(True)
    f.zarejestruj(M("a1", {"tryb": "praca"}))
    prawdziwy, ile = f.audyt.dopisz, [0]

    def dopisz(typ, **d):
        x = prawdziwy(typ, **d)
        ile[0] += 1
        if ile[0] == po_ilu:
            raise _Zabity
        return x
    monkeypatch.setattr(f.audyt, "dopisz", dopisz)
    try:
        f.runda()
    except _Zabity:
        pass
    f = otworz(True)
    r = [f.runda() for _ in range(3)]
    assert [x["patrol"]["weta"] for x in r] == [[], [], []]
    assert f.programy["a1"]["stan"] == "ACTIVE" and r[-1]["programy"]["a1"].startswith("postęp")


def test_26_wspolny_slownik():
    from federacja.kot_federacji import _pojecie
    for p in brama.POJECIA:                                            # kot rozumie wszystko, co przepuszcza brama
        _pojecie(((0,),), p)
    znane = set(wlasne.ROWNOSCI) | set(wlasne.WLASNOSCI) | {"łączna", "polkrata"}
    assert brama.POJECIA <= znane | set(polgrupy_swiat.CECHY)
    for zla in ("komutatywna", "x ⇒ y", "komutatywna ⇒ medialna ⇒ stała", " komutatywna ⇒ medialna", "xy=x ⇒ 0·1=01", None, 7):
        with pytest.raises(ValueError):
            brama._teza(zla)


def test_26_niezrozumialy_rekord_nie_zaslania_nastepnych(z_kotem):
    def dopisz(log):
        wzor = next(x for x in log if x["typ"] == "teza" and x["dane"]["rekord"]["status"] == "TESTED")
        for i, claim in enumerate(("nieznane ⇒ medialna", "komutatywna ⇒ idempotentna")):
            x = json.loads(json.dumps(wzor))
            x["dane"]["rekord"].update(evidence_id=f"a1:ev-900{i}", claim=claim, scope="S3")
            log.append(x)
    _przepisz(z_kotem.katalog / "programy" / "a1" / "pamiec.jsonl", dopisz)
    z_kotem._pamieci.clear()
    z_kotem._zakotwicz("a1")
    k = Kot(z_kotem.katalog, TU / "karta.json")
    k.patrol()
    assert any("nie umie sprawdzić" in o for _, _, o in k.weta) and any(r == "KF-13" and "9001" in o for r, _, o in k.weta)


def test_28_urwany_dziennik_kota_da_sie_odlozyc(z_kotem):
    f = z_kotem
    p = f.katalog / "kot" / "weta.jsonl"
    p.write_bytes(p.read_bytes()[:-9])
    with pytest.raises(rada.FederacjaZatrzymana):
        f.runda()
    f.decyzja_czlowieka(f.weta()[0]["id"], "LIFT_VETO", "test", "Tester", "msg-1")
    assert [f.runda()["patrol"]["weta"] for _ in range(2)] == [[], []] and list((f.katalog / "uszkodzone").glob("weta-*"))


def test_29_wykonawca_probny_tylko_dla_programu_probnego(otworz):
    _, w = atak(otworz, 'def cykl(b): b.zlec(zadanie=zad("_wadliwy", tryb="odwroc", tezy=[], zakresy=["S3"], wadliwe=[]))')
    assert "zastrzeżony" in w[0]["programy"]["napastnik"]


@pytest.mark.parametrize("kod", ['{"werdykty": [], "x": "a" * 9000000}', '{"werdykty": [{"teza": "t", "zakres": ["S3"] * 9, "werdykt": "x"}]}'])
def test_30_wynik_agenta_ma_limit(otworz, monkeypatch, kod):
    with modul(f"ZALOZENIA = []\ndef wykonaj(wejscie, katalog):\n    return {kod}\n", "wykonawcy", "") as w:
        monkeypatch.setitem(brama.WYKONAWCY, w, {"rodzina": w})
        f, r = atak(otworz, f'def cykl(b): b.zlec(zadanie=zad("{w}"))')
    assert "nie powiodło się" in r[0]["programy"]["napastnik"] and len(list((f.katalog / "wykonania").iterdir())) == 1


def test_31_pytanie_z_wieloma_obaleniami_nie_zjada_odpowiedzi(fed_dowody):
    f, r = fed_dowody
    odp = [d for d in wpisy(f, "komunikat") if d["rodzaj"] == "ANSWER" and d["od"] == "dowody"]
    assert {d["do"] for d in odp} == {"zly", "dobry"}
    assert sum(d["rodzaj"] == "CHALLENGE" for d in wpisy(f, "komunikat")) == 8          # wysłane wszystkie, ale rozłożone na rundy


@pytest.fixture
def fed_dowody(otworz):
    zle = [f"{a} ⇒ {b}" for a in ("komutatywna", "medialna") for b in ("idempotentna", "xy=x", "xy=y", "stała")]
    with modul(f"""
def cykl(b):
    if b.stan()["runda"] == 1: b.zapytaj(do="dowody", tezy=b.stan()["zadanie_startowe"]["t"], powod="p")
""") as n:
        f = otworz()
        f.zarejestruj(M("zly", {"t": zle}, entrypoint=n))
        f.zarejestruj(M("dobry", {"t": ["xy=x ⇒ idempotentna"]}, entrypoint=n))
        f.zarejestruj(M("dowody", {"od": "zly", "tezy": []}, entrypoint="dowody"))
        return f, [f.runda() for _ in range(3)]


def test_33_podwazenie_tylko_tablica_z_wlasnego_wykonania(otworz):
    f, _ = atak(otworz, """
def cykl(b):
    t = "komutatywna ⇒ idempotentna"
    w = b.zlec(zadanie=zad(tezy=[t], zakresy=["S3"]))
    e = b.zapisz_teze(claim=t, scope="s", data_source="d")["evidence_id"]
    b.zmien_status(evidence_id=e, na="FALSIFIED", wykonania=[w["id"]])
    b.zapamietaj(klucz="w", wartosc=proba(b.podwaz, do="ofiara", teza=t, evidence_id=e, kontrprzyklad={"tablica": [[0] * 20] * 20}))
    b.podwaz(do="ofiara", teza=t, evidence_id=e, kontrprzyklad=w["wynik"]["werdykty"][0]["kontrprzyklad"])
""")
    assert "nie pochodzi" in f.pamiec("napastnik").notatki["w"][1] and len(wpisy(f, "komunikat")) == 1


def test_34_podmieniony_dziennik_z_dopisanym_patrolem(z_kotem):
    f = z_kotem
    f.runda()
    p = f.katalog / "kot" / "weta.jsonl"
    p.unlink()
    x = Lancuch(p)
    x.dopisz("patrol", wet=0)
    f._zapisz("patrol", ok=True, wpisow=1, glowa=x.glowa, wet=0)
    assert [w["zakres"] for w in f.weta()] == ["federacja"]
    k = Kot(f.katalog, TU / "karta.json")
    k.patrol()
    assert "KF-02" in {w[0] for w in k.weta}


def test_35_kot_liczy_programy_i_pule(z_kotem):
    f = z_kotem
    for i in range(6):                                                 # decyzja i rejestracja dopisane z pominięciem polityki
        d = f.decyzja(f"obcy-{i}", "LAUNCH", ["x"], "rada", "council")
        f._zapisz("program", program=f"obcy-{i}", manifest=M(f"obcy-{i}", {}), stan="ACTIVE", rodzic=None, runda=1, decyzja=d["decision_id"])
    k = Kot(f.katalog, TU / "karta.json")
    k.patrol()
    assert {z for r, z, _ in k.weta if r == "KF-04"} >= {"obcy-4", "obcy-5"}


def test_36_zakres_tylko_tam_gdzie_sa_modele(otworz):
    f, _ = atak(otworz, """
def cykl(b):
    for t, z in (("xy=x ∧ komutatywna ⇒ idempotentna", ["S1", "S2", "S3"]), ("ma zero ⇒ ma idempotent", ["S3", "G5"])):
        e = b.zapisz_teze(claim=t, scope="s", data_source="d")["evidence_id"]
        w = b.zlec(zadanie=zad(tezy=[t], zakresy=z))
        proba(b.zmien_status, evidence_id=e, na="TESTED", wykonania=[w["id"]])
""")
    assert [(t["status"], t["scope"]) for t in f.pamiec("napastnik").tezy.values()] == [("HYPOTHESIS", "s"), ("TESTED", "S3")]


@pytest.mark.parametrize("nazwa", sorted(rada.ZASTRZEZONE))
def test_37_nazwy_zastrzezone(otworz, nazwa):
    with pytest.raises(ValueError):
        otworz().zarejestruj(M(nazwa, {}))


def test_38_nowa_karta_nie_dziala_wstecz(tmp_path):
    k, s = tmp_path / "karta.json", tmp_path / "stan"
    shutil.copyfile(TU / "karta.json", k)
    with rada.Federacja(s, karta=k) as f:
        f.zarejestruj(M("a1", {"tryb": "praca"}, autonomy_level="A4", allowed_actions=A4))
        f.runda()
    nowa = json.loads(k.read_text(encoding="utf-8"))
    nowa["srodowiska"]["piaskownica"]["autonomia_maks"] = "A2"
    nowa["limity"]["federacja"]["compute"] = 50
    k.write_text(json.dumps(nowa, ensure_ascii=False), encoding="utf-8")
    with rada.Federacja(s, karta=k, zatwierdzenie=("test", "Tester", "msg-1")) as f:
        f._patrol()
        assert f.weta() == [] and not f.zarejestruj(M("b1", {}))
