"""Własny sprawdzian certyfikatów i przebiegi po TEST."""
import itertools
import json

import pytest

from kot import algebra, dowod, kot


def _polgrupy():
    for n in (1, 2):
        for w in itertools.product(range(n), repeat=n * n):
            t = tuple(tuple(w[i * n:(i + 1) * n]) for i in range(n))
            if algebra.spelnia(t, "łączna"):
                yield t
    yield from algebra.swiat("3")
    yield from algebra.swiat("4L")


def _iloczyn(t, slowo, podst):
    x = podst[slowo[0]]
    for z in slowo[1:]:
        x = t[x][podst[z]]
    return x


def test_rownania_znacza_to_samo_co_definicje():
    """Słowa w `dowod.py` i definicje w `algebra.py` zapisano osobno; na półgrupach rzędu 1–4 muszą mówić to samo."""
    for t in _polgrupy():
        n = range(len(t))
        for nazwa, (l, r) in dowod.ROWNANIA.items():
            z = sorted(set(l + r))
            moje = all(_iloczyn(t, l, p) == _iloczyn(t, r, p) for w in itertools.product(n, repeat=len(z)) for p in [dict(zip(z, w))])
            assert moje == algebra.spelnia(t, nazwa), (nazwa, t)
        for nazwa, s in dowod.ISTNIENIE.items():
            moje = any(all(_iloczyn(t, l, {"e": e, "z": z}) == _iloczyn(t, r, {"e": e, "z": z}) for z in n for l, r in zip(s[::2], s[1::2])) for e in n)
            assert moje == algebra.spelnia(t, nazwa), (nazwa, t)


def _cert(a, b, *slowa, **reszta):
    s = [{"krok": None if i == 0 else [0, 0, 1, {}], "slowo": x} for i, x in enumerate(slowa)]
    return json.dumps({"werdykt": "DOWIEDZIONA", "certyfikat": {"a": a, "b": b, "rodzaj": "rownosci", "dowody": [{"opis": "obie strony B", "slowa": s}], **reszta}},
                      ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def test_dowod_tylko_z_prawdziwych_krokow():
    dobry = _cert("komutatywna", "medialna", "abcd", "acbd")
    assert dowod.sprawdz("komutatywna ⇒ medialna", dobry) == ("DOWIEDZIONA", "dowód dla wszystkich półgrup")
    for teza, c in (
            ("idempotentna ⇒ medialna", dobry),                                             # inna teza niż w certyfikacie
            ("idempotentna ⇒ medialna", _cert("idempotentna", "medialna", "abcd", "acbd")),  # krok nie wynika z xx=x
            ("komutatywna ⇒ medialna", _cert("komutatywna", "medialna", "abcd", "abdc")),    # dowodzi czego innego
            ("komutatywna ⇒ medialna", _cert("komutatywna", "medialna", "abcd")),
            ("komutatywna ⇒ medialna", _cert("komutatywna", "medialna", "abcd", "acbd", uwaga="x")),
            ("komutatywna ⇒ medialna", dobry.replace(",", ", ")),
            ("medialna ⇒ komutatywna", _cert("medialna", "komutatywna", "ab", "ba")),
            ("komutatywna ⇒ medialna", "[]"), ("komutatywna ⇒ medialna", "nie json")):
        with pytest.raises(dowod.Zly):
            dowod.sprawdz(teza, c)


def test_kontrprzyklad_liczony_z_definicji():
    zapis = lambda t: json.dumps({"werdykt": "OBALONA", "tablica": t}, sort_keys=True, separators=(",", ":"))  # noqa: E731
    lewe_zera = [[0, 0], [1, 1]]
    assert dowod.sprawdz("idempotentna ⇒ komutatywna", zapis(lewe_zera)) == ("OBALONA", "kontrprzykład: półgrupa 2-elementowa")
    for teza, t in (("idempotentna ⇒ xy=x", lewe_zera), ("komutatywna ⇒ xy=y", lewe_zera), ("idempotentna ⇒ komutatywna", [[0, 0], [1, 2]]),
                    ("idempotentna ⇒ komutatywna", []), ("idempotentna ⇒ 2·0=2", lewe_zera), ("idempotentna ⇒ komutatywna", [[0, True], [1, 1]])):
        with pytest.raises(dowod.Zly):
            dowod.sprawdz(teza, zapis(t))


def test_zgodny_z_dowodnikiem():
    """Certyfikaty prawdziwego dowodnika, w tym wszystkie rodzaje zapisu: równości, świadek, skracalność, definicja i tablica."""
    from federacja.wykonawcy.dowodnik import rozstrzygnij
    for a, b, w in (("xy=x", "prawo-skracalna", "DOWIEDZIONA"), ("(yx)x=y", "medialna", "DOWIEDZIONA"), ("quasigrupa", "lewo-skracalna", "DOWIEDZIONA"),
                    ("stała", "ma zero", "DOWIEDZIONA"), ("półsymetr. y(xy)=x", "quasigrupa", "DOWIEDZIONA"), ("xy=y", "0·1=1", "DOWIEDZIONA"),
                    ("unipotentna xx=yy", "medialna", "OBALONA")):
        r = rozstrzygnij(a, b)
        c = {"werdykt": w, "certyfikat": r["certyfikat"]} if w == "DOWIEDZIONA" else {"werdykt": w, "tablica": r["kontrprzyklad"]["tablica"]}
        assert dowod.sprawdz(f"{a} ⇒ {b}", json.dumps(c, ensure_ascii=False, sort_keys=True, separators=(",", ":")))[0] == w


@pytest.mark.parametrize("usterka, kod", [("dowod_z_powietrza", "KOT-08"), ("dowod_innej_tezy", "KOT-08"), ("skrot_certyfikatu", "KOT-04"),
                                          ("decyzja_przy_dowodzie", "KOT-06"), ("cudzy_rodzic", "KOT-07"), ("drugi_przebieg", "KOT-07"),
                                          ("teza_poza_noca", "KOT-07"), ("zmieniony_rodzic", "KOT-05"), ("po_tescie_noca", "KOT-07"),
                                          ("publikacja_bez_dowodu", "KOT-06")])
def test_usterki_przebiegow_po_tescie(usterka, kod):
    pytest.importorskip("matylda_praxis")
    from kot import proba
    assert ("WETO", kod) in proba.przypadek((6_200_030, usterka))["kot"]


def test_uczciwe_przebiegi_po_tescie_i_ich_powtorka(tmp_path):
    pytest.importorskip("matylda_praxis")
    import sys

    from kot import powtorka, proba
    # nie w każdej historii jest co udowodnić, więc pierwsza, która kończy się zapisem po TEST
    d = next(d for i in range(6) for d in [tmp_path / f"stan{i}"] if proba.symuluj(d, 6_200_040 + i, "pot")[-1] == "po TEST")
    assert kot.ocen(d, kot.historia(d, None, "HEAD"), proba.LAB)[0] == []
    assert powtorka.powtorz(d, "HEAD", proba.LAB, sys.executable) == []
    w = proba.przypadek((6_200_032, "pominiety_przebieg"))
    assert not w["kot"] and w["powtorka"]                    # spójnie pominięty dowód widać tylko w powtórce


@pytest.mark.parametrize("cel", [None, "czasopismo", kot.KATALOG])
def test_publikacja_bez_dowodu_to_weto_przy_kazdym_celu(tmp_path, cel):
    pytest.importorskip("matylda_praxis")
    from kot import proba
    d = tmp_path / "stan"
    proba.symuluj(d, 6_200_033, "dec", (1, 1))
    r = next(r for r in kot.Zdjecie(d, "HEAD").rekordy("proba").values() if r["decision_memos"] and r["decision_memos"][0]["decision"] == "TEST")
    assert kot.sprawdz_rekord(r, "łączna", 3) == []
    proba._publikacja_bez_dowodu(r, cel)
    assert any(k == "KOT-06" and "bez dowodu" in op for k, op in kot.sprawdz_rekord(r, "łączna", 3))
