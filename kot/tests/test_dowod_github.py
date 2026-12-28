"""Zgoda z komentarza w zgłoszeniu GitHuba (kanał decyzji bez Claude) jest tak samo rozpoznawalna jak zgoda z wątku."""
from kot.kot import DOWOD


def _uzasadnienie(dowod):
    return f"Zgoda na propozycję. [decyzja w wątku: odpowiedź {dowod}, pozycja 3, lista sha256:0123456789abcdef]"


def test_przyjmuje_watek_i_komentarz_github():
    for d in ("cmsg_01AAAAAAAAAAAAAAAAAAAAAA", "gh_3141592653"):
        assert DOWOD.search(_uzasadnienie(d))[1] == d


def test_odrzuca_inne_dowody():
    for d in ("gh_12", "gh_31415x", "gh_", "github_3141592653", "cmsg_1", "tak"):
        assert not DOWOD.search(_uzasadnienie(d))
