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
