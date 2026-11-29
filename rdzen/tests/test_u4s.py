"""U4S: uniwersum rzędu 4 domknięte na izomorfizm i prz_sym na nim."""
import numpy as np
import pytest

from matylda_rdzen import uniwersum4s as u4s


def test_u4s_zamkniete_i_stale():
    U = u4s.wczytaj()
    J = u4s.obrazy()                       # assert w środku: każdy obraz leży w U4S
    assert J.shape == (24, len(U)) and (J[0] == np.arange(len(U))).all()
    assert u4s.sha256() == u4s.SHA256_U4S


def test_u4s_zawiera_u4_i_swiat_to_orbita():
    from matylda_rdzen.prawdziwosc import orbita
    from matylda_rdzen.swiat import zbuduj_swiat
    a, b = zbuduj_swiat("łączna", 4, "literaly"), zbuduj_swiat("łączna", "4S", "literaly")
    assert len(b.world) >= len(a.world)
    W = set(b.world.tolist())
    assert set(orbita(b.world[:50], len(u4s.wczytaj())).tolist()) <= W   # prawo równościowe: świat zamknięty na izomorfizm


def test_prz_sym_odmawia_na_u4():
    from matylda_rdzen.petla import uruchom
    from matylda_rdzen.prawdziwosc import HeurystykaPrzyrostuSym
    with pytest.raises(ValueError):
        uruchom("łączna", 0, "S", budzet=300, budzet_snu=50, rzad=4, slownik="literaly", cex_cap=1,
                intuicja=HeurystykaPrzyrostuSym(True, True))


def test_domyslna_intuicja_4s_i_deklaracja_uniwersum():
    """Decyzja Michała (29.11, po PRAWDZIWOSC4): rząd "4S" → prz_sym z zadeklarowanym uniwersum; U4 bez zmian."""
    from matylda_rdzen.petla import domyslna_intuicja
    from matylda_rdzen.prawdziwosc import _uniwersum
    from matylda_rdzen.swiat import T
    d = domyslna_intuicja("4S")
    assert d.nazwa == "prz_sym[FE]" and d.uniwersum == "4S"
    assert domyslna_intuicja(3).uniwersum == "3" and domyslna_intuicja(4).nazwa == "heur_przyrostu[m=1]"
    n4s = len(u4s.wczytaj())
    assert len(_uniwersum(n4s, "4S")[1]) == 24 and len(_uniwersum(len(T), "3")[1]) == 6
    for nm, ocz in ((n4s, "3"), (len(T), "4S"), (n4s, "4"), (n4s - 1, None)):
        with pytest.raises(ValueError):
            _uniwersum(nm, ocz)
