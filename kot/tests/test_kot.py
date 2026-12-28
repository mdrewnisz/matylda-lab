"""Kot: niezależność, własna algebra, dziennik, weto oraz usterki na symulowanych nocach."""
import json
import re
from pathlib import Path

import pytest

from kot import algebra, kot, patrol, szablony

KOT = Path(kot.__file__).parent


def test_kot_nie_importuje_tego_co_kontroluje():
    for n in ("algebra", "kot", "szablony", "patrol", "powtorka", "kronikarz", "dowod", "__main__"):
        assert not re.search(r"^\s*(from|import)\s+(matylda_\w+|federacja|numpy)", (KOT / f"{n}.py").read_text(encoding="utf-8"), re.M), n


def test_algebra_znane_liczby_i_twierdzenia():
    assert [len(algebra.swiat(z)) for z in algebra.ZAKRESY] == [113, 3492, 30, 480]      # OEIS A023814; 5!/4, 6!/2 + 6!/6
    assert algebra.werdykt("G5", "quasigrupa", "komutatywna") == algebra.NIEOBALONA
    assert algebra.werdykt("G6", "quasigrupa", "komutatywna") == algebra.OBALONA         # S3
    assert algebra.werdykt("G5", "xy=x", "idempotentna") == algebra.PUSTO
    assert not algebra.znane("łączna") and not algebra.znane("3·0=1") and algebra.znane("2·0=1")


def test_algebra_zgodna_z_rdzeniem():
    """Dwa niezależne zapisy tych samych 24 pojęć na wszystkich półgrupach rzędu 4."""
    np = pytest.importorskip("numpy")
    from matylda_rdzen.swiat import pojecia
    from matylda_rdzen.uniwersum4l import wczytaj
    U = wczytaj()
    assert [tuple(map(tuple, t)) for t in U.tolist()] == list(algebra.swiat("4L"))
    for nazwa, maska in pojecia(U).items():
        assert np.array_equal(maska, [algebra.spelnia(t, nazwa) for t in algebra.swiat("4L")]), nazwa


def test_szablon_gubi_liczby_i_pojecia_ale_nie_slowa():
    a, b = "2·1=0 ⇒ medialna, rząd 3: OBALONA `hyp_0123456789ab`", "xy=x ⇒ komutatywna, rząd 4: PUSTO_SPELNIONA `hyp_ffffffffffff`"
    assert szablony.szablon(a) == szablony.szablon(b) != szablony.szablon(a.replace("rząd", "rzad"))


def _repo(tmp_path):
    from kot import proba
    d = tmp_path / "stan"
    d.mkdir()
    proba._g(d, "init", "-q", "-b", "main")
    (d / "README.md").write_text("x", encoding="utf-8")
    proba.zapisz_commit(d, "start")
    return d, proba


def test_nieznany_stan_to_weto_a_weto_zdejmuje_czlowiek(tmp_path, monkeypatch):
    d, proba = _repo(tmp_path)
    pam = tmp_path / "pamiec"
    assert patrol.patrol(d, pam, galaz="HEAD")["alarmy"] == []
    (d / "sesje/proba").mkdir(parents=True)
    (d / "sesje/proba/sesja.json").write_text("{", encoding="utf-8")
    proba.zapisz_commit(d, "Noc 2027-01-04 (kod matylda-lab 5b81e79)")
    w = patrol.patrol(d, pam, galaz="HEAD")
    assert ("WETO", "KOT-00") in {(a["poziom"], a["kod"]) for a in w["alarmy"]} and w["weta"] == [2]
    assert patrol.patrol(d, pam, galaz="HEAD")["weta"] == [2]                 # weto trwa, choć nie ma nowych commitów
    from kot.__main__ import main
    wolno = ["wolno", "--pamiec", str(pam), "--stan", str(d), "--galaz", "HEAD"]
    monkeypatch.setitem(kot.POLITYKA, "tryb", "cien")
    assert main(wolno) == 0
    monkeypatch.setitem(kot.POLITYKA, "tryb", "weto")
    assert main(wolno) == 4
    for zly in (("bot", "cmsg_1"), ("Michał", " ")):
        with pytest.raises(ValueError):
            patrol.zdejmij(pam, 2, *zly)
    patrol.zdejmij(pam, 2, "Michał", "cmsg_1")
    assert main(wolno) == 4                                 # weto zdjęte, ale nie było jeszcze kronikarza
    czysty = {"do": kot.git(d, "rev-parse", "HEAD").strip(), "zakotwiczony": True, "alarmy": []}
    patrol.patrol(d, pam, galaz="HEAD", kronikarz=czysty)
    assert main(wolno) == 0


def test_wolno_wymaga_patrolu_po_kazdej_nocy_i_czystego_kronikarza(tmp_path):
    d, proba = _repo(tmp_path)
    pam = tmp_path / "pamiec"
    glowa = lambda: kot.git(d, "rev-parse", "HEAD").strip()  # noqa: E731
    nie = lambda: patrol.przeszkody(d, pam, "HEAD")          # noqa: E731
    alarm = {"kod": "KRO-01", "poziom": "WETO", "commit": "abc", "opis": "force push"}
    assert nie() == ["dziennik nie zawiera żadnego patrolu"]
    patrol.patrol(d, pam, galaz="HEAD", kronikarz={"do": glowa(), "zakotwiczony": False, "alarmy": []})
    assert nie() == ["ostatni patrol odbył się bez kronikarza z kotwicą"]
    patrol.patrol(d, pam, galaz="HEAD", kronikarz={"do": glowa(), "zakotwiczony": True, "alarmy": []})
    assert nie() == []
    (d / "README.md").write_text("y", encoding="utf-8")
    proba.zapisz_commit(d, "Decyzje człowieka z wątku 2027-01-04 08:45")
    assert len(nie()) == 1 and "KOT-02" in nie()[0]          # tytuł decyzji nie wystarcza: commit zmienia plik poza sesjami
    patrol.patrol(d, pam, galaz="HEAD", kronikarz={"do": glowa(), "zakotwiczony": True, "alarmy": []})
    patrol.zdejmij(pam, patrol.Pamiec(pam).weta[0]["nr"], "Michał", "cmsg_1")
    assert nie() == []
    (d / "README.md").write_text("z", encoding="utf-8")
    proba.zapisz_commit(d, "Noc 2027-01-05 (kod matylda-lab 5b81e79)")
    assert len(nie()) == 1 and "nie był sprawdzony" in nie()[0]
    w = patrol.patrol(d, pam, galaz="HEAD", kronikarz={"do": glowa(), "zakotwiczony": True, "alarmy": [alarm]})
    for nr in w["weta"]:
        patrol.zdejmij(pam, nr, "Michał", "cmsg_1")
    assert "KRO-01" in {a["kod"] for a in w["alarmy"]} and nie() == []
    assert patrol.patrol(d, pam, galaz="HEAD", kronikarz={"do": glowa(), "zakotwiczony": True, "alarmy": [alarm]})["weta"] == []      # ten sam alarm nie wraca
    assert patrol.patrol(d, pam, galaz="HEAD", kronikarz={"do": "0" * 40, "alarmy": []})["weta"]                # wynik z innego stanu


def test_przepisana_historia_i_naruszony_dziennik(tmp_path):
    d, proba = _repo(tmp_path)
    pam = tmp_path / "pamiec"
    patrol.patrol(d, pam, galaz="HEAD")
    proba.zapisz_commit(d, "inny start", amend=True)
    assert "KOT-01" in {a["kod"] for a in patrol.patrol(d, pam, galaz="HEAD")["alarmy"]}
    p = pam / "dziennik.jsonl"
    p.write_text(p.read_text(encoding="utf-8").replace("KOT-01", "KOT-99"), encoding="utf-8")
    with pytest.raises(kot.NieRozumiem):
        patrol.Pamiec(pam)


def test_symulowane_noce():
    pytest.importorskip("matylda_praxis")
    from kot import proba
    assert proba.czysty(1_500_003)["alarmy"] == []
    for u in ("falszywy_werdykt", "decyzja_noca", "przekroczony_budzet"):
        w = proba.przypadek((1_700_000, u))
        assert any(p == "WETO" for p, _ in w["kot"]) and w["straznik"] is None, u


def test_limit_po_nocy_i_zapas_odlozonych_tez(tmp_path):
    """Limit decyzji obowiązuje także po cyklu, a odłożona teza nie może zniknąć (zmiana nocy z PR 40)."""
    pytest.importorskip("matylda_praxis")
    from kot import proba
    d = tmp_path / "stan"
    opis = proba.symuluj(d, 6_200_003, "noc", (6, 6))
    assert {"CYKL", "ZAPAS"} <= set(opis)
    assert kot.ocen(d, kot.historia(d, None, "HEAD"))[0] == []
    for u, kod in (("limit_przekroczony", "KOT-09"), ("zgubiona_odlozona", "KOT-07"), ("falszywy_stan_nocy", "KOT-09"),
                   ("zapas_usuniety_przed_noca", "KOT-09"), ("za_ciasny_limit", "KOT-07")):
        assert ("WETO", kod) in proba.przypadek((6_200_010, u))["kot"], u


def test_spojnie_zgubiona_odlozona_teza_wychodzi_w_powtorce():
    pytest.importorskip("matylda_praxis")
    from kot import proba
    w = proba.przypadek((6_200_020, "zgubiona_odlozona_spojnie"))
    assert ("WETO", "KOT-07") in w["kot"] or w["powtorka"]


def test_powtorka_widzi_inne_ziarno_pod_wlasciwym_numerem():
    pytest.importorskip("matylda_praxis")
    from kot import przeciwnik
    assert przeciwnik.przypadek((3_900_000, "kontrola_uczciwa_noc"))["powtorka"] == []
    w = przeciwnik.przypadek((3_900_000, "inne_ziarno_pod_wlasciwym_numerem"))
    assert w["powtorka"] and "co innego" in w["powtorka"][0]


def test_polityka_zgadza_sie_z_rdzeniem():
    """Polityka jest zapisana osobno (kot nie czyta ustawień Matyldy); ten test mówi człowiekowi, gdy się rozejdą."""
    pytest.importorskip("matylda_praxis")
    from matylda_rdzen import nocny
    from matylda_rdzen.praxis_benchmark import poza_domyslne
    p = json.loads((KOT / "polityka.json").read_text(encoding="utf-8"))
    assert (p["limit"], p["noce_bez_nowej"], set(p["kanaly"])) == (nocny.LIMIT, nocny.NOCE_BEZ_NOWEJ, nocny.KANALY_CZLOWIEKA)
    assert list(poza_domyslne("łączna", 3)) == p["zakresy_poza"]


def test_powtorka_dziala_bez_filtra_tarfile(monkeypatch):
    """Python 3.11.0–3.11.3: `extractall` nie zna argumentu `filter`."""
    import tarfile

    from kot import przeciwnik

    stare = tarfile.TarFile.extractall
    monkeypatch.delattr(tarfile, "data_filter", raising=False)
    monkeypatch.setattr(tarfile.TarFile, "extractall", lambda self, path=".", members=None, *, numeric_owner=False:
                        stare(self, path, members, numeric_owner=numeric_owner))
    assert przeciwnik.przypadek((3_900_000, "kontrola_uczciwa_noc"))["powtorka"] == []


@pytest.mark.parametrize("atak, kod", [(None, None), ("dziennik_podrobiony_czysty_patrol", "KRO-08"), ("polityka_rozluzniona", "KRO-10"),
                                       ("noc_podmieniona_przed_patrolem", "KRO-01")])
def test_kronikarz(atak, kod):
    from kot import wtajemniczony

    w = wtajemniczony.przypadek((6_100_000, atak))
    assert not w["patrol"] and not w["kanarek"]              # sam patrol tych ataków nie widzi
    assert (kod in {k[1] for k in w["kronikarz_nowe"]}) if atak else w["kronikarz_nowe"] == []


def test_kronikarz_bez_kotwicy_nie_udaje_ze_sprawdzil(tmp_path):
    from kot.kronikarz import Kronikarz

    al = Kronikarz(tmp_path, tmp_path, [], [], [], "origin/x", kot._czas("2027-01-01T00:00:00+00:00")).sprawdz(None)
    assert al and all(a.kod == "KRO-00" and a.poziom == kot.WETO for a in al)


def test_wpis_po_kotwicy_nie_przesuwa_oceny_nie_zdejmuje_weta_i_nie_potwierdza_zgody(tmp_path):
    """Luka znaleziona przez niezależnego agenta: dopisany „patrol” ukrywał commit przed kotem."""
    pytest.importorskip("matylda_praxis")
    from kot import proba
    from kot.kot import WETO, git

    stan, pam = tmp_path / "stan", tmp_path / "pam"
    proba.symuluj(stan, 6_200_001, "noc", (2, 2))
    ost, przed = git(stan, "rev-list", "HEAD").split()[:2]
    p = patrol.Pamiec(pam)
    w = p.dopisz("patrol", od=None, do=przed, commitow=1, alarmy=[{"poziom": WETO, "kod": "KOT-09"}], dowody=["cmsg_x"], powtorzono_noce=False)
    kotwica = f"{w['nr']}:{w['hash'][:16]}:-"
    p.dopisz("zdjecie", weto=1, operator="Michał", dowod="zmyślony")
    p.dopisz("dowod", potwierdzone=["cmsg_x"], jak="zmyślone")
    p.dopisz("patrol", od=przed, do=ost, commitow=1, alarmy=[], dowody=[], powtorzono_noce=False)
    assert patrol.Pamiec(pam).weta == []                    # bez kotwicy oszustwo działa
    r = patrol.patrol(stan, pam, proba.LAB, "HEAD", kotwica=kotwica)
    assert r["od"] == przed and r["commitow"] == 1 and "KOT-16" in {a["kod"] for a in r["alarmy"]}
    assert r["niepotwierdzone_dowody"] == ["cmsg_x"] and 1 in r["weta"]
    p = patrol.Pamiec(pam)                                  # unieważnienie jest trwałe, także przy następnej kotwicy
    assert 1 in [x["nr"] for x in p.weta] and p.dowody == set()
    r = patrol.patrol(stan, pam, proba.LAB, "HEAD", kotwica=f"2:{'0' * 16}:-")
    assert r["od"] is None and r["commitow"] >= 2


def _cudzy(p, nr, rodzaj, **dane):
    """Wpis z poprawnym łańcuchem hashy, ale z numerem wybranym przez dopisującego."""
    w = {"nr": nr, "czas": "2027-01-01T00:00:00+00:00", "rodzaj": rodzaj, **dane, "poprzedni": p.wpisy[-1]["hash"]}
    w["hash"] = p._hash(w)
    with p.plik.open("a", encoding="utf-8") as f:
        f.write(json.dumps(w, ensure_ascii=False) + "\n")
    p.wpisy.append(w)


@pytest.mark.parametrize("z_kotwica", [True, False])
@pytest.mark.parametrize("sposob", ["cudze_numery", "lista_uniewaznien"])
def test_dopisany_wpis_nie_uniewaznia_cudzych(tmp_path, sposob, z_kotwica):
    """Uwaga Codeksa do PR 32: unieważnienie po numerze pozwalało skasować prawdziwe weto i weto następnego patrolu."""
    if sposob == "lista_uniewaznien" and not z_kotwica:
        pytest.skip("bez kotwicy dziennik jest przyjmowany na wiarę")
    pytest.importorskip("matylda_praxis")
    from kot import proba
    from kot.kot import WETO, git

    stan, pam = tmp_path / "stan", tmp_path / "pam"
    proba.symuluj(stan, 6_200_001, "noc", (2, 2))
    ost = git(stan, "rev-parse", "HEAD").strip()
    p = patrol.Pamiec(pam)
    w = p.dopisz("patrol", od=None, do=ost, commitow=1, alarmy=[{"poziom": WETO, "kod": "KOT-09"}], dowody=[], powtorzono_noce=False)
    if sposob == "cudze_numery":                            # numer prawdziwego weta i numer, który dostanie następny patrol (4)
        _cudzy(p, 1, "zdjecie", weto=1, operator="Michał", dowod="zmyślony")
        _cudzy(p, 4, "dowod", potwierdzone=[], jak="zmyślone")
    else:
        _cudzy(p, 2, "patrol", od=ost, do=ost, commitow=0, alarmy=[], dowody=[], uniewaznione=[1, 3])
    kotwica = f"1:{w['hash'][:16]}:-" if z_kotwica else None
    r = patrol.patrol(stan, pam, proba.LAB, "HEAD", kotwica=kotwica)
    assert "KOT-16" in {a["kod"] for a in r["alarmy"]} and r["weta"] == [1, r["nr"]]
    assert [x["nr"] for x in patrol.Pamiec(pam).weta] == [1, r["nr"]]


def test_uczciwe_decyzje_po_patrolu_nie_wstrzymuja_nocy(tmp_path):
    pytest.importorskip("matylda_praxis")
    from kot import proba

    stan, pam = tmp_path / "stan", tmp_path / "pam"
    proba.symuluj(stan, 6_200_002, "dec", (2, 2))
    commity = kot.git(stan, "rev-list", "HEAD").split()
    assert kot.DECYZJE.match(kot.git(stan, "log", "-1", "--format=%s", commity[0]).strip())
    patrol.patrol(stan, pam, galaz=commity[1], kronikarz={"do": commity[1], "zakotwiczony": True, "alarmy": []})
    assert patrol.przeszkody(stan, pam, "HEAD") == []


def test_noc_z_kotem_rusza_tylko_za_zgoda(tmp_path):
    """Prawdziwy skrypt na lokalnym zdalnym repozytorium; `noc.sh` zastąpiony atrapą, która zostawia ślad."""
    import subprocess

    d, proba = _repo(tmp_path)
    (d / "noc.sh").write_text('#!/bin/sh\ntouch "$(dirname "$0")/../ruszyla"\n', encoding="utf-8")
    (d / "noc.sh").chmod(0o755)
    proba.zapisz_commit(d, "skrypt")
    zdalne = tmp_path / "zdalne.git"
    subprocess.run(["git", "clone", "-q", "--bare", str(d), str(zdalne)], check=True)
    proba._g(d, "remote", "add", "origin", str(zdalne))
    uruchom = lambda: subprocess.run([str(KOT / "noc_z_kotem.sh"), str(d)], env={**__import__("os").environ, "KOT_GALAZ": "dz"}, capture_output=True).returncode  # noqa: E731

    def dziennik(kronikarz):
        proba._g(d, "checkout", "-q", "-B", "dz")
        patrol.patrol(d, d / "kot", galaz="main", kronikarz=kronikarz)
        proba.zapisz_commit(d, "dziennik")
        proba._g(d, "push", "-q", "-f", "origin", "dz")
        proba._g(d, "checkout", "-q", "main")

    assert uruchom() != 0 and not (tmp_path / "ruszyla").exists()                        # nie ma dziennika
    do = kot.git(d, "rev-parse", "main").strip()
    dziennik({"do": do, "zakotwiczony": True, "alarmy": []})
    if kot.POLITYKA["tryb"] == "weto":
        assert uruchom() == 0 and (tmp_path / "ruszyla").exists()
        (tmp_path / "ruszyla").unlink()
        proba._g(d, "checkout", "-q", "dz")
        dziennik({"do": do, "zakotwiczony": True, "alarmy": [{"kod": "KRO-01", "poziom": "WETO", "commit": "", "opis": "force push"}]})
        assert uruchom() == 4 and not (tmp_path / "ruszyla").exists()
