"""Nowości: światy zgodne z OEIS, weryfikator na znanych twierdzeniach i fałszach, język tez bez dostępu do Pythona, noc."""
import json

import pytest

from matylda_rdzen import nowosci as N
from matylda_rdzen import nowosci_swiaty as S


def licz(klasa, f, maks):
    return [sum(bool(f(o)) for o in S.obiekty(klasa, n)) for n in range(1, maks + 1)]


@pytest.mark.parametrize("nazwa,oeis", [
    ("spojny", [1, 1, 2, 6, 21, 112, 853]), ("drzewo", [1, 1, 1, 2, 3, 6, 11]), ("hamiltonowski", [1, 0, 1, 3, 8, 48, 383]),
    ("bez_trojkata", [1, 2, 3, 7, 14, 38, 107]), ("doskonaly", [1, 2, 4, 11, 33, 148, 906]), ("dwudzielny", [1, 2, 3, 7, 13, 35, 88]),
    ("cieciwowy", [1, 2, 4, 10, 27, 94, 393]), ("bez_P4", [1, 2, 4, 10, 24, 66, 180]), ("samodopelniajacy", [1, 0, 0, 1, 2, 0, 0])])
def test_grafy_oeis(nazwa, oeis):
    assert licz("graf", lambda o: o[nazwa], 7) == oeis


def test_spojnosc_oeis():
    assert licz("graf", lambda o: o["kappa"] >= 2, 7) == [0, 0, 1, 3, 10, 56, 468]
    assert licz("graf", lambda o: o["lambda_"] >= 2, 7) == [0, 0, 1, 3, 11, 60, 502]


@pytest.mark.parametrize("nazwa,oeis", [("przemienna", [1, 3, 12, 58, 325]), ("pasmo", [1, 3, 10, 46, 251]), ("ma_jedynke", [1, 2, 7, 35, 228]),
                                        ("odwrotna", [1, 2, 5, 16, 52]), ("jest_grupa", [1, 1, 1, 2, 1])])
def test_polgrupy_oeis(nazwa, oeis):
    assert licz("polgrupa", lambda o: o[nazwa], 5) == oeis


def test_grupy_znane_wartosci():
    w = sorted((o["podgrupy"], o["automorfizmy"], o["klasy_sprzezonosci"], o["rzad_komutanta"], o["podgrupy_normalne"]) for o in S.obiekty("grupa", 8))
    assert w == [(4, 4, 8, 1, 4), (6, 24, 5, 2, 6), (8, 8, 8, 1, 8), (10, 8, 5, 2, 6), (16, 168, 8, 1, 16)]


def test_zbiory_spojne_i_sti():
    k4 = next(o for o in S.obiekty("graf", 4) if o["pelny"])
    assert (k4["zbiory_spojne"], k4["suma_spojnych"]) == (15, 32)
    p3, p4 = (next(o for o in S.obiekty("graf", n) if o["drzewo"] and o["Delta"] == 2) for n in (3, 4))
    assert (p3["zbiory_spojne"], p3["suma_spojnych"], p3["sti"]) == (6, 10, True)                     # transmisje 3, 2, 3
    assert not p4["sti"]                                                                               # transmisje 6, 4, 4, 6


def T(klasa, zal, wn):
    return {"klasa": klasa, "zalozenia": zal, "wniosek": wn}


@pytest.mark.parametrize("t", [
    T("graf", [], "chi <= Delta + 1"), T("graf", ["n >= 3", "2 * delta >= n"], "hamiltonowski"),        # Dirac
    T("graf", ["dwudzielny"], "skojarzenie == pokrycie"), T("graf", ["m > 0"], "Delta <= indeks_chromatyczny <= Delta + 1"),
    T("graf", [], "kappa <= lambda_ and lambda_ <= delta"), T("graf", ["bez_trojkata"], "4 * m <= n * n"),
    T("graf", ["doskonaly"], "chi_dopelnienia == alfa"),
    T("grupa", [], "n % rzad_komutanta == 0"), T("grupa", ["n % 2 == 0"], "inwolucje % 2 == 1"),
    T("polgrupa", ["odwrotna"], "regularna")])
def test_znane_twierdzenia_przechodza(t):
    r = N.sprawdz(t, [n for n in N.zakres(t["klasa"]) if n <= 7 or t["klasa"] != "graf"])
    assert r["status"] == N.NIEOBALONA and r["wsparcie"] > 0


def test_obalenie_ma_najmniejszy_kontrprzyklad():
    r = N.sprawdz(T("graf", [], "chi == omega"))
    assert (r["status"], r["rzad"], r["wartosci"]) == (N.OBALONA, 5, {"chi": 3, "omega": 2})          # C5
    assert N.sprawdz(T("grupa", [], "przemienna"))["rzad"] == 6                                        # S3


def test_pusta_i_nieokreslona():
    assert N.sprawdz(T("graf", ["omega > chi"], "spojny"), [1, 2, 3])["status"] == N.PUSTA
    assert N.sprawdz(T("graf", [], "srednica <= n"), [1, 2, 3])["status"] == N.ZLE
    assert N.sprawdz(T("graf", ["spojny"], "srednica <= n - 1"), [1, 2, 3, 4])["status"] == N.NIEOBALONA


@pytest.mark.parametrize("w", ["__import__('os')", "n.__class__", "[n]", "n ** 9", "lambda: 1", "nieznane > 1", "'a'", "n if n else m", "max()", "1.5 < n", "("])
def test_jezyk_odrzuca_reszte(w):
    with pytest.raises(N.ZlaTeza):
        N.sprawdz(T("graf", [], w), [1])


def test_przenumerowanie_nie_zmienia_niezmiennikow():
    import random
    R = random.Random(3)
    for kl, n in (("graf", 6), ("polgrupa", 4), ("grupa", 12)):
        for o in R.sample(S.obiekty(kl, n), min(12, len(S.obiekty(kl, n)))):
            p = list(range(n))
            R.shuffle(p)
            q = S.przenumeruj(o, p)
            assert {k: o[k] for k in S.slownik(kl)} == {k: q[k] for k in S.slownik(kl)}


def test_warianty_naprawa_i_charakteryzacja():
    w = N.warianty(T("polgrupa", ["regularna", "przemienna"], "odwrotna"))
    bez = [v for v in w if v["rodzaj"].startswith("bez założenia")]
    assert bez and all(v["status"] == N.OBALONA for v in bez)
    w = N.warianty(T("polgrupa", ["regularna"], "odwrotna"))                                           # fałsz: potrzebna naprawa
    n = [v for v in w if v["rodzaj"].startswith("naprawa")]
    assert n and all(v["kontrola"] for v in n)
    w = N.warianty(T("grupa", [], "klasy_sprzezonosci <= n"))
    assert any("„przemienna”" in v["rodzaj"] and v["status"] == N.NIEOBALONA and v["kontrola"] == N.NIEOBALONA for v in w)


def test_warianty_slabsze_zalozenie():
    w = N.warianty(T("graf", ["n >= 3", "2 * delta >= n + 1"], "hamiltonowski"))
    assert not any(v["rodzaj"].startswith("odwrócenie") and v["status"] == N.OBALONA for v in w)
    w = N.warianty(T("graf", ["spojny", "Delta <= 1"], "trasowalny"))                                  # Delta <= 2 też wystarcza
    assert any(v["rodzaj"].startswith("słabsze „Delta <= 2”") and v["status"] == N.NIEOBALONA for v in w)


def wejscie(**zm):
    t = {"opis": "liczba klas", "miejsce": "Tw. 1", "pochodzenie": "twierdzenie", "przeklad": "dokladny", **T("grupa", [], "klasy_sprzezonosci <= n"), **zm}
    return {"prace": [{"id": "2612.00001", "tytul": "A [x](http://zle) `b`", "url": "https://arxiv.org/abs/2612.00001", "ocena": "tezy", "powod": "ok", "tezy": [t]},
                      {"id": "2612.00002", "tytul": "B", "url": "https://arxiv.org/abs/2612.00002", "ocena": "poza_zasiegiem", "powod": "analiza"}]}


def test_noc_zapis_powtorka_i_znane(tmp_path):
    w = N.noc(tmp_path, wejscie(), "2026-12-22")
    assert (w["przejrzane"], w["z_tezami"]) == (2, 1)
    przed = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    assert N.noc(tmp_path, wejscie(), "2026-12-22")["stan"] == "JUZ_BYLA"
    assert przed == {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    assert N.noc(tmp_path, wejscie(), "2026-12-23")["pominiete_znane"] == 2
    md = (tmp_path / "raporty/2026-12-22.md").read_text(encoding="utf-8")
    assert "](http://zle)" not in md and "Poza zasięgiem" in md
    assert len(json.loads((tmp_path / "prace.json").read_text(encoding="utf-8"))) == 2


def test_noc_obalone_twierdzenie_to_zly_przeklad(tmp_path):
    w = N.noc(tmp_path, wejscie(wniosek="przemienna"), "2026-12-22")
    t = w["prace"][0]["tezy"][0]
    assert t["status"] == N.OBALONA and t["uwaga"] == "sprawdź przekład" and t["warianty"] == []


@pytest.mark.parametrize("zm", [{"status": "UDOWODNIONA"}, {"pochodzenie": "x"}, {"klasa": "fizyka"}, {"wniosek": "zmyslone == 1"}, {"zalozenia": "n>1"}])
def test_noc_odrzuca_zle_wejscie(tmp_path, zm):
    with pytest.raises(N.ZlaTeza):
        N.noc(tmp_path, wejscie(**zm), "2026-12-22")
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("w", ["min(n) > 1", "max() > 1", "abs(n, m) > 1", "abs() > 1"])
def test_zla_liczba_argumentow_to_zle_wejscie(w):
    with pytest.raises(N.ZlaTeza):
        N._drzewo(w, "graf")
