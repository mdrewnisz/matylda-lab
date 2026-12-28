"""Lokalny panel rdzenia Matyldy: klient nad `cykl_praxis` i magazynem Praxis (ADR 0007: jedna droga zapisu).

    cd rdzen && python -m matylda_rdzen.gui            # http://127.0.0.1:7575/

Panel niczego nie wymyśla: każda operacja woła istniejące funkcje rdzenia i protokołu.
- Cykl: `cykl_praxis.zasiej` (rdzeń, tylko seedy) i `cykl_praxis.prowadz_magazyn` (operator, najwyżej do recenzji).
- Kolejka: liczona na żywo z magazynu Praxis (rekordy z benchmarkiem i recenzją bieżącej wersji, bez decyzji).
- Decyzje: wyłącznie `cykl_praxis.decyduj` / `decyduj_zbiorczo` (PraxisService.decide + CallbackHumanApproval). Zgoda człowieka
  w panelu = przepisanie słowa decyzji (jak w terminalu), kanał „lab-gui” / „lab-gui-zbiorczo”, więc w rekordzie Praxis
  zgoda z panelu jest odróżnialna od zgody z terminala. Zgodność decyzji z werdyktem sprawdza `sprawdz_zgodnosc` jak w CLI.
- Raporty: tylko odczyt plików .md z `rdzen/` i `benchmarks/`.
Serwer słucha tylko na 127.0.0.1, sprawdza Host i Origin (ochrona przed DNS rebinding), a zapisy wymagają nagłówka X-Matylda.
"""
from __future__ import annotations

import json
import re
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

RDZEN = Path(__file__).resolve().parents[2]
LAB = RDZEN.parent
STATYCZNE = Path(__file__).resolve().parent / "statyczne"
KATALOG_DOMYSLNY = RDZEN / "sesje"
RZEDY = (3, 4, "4S")
ZIARNA_EKSPERYMENTOW = 5000          # pula ziaren rdzenia dla eksperymentów (pamięć projektu: rdzeń od 5000)
KANAL, KANAL_ZBIORCZY = "lab-gui", "lab-gui-zbiorczo"
_NAZWA = re.compile(r"^[A-Za-z0-9_.-]{1,80}$")
_BLOKADA = threading.Lock()


class BladZadania(Exception):
    def __init__(self, status: int, tekst: str):
        super().__init__(tekst)
        self.status = status


def _teraz() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _rzad(x) -> int | str:
    s = str(x).strip()
    r = int(s) if s.isdigit() else s
    if r not in RZEDY:
        raise BladZadania(400, f"rząd musi być jednym z {RZEDY}")
    return r


def _json(p: Path, domyslnie=None):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else domyslnie


def _zapisz(p: Path, dane) -> None:
    p.write_text(json.dumps(dane, ensure_ascii=False, indent=1), encoding="utf-8")


def praxis_dostepny() -> bool:
    from ..praxis_most import praxis_dostepny as d
    return d()


def prawa_do_wyboru() -> list[str]:
    """Nazwy pojęć słownika rdzenia, które mogą być prawem H świata (bez literałów a·b=c i ⊤)."""
    from ..s1 import SLOWNIK
    from ..swiat import zbuduj_swiat
    nazwy: list[str] = []
    for h in ("łączna", "komutatywna"):                  # świat nie zawiera własnego H wśród pojęć
        nazwy += [n for n in zbuduj_swiat(h, 3, SLOWNIK).names if "·" not in n and n != "⊤" and n not in nazwy]
    return sorted(nazwy, key=lambda n: (n != "łączna", n))


class Panel:
    """Logika panelu niezależna od HTTP (testowalna bez serwera)."""

    def __init__(self, katalog: str | Path = KATALOG_DOMYSLNY):
        self.katalog = Path(katalog)
        self.katalog.mkdir(parents=True, exist_ok=True)
        self._prawa: list[str] | None = None

    # ── sesje ────────────────────────────────────────────────────────────────
    def _sesja(self, sid: str) -> Path:
        if not _NAZWA.match(sid or ""):
            raise BladZadania(400, "niepoprawna nazwa sesji")
        d = self.katalog / sid
        if not (d / "sesja.json").exists():
            raise BladZadania(404, f"nie ma sesji {sid}")
        return d

    def _repo(self, d: Path):
        from matylda_praxis.adapters.sqlite import SQLiteArtifactRepository
        return SQLiteArtifactRepository(d / "praxis.sqlite3")

    def stan(self) -> dict:
        from ..petla import domyslna_intuicja
        if self._prawa is None:
            self._prawa = prawa_do_wyboru()
        return {"praxis": praxis_dostepny(), "katalog": str(self.katalog), "prawa": self._prawa,
                "rzedy": list(RZEDY), "ziarna_eksperymentow_od": ZIARNA_EKSPERYMENTOW,
                "intuicja": {str(r): getattr(domyslna_intuicja(r), "nazwa", type(domyslna_intuicja(r)).__name__) for r in RZEDY},
                "kanal": KANAL}

    def sesje(self) -> list[dict]:
        out = []
        for d in sorted(self.katalog.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
            meta = _json(d / "sesja.json")
            if not meta:
                continue
            hist = _json(d / "historia.json", [])
            out.append({**meta, "cykli": len(hist), "ostatni": hist[-1] if hist else None})
        return out

    def nowa_sesja(self, prawo: str, rzad, nazwa: str | None = None) -> dict:
        if not praxis_dostepny():
            raise BladZadania(503, "brak pakietu matylda_praxis (pip install -e ../../Matylda-praxis)")
        rz = _rzad(rzad)
        if self._prawa is None:
            self._prawa = prawa_do_wyboru()
        if prawo not in self._prawa:
            raise BladZadania(400, f"nieznane prawo {prawo!r}")
        if nazwa:
            sid = nazwa.strip()
        else:
            slug = re.sub(r"[^A-Za-z0-9]+", "-", prawo.translate(str.maketrans("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ", "acelnoszzACELNOSZZ"))).strip("-")
            sid = f"{slug or 'H'}_r{rz}_{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        if not _NAZWA.match(sid):
            raise BladZadania(400, "nazwa sesji: litery, cyfry, . _ - (do 80 znaków)")
        d = self.katalog / sid
        if d.exists():
            raise BladZadania(409, f"sesja {sid} już istnieje")
        d.mkdir(parents=True)
        meta = {"id": sid, "prawo": prawo, "rzad": rz, "utworzona": _teraz()}
        _zapisz(d / "sesja.json", meta)
        _zapisz(d / "historia.json", [])
        return meta

    def sesja(self, sid: str) -> dict:
        d = self._sesja(sid)
        meta = _json(d / "sesja.json")
        return {**meta, "historia": _json(d / "historia.json", []), "przebudzenie": _json(d / "przebudzenie.json"),
                "cykl": {k: v for k, v in (_json(d / "cykl.json") or {}).items() if k != "slady"} or None}

    # ── cykl ─────────────────────────────────────────────────────────────────
    def cykl(self, sid: str, ziarno: int, prowadz: bool = True, przyjete: set | None = None) -> dict:
        from ..cykl_praxis import prowadz_magazyn, zasiej
        d = self._sesja(sid)
        meta = _json(d / "sesja.json")
        ziarno = int(ziarno)
        hist = _json(d / "historia.json", [])
        uwagi = []
        if ziarno >= ZIARNA_EKSPERYMENTOW:
            uwagi.append(f"Ziarno {ziarno} należy do puli eksperymentów rdzenia (≥ {ZIARNA_EKSPERYMENTOW}); "
                         "przebieg z panelu jest pokazowy i nie jest wpisany do rejestru ziaren.")
        if any(h["ziarno"] == ziarno for h in hist):
            uwagi.append(f"Ziarno {ziarno} było już użyte w tej sesji: rdzeń jest deterministyczny, więc filtr odrzuci duplikaty.")
        o = zasiej(meta["prawo"], meta["rzad"], ziarno, d, przyjete=przyjete)
        wpis = {"nr": len(hist) + 1, "ziarno": ziarno, "czas": _teraz(), "intuicja": o["intuicja"], "wywolania": o["wywolania"],
                "cykle_snu": o["cykle"], "koniec_dnia1": o["koniec_dnia1"], "pokrycie_TR": o["pokrycie_TR"], "seedy": o["seedy"],
                "odfiltrowane": o["filtr"], "werdykty_czuwania": o["werdykty"], "prowadzony": False}
        if prowadz:
            c = prowadz_magazyn(d, meta["prawo"], meta["rzad"])
            wpis.update(prowadzony=True, werdykty_benchmarku=c["werdykty"], doszlo_do_decyzji=c["doszlo_do_decyzji"],
                        zatrzymania=c["zatrzymania"], decyzje_do_podjecia=c["decyzje_do_podjecia"],
                        obalone_dopiero_poza_zakresem=c["obalone_dopiero_poza_zakresem"])
        hist.append(wpis)
        _zapisz(d / "historia.json", hist)
        return {"wpis": wpis, "uwagi": uwagi}

    def prowadz(self, sid: str) -> dict:
        from ..cykl_praxis import prowadz_magazyn
        d = self._sesja(sid)
        meta = _json(d / "sesja.json")
        if not (d / "przebudzenie.json").exists():
            raise BladZadania(400, "najpierw uruchom cykl (zasiej)")
        c = prowadz_magazyn(d, meta["prawo"], meta["rzad"])
        hist = _json(d / "historia.json", [])
        if hist:
            hist[-1].update(prowadzony=True, werdykty_benchmarku=c["werdykty"], doszlo_do_decyzji=c["doszlo_do_decyzji"],
                            zatrzymania=c["zatrzymania"], decyzje_do_podjecia=c["decyzje_do_podjecia"],
                            obalone_dopiero_poza_zakresem=c["obalone_dopiero_poza_zakresem"])
            _zapisz(d / "historia.json", hist)
        return {k: v for k, v in c.items() if k != "slady"}

    # ── kolejka i rejestr (na żywo z Praxis) ─────────────────────────────────
    def _opis(self, r) -> dict:
        from ..cykl_praxis import propozycja_decyzji, przeslanka, stan_pamieci
        from ..certyfikat_tezy import werdykt_rekordu
        teza = r.artifact.claim or r.title.split(" (świat", 1)[0]
        o: dict[str, Any] = {"id": r.id, "teza": teza, "przeslanka": przeslanka(teza), "stan": r.effective_state.value,
                             "wersja": r.current.number, "genealogia": next(iter(r.artifact.evidence_for), "")}
        if r.decision_memos:
            m = r.decision_memos[-1]
            o["decyzja"] = {"decyzja": m.decision.value, "powod": m.reason_code.value if m.reason_code else None,
                            "uzasadnienie": m.rationale, "operator": m.approval.operator_id, "kanal": m.approval.channel,
                            "czas": m.decided_at, "rekomendacja_widziana": m.recommendation_seen.value}
        bench = [b for b in r.benchmark_results if b.artifact_version == r.current.number]
        rec = [x for x in r.hostile_reviews if x.artifact_version == r.current.number]
        if bench:
            try:
                w = werdykt_rekordu(bench[-1].result, r.artifact.scope, r.artifact.claim)
            except ValueError as e:
                o["blad_werdyktu"] = str(e)
            else:
                pam = stan_pamieci(bench[-1].existing_solution_search)
                o.update(werdykt=w["werdykt"], klasa=w["klasa"], werdykt_w_zakresie=w["werdykt_w_zakresie"], zakres=w["zakres"], rzad=w["rzad"],
                         poza={str(p["rzad"]): p["werdykt"] for p in w["poza"]}, kontrprzyklad=w["kontrprzyklad"],
                         kontrprzyklad_rzad=w["kontrprzyklad_rzad"], pamiec_czuwania=pam,
                         propozycja=propozycja_decyzji(w["werdykt"], pam, bool(w["poza"])))
        if rec:
            o["rekomendacja"] = rec[-1].recommendation.value
            o["zarzut"] = rec[-1].strongest_objection
        pf = [c for c in r.preflight_checks if c.artifact_version == r.current.number]
        if pf and not pf[-1].passed:
            o["preflight"] = [f"{i.code}:{i.field}" for i in pf[-1].issues]
        return o

    def kolejka(self, sid: str) -> dict:
        from ..cykl_praxis import grupa_do_decyzji
        repo = self._repo(self._sesja(sid))
        opisy = [self._opis(r) for r in repo.list()]
        czeka = [o for o in opisy if "decyzja" not in o and "propozycja" in o and "rekomendacja" in o]
        zdecydowane = sorted((o for o in opisy if "decyzja" in o), key=lambda o: o["decyzja"]["czas"], reverse=True)
        w_drodze = [o for o in opisy if "decyzja" not in o and o not in czeka]
        grupy: dict[str, list[dict]] = {}
        for o in czeka:
            if o["propozycja"]["decyzja"] == "TEST":
                grupy.setdefault(o["przeslanka"], []).append(o)
        zbiorcze = []
        for a, czl in sorted(grupy.items(), key=lambda kv: (-len(kv[1]), kv[0])):
            ok = {r.id for r, _ in grupa_do_decyzji(repo, a)}
            for o in czl:
                o["zbiorczo"] = o["id"] in ok
            zbiorcze.append({"przeslanka": a, "rekordy": sorted(czl, key=lambda o: o["teza"]),
                             "do_zatwierdzenia": sorted(o["id"] for o in czl if o["zbiorczo"]),
                             "puste_poza": sum("PUSTO_SPELNIONA" in o["poza"].values() for o in czl)})
        pojedyncze = [o for o in czeka if o["propozycja"]["decyzja"] != "TEST" or not o.get("zbiorczo")]
        return {"zbiorcze": zbiorcze, "pojedyncze": sorted(pojedyncze, key=lambda o: o["teza"]), "zdecydowane": zdecydowane,
                "w_drodze": w_drodze, "licznik": {"rekordow": len(opisy), "czeka": len(czeka), "zdecydowane": len(zdecydowane),
                                                  "w_drodze": len(w_drodze),
                                                  "decyzji_czlowieka": len(zbiorcze) + len(pojedyncze)}}

    def rekord(self, sid: str, rid: str) -> dict:
        from matylda_praxis.adapters.codec import record_to_dict
        repo = self._repo(self._sesja(sid))
        try:
            r = repo.get(rid)
        except KeyError as e:
            raise BladZadania(404, f"nie ma rekordu {rid}") from e
        return {"opis": self._opis(r), "rekord": record_to_dict(r)["record"]}

    # ── decyzje człowieka ────────────────────────────────────────────────────
    def decyzja(self, sid: str, dane: dict) -> dict:
        from ..cykl_praxis import decyduj
        d = self._sesja(sid)
        decyzja = str(dane.get("decyzja", "")).strip().upper()
        operator = str(dane.get("operator", "")).strip()
        uzasadnienie = str(dane.get("uzasadnienie", "")).strip()
        if not operator or not uzasadnienie:
            raise BladZadania(400, "operator i uzasadnienie są wymagane")
        if str(dane.get("potwierdzenie", "")).strip() != decyzja or not decyzja:
            raise BladZadania(403, f"Brak zgody: aby zatwierdzić, przepisz słowo decyzji ({decyzja or '?'}).")
        kw = {k: str(dane[k]).strip() for k in ("reentry_condition", "review_date", "publication_target") if str(dane.get(k) or "").strip()}
        try:
            m = decyduj(str(d / "praxis.sqlite3"), str(dane.get("id", "")), decyzja, uzasadnienie, operator,
                        str(dane.get("powod") or "").strip().upper() or None, potwierdz=lambda req: True, kanal=KANAL, **kw)
        except KeyError as e:
            raise BladZadania(404, f"nie ma rekordu {dane.get('id')}") from e
        return {"decyzja": m.decision.value, "rekord": dane.get("id"), "kanal": m.approval.channel, "operator": m.approval.operator_id}

    def decyzja_zbiorcza(self, sid: str, dane: dict) -> dict:
        from ..cykl_praxis import decyduj_zbiorczo
        d = self._sesja(sid)
        operator = str(dane.get("operator", "")).strip()
        uzasadnienie = str(dane.get("uzasadnienie", "")).strip()
        if not operator or not uzasadnienie:
            raise BladZadania(400, "operator i uzasadnienie są wymagane")
        widziane = sorted(map(str, dane.get("ids") or []))
        slowo = str(dane.get("potwierdzenie", "")).strip()

        def potwierdz(lista):                     # zgoda obejmuje dokładnie listę, którą człowiek widział
            return sorted(rid for rid, _, _ in lista) == widziane and slowo == f"TEST {len(lista)}"

        from matylda_praxis.protocol.errors import ApprovalDenied
        try:
            return decyduj_zbiorczo(str(d / "praxis.sqlite3"), str(dane.get("przeslanka", "")), uzasadnienie, operator,
                                    pomin=tuple(dane.get("pomin") or ()), potwierdz=potwierdz, kanal=KANAL_ZBIORCZY)
        except ApprovalDenied as e:
            raise BladZadania(403, f"Brak zgody: przepisz „TEST {len(widziane)}”; lista na serwerze musi być tą, którą widzisz "
                                   "(odśwież kolejkę, jeśli coś się zmieniło).") from e

    # ── raporty (tylko odczyt) ───────────────────────────────────────────────
    def raporty(self) -> list[dict]:
        grupy = (("Rdzeń: wyniki i recenzje", RDZEN / "wyniki", "*.md"), ("Rdzeń: plany i prerejestracje", RDZEN, "*.md"),
                 ("Benchmark GSI: wyniki", LAB / "benchmarks" / "wyniki", "*.md"), ("Benchmark GSI", LAB / "benchmarks", "*.md"))
        out = []
        for grupa, kat, wzor in grupy:
            for p in sorted(kat.glob(wzor)):
                out.append({"grupa": grupa, "nazwa": p.stem, "sciezka": str(p.relative_to(LAB)), "rozmiar": p.stat().st_size,
                            "zmieniony": datetime.fromtimestamp(p.stat().st_mtime, timezone.utc).isoformat(timespec="minutes")})
        return out

    def raport(self, sciezka: str) -> dict:
        dozwolone = {r["sciezka"] for r in self.raporty()}
        if sciezka not in dozwolone:
            raise BladZadania(404, "nie ma takiego raportu")
        return {"sciezka": sciezka, "tresc": (LAB / sciezka).read_text(encoding="utf-8")}

    # ── routing ──────────────────────────────────────────────────────────────
    def obsluz(self, metoda: str, sciezka: str, dane: dict | None = None) -> tuple[int, Any]:
        s = [unquote(x) for x in urlsplit(sciezka).path.split("/") if x]
        q = dict(x.split("=", 1) for x in urlsplit(sciezka).query.split("&") if "=" in x)
        dane = dane or {}
        try:
            if s[:1] != ["api"]:
                return 404, {"blad": "nie ma takiej ścieżki"}
            s = s[1:]
            if metoda == "GET":
                if s == ["stan"]:
                    return 200, self.stan()
                if s == ["sesje"]:
                    return 200, self.sesje()
                if len(s) == 2 and s[0] == "sesje":
                    return 200, self.sesja(s[1])
                if len(s) == 3 and s[0] == "sesje" and s[2] == "kolejka":
                    return 200, self.kolejka(s[1])
                if len(s) == 4 and s[0] == "sesje" and s[2] == "rekord":
                    return 200, self.rekord(s[1], s[3])
                if s == ["raporty"]:
                    return 200, self.raporty()
                if s == ["raport"]:
                    return 200, self.raport(unquote(q.get("p", "")))
            if metoda == "POST":
                with _BLOKADA:                      # jeden zapis naraz (SQLite Praxis i pliki sesji)
                    if s == ["sesje"]:
                        return 201, self.nowa_sesja(dane.get("prawo", ""), dane.get("rzad", 3), dane.get("nazwa"))
                    if len(s) == 3 and s[0] == "sesje" and s[2] == "cykl":
                        return 200, self.cykl(s[1], dane.get("ziarno", 0), bool(dane.get("prowadz", True)))
                    if len(s) == 3 and s[0] == "sesje" and s[2] == "prowadz":
                        return 200, self.prowadz(s[1])
                    if len(s) == 3 and s[0] == "sesje" and s[2] == "decyzja":
                        return 200, self.decyzja(s[1], dane)
                    if len(s) == 3 and s[0] == "sesje" and s[2] == "decyzja-zbiorcza":
                        return 200, self.decyzja_zbiorcza(s[1], dane)
            return 404, {"blad": "nie ma takiej ścieżki"}
        except BladZadania as e:
            return e.status, {"blad": str(e)}
        except Exception as e:                       # odmowy protokołu Praxis, niezgodność decyzji z werdyktem itp.
            nazwa = type(e).__name__
            status = 409 if nazwa == "ConcurrencyConflict" else 403 if nazwa == "ApprovalDenied" else 400
            return status, {"blad": f"{nazwa}: {e}"}


TYPY = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8",
        ".svg": "image/svg+xml"}


def serwer(panel: Panel, host: str = "127.0.0.1", port: int = 7575) -> ThreadingHTTPServer:
    def zaufane_zrodlo(h) -> bool:
        """Ochrona przed DNS rebinding i obcymi stronami: Host musi być pętlą zwrotną na tym porcie,
        a Origin (gdy przeglądarka go wysyła) musi wskazywać na sam panel."""
        port = h.server.server_address[1]
        dozwolone = {f"127.0.0.1:{port}", f"localhost:{port}", f"[::1]:{port}"}
        if (h.headers.get("Host") or "") not in dozwolone:
            return False
        origin = h.headers.get("Origin")
        return origin is None or origin in {f"http://{x}" for x in dozwolone}

    class Obsluga(BaseHTTPRequestHandler):
        def _pisz(self, status: int, cialo: bytes, typ: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", typ)
            self.send_header("Content-Length", str(len(cialo)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(cialo)

        def _json(self, status: int, dane) -> None:
            self._pisz(status, json.dumps(dane, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

        def do_GET(self):  # noqa: N802
            if not zaufane_zrodlo(self):
                return self._json(403, {"blad": "dostęp tylko z panelu na 127.0.0.1"})
            sc = urlsplit(self.path).path
            if not sc.startswith("/api/"):
                nazwa = "index.html" if sc in ("/", "") else sc.lstrip("/")
                p = (STATYCZNE / nazwa).resolve()
                if p.parent == STATYCZNE.resolve() and p.is_file() and p.suffix in TYPY:
                    return self._pisz(200, p.read_bytes(), TYPY[p.suffix])
                return self._json(404, {"blad": "nie ma takiego pliku"})
            self._json(*panel.obsluz("GET", self.path))

        def do_POST(self):  # noqa: N802
            if not zaufane_zrodlo(self) or self.headers.get("X-Matylda") != "1":
                return self._json(403, {"blad": "zapis tylko z panelu (brak nagłówka X-Matylda)"})
            n = int(self.headers.get("Content-Length") or 0)
            if n > 1_000_000:
                return self._json(413, {"blad": "za duże żądanie"})
            try:
                dane = json.loads(self.rfile.read(n) or b"{}")
            except (UnicodeDecodeError, json.JSONDecodeError):
                return self._json(400, {"blad": "ciało musi być obiektem JSON"})
            if not isinstance(dane, dict):
                return self._json(400, {"blad": "ciało musi być obiektem JSON"})
            self._json(*panel.obsluz("POST", self.path, dane))

        def log_message(self, *a):
            return

    return ThreadingHTTPServer((host, port), Obsluga)
