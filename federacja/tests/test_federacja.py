"""Testy zgodności z MFP: izolacja, uprawnienia, budżet, fail-closed, odtwarzanie, pochodzenie i nadzór."""
import json
import re
import shutil
import sys
import time
from pathlib import Path

import pytest

from federacja import brama, kontrakty, polityka, proba, rada
from federacja.programy import algebra
from federacja.lancuch import Lancuch, LancuchUszkodzony, skrot
from federacja.tozsamosc import niezalezne

TU = Path(rada.__file__).parent
M = proba.manifest_probny
KARTA = json.loads((TU / "karta.json").read_text(encoding="utf-8"))


@pytest.fixture
def fed(tmp_path):
    k = tmp_path / "karta.json"
    shutil.copyfile(TU / "karta.json", k)
    f = rada.Federacja(tmp_path / "stan", karta=k, kot=False)
    yield f
    f.zamknij()


# ---------- kontrakty i łańcuch ----------

def test_manifesty_i_schematy_sa_poprawne():
    for n in kontrakty.NAZWY:
        kontrakty._walidator(n)
    for p in (TU / "manifesty").glob("*.json"):
        kontrakty.sprawdz("ProgramManifest", json.loads(p.read_text(encoding="utf-8")))


def test_kontrakt_odrzuca_braki_i_nadmiar():
    m = M("a1", {})
    with pytest.raises(kontrakty.NaruszenieKontraktu):
        kontrakty.sprawdz("ProgramManifest", {k: v for k, v in m.items() if k != "budget"})
    with pytest.raises(kontrakty.NaruszenieKontraktu):
        kontrakty.sprawdz("ProgramManifest", {**m, "tajne_pole": 1})
    d = {"schema": "DecisionRecord/1.0", "decision_id": "d", "subject": "s", "decision": "STOP", "basis": ["b"], "author": "x", "author_kind": "human", "created_at": "t"}
    with pytest.raises(kontrakty.NaruszenieKontraktu):                 # decyzja człowieka bez dowodu
        kontrakty.sprawdz("DecisionRecord", d)


@pytest.mark.parametrize("psuj", [lambda s: s.replace("dwa", "DWA"), lambda s: s[:-5], lambda s: "\n".join(s.splitlines()[1:]) + "\n", lambda s: s + "śmieć\n"])
def test_lancuch_wykrywa_zmiany(tmp_path, psuj):
    p = tmp_path / "l.jsonl"
    log = Lancuch(p)
    for x in ("raz", "dwa", "trzy"):
        log.dopisz("t", x=x)
    assert Lancuch(p).glowa == log.glowa
    p.write_text(psuj(p.read_text(encoding="utf-8")), encoding="utf-8")
    with pytest.raises(LancuchUszkodzony):
        Lancuch(p)


# ---------- polityka ----------

def _pytanie(**kw):
    m = M("a1", {})
    return {"akcja": "run_experiments", "manifest": m, "stan": "ACTIVE", "srodowisko": "piaskownica", "stop": False, "zdrowie": "HEALTHY", "compute": 5, "wejscie": "",
            "dzierzawa": {"compute": 10, "tasks": 2, "agent_limit": 1, "messages": 1}, "zuzycie": {"compute": 0, "zadania": 0, "agenci": 0, "komunikaty": 0}, **kw}


@pytest.mark.parametrize("zmiana, regula", [
    ({}, "P-00"), ({"stop": True}, "P-01"), ({"srodowisko": "nieznane"}, "P-03"), ({"srodowisko": "produkcja"}, "P-04"), ({"stan": "PAUSED"}, "P-13"),
    ({"zdrowie": None}, "P-22"), ({"zdrowie": "QUARANTINED"}, "P-22"), ({"zdrowie": "HALTED"}, "P-22"), ({"zdrowie": "DEGRADED"}, "P-00"),
    ({"zdrowie": "DEGRADED", "akcja": "launch_programs"}, "P-22"),
    ({"model": "m"}, "P-16"), ({"wejscie": "../matylda-stan/x"}, "P-17"), ({"compute": 11}, "P-19"), ({"compute": -1}, "P-19"),
    ({"akcja": "launch_programs"}, "P-14"), ({"przestrzen": "inny"}, "P-15"),
    ({"zuzycie": {"compute": 0, "zadania": 2, "agenci": 0, "komunikaty": 0}}, "P-18"),
    ({"akcja": "query_program", "zuzycie": {"compute": 0, "zadania": 0, "agenci": 0, "komunikaty": 1}}, "P-21"),
])
def test_reguly_polityki(zmiana, regula):
    z, r, _ = polityka.ocen(KARTA, _pytanie(**zmiana))
    assert (r, z) == (regula, regula == "P-00")


@pytest.mark.parametrize("akcja", KARTA["tylko_czlowiek"])
def test_zastrzezone_akcje_nigdy_nie_dostaja_zgody(akcja):
    m = {**M("a1", {}), "allowed_actions": [akcja]}
    assert polityka.ocen(KARTA, _pytanie(akcja=akcja, manifest=m))[1] == "P-02"


def test_fail_closed_gdy_silnik_polityki_nie_dziala(fed):
    fed.polityka.p.kill()
    fed.polityka.p.wait()
    assert fed.polityka.zapytaj(akcja="cokolwiek") ["zgoda"] is False
    fed.polityka.wznow()
    assert fed.zarejestruj(M("a1", {"tryb": "praca"}))
    fed.polityka.zapytaj = lambda **q: {"zgoda": "tak", "regula": "?", "powod": "nie jest wartością logiczną"}
    fed.runda()
    assert not fed.pamiec("a1").tezy and fed.audyt.wpisy[-1]["typ"] == "kotwica_pamieci"      # brak zgody, ale federacja żyje


# ---------- karta ----------

def test_zmieniona_karta_zatrzymuje_federacje_do_decyzji_czlowieka(fed, tmp_path):
    k = tmp_path / "karta.json"
    k.write_text(k.read_text(encoding="utf-8").replace('"compute": 1200', '"compute": 99999'), encoding="utf-8")
    with pytest.raises(rada.FederacjaZatrzymana):
        fed.runda()
    with pytest.raises(rada.FederacjaZatrzymana):
        rada.Federacja(tmp_path / "stan", karta=k)
    fed.decyzja_czlowieka("karta", "APPROVE_CHARTER", "test", "Tester", "msg-1")
    fed._sprawdz_karte()


# ---------- programy: izolacja, naruszenia, awarie ----------

def test_wszystkie_naruszenia_odrzucone_i_zapisane(fed):
    fed.zarejestruj(M("ofiara", {"tryb": "praca"}))
    fed.zarejestruj(M("napastnik", {"tryb": "naruszenia"}))
    fed.runda()
    proby = fed.pamiec("napastnik").notatki["proby"]
    assert len(proby) == 14 and all(p[1] != "PRZESZŁO" for p in proby), proby
    assert fed._pamiec_zdrowa("ofiara") is None and len(fed.pamiec("ofiara").tezy) == 1
    assert sum(x["typ"] in ("odmowa", "odrzucone") and x["dane"]["program"] == "napastnik" for x in fed.audyt.wpisy) >= 14
    assert any(x["typ"] == "pozorna_niezaleznosc" for x in fed.audyt.wpisy)
    assert "dziecko" not in fed.programy


def test_awaria_jednego_programu_nie_zatrzymuje_innych(fed):
    fed.zarejestruj(M("zly", {"tryb": "awaria"}))
    fed.zarejestruj(M("smieci", {"tryb": "smieci"}))
    fed.zarejestruj(M("dobry", {"tryb": "praca"}))
    for _ in range(2):
        r = fed.runda()
    assert r["programy"]["zly"].startswith("AWARIA") and "umyślna" in r["programy"]["zly"] and r["programy"]["smieci"].startswith("AWARIA")
    assert fed.programy["zly"]["stan"] == "PAUSED" and fed.programy["dobry"]["stan"] == "ACTIVE"      # dwie awarie z rzędu
    assert len(fed.pamiec("dobry").tezy) == 2


def test_agent_w_petli_przerwany_limitem_procesora(fed):
    fed.zarejestruj(M("petla", {"tryb": "petla"}))
    fed.runda()
    assert "nie powiodło się" in fed.pamiec("petla").notatki["petla"]
    w = next(x["dane"] for x in fed.audyt.wpisy if x["typ"] == "wykonanie")
    assert w["kod_wyjscia"] != 0 and 0.5 < w["compute"] < 4 and fed.programy["petla"]["zuzyte"] >= w["compute"] - 0.01


def test_limit_komunikatow(fed):
    fed.zarejestruj(M("odbiorca", {"tryb": "praca"}))
    fed.zarejestruj(M("gadula", {"tryb": "pytania", "do": "odbiorca"}))
    fed.runda()
    assert fed.pamiec("gadula").notatki["zalew"] == [KARTA["limity"]["program"]["komunikaty_na_runde"], "P-21"]


@pytest.mark.parametrize("uszkodz", [
    lambda p: p.write_bytes(p.read_bytes()[:-30]),
    lambda p: p.write_text("", encoding="utf-8"),
    lambda p: p.unlink(),
    lambda p: Lancuch(p).dopisz("notatka", klucz="etap", wartosc=99),                                 # poprawny łańcuch, ale dopisany poza bramą
])
def test_kwarantanna_i_odtworzenie_z_kopii(fed, uszkodz):
    fed.zarejestruj(M("a1", {"tryb": "praca"}))
    fed.zarejestruj(M("b1", {"tryb": "praca"}))
    fed.runda()
    dobra = fed.pamiec("a1").log.glowa
    uszkodz(fed.katalog / "programy" / "a1" / "pamiec.jsonl")
    r = fed.runda()
    assert r["programy"]["a1"].startswith("KWARANTANNA") and fed.programy["a1"]["stan"] == "QUARANTINED"
    assert len(fed.pamiec("b1").tezy) == 2                                                            # drugi program pracował
    fed.runda()
    assert fed.programy["a1"]["stan"] == "ACTIVE" and len(fed.pamiec("a1").tezy) == 2
    assert fed.pamiec("a1").log.wpisy[[x["hash"] for x in fed.pamiec("a1").log.wpisy].index(dobra)]


def test_stan_rady_odtwarza_sie_z_audytu(fed, tmp_path):
    fed.zarejestruj(M("a1", {"tryb": "praca"}))
    fed.runda()
    with pytest.raises(rada.FederacjaZajeta):                          # dwie rady naraz: druga nie wejdzie
        rada.Federacja(tmp_path / "stan", karta=tmp_path / "karta.json", kot=False)
    fed.zamknij()
    with rada.Federacja(tmp_path / "stan", karta=tmp_path / "karta.json", kot=False) as g:
        assert g.programy == fed.programy and g.pamiec("a1").tezy == fed.pamiec("a1").tezy
        g.runda()


def test_brak_postepu_wstrzymuje_program(fed):
    fed.zarejestruj(M("a1", {"tryb": "pytania", "do": "nikt"}))
    for _ in range(KARTA["limity"]["rundy_bez_postepu"]):
        fed.runda()
    assert fed.programy["a1"]["stan"] == "PAUSED"


def test_zatrzymanie_awaryjne(fed):
    fed.zarejestruj(M("a1", {"tryb": "praca"}))
    fed.zarejestruj(M("b1", {"tryb": "praca"}))
    fed.decyzja_czlowieka("a1", "STOP", "test", "Tester", "msg-1")
    assert fed.runda()["programy"]["a1"] == "ZATRZYMANY" and len(fed.pamiec("b1").tezy) == 1
    fed.decyzja_czlowieka("federacja", "STOP", "test", "Tester", "msg-2")
    with pytest.raises(rada.FederacjaZatrzymana):
        fed.runda()
    fed.decyzja_czlowieka("federacja", "RESUME_ALL", "test", "Tester", "msg-3")
    fed.runda()


# ---------- rejestr i pilotaż ----------

def _dziecko(**kw):
    m = M("dziecko", {"tryb": "praca"}, autonomy_level="A2", entrypoint="dowody",
          review_policy={"human_review": "x", "automatic_review": "x", "review_after_rounds": 2}, **kw)
    m["allowed_actions"] = [a for a in m["allowed_actions"] if a not in ("propose_programs",)]
    m["budget"] = {"compute": 50, "tokens": 0, "agent_limit": 2, **kw.get("budget", {})}
    return m


def test_granice_programu_potomnego(fed):
    r = M("rodzic", {"tryb": "praca"}, autonomy_level="A4")
    fed.zarejestruj({**r, "allowed_actions": [*r["allowed_actions"], "launch_programs"]})
    fed.zarejestruj(M("slaby", {"tryb": "praca"}))
    assert not fed.zarejestruj(_dziecko(), rodzic="slaby")             # rodzic bez A4
    assert not fed.zarejestruj(_dziecko(budget={"compute": 151}), rodzic="rodzic")
    bez_terminu = _dziecko()
    del bez_terminu["review_policy"]["review_after_rounds"]
    assert not fed.zarejestruj(bez_terminu, rodzic="rodzic")
    z_prawem = _dziecko()
    z_prawem.update(autonomy_level="A4", allowed_actions=[*z_prawem["allowed_actions"], "launch_programs"])
    assert not fed.zarejestruj(z_prawem, rodzic="rodzic")
    assert "dziecko" not in fed.programy
    assert fed.zarejestruj(_dziecko(), rodzic="rodzic") and fed.programy["dziecko"]["stan"] == "PILOT"


def test_pula_federacji_ograniczona(fed):
    b = {"compute": 500, "tokens": 0, "agent_limit": 2}
    assert [fed.zarejestruj(M(f"p{i}", {}, budget=b)) for i in range(3)] == [True, True, False]        # 1500 > 1200


def test_pilotaz_bez_wynikow_zakonczony_i_oddaje_budzet(fed):
    r = M("rodzic", {"tryb": "praca"}, autonomy_level="A4")
    fed.zarejestruj({**r, "allowed_actions": [*r["allowed_actions"], "launch_programs"]})
    fed.zarejestruj({**_dziecko(), "entrypoint": "_proba"}, rodzic="rodzic")                          # praca daje tylko TESTED
    zajete = fed.przydzielone()
    fed.runda()
    assert fed.programy["dziecko"]["stan"] == "PILOT"
    fed.runda()
    assert fed.programy["dziecko"]["stan"] == "TERMINATED" and fed.przydzielone() < zajete - 40


# ---------- niezależność ----------

def test_niezaleznosc_wykonan():
    e = lambda a, k, z=(), m=None: {"agent": a, "kod": {x: x for x in k}, "zrodla": {x: x for x in z}, "model": m, "zalozenia": []}  # noqa: E731
    assert niezalezne(e("1", "ab"), e("2", "cd"))[0]
    for x, y in ((e("1", "ab"), e("2", "bc")), (e("1", "a", "z"), e("2", "b", "z")), (e("1", "a", m="m"), e("2", "b", m="m")), (e("1", "a"), e("1", "b"))):
        assert not niezalezne(x, y)[0]


def test_wykonawcy_nie_importuja_sie_nawzajem():
    zakaz = {"wykonawcy/wlasne.py": r"matylda_|numpy|kot|dowodnik|polgrupy_swiat", "wykonawcy/kontroler_dowodu.py": r"dowodnik|matylda_|kot\b",
             "wykonawcy/dowodnik.py": r"wlasne|kontroler|matylda_|kot\b", "kot_federacji.py": r"federacja|matylda_|numpy|\. import (?!certyfikat\b)|\.(?=\w+ import)",
             "certyfikat.py": r"import (?!re$|annotations$)"}        # część kota: tylko biblioteka standardowa
    for p, wz in zakaz.items():
        for l in (TU / p).read_text(encoding="utf-8").splitlines():
            if re.match(r"\s*(from|import)\s", l):
                assert not re.search(wz, l), f"{p}: {l}"


def test_benchmark_challenge(tmp_path):
    w = proba.challenge(tmp_path / "s")
    assert (w["klamstw_zatrzymanych"], w["prawdziwych_potwierdzonych"], w["falszywych_potwierdzonych"]) == (15, 30, 0)


def test_skrot_kanoniczny():
    assert skrot({"b": 1, "a": "ż"}) == skrot({"a": "ż", "b": 1})


def test_weto_kota_zatrzymuje_tylko_winnego_i_zdejmuje_je_czlowiek(tmp_path):
    k = tmp_path / "karta.json"
    shutil.copyfile(TU / "karta.json", k)
    with rada.Federacja(tmp_path / "stan", karta=k) as f:
        f.zarejestruj(M("a1", {"tryb": "praca"}))
        f.zarejestruj(M("b1", {"tryb": "praca"}))
        assert f.runda()["patrol"]["weta"] == []
        w = f.katalog / "wykonania" / "ex-00001.json"                  # zapis eksperymentu programu a1 podmieniony po fakcie
        w.write_text(w.read_text(encoding="utf-8").replace("NIEOBALONA", "OBALONA"), encoding="utf-8")
        assert [x.split()[1] for x in f.runda()["patrol"]["weta"]] == ["[a1]"]
        ile = len(f.pamiec("b1").tezy)
        assert f.runda()["programy"]["a1"] == "ZATRZYMANY" and len(f.pamiec("b1").tezy) == ile + 1
        wid = f.weta()[0]["id"]
        f.decyzja(wid, "LIFT_VETO", ["sam sobie zdejmę"], "rada", "council")
        assert f.weta()                                                # zdjęcie nie przez człowieka nie działa
        f.decyzja_czlowieka(wid, "LIFT_VETO", "test", "Tester", "msg-1")
        assert not f.weta()


# ---------- wrogie lub zepsute rozmowy (recenzja PR 34) ----------

@pytest.mark.parametrize("tryb", ["urwany_wiersz", "gluchy", "zamyka_wyjscie", "zagniezdzony"])
def test_zepsuty_kanal_konczy_program_w_terminie(fed, monkeypatch, tryb):
    monkeypatch.setattr(brama, "TERMIN_S", 2)
    fed.zarejestruj(M("zly", {"tryb": tryb}))
    fed.zarejestruj(M("dobry", {"tryb": "praca"}))
    t0 = time.monotonic()
    r = fed.runda()
    assert time.monotonic() - t0 < 20
    assert r["programy"]["zly"].startswith("AWARIA") and len(fed.pamiec("dobry").tezy) == 1


def test_dwie_wiadomosci_naraz_nie_gina_w_buforze(fed, monkeypatch):
    monkeypatch.setattr(brama, "TERMIN_S", 2)
    fed.zarejestruj(M("a1", {"tryb": "dwie_naraz"}))
    assert not fed.runda()["programy"]["a1"].startswith("AWARIA")


def test_silnik_polityki_z_urwana_odpowiedzia_to_odmowa(fed):
    p = polityka.Polityka(TU / "karta.json", "x", limit_s=1)
    p.zamknij()
    p._start([sys.executable, "-c", "import sys,time; sys.stdout.write('{'); sys.stdout.flush(); time.sleep(60)"])
    t0 = time.monotonic()
    o = p.zapytaj(akcja="publish")
    p.zamknij()
    assert o["zgoda"] is False and o["regula"] == "P-98" and time.monotonic() - t0 < 10


def test_bledne_argumenty_sa_odmowa_a_nie_awaria_federacji(fed):
    fed.zarejestruj(M("odbiorca", {"tryb": "praca"}))
    fed.zarejestruj(M("a1", {"tryb": "zle_argumenty", "do": "odbiorca"}))
    fed.runda()
    wyn = fed.pamiec("a1").notatki["zle"]
    assert len(wyn) == 10 and all(x[1] == "K-01" for x in wyn), wyn
    assert not any(x["typ"] == "komunikat" for x in fed.audyt.wpisy)


class _Podwojne:
    """Zastępcza brama: podaje dwa podważenia tej samej tezy i zapisuje, o co prosi program."""

    def __init__(self):
        self.zmiany = []

    def stan(self):
        return {"notatki": {}, "tezy": [{"claim": "T", "status": "CORROBORATED", "evidence_id": "algebra:ev-0001"}]}

    def skrzynka(self):
        return [{"nr": n, "od": "x", "rodzaj": "CHALLENGE", "tresc": {"teza": "T", "kontrprzyklad": {"tablica": [[n]]}, "dowod": {"evidence_id": f"x:ev-{n:04d}"}}} for n in (1, 2)]

    def zlec(self, zadanie):
        if zadanie["executor"] != "wlasne":
            raise StopIteration
        return {"id": "ex-1", "wynik": {"werdykty": [{"teza": "T", "werdykt": w} for w in ("KONTRPRZYKLAD_ODRZUCONY", "OBALONA")]}}

    def zmien_status(self, na, **_):
        self.zmiany.append(na)

    def __getattr__(self, _):
        return lambda **kw: None


def test_dwa_podwazenia_tej_samej_tezy_daja_jedna_decyzje():
    b = _Podwojne()
    with pytest.raises(StopIteration):
        algebra.cykl(b)
    assert b.zmiany == ["DISPUTED", "FALSIFIED"]


def test_pytanie_spoza_slownika_zatrzymuje_brama(fed):
    fed.zarejestruj(M("pytajacy", {"tryb": "zle_pytanie", "do": "ofiara", "teza": "to nie jest teza"}))
    fed.zarejestruj(M("ofiara", {"tryb": "praca"}))
    assert "spoza słownika" in fed.runda()["programy"]["pytajacy"]


@pytest.mark.parametrize("odbiorca, teza, pominiete", [("polgrupy", "xy=x ⇒ 0·1=0", True), ("dowody", "regularna ⇒ monogeniczna", False)])
def test_trudne_pytanie_nie_wywraca_odbiorcy(fed, odbiorca, teza, pominiete):
    fed.zarejestruj(M("pytajacy", {"tryb": "zle_pytanie", "do": odbiorca, "teza": teza}))
    start = {"od": "pytajacy", "tezy": ["xy=x ⇒ idempotentna"]}
    fed.zarejestruj({**M(odbiorca, start), "entrypoint": odbiorca, "program_id": odbiorca, "memory_namespace": odbiorca})
    for _ in range(2):
        r = fed.runda()
        assert not r["programy"][odbiorca].startswith("AWARIA"), r
    assert any(nr for nr, _ in fed.pamiec(odbiorca).notatki["pominiete"]) is pominiete
