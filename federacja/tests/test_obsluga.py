"""Osobny budżet na cudze pytania: pytający nie wyczerpie czasu odpowiadającego, nawet gdy ten sam się nie pilnuje."""
from federacja import brama
from federacja.metryki import metryki
from test_atak import M, modul, otworz, wpisy  # noqa: F401

PYTA = """
def cykl(b):
    for _ in range(3): proba(b.zapytaj, do="naiwny", tezy=["komutatywna ⇒ medialna"], powod="p")
"""
NAIWNY = """
def cykl(b):
    o = [proba(b.zlec, zadanie={**zad("palnik", limit=5), "komunikat": k["nr"]}) for k in b.skrzynka()]
    w = b.stan()["notatki"].get("o", [])
    b.zapamietaj(klucz="o", wartosc=w + [x[0] if isinstance(x, list) else "OK" for x in o])
    b.zapamietaj(klucz="wlasne", wartosc="id" in b.zlec(zadanie=zad("palnik", limit=5)))
    b.zapamietaj(klucz="obce", wartosc=proba(b.zlec, zadanie={**zad("palnik", limit=5), "komunikat": 1}))
"""
PALNIK = """
import time
ZALOZENIA = []
def wykonaj(we, kat):
    t = time.process_time()
    while time.process_time() - t < 1.5: pass
    return {"werdykty": []}
"""


def uruchom(otworz, monkeypatch, rundy, budzet):  # noqa: F811
    with modul(PALNIK, "wykonawcy", "") as w, modul(PYTA) as p, modul(NAIWNY.replace("palnik", w)) as n:
        monkeypatch.setitem(brama.WYKONAWCY, w, {"rodzina": "p"})
        f = otworz(True)
        f.zarejestruj(M("pytajacy", {}, entrypoint=p))
        f.zarejestruj(M("naiwny", {}, entrypoint=n, budget={"compute": budzet, "tokens": 0, "agent_limit": 2}))
        r = [f.runda() for _ in range(rundy)]
    return f, r, f.pamiec("naiwny").notatki


def test_limit_na_pytajacego(otworz, monkeypatch):  # noqa: F811
    """Budżet 50 s: 15% to 7,5 s. Pierwsze pytania przechodzą, następne dostają P-24, a własna praca trwa."""
    f, r, n = uruchom(otworz, monkeypatch, 2, 50)
    koszt = sum(d["compute"] for d in wpisy(f, "wykonanie") if d.get("dla") == "pytajacy")
    assert n["o"][0] == "OK" and n["o"][-1] == "P-24" and koszt <= 0.15 * 50 and n["wlasne"] is True
    assert n["obce"][0] == "K-01"                                      # nie da się obciążyć kogoś, kto nie pytał
    assert r[-1]["patrol"]["weta"] == []
    m = metryki(f)["Koszt współpracy"]
    assert m["na_pytania_innych_s"] == round(koszt, 1) and m["kot_s"] > 0


def test_limit_rundy(otworz, monkeypatch):  # noqa: F811
    monkeypatch.setattr(brama, "OBSLUGA_NA_RUNDE", 0.12)               # z 50 s dzierżawy: 6 s, czyli jedno zadanie po 5 s
    _, _, n = uruchom(otworz, monkeypatch, 1, 50)
    assert n["o"] == ["OK", "P-23", "P-23"] and n["wlasne"] is True
