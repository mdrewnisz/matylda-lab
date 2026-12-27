"""Zewnętrzna kotwica: stan przepisany w całości, z poprawnymi łańcuchami, nadal ma się nie zgadzać z rejestrem."""
import json
import shutil
import subprocess

import pytest

from federacja import rada
from federacja.__main__ import main
from federacja.lancuch import Lancuch
from federacja.rejestr import Rejestr, RejestrNiedostepny, RejestrNiezgodny
from test_atak import M


def git(*a, **k):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@localhost", *map(str, a)], check=True, capture_output=True, text=True, **k).stdout


@pytest.fixture
def zdalne(tmp_path):
    z = tmp_path / "zdalne.git"
    git("init", "-q", "--bare", "-b", "main", z)
    r = tmp_path / "robocze"
    git("clone", "-q", z, r)
    (r / "README").write_text("rejestr")
    git("-C", r, "add", "."), git("-C", r, "commit", "-qm", "start"), git("-C", r, "push", "-q", "origin", "HEAD:main")
    return z


@pytest.fixture
def stan(tmp_path, zdalne):
    """Federacja po dwóch zakotwiczonych rundach, z kotem."""
    with rada.Federacja(tmp_path / "s", rejestr=Rejestr(zdalne)) as f:
        f.zarejestruj(M("a1", {"tryb": "praca"}))
        w = [f.runda() for _ in range(2)]
        assert [x["kotwica"]["kotwic"] for x in w] == [2, 3] and w[-1]["kotwica"]["niezakotwiczone"] == 0
        f.testowe_id = f.id
    return tmp_path / "s", f.testowe_id


def przepisz(p, zmien):
    """Napastnik z prawem zapisu do całego katalogu: nowy łańcuch, w którym wszystkie skróty się zgadzają."""
    stare = Lancuch(p).wpisy
    p.unlink()
    n = Lancuch(p)
    for x in zmien(stare):
        n.dopisz(x["typ"], **x["dane"])


def test_zgodny_stan_przechodzi_a_plik_rejestru_tylko_rosnie(stan, zdalne):
    s, fid = stan
    assert Rejestr(zdalne).sprawdz(s, fid, True) == {"kotwic": 3, "ostatnia": len(Lancuch(s / "audyt.jsonl").wpisy), "niezakotwiczone": 0}
    assert git("-C", zdalne, "ls-tree", "-r", "--name-only", "main").split() == ["README", f"kotwice/{fid}.jsonl"]


@pytest.mark.parametrize("plik,zmien", [
    ("audyt.jsonl", lambda w: w),                                      # sama zmiana czasów
    ("audyt.jsonl", lambda w: w[:-3]),
    ("kot/weta.jsonl", lambda w: [{"typ": "patrol", "dane": {}}]),
])
def test_przepisany_lancuch_nie_zgadza_sie_z_rejestrem(stan, zdalne, plik, zmien):
    s, fid = stan
    przepisz(s / plik, zmien)
    with pytest.raises(RejestrNiezgodny):
        Rejestr(zdalne).sprawdz(s, fid, True)


def test_skrocony_audyt_zatrzymuje_runde(stan, zdalne):
    s, _ = stan
    p = s / "audyt.jsonl"
    p.write_bytes(b"".join(p.read_bytes().splitlines(keepends=True)[:-4]))
    with rada.Federacja(s, rejestr=Rejestr(zdalne)) as f:
        with pytest.raises(rada.FederacjaZatrzymana, match="NIEZGODNY Z ZEWNĘTRZNĄ KOTWICĄ"):
            f.runda()


def test_rejestru_nie_da_sie_pominac_ani_podmienic(stan, zdalne, tmp_path):
    s, _ = stan
    shutil.copytree(zdalne, tmp_path / "inne.git")
    for r in (None, Rejestr(tmp_path / "inne.git")):
        with rada.Federacja(s, rejestr=r) as f:
            with pytest.raises(rada.FederacjaZatrzymana, match="podaj ten rejestr"):
                f.runda()


def test_brak_lacznosci_zatrzymuje_runde(stan, zdalne):
    s, _ = stan
    zdalne.rename(zdalne.with_suffix(".nie"))
    with rada.Federacja(s, rejestr=Rejestr(zdalne)) as f:
        n = len(f.audyt.wpisy)
        with pytest.raises(rada.FederacjaZatrzymana, match="niedostępny"):
            f.runda()
        assert len(f.audyt.wpisy) == n


def test_podmiana_calego_katalogu_na_inna_federacje(stan, zdalne, tmp_path):
    s, fid = stan
    shutil.rmtree(s)
    with rada.Federacja(s, rejestr=Rejestr(zdalne)) as f:
        assert f.id != fid
    with pytest.raises(rada.FederacjaZatrzymana, match="inna federacja"):
        rada.Federacja(s, rejestr=Rejestr(zdalne), oczekiwane_id=fid)


def _popraw(zdalne, tmp_path, zmien, *push):
    r = tmp_path / "wlamanie"
    git("clone", "-q", zdalne, r)
    p = next((r / "kotwice").glob("*.jsonl"))
    zmien(p)
    git("-C", r, "add", "-A"), git("-C", r, "commit", "-qm", "x"), git("-C", r, "push", "-q", *push, "origin", "HEAD:main")
    return r


def test_poprawiona_albo_skasowana_kotwica_jest_widoczna_w_historii(stan, zdalne, tmp_path):
    s, fid = stan
    calosc = {}

    def wytnij(p):
        calosc["t"] = p.read_text()
        p.write_text("".join(calosc["t"].splitlines(keepends=True)[:-1]))
    r = _popraw(zdalne, tmp_path, wytnij)
    with pytest.raises(RejestrNiezgodny, match="zmienił wcześniejsze"):
        Rejestr(zdalne).sprawdz(s, fid)
    (r / "kotwice" / f"{fid}.jsonl").write_text(calosc["t"])           # przywrócenie treści nie zaciera śladu
    git("-C", r, "commit", "-qam", "y"), git("-C", r, "push", "-q", "origin", "HEAD:main")
    with pytest.raises(RejestrNiezgodny, match="zmienił wcześniejsze"):
        Rejestr(zdalne).sprawdz(s, fid)


def test_rejestr_bez_kotwic_po_rundzie_to_niezgodnosc(stan, zdalne, tmp_path):
    """Nadpisana gałąź: rejestr wygląda jak nowy, ale audyt pamięta, że kotwice już były."""
    s, _ = stan
    pierwszy = git("-C", zdalne, "rev-list", "--max-parents=0", "main").strip()
    git("-C", zdalne, "update-ref", "refs/heads/main", pierwszy)
    with rada.Federacja(s, rejestr=Rejestr(zdalne)) as f:
        with pytest.raises(rada.FederacjaZatrzymana, match="nie zna federacji"):
            f.runda()


@pytest.mark.parametrize("wiersz", ["nie json", "{}", '{"nr": "1"}', "[1]"])
def test_smieci_w_rejestrze_to_niezgodnosc_a_nie_awaria(stan, zdalne, tmp_path, wiersz):
    s, fid = stan
    _popraw(zdalne, tmp_path, lambda p: p.write_text(p.read_text() + wiersz + "\n"))
    with pytest.raises(RejestrNiezgodny):
        Rejestr(zdalne).sprawdz(s, fid)


def test_wpisy_miedzy_rundami_sa_doganiane(stan, zdalne):
    s, fid = stan
    with rada.Federacja(s, rejestr=Rejestr(zdalne)) as f:
        f.decyzja_czlowieka("federacja", "STOP", "test", "Tester", "msg-1")
        assert Rejestr(zdalne).sprawdz(s, fid)["niezakotwiczone"] == 1
        f.decyzja_czlowieka("federacja", "RESUME_ALL", "test", "Tester", "msg-2")
        assert f.runda()["kotwica"]["niezakotwiczone"] == 0


def test_odlozony_dziennik_kota_nie_blokuje_na_zawsze(stan, zdalne):
    s, _ = stan
    (s / "kot" / "weta.jsonl").write_text("zepsute\n")
    with rada.Federacja(s, rejestr=Rejestr(zdalne)) as f:
        f.decyzja_czlowieka(f.weta()[0]["id"], "LIFT_VETO", "test", "Tester", "msg-1")
        assert f.runda()["patrol"]["weta"] == []
        assert f.runda()["kotwica"]["niezakotwiczone"] == 0


def test_polecenie_kotwica(stan, zdalne, capsys):
    s, fid = stan
    arg = ["kotwica", "--stan", str(s), "--rejestr", str(zdalne), "--id", fid]
    assert main(arg) == 0
    assert json.loads(capsys.readouterr().out)["kotwic"] == 3
    przepisz(s / "kot" / "weta.jsonl", lambda w: w)
    assert main(arg) == 4


def test_niedostepne_zdalne_ma_wlasny_blad(tmp_path):
    with rada.Federacja(tmp_path / "s", kot=False):
        pass
    with pytest.raises(RejestrNiedostepny):
        Rejestr(tmp_path / "nie-ma").sprawdz(tmp_path / "s", "x")


@pytest.mark.parametrize("zly", [("nie-ma.git", "main"), ("zdalne.git", "nie-ma")])
def test_zly_adres_nie_wiaze_federacji(tmp_path, zdalne, zly):
    """Wpis o rejestrze jest nieodwołalny, więc literówka nie może go utworzyć."""
    with pytest.raises(rada.FederacjaZatrzymana, match="nie został włączony"):
        rada.Federacja(tmp_path / "s", rejestr=Rejestr(tmp_path / zly[0], zly[1]))
    with rada.Federacja(tmp_path / "s", rejestr=Rejestr(zdalne)) as f:
        assert f.runda()["kotwica"]["niezakotwiczone"] == 0
