"""Certyfikat tezy po decyzji TEST: dowód dla WSZYSTKICH półgrup albo skończony kontrprzykład (ADR 0008 Praxis, decyzja Michała 28.12).

Certyfikat szuka `federacja.wykonawcy.dowodnik`, ale nic nie jest prawdą dlatego, że on tak napisał. Każdy certyfikat przechodzi dwa osobno
napisane kontrolery, które dowodnika nie importują:
  dowód          – `federacja.wykonawcy.kontroler_dowodu` i `federacja.certyfikat`;
  kontrprzykład  – `federacja.wykonawcy.wlasne` i `kot.algebra` (przeliczenie tablicy z definicji).
Kontrola powtarza się przy KAŻDYM odczycie werdyktu, więc uszkodzony albo podmieniony certyfikat nie da się zatwierdzić.

W wyniku benchmarku certyfikat zajmuje jedną linię `certyfikat={…}` przed maszynową linią weryfikatora, której format się nie zmienia.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

from .praxis_benchmark import OBALONA, STRZALKA, odczytaj_werdykt_artefaktu, swiat_z_zakresu

LAB = Path(__file__).resolve().parents[2]
if str(LAB) not in sys.path:                               # federacja i kot leżą w repozytorium obok rdzenia
    sys.path.append(str(LAB))

DOWIEDZIONA = "DOWIEDZIONA"
KATALOG = "katalog twierdzeń Matyldy"                      # cel PUBLISH: wpis wewnętrzny, nie twierdzenie o nowości
KLASA = "[klasa: wszystkie niepuste półgrupy]"
_ZNAK = "certyfikat="


def _json(x) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def znajdz(teza: str) -> str | None:
    """Certyfikat (JSON) dla tezy „A ⇒ B” o półgrupach albo None, gdy dowodnik nie rozstrzyga."""
    from federacja.wykonawcy.dowodnik import rozstrzygnij
    w = rozstrzygnij(*teza.split(STRZALKA))
    if w["werdykt"] == DOWIEDZIONA:
        return _json({"werdykt": DOWIEDZIONA, "certyfikat": w["certyfikat"]})
    if w["werdykt"] == OBALONA:
        return _json({"werdykt": OBALONA, "tablica": w["kontrprzyklad"]["tablica"]})
    return None


def sprawdz(teza: str, certyfikat: str) -> dict | None:
    """{"werdykt", "opis"} tylko wtedy, gdy oba kontrolery przyjmą certyfikat dla dokładnie tej tezy; inaczej None."""
    from federacja import certyfikat as drugi
    from federacja.wykonawcy import kontroler_dowodu, wlasne
    from kot import algebra
    try:
        c = json.loads(certyfikat)
        if c["werdykt"] == DOWIEDZIONA:
            if kontroler_dowodu.certyfikat_ok(teza, c["certyfikat"]) is True and drugi.dobry(teza, c["certyfikat"]) is True:
                return {"werdykt": DOWIEDZIONA, "opis": "dowód dla wszystkich półgrup"}
        elif c["werdykt"] == OBALONA:
            t, (a, b) = c["tablica"], teza.split(STRZALKA)
            if (wlasne.sprawdz_tablice(teza, t)["werdykt"] == OBALONA
                    and algebra.spelnia(t, "łączna") and algebra.spelnia(t, a) and not algebra.spelnia(t, b)):
                return {"werdykt": OBALONA, "opis": f"kontrprzykład: półgrupa {len(t)}-elementowa"}
    except (KeyError, TypeError, ValueError, IndexError, AttributeError, RecursionError):
        pass                                               # zły kształt certyfikatu = certyfikat odrzucony
    return None


class KontrolerCertyfikatow:
    """Port `CertificateVerifier` Praxis. Dotyczy tylko światów z H = łączna, bo certyfikat mówi o półgrupach."""

    def verify(self, request):
        from matylda_praxis.domain.models import CertificateEvidence
        from matylda_praxis.domain.types import CertificateOutcome
        sw = swiat_z_zakresu(request.scope)
        w = sprawdz(request.claim, request.certificate) if sw and sw[0] == "łączna" else None
        if w is None:
            return None
        return CertificateEvidence(
            "matylda_rdzen.certyfikat_tezy (dwa kontrolery)",
            CertificateOutcome.PROVED if w["werdykt"] == DOWIEDZIONA else CertificateOutcome.REFUTED,
            request.claim, f"{KLASA} {request.scope}", hashlib.sha256(request.certificate.encode()).hexdigest())


def dopisz(kontrakt: dict, teza: str, certyfikat: str) -> dict:
    """Benchmark przebiegu po TEST: zwykłe sprawdzenie w światach skończonych i certyfikat dla całej klasy."""
    w = sprawdz(teza, certyfikat)
    if w is None:
        raise ValueError(f"kontrolery nie przyjęły certyfikatu tezy {teza}")
    sha = hashlib.sha256(certyfikat.encode()).hexdigest()
    return {**kontrakt,
            "sources": [*kontrakt["sources"], f"certyfikat sha256:{sha}, sprawdzony przez dwa niezależne kontrolery"],
            "existing_solution_search": kontrakt["existing_solution_search"] +
            " Certyfikat rozstrzyga prawdziwość, nie nowość: teza może być znanym faktem o półgrupach.",
            "result": f"WERDYKT DLA WSZYSTKICH PÓŁGRUP: {w['werdykt']} ({w['opis']}).\n{_ZNAK}{certyfikat}\n{kontrakt['result']}"}


def werdykt_rekordu(result: str, scope: str, teza: str) -> dict:
    """`odczytaj_werdykt_artefaktu`, a dla przebiegu po TEST także ponownie sprawdzony certyfikat: `werdykt` staje się wtedy werdyktem
    dla wszystkich półgrup, a `klasa` jego opisem (None = zwykły rekord). Niezgodność to ValueError, nigdy cichy słabszy werdykt."""
    w = {**odczytaj_werdykt_artefaktu(result, scope), "klasa": None}
    linie = [x[len(_ZNAK):] for x in result.splitlines() if x.startswith(_ZNAK)]
    if KLASA not in scope:
        if linie:
            raise ValueError("Certyfikat w rekordzie, którego zakres go nie deklaruje")
        return w
    c = sprawdz(teza, linie[0]) if len(linie) == 1 else None
    if c is None:
        raise ValueError("Brak certyfikatu przyjętego przez oba kontrolery")
    if c["werdykt"] == DOWIEDZIONA and w["werdykt"] == OBALONA:
        raise ValueError("Sprzeczność: teza ma dowód i kontrprzykład")
    return {**w, "werdykt": c["werdykt"], "klasa": c["opis"]}


__all__ = ["DOWIEDZIONA", "KATALOG", "KLASA", "KontrolerCertyfikatow", "dopisz", "sprawdz", "werdykt_rekordu", "znajdz"]
