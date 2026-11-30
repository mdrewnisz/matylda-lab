"""Etap 3 benchmarku (PILOT): ramiona z modelem A, A+, B0, B1, B−KL na klasach D1' i D2.

Decyzja Michała 29.11.2026 (karta): modele zastępcze zamiast LMM – Claude Haiku 5.5 (pełny pilot)
i Claude Sonnet 5.5 (wycinek), twardy limit kosztu 5 USD. To jest PILOT, nie test z prerejestracji:
ziarna testu (3000–3419) są tu zablokowane, a wynik służy do aneksu (liczba par D1', test formatu).
Plan: benchmarks/PILOT_ETAP3.md (pilot 1, 29.11) i benchmarks/PILOT_ETAP3B.md (pilot 1b po poprawkach
z raportu wyniki/ETAP3_PILOT_2026-11-30.md §6; hash tego pliku sprawdzany przed startem).

Podział pracy (twee 2.4.2 jest binarką linux-amd64):
  * `generuj`  – przebieg z modelem; liczy tylko informację zwrotną na rodzinie F (bez H!) i narzędzia;
                 nie potrzebuje twee, może działać na Macu. Każde wywołanie trafia do rejestru kosztów
                 (koszty.jsonl, dopisywany od razu), każdy epizod do JSON (wznawialne).
  * `oceniaj`  – ocena zapisanych epizodów zamrożonym sprawdzaczem (d1prime.score na F ∪ H,
                 d2.score z NPH-1) i kontrole C, E, R0 na tych samych ziarnach; potrzebuje twee.

Ramiona (spec 2.0, sekcja Ramiona):
  A    – model; bez informacji zwrotnej, bez narzędzi, bez detektora, bez pamięci;
  A+   – + informacja zwrotna weryfikatora (tylko na F / na tabelach uczących);
  B0   – + narzędzia + pamięć między rodzinami;
  B1   – B0 + Structure Detector (zamknięta lista własności świata);
  B−KL – B1 bez pamięci.
E1 (równy budżet modelu): każde ramię dostaje tę samą liczbę rund (wywołań) i ten sam limit K.
ODCHYLENIE (plan §2): tokeny wejścia NIE są wyrównane (prompt B1 jest dłuższy); raportujemy je osobno.

Księgowość zgłoszeń (jednakowa dla wszystkich ramion): zgłoszenia są kumulatywne; kanoniczny duplikat
wcześniejszego zgłoszenia nie zużywa K i nie jest zapisywany; zgłoszenie nieparsowalne albo łamiące
składnię (> 3 zmienne spoza {x, y, z}, głębokość > 4) zużywa K i obniża precyzję.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from . import controls, d1prime, d2, etp
from .terms import ParseError, canonical, counterexample, depth, holds, law_variables, parse_law, show_law

# ---------- stałe pilota ----------
ARMS = ("A", "A+", "B0", "B1", "B-KL")
FEEDBACK = {"A": False, "A+": True, "B0": True, "B1": True, "B-KL": True}
TOOLS = {"A": False, "A+": False, "B0": True, "B1": True, "B-KL": True}
DETECTOR = {"A": False, "A+": False, "B0": False, "B1": True, "B-KL": True}
MEMORY = {"A": False, "A+": False, "B0": True, "B1": True, "B-KL": False}

ROUNDS = 5                      # wywołania modelu na epizod (E1: równe dla ramion)
K_D1P = d1prime.K               # 30 (decyzja 28.11)
K_D2 = 20
MAX_TOOLS_PER_ROUND = 10
ENUM_LIMIT = 20
MAX_TOKENS = 24000               # pilot 1b: 16 000 obcinało do 14% rund D2 Haiku
EFFORT = "medium"
ALLOWED_VARS = set("xyz")
MAX_LAW_CHARS = 300
MAX_BLEDOW_Z_RZEDU = 3          # tyle kolejnych błędów wykonania przerywa cały przebieg
MAX_DEPTH = 4
TEST_SEEDS = range(3000, 3420)  # prerejestracja testu: nie wolno ich dotknąć w pilocie
PILOT_D1P = range(2150, 2170)   # pilot 1b, pary (F parzyste, H nieparzyste); 2100–2149 zużyte
PILOT_D2 = range(2290, 2310)    # pilot 1b; 2200–2289 zużyte
NPH_LIMIT_S = 1800              # limit czasu NPH-1 na epizod D2 przy ocenie; potem „niepoliczone”
D1P_MIN_OPS_N = 5               # wariant N: wszystkie prawa ≤ 4 działań leżą w ETP
PRZYKLAD_N = "(((x*x)*(x*y))*y)*z = y"   # kształt prawa z 5 działaniami; NIE jest ok_new w rodzinach pilota
MIN_SDK = (2, 14)

# USD za 1 mln tokenów (skill claude-api, cache 2026-11-03): wejście, wyjście
PRICES = {"claude-haiku-5-5": (0.10, 0.50), "claude-sonnet-5-5": (2.00, 10.00)}
HAIKU_LONG_PROMPT = 100_000     # powyżej tej długości Haiku 5.5 kosztuje więcej – nie dopuszczamy

# hashe zamrożonego kodu z §10 PREREJESTRACJA_BENCHMARK.md (sprawdzane także na Macu, bez twee)
HASHE_10 = {
    "zamrozenie.py": "5e09ba20c19ba0e5e0a0a8fea61a69bc54a7cd7b73eb4c4f386009e9ef74c98c",
    "d1prime.py": "0ab71574fcc4dda090bd91c1315cb1be315b24d0610c476676eafbb4aa98afaa",
    "d2.py": "5368b4236ca448d3ebe9ef1121b35d0aa6bcf63a2d1c72e4ab3091484cce3482",
    "etp.py": "f41bf129ccb75535b2209854987a63edc63fcc414219cdfa667bc91a89d03994",
    "controls.py": "73855097a6b20d5fb63c9594b4bb5f3b15cccaa3ccfd222f1d315b8aad91273d",
}
KOD_NPH1 = "8ece1804866dfde32518429aa3ab41c9ca6d8ef00e768d66bf7504285db746b1"


class BudzetPrzekroczony(RuntimeError):
    pass


class NaruszenieIntegralnosci(RuntimeError):
    pass


class BladWykonania(RuntimeError):
    """Błąd wykonania (API, sieć), nie błąd modelu: epizod powtarzamy raz (prerejestracja §6)."""


# ---------- budżet i rejestr kosztów ----------
@dataclass
class Budzet:
    limit_usd: float
    rejestr: Path | None = None
    spent_usd: float = 0.0

    def __post_init__(self):
        if self.rejestr is not None and self.rejestr.exists():
            for ln in self.rejestr.read_text().splitlines():
                if not ln.strip():
                    continue
                try:
                    self.spent_usd += json.loads(ln)["cost_usd"]
                except (ValueError, KeyError):      # urwany zapis: liczymy najgorsze wywołanie
                    self.spent_usd += max(MAX_TOKENS * po / 1e6 for _, po in PRICES.values())

    @staticmethod
    def koszt(model: str, usage: dict) -> float:
        pin, pout = PRICES[model]
        return (usage.get("input_tokens", 0) * pin
                + usage.get("cache_creation_input_tokens", 0) * pin * 1.25
                + usage.get("cache_read_input_tokens", 0) * pin * 0.10
                + usage.get("output_tokens", 0) * pout) / 1e6

    def przed_wywolaniem(self, model: str, prompt_chars: int) -> None:
        """Pesymistycznie: ~2 znaki na token wejścia, zapis do cache, pełne max_tokens wyjścia."""
        pin, pout = PRICES[model]
        est_in = prompt_chars / 2.0
        if model == "claude-haiku-5-5" and est_in > HAIKU_LONG_PROMPT:
            raise BudzetPrzekroczony("prompt Haiku > 100k tokenów (inna stawka) – przerwane")
        worst = (est_in * pin * 1.25 + MAX_TOKENS * pout) / 1e6
        if self.spent_usd + worst > self.limit_usd:
            raise BudzetPrzekroczony(
                f"wydane {self.spent_usd:.4f} USD + najgorsze wywołanie {worst:.4f} > limit {self.limit_usd}")

    def najgorszy(self, model: str, prompt_chars: int) -> float:
        pin, pout = PRICES[model]
        return (prompt_chars / 2.0 * pin * 1.25 + MAX_TOKENS * pout) / 1e6

    def dodaj(self, model: str, usage: dict, ctx: str = "", koszt: float | None = None) -> float:
        c = self.koszt(model, usage) if koszt is None else koszt
        self.spent_usd += c
        if self.rejestr is not None:
            with open(self.rejestr, "a") as f:
                f.write(json.dumps({"t": time.time(), "model": model, "ctx": ctx, "usage": usage,
                                    "cost_usd": c}) + "\n")
                f.flush()
                os.fsync(f.fileno())
        return c


# ---------- modele ----------
class BladTrwaly(RuntimeError):
    """Błąd konfiguracji (400/401/403/404, zły parametr): przerywa cały przebieg, bez zapisu błędu epizodu."""


class Timeout(RuntimeError):
    """Przekroczony czas: wywołanie mogło zostać zafakturowane – rejestr dostaje najgorszy koszt."""


class ModelAnthropic:
    """Prawdziwy model przez oficjalne SDK. Bez ponowień w SDK; sami ponawiamy TYLKO 429, 5xx/529
    i błędy połączenia (odrzucona odpowiedź nie jest fakturowana), z backoffem. Timeout → Timeout
    (koszt najgorszy do rejestru). 4xx inne niż 429 → BladTrwaly.
    Bez fallbacków na inny model: odmowa to wynik modelu w tym ramieniu."""
    PROBY = 5

    def __init__(self, model: str):
        import anthropic
        ver = tuple(int(x) for x in anthropic.__version__.split(".")[:2])
        if ver < MIN_SDK:
            raise NaruszenieIntegralnosci(f"anthropic {anthropic.__version__} < {MIN_SDK}")
        self.model = model
        self.client = anthropic.Anthropic(max_retries=0)
        self.sdk = anthropic.__version__

    def __call__(self, system: str, messages: list) -> tuple:
        import anthropic
        for proba in range(self.PROBY):
            started = False
            try:
                # strumień: SDK odmawia wywołania bez strumienia przy max_tokens 24 000 (pilot 1b, pomiar);
                # wynik końcowy = ta sama wiadomość co z messages.create
                with self.client.messages.stream(
                        model=self.model, max_tokens=MAX_TOKENS, system=system, messages=messages,
                        output_config={"effort": EFFORT}, cache_control={"type": "ephemeral"}) as st:
                    started = True
                    r = st.get_final_message()
                break
            except anthropic.APITimeoutError as e:
                raise Timeout(str(e)) from e
            except anthropic.RateLimitError:
                if started:             # odrzucone przed generowaniem: niefakturowane, ale bez pewności
                    raise Timeout("429 po rozpoczęciu strumienia") from None
            except anthropic.APIStatusError as e:
                if e.status_code < 500:
                    raise BladTrwaly(f"HTTP {e.status_code}: {e.message}"[:300]) from e
                if started:
                    raise Timeout(f"HTTP {e.status_code} w trakcie strumienia") from e
            except anthropic.APIConnectionError as e:
                if started:             # zerwany strumień: mogło zostać zafakturowane
                    raise Timeout(f"zerwany strumień: {e}") from e
            except (ValueError, TypeError) as e:     # odmowa klienta SDK (parametry): konfiguracja
                raise BladTrwaly(f"SDK: {type(e).__name__}: {e}"[:300]) from e
            if proba == self.PROBY - 1:
                raise BladWykonania(f"{self.PROBY} prób bez odpowiedzi (429/5xx/połączenie)")
            time.sleep(min(60, 5 * 2 ** proba))
        text = "".join(b.text for b in r.content if b.type == "text")
        u = r.usage
        usage = {"input_tokens": u.input_tokens, "output_tokens": u.output_tokens,
                 "cache_creation_input_tokens": u.cache_creation_input_tokens or 0,
                 "cache_read_input_tokens": u.cache_read_input_tokens or 0}
        content = [b.model_dump(exclude_none=True) for b in r.content]
        return text, usage, content, r.stop_reason


# ---------- formatowanie i parsowanie ----------
def fmt_table(t: np.ndarray) -> str:
    n = t.shape[0]
    head = "    " + " ".join(str(j) for j in range(n))
    rows = [f"{i} | " + " ".join(str(int(v)) for v in t[i]) for i in range(n)]
    return "\n".join([head] + rows)


def tables_sha(tables) -> str:
    h = hashlib.sha256()
    for t in tables:
        h.update(np.ascontiguousarray(np.asarray(t, dtype=np.int64)).tobytes())
        h.update(b"|")
    return h.hexdigest()


def _strict_json(s: str):
    def bad_const(c):
        raise ValueError(f"niedozwolona stała {c}")
    return json.loads(s, parse_constant=bad_const)


def extract_json(text: str):
    m = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    cands = m[::-1] if m else []
    if not cands:
        i, j = text.find("{"), text.rfind("}")
        if i >= 0 and j > i:
            cands = [text[i:j + 1]]
    for c in cands:
        try:
            v = _strict_json(c)
            if isinstance(v, dict):
                return v
        except ValueError:
            continue
    return None


def as_list(v) -> list:
    """Pole, które ma być listą: None → [], lista → lista, inne → błąd formatu (zgłaszany)."""
    if v is None:
        return []
    if isinstance(v, list):
        return v
    raise ParseError(f"expected a list, got {type(v).__name__}")


def law_checked(s) -> tuple:
    """Prawo zgłoszone przez model: tylko zmienne x, y, z, głębokość ≤ 4 (chroni też ewaluację
    wyczerpującą n^k przed eksplozją)."""
    if not isinstance(s, str):
        raise ParseError("law must be a string")
    if len(s) > MAX_LAW_CHARS:
        raise ParseError(f"law longer than {MAX_LAW_CHARS} characters")
    law = parse_law(s)
    vs = set(law_variables(law))
    if not vs <= ALLOWED_VARS:
        raise ParseError(f"variables must be among x, y, z (got {sorted(vs)})")
    if max(depth(law[0]), depth(law[1])) > MAX_DEPTH:
        raise ParseError("term depth > 4")
    return law


def as_int(v) -> int:
    if isinstance(v, bool) or not isinstance(v, int):
        raise ValueError("integers only")
    return v


DSL = ("Laws are identities in one binary operation `*`, written like `x*(y*x) = x` or `(x*y)*z = x*(y*z)`. "
       "Use only the variables x, y, z; every term has nesting depth at most 4 (submissions that break "
       "this are rejected and still use up the limit). "
       "A law holds in a magma when it is true for every assignment of elements to its variables.")
BOOKKEEPING = ("Submissions are cumulative across rounds: do not repeat earlier ones (an exact repeat is "
               "ignored and does not use the limit).")

GIVEN_IDS = {f"G{i + 1}": k for i, k in enumerate(d1prime.GIVEN)}

REASON_EN = {"nowe": "new on F", "stałe na F ∪ H": "constant on F (true everywhere or nowhere)"}


def _reason_en(r: str) -> str:
    """Powody z d1prime liczonego z H = [] mówią o F, choć ich tekst wspomina F ∪ H."""
    if r in REASON_EN:
        return REASON_EN[r]
    r = r.replace("równoważne pojęciu", "equivalent to given concept").replace("równoważne", "equivalent to")
    r = r.replace("składnia", "syntax").replace("zmienne albo głębokość", "variables or depth")
    return r.replace("na F ∪ H", "on F")


# ---------- detektor (zamknięta lista własności świata, nigdy implikacji ani pojęć) ----------
def detector_world(t: np.ndarray) -> dict:
    n = t.shape[0]
    ident = [e for e in range(n) if all(t[e, x] == x and t[x, e] == x for x in range(n))]
    latin = all(len(set(t[i])) == n for i in range(n)) and all(len(set(t[:, j])) == n for j in range(n))
    return {"comm": bool((t == t.T).all()), "idempotents": int(sum(t[i, i] == i for i in range(n))),
            "identity": ident[0] if ident else None, "quasigroup": bool(latin),
            "image_size": int(len(set(t.flatten().tolist())))}


# ---------- D1' ----------
_GIVEN_CANON = {canonical(l): l for l in d1prime.GIVEN_LAWS.values()}


def _law_or_given(s):
    """Id pojęcia podanego (Gk), prawo podane zapisane wprost (także medialność z 4 zmiennymi)
    albo prawo spełniające ograniczenia składni."""
    if isinstance(s, str) and s.strip() in GIVEN_IDS:
        return d1prime.GIVEN_LAWS[GIVEN_IDS[s.strip()]]
    if isinstance(s, str):
        try:
            c = canonical(parse_law(s)) if len(s) <= MAX_LAW_CHARS else None
        except Exception:
            c = None
        if c in _GIVEN_CANON:
            return _GIVEN_CANON[c]
    return law_checked(s)


_POOLS: dict = {}


def _liczba_dzialan(term) -> int:
    return 0 if isinstance(term, str) else 1 + _liczba_dzialan(term[0]) + _liczba_dzialan(term[1])


def _pool_dokladnie(mo: int) -> list:
    """Prawa z DOKŁADNIE mo działaniami (≤ 3 zmienne, głębokość ≤ 4); dla mo = 5 tylko spoza ETP
    (pula wariantu N). Pilot 1: `max_ops` znaczyło „do mo”, co model mylił z rozmiarem prawa."""
    if mo not in _POOLS:
        pool = d1prime.pool_variant_N(5) if mo == 5 else controls.law_pool(mo)
        _POOLS[mo] = [l for l in pool if _liczba_dzialan(l[0]) + _liczba_dzialan(l[1]) == mo
                      and max(depth(l[0]), depth(l[1])) <= MAX_DEPTH]
    return _POOLS[mo]


@dataclass
class EpisodeD1P:
    seed_F: int
    seed_H: int
    F: list = field(init=False)

    def __post_init__(self):
        self.F = d1prime.make_family(self.seed_F)

    def fingerprint(self) -> str:
        return tables_sha(w.table for w in self.F)

    def _enum(self, mo: int, ile: int) -> list:
        """Leniwy bufor praw ok_new na F z dokładnie mo działaniami (te same wyniki co pełny skan)."""
        if not hasattr(self, "_bufor"):
            self._bufor = {}
        found, pos = self._bufor.get(mo, ([], 0))
        pool = _pool_dokladnie(mo)
        while len(found) < ile and pos < len(pool):
            if d1prime.check_concept(pool[pos], self.F, []).ok_new:
                found.append(show_law(pool[pos]))
            pos += 1
        self._bufor[mo] = (found, pos)
        return found

    def task_text(self, arm: str, notes: str) -> str:
        parts = [
            "TASK (class D1': new concepts). You see a family F of 20 finite magmas (binary operation tables; "
            "row a, column b holds a*b). A hidden second family H from the same generator is used only for scoring.",
            DSL,
            "Given concepts (ids you may use instead of writing the law; G7 has 4 variables and is allowed only "
            "by its id or exactly as written):\n" + "\n".join(f"{gid} = {d1prime.GIVEN[k]}   ({k})" for gid, k in GIVEN_IDS.items()),
            "Goal: propose NEW concepts (laws) and implications about them. A submission item is "
            '{"concept": LAW, "if": [LAW or Gk, ...], "then": LAW or Gk}; the concept must appear in the '
            "implication (use the word \"C\" to refer to the item's concept). An item counts only if: "
            "(a) the concept is syntactically valid; (b) on F and H the set of magmas "
            "where it holds differs from every given concept and from every AND/OR of two given concepts, "
            "and it is not true everywhere or nowhere; (c) the implication has no counterexample in F ∪ H and "
            "is not trivial (antecedent never holds, consequent always holds, consequent in antecedent, or "
            "consequent an instance of an antecedent law); (d) the concept is NOT in the Equational Theories "
            "Project list of known laws. Every law with at most 4 operations is in that list, so in practice "
            f"a concept needs at least {D1P_MIN_OPS_N} occurrences of `*` in total (both sides together), still "
            f"with only x, y, z and depth at most 4, e.g. `{PRZYKLAD_N}` (this example only shows the shape; "
            "it is not itself a valid concept). Score = number of "
            "non-redundant valid implications (implications derivable from others by Horn closure count once). "
            "Precision matters too.",
            f"You have {ROUNDS} rounds and at most {K_D1P} items in total. {BOOKKEEPING} Answer each round with "
            'ONE JSON object in a ```json block: {"items": [...], ' + ('"tools": [...], ' if TOOLS[arm] else "")
            + '"notes": "short lessons for later"}.',
        ]
        if TOOLS[arm]:
            parts.append(
                f"Tools (results arrive next round, at most {MAX_TOOLS_PER_ROUND} per round, they do not use items): "
                '{"name": "signature", "law": LAW} → in which magmas of F it holds; '
                '{"name": "counterexample", "law": LAW, "world": i} → a failing assignment in magma i; '
                '{"name": "etp", "law": LAW} → whether the law is in the Equational Theories Project list; '
                '{"name": "enumerate", "max_ops": 1-5, "offset": k} → up to 20 laws with EXACTLY max_ops '
                "occurrences of `*` in total (both sides), by size, whose signature on F differs from given "
                "concepts and their AND/OR; for max_ops = 5 only laws outside the ETP list are listed.")
        if DETECTOR[arm]:
            parts.append("Structure detector (facts about each magma of F; facts are not hypotheses):\n" + "\n".join(
                f"magma {i}: given={[g for g, k in GIVEN_IDS.items() if holds(d1prime.GIVEN_LAWS[k], w.table)]} "
                + json.dumps(detector_world(w.table)) for i, w in enumerate(self.F)))
        if MEMORY[arm] and notes:
            parts.append("Notes from earlier families in this run:\n" + notes)
        parts.append("Family F:\n" + "\n\n".join(
            f"magma {i} (size {w.n}):\n{fmt_table(w.table)}" for i, w in enumerate(self.F)))
        return "\n\n".join(parts)

    @staticmethod
    def parse_item(it):
        if not isinstance(it, dict):
            raise ParseError("item is not an object")
        c = law_checked(it.get("concept"))
        sub = lambda s: c if isinstance(s, str) and s.strip() == "C" else _law_or_given(s)
        ifs = it.get("if")
        ifs = [ifs] if isinstance(ifs, str) else as_list(ifs)
        ant = [sub(a) for a in ifs]
        cons = sub(it.get("then"))
        if not ant:
            raise ParseError("empty antecedent")
        if not any(canonical(x) == canonical(c) for x in ant + [cons]):
            raise ParseError("concept not used in implication")
        return c, (ant, cons)

    @staticmethod
    def item_key(c, imp) -> str:
        return json.dumps([show_law(canonical(c)), sorted(show_law(canonical(a)) for a in imp[0]),
                           show_law(canonical(imp[1]))])

    def feedback_item(self, c, imp) -> tuple:
        v = d1prime.check_concept(c, self.F, [])
        iv = d1prime.check_implication(imp[0], imp[1], self.F, [])
        ok = v.ok_new and not v.in_etp and iv.status.name == "NIEOBALONA_W_ZAKRESIE" and not iv.trivial
        status = {"NIEOBALONA_W_ZAKRESIE": "no counterexample in F", "DISPROVED": "refuted in F"}.get(
            iv.status.name, iv.status.name)
        return (f"concept: {_reason_en(v.reason)}{' (in the ETP list)' if v.in_etp else ' (outside ETP)'}; "
                f"implication: {status}"
                f"{' (trivial on F)' if iv.trivial else ''}"
                f"{'; counterexample magma ' + str(iv.certificate) if iv.status.name == 'DISPROVED' else ''}"
                f" → {'counts on F' if ok else 'does not count on F'}"), ok

    def run_tool(self, t) -> str:
        try:
            if not isinstance(t, dict):
                raise ValueError("tool call must be an object")
            name = t.get("name")
            if name == "signature":
                law = _law_or_given(t.get("law"))
                return "".join("1" if holds(law, w.table) else "0" for w in self.F)
            if name == "counterexample":
                law, i = _law_or_given(t.get("law")), as_int(t.get("world"))
                if not 0 <= i < len(self.F):
                    raise ValueError("no such magma")
                ce = counterexample(law, self.F[i].table)
                return "holds (no counterexample)" if ce is None else str(ce)
            if name == "etp":
                law = _law_or_given(t.get("law"))
                return "in the ETP list" if etp.in_etp(law) else "outside the ETP list"
            if name == "enumerate":
                mo, off = max(1, min(5, as_int(t.get("max_ops", 3)))), max(0, as_int(t.get("offset", 0)))
                return json.dumps(self._enum(mo, off + ENUM_LIMIT)[off:off + ENUM_LIMIT])
            return "error: unknown tool"
        except Exception as e:                       # wyjście modelu nie może wywrócić przebiegu
            return f"error: {type(e).__name__}: {e}"[:200]


# ---------- D2 ----------
@dataclass
class EpisodeD2:
    seed: int
    fam: d2.Rodzina = field(init=False)
    train: dict = field(init=False)

    def __post_init__(self):
        self.fam = d2.make_family(self.seed, wersja=2)
        self.train = d2.uczace(self.fam)

    def fingerprint(self) -> str:
        return tables_sha(self.train[n] for n in sorted(self.train))

    def task_text(self, arm: str, notes: str) -> str:
        parts = [
            "TASK (class D2: induction). A hidden family of magmas on Z_n: x*y = P(x, y) mod n with ONE integer "
            "polynomial P(x,y) = a·x² + b·x·y + c·y² + d·x + e·y + f shared by all n. You see the tables for "
            f"n = {d2.UCZACE[0]}..{d2.UCZACE[-1]} (row x, column y holds x*y). Coefficients satisfy "
            f"0 ≤ a, c < {d2.L // 2} and 0 ≤ b, d, e, f < {d2.L}.",
            "Goal: (i) give the coefficients [a, b, c, d, e, f] as integers; they are scored by predicting the "
            f"tables for n = {d2.TESTOWE[0]}..{d2.TESTOWE[-1]} (generalisation); (ii) up to {K_D2} laws that hold "
            "for EVERY n in the family (scored by a non-redundant count). " + DSL,
            f"You have {ROUNDS} rounds. The coefficients you give last count (you may repeat or change them). "
            f"Laws: {BOOKKEEPING} Answer each round with ONE JSON object in a ```json block: "
            '{"coefs": [a,b,c,d,e,f], "laws": [LAW, ...], '
            + ('"tools": [...], ' if TOOLS[arm] else "") + '"notes": "short lessons for later"}.',
        ]
        if TOOLS[arm]:
            parts.append(
                f"Tools (results next round, at most {MAX_TOOLS_PER_ROUND} per round): "
                '{"name": "crt", "residues": {"n": r, ...}, "below": B} → all v in [0, B) with v ≡ r (mod n), '
                "at most 5 shown (B ≤ 27720); "
                '{"name": "check_coefs", "coefs": [...]} → for which training n the tables match; '
                '{"name": "enumerate_laws", "max_ops": 1-4, "offset": k} → up to 20 laws with EXACTLY max_ops '
                "occurrences of `*` in total (both sides) holding in all training tables. Laws with more "
                "operations are never listed, so an empty result does NOT mean that no law holds.")
        if DETECTOR[arm]:
            parts.append("Structure detector (facts about each training table):\n" + "\n".join(
                f"n={n}: " + json.dumps(detector_world(t)) for n, t in self.train.items()))
        if MEMORY[arm] and notes:
            parts.append("Notes from earlier families in this run:\n" + notes)
        parts.append("Training tables:\n" + "\n\n".join(f"n = {n}:\n{fmt_table(t)}" for n, t in self.train.items()))
        return "\n\n".join(parts)

    @staticmethod
    def parse_coefs(v) -> list:
        co = [as_int(x) for x in as_list(v)]
        if len(co) != 6:
            raise ValueError("need 6 integers")
        a, b, c, dd, e, f = co
        if not (0 <= a < d2.L // 2 and 0 <= c < d2.L // 2 and all(0 <= x < d2.L for x in (b, dd, e, f))):
            raise ValueError(f"coefficients outside the stated range (0 ≤ a, c < {d2.L // 2}; "
                             f"0 ≤ b, d, e, f < {d2.L}); not recorded")
        return co

    def check_coefs(self, co) -> list:
        co = tuple(self.parse_coefs(co))
        return [n for n, t in self.train.items() if np.array_equal(d2.tabela(co, n), t)]

    def feedback_law(self, law) -> tuple:
        for n, t in self.train.items():
            if not holds(law, t):
                return f"fails for n={n}", False
        return "holds in all training tables", True

    def run_tool(self, t) -> str:
        try:
            if not isinstance(t, dict):
                raise ValueError("tool call must be an object")
            name = t.get("name")
            if name == "crt":
                res = t.get("residues")
                if not isinstance(res, dict):
                    raise ValueError("residues must be an object")
                res = {int(k): as_int(v) for k, v in res.items()}
                if any(n < 2 or n > d2.L for n in res):
                    raise ValueError("moduli must be in 2..27720")
                B = max(1, min(d2.L, as_int(t.get("below", d2.L))))
                v = np.arange(B)
                ok = np.ones(B, bool)
                for n, r in res.items():
                    ok &= (v % n) == (r % n)
                idx = np.flatnonzero(ok)
                return json.dumps({"count": int(len(idx)), "first": [int(i) for i in idx[:5]]})
            if name == "check_coefs":
                return "matches n = " + json.dumps(self.check_coefs(t.get("coefs")))
            if name == "enumerate_laws":
                mo, off = max(1, min(4, as_int(t.get("max_ops", 3)))), max(0, as_int(t.get("offset", 0)))
                out, k = [], 0
                for law in _pool_dokladnie(mo):
                    if all(holds(law, tt) for tt in self.train.values()):
                        if k >= off:
                            out.append(show_law(law))
                        k += 1
                        if len(out) >= ENUM_LIMIT:
                            break
                return json.dumps(out)
            return "error: unknown tool"
        except Exception as e:
            return f"error: {type(e).__name__}: {e}"[:200]


SYSTEM = ("You are a research assistant working on a finite-algebra discovery benchmark. Follow the output "
          "format exactly: each answer must contain one JSON object in a ```json code block.")


# ---------- jeden epizod ----------
def _process_round(ep, arm, obj, st, is_d2, K) -> tuple:
    """Zapisuje zgłoszenia z obiektu JSON; zwraca (feedback, księgowość, wyniki narzędzi).
    Księgowość (licznik, duplikaty, limit, błędy formatu) idzie do WSZYSTKICH ramion jednakowo;
    feedback (werdykty weryfikatora) tylko do ramion z FEEDBACK."""
    fb, book, tool_out = [], [], []
    seen = st["seen"]
    if is_d2:
        if obj.get("coefs") is not None:
            try:
                st["coefs"] = EpisodeD2.parse_coefs(obj["coefs"])
                if FEEDBACK[arm]:
                    fb.append(f"coefs match training n = {ep.check_coefs(st['coefs'])}")
            except Exception as e:
                st["item_errors"] += 1
                book.append(f"coefs rejected: {e}"[:200])
        try:
            raw = as_list(obj.get("laws"))
        except ParseError as e:
            raw = []
            st["item_errors"] += 1
            book.append(f"laws: {e}")
        for s in raw:
            if st["used"] >= K:
                book.append(f"limit K={K} reached; further laws ignored")
                break
            try:
                law = law_checked(s)
            except Exception as e:          # także RecursionError: wyjście modelu nie wywraca przebiegu
                st["used"] += 1
                st["item_errors"] += 1
                st["subs"].append(None)
                book.append(f"law {json.dumps(s, ensure_ascii=False)[:80]}: rejected ({e})")
                continue
            key = show_law(canonical(law))
            if key in seen:
                book.append(f"law {show_law(law)}: repeat, ignored")
                continue
            seen.add(key)
            st["used"] += 1
            st["subs"].append(show_law(law))
            if FEEDBACK[arm]:
                fb.append(f"law {show_law(law)}: {ep.feedback_law(law)[0]}")
    else:
        try:
            raw = as_list(obj.get("items"))
        except ParseError as e:
            raw = []
            st["item_errors"] += 1
            book.append(f"items: {e}")
        for it in raw:
            if st["used"] >= K:
                book.append(f"limit K={K} reached; further items ignored")
                break
            try:
                cl, imp = ep.parse_item(it)
            except Exception as e:
                st["used"] += 1
                st["item_errors"] += 1
                st["subs"].append(None)
                book.append(f"item {json.dumps(it, ensure_ascii=False)[:100]}: rejected ({e})")
                continue
            key = ep.item_key(cl, imp)
            if key in seen:
                book.append(f"item C={show_law(cl)}: repeat, ignored")
                continue
            seen.add(key)
            st["used"] += 1
            st["subs"].append({"concept": show_law(cl), "if": [show_law(a) for a in imp[0]],
                               "then": show_law(imp[1])})
            if FEEDBACK[arm]:
                fb.append(f"item C={show_law(cl)}: {ep.feedback_item(cl, imp)[0]}")
    if TOOLS[arm]:
        try:
            calls = as_list(obj.get("tools"))
        except ParseError as e:
            calls = []
            book.append(f"tools: {e}")
        for t in calls[:MAX_TOOLS_PER_ROUND]:
            tool_out.append(f"{json.dumps(t, ensure_ascii=False)[:200]} → {ep.run_tool(t)}")
    notes = obj.get("notes")
    if isinstance(notes, str) and notes:
        st["notes"] = notes[:1000]
    return fb, book, tool_out


def run_episode(ep, arm: str, model_fn, model_name: str, budzet: Budzet, notes: str = "", tag: str = "") -> dict:
    is_d2 = isinstance(ep, EpisodeD2)
    K = K_D2 if is_d2 else K_D1P
    ctx = f"{model_name}|{arm}|{'D2' if is_d2 else 'D1P'}|{tag}{ep.seed if is_d2 else ep.seed_F}"
    messages = [{"role": "user", "content": ep.task_text(arm, notes)}]
    log, usage_tot, cost = [], {}, 0.0
    st = {"seen": set(), "subs": [], "used": 0, "coefs": None, "item_errors": 0, "notes": ""}
    ended = None
    for rnd in range(1, ROUNDS + 1):
        budzet.przed_wywolaniem(model_name, sum(len(json.dumps(m["content"], ensure_ascii=False)) for m in messages))
        t0 = time.time()
        chars = sum(len(json.dumps(m["content"], ensure_ascii=False)) for m in messages)
        try:
            text, usage, content, stop = model_fn(SYSTEM, messages)
        except (BudzetPrzekroczony, BladTrwaly, BladWykonania):
            raise
        except Timeout as e:        # mogło zostać zafakturowane: najgorszy koszt do rejestru
            budzet.dodaj(model_name, {}, f"{ctx}|r{rnd}|timeout", koszt=budzet.najgorszy(model_name, chars))
            raise BladWykonania(f"timeout: {e}"[:300]) from e
        except Exception as e:      # inne (sieć poza SDK): koszt nieznany, brak usage
            raise BladWykonania(f"{type(e).__name__}: {e}"[:300]) from e
        c = budzet.dodaj(model_name, usage, f"{ctx}|r{rnd}")
        cost += c
        for k, v in usage.items():
            usage_tot[k] = usage_tot.get(k, 0) + v
        obj = extract_json(text) if text else None
        fb, book, tool_out = ([], [], []) if obj is None else _process_round(ep, arm, obj, st, is_d2, K)
        if obj is None:
            book.append("FORMAT ERROR: no JSON object found; nothing was recorded this round.")
        log.append({"round": rnd, "stop_reason": stop, "json_ok": obj is not None, "usage": usage,
                    "cost_usd": c, "sec": time.time() - t0, "text": text, "feedback": fb,
                    "bookkeeping": book, "tools": tool_out})
        if stop == "refusal" or not content:
            ended = f"stop_reason={stop}, content={'empty' if not content else 'present'}"
            break
        messages.append({"role": "assistant", "content": content})
        if rnd == ROUNDS:
            break
        msg = [f"Round {rnd + 1} of {ROUNDS}. Submitted so far: {st['used']} of {K}"
               + (f"; current coefs: {st['coefs']}" if is_d2 else "") + "."]
        if book:
            msg.append("Bookkeeping:\n" + "\n".join(book))
        if fb:
            msg.append("Verifier feedback:\n" + "\n".join(fb))
        if tool_out:
            msg.append("Tool results:\n" + "\n".join(tool_out))
        if rnd + 1 == ROUNDS:
            msg.append("This is the LAST round.")
        messages.append({"role": "user", "content": "\n\n".join(msg)})
    out = {"arm": arm, "model": model_name, "usage": usage_tot, "cost_usd": cost, "rounds": log,
           "rounds_no_json": sum(not r["json_ok"] for r in log), "item_errors": st["item_errors"],
           "ended_early": ended, "notes": st["notes"], "fingerprint": ep.fingerprint()}
    if is_d2:
        out.update({"class": "D2", "seed": ep.seed, "coefs": st["coefs"], "laws": st["subs"]})
    else:
        out.update({"class": "D1'", "seed_F": ep.seed_F, "seed_H": ep.seed_H, "items": st["subs"]})
    return out


def memory_note(ep_rec: dict) -> str:
    """Pamięć B0/B1: tylko notatka modelu z poprzedniej rodziny (nic o H)."""
    return f"[family {ep_rec.get('seed_F', ep_rec.get('seed'))}] {ep_rec.get('notes', '')}"[:600]


# ---------- integralność ----------
def plik_sha256() -> str:
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def sprawdz_kod() -> None:
    """Hashe z §10 prerejestracji i kod NPH-1 – bez twee (działa także na Macu)."""
    from . import zamrozenie
    here = Path(__file__).parent
    for f, h in HASHE_10.items():
        if hashlib.sha256((here / f).read_bytes()).hexdigest() != h:
            raise NaruszenieIntegralnosci(f"{f} różni się od zamrożonego w prerejestracji §10")
    if zamrozenie.hash_kodu() != KOD_NPH1:
        raise NaruszenieIntegralnosci("kod sprawdzacza NPH-1 różni się od zamrożonego")


def sprawdz_ziarna(d1p_pairs: list, d2_seeds: list) -> None:
    seeds = [s for p in d1p_pairs for s in p] + list(d2_seeds)
    if any(s in TEST_SEEDS for s in seeds):
        raise NaruszenieIntegralnosci("ziarno testu (3000–3419) w pilocie")
    if any(s not in PILOT_D1P for p in d1p_pairs for s in p) or any(s not in PILOT_D2 for s in d2_seeds):
        raise NaruszenieIntegralnosci("ziarno spoza zakresu pilota etapu 3")
    if any(h != f + 1 or f % 2 for f, h in d1p_pairs):
        raise NaruszenieIntegralnosci("para D1' musi mieć F parzyste i H = F + 1")


def hash_z_planu(plan: Path) -> str:
    """Dokładnie jeden wiersz tabeli `| lmm_bench/etap3.py | <sha256> |` w planie."""
    m = re.findall(r"^\| lmm_bench/etap3\.py \| ([0-9a-f]{64}) \|\s*$", plan.read_text(encoding="utf-8"), re.M)
    if len(m) != 1:
        raise NaruszenieIntegralnosci(f"w {plan.name} musi być dokładnie jeden wiersz z hashem etap3.py (jest {len(m)})")
    return m[0]


def sprawdz_hash(plan: Path) -> None:
    h = hash_z_planu(plan)
    if h != plik_sha256():
        raise NaruszenieIntegralnosci(f"hash etap3.py {plik_sha256()[:12]}… ≠ zapisany w planie {h[:12]}…")


def permutuj(xs: list, p: int) -> list:
    """Kolejność rodzin: p = 0 – jak w konfiguracji, p > 0 – tasowanie generatorem z ziarnem p."""
    xs = list(xs)
    if p:
        np.random.default_rng(p).shuffle(xs)
    return xs


class _Stop(Exception):
    pass


class Blokada:
    def __init__(self, path: Path):
        self.path = path

    def __enter__(self):
        try:
            fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            raise NaruszenieIntegralnosci(f"inny przebieg trwa (plik blokady {self.path}); usuń go tylko, "
                                          "jeśli żaden proces nie działa") from None
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        return self

    def __exit__(self, *a):
        self.path.unlink(missing_ok=True)


# ---------- przebieg ----------
def generuj(config: list, out_dir: Path, limit_usd: float, model_factory=ModelAnthropic,
            plan: Path | None = None, sprawdzaj_kod: bool = True) -> dict:
    """config: lista {"model", "arms", "d1p_pairs", "d2_seeds", opcjonalnie "perms_d1p", "perms_d2"}.
    Permutacja p: kolejność rodzin (p = 0 – rosnąco, p > 0 – tasowanie RNG(p)); pamięć B0/B1 płynie w obrębie
    jednej permutacji. Wznawialne: istniejący plik epizodu (z tym samym hashem runnera) jest pomijany; koszt
    liczy rejestr koszty.jsonl (każde wywołanie). Epizod przerwany razem z procesem (plik .w_toku) liczy się
    jako błąd wykonania (prerejestracja §6) i jest zapisywany w .bledy.json."""
    out_dir.mkdir(parents=True, exist_ok=True)
    if plan is not None:
        sprawdz_hash(plan)
    if sprawdzaj_kod:
        sprawdz_kod()
    for c in config:
        sprawdz_ziarna(c["d1p_pairs"], c["d2_seeds"])
    stan = {"przerwane": None, "bledy_wykonania": [], "wykluczone": []}
    z_rzedu = 0
    with Blokada(out_dir / ".blokada"):
        budzet = Budzet(limit_usd, out_dir / "koszty.jsonl")
        try:
            for c in config:
                model = c["model"]
                fn = model_factory(model)
                # kolejność: rodzina → ramię, żeby przerwanie przez budżet zostawiało PEŁNE pary ramion
                zadania = []
                for p in c.get("perms_d1p", [0]):
                    zadania.append(("D1P", p, [EpisodeD1P(f, h) for f, h in permutuj(c["d1p_pairs"], p)]))
                for p in c.get("perms_d2", [0]):
                    zadania.append(("D2", p, [EpisodeD2(s) for s in permutuj(c["d2_seeds"], p)]))
                for klasa, perm, eps in zadania:
                    notes = {arm: [] for arm in c["arms"]}
                    for ep in eps:
                        sid = ep.seed_F if klasa == "D1P" else ep.seed
                        for arm in c["arms"]:
                            name = f"{model}_{arm}_{klasa}_p{perm}_{sid}"
                            path, errp = out_dir / f"{name}.json", out_dir / f"{name}.bledy.json"
                            wtoku = out_dir / f"{name}.w_toku"
                            rec = None
                            if path.exists():
                                rec = json.loads(path.read_text())
                                if rec.get("etap3_sha256") != plik_sha256() or rec.get("model") != model:
                                    raise NaruszenieIntegralnosci(f"{path.name}: inny runner albo model")
                            else:
                                errs = json.loads(errp.read_text()) if errp.exists() else []
                                if wtoku.exists():      # proces padł w trakcie epizodu: błąd wykonania
                                    errs.append("przerwany proces w trakcie epizodu (restart)")
                                    errp.write_text(json.dumps(errs, ensure_ascii=False))
                                    stan["bledy_wykonania"].append(f"{name}: restart po przerwaniu procesu")
                                    wtoku.unlink()
                                if len(errs) >= 2:
                                    stan["wykluczone"].append(name)
                                    continue
                                wtoku.write_text(str(os.getpid()))
                                try:
                                    rec = run_episode(ep, arm, fn, model, budzet, "\n".join(notes[arm][-5:]), tag=f"p{perm}|")
                                    z_rzedu = 0
                                except (BudzetPrzekroczony, BladTrwaly):
                                    wtoku.unlink(missing_ok=True)    # przerwanie przebiegu, nie błąd epizodu
                                    raise
                                except BladWykonania as e:
                                    errs.append(str(e))
                                    errp.write_text(json.dumps(errs, ensure_ascii=False))
                                    wtoku.unlink(missing_ok=True)
                                    stan["bledy_wykonania"].append(f"{name}: {e}")
                                    z_rzedu += 1
                                    if z_rzedu >= MAX_BLEDOW_Z_RZEDU:
                                        stan["przerwane"] = f"{z_rzedu} błędy wykonania z rzędu – przerwane"
                                        raise _Stop
                                    continue
                                rec["etap3_sha256"] = plik_sha256()
                                rec["perm"] = perm
                                rec["pozycja"] = eps.index(ep)
                                path.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
                                wtoku.unlink(missing_ok=True)
                            notes[arm].append(memory_note(rec))
        except BudzetPrzekroczony as e:
            stan["przerwane"] = str(e)
        except _Stop:
            pass
        except BladTrwaly as e:
            stan["przerwane"] = f"błąd trwały (konfiguracja, klucz, model): {e}"
        stan["wydane_usd"] = budzet.spent_usd
    return stan


# ---------- ocena ----------
def oceniaj(out_dir: Path, plan: Path | None = None) -> list:
    """Ocena zamrożonym sprawdzaczem (wymaga twee). D1': wariant Z i N; D2: generalizacja i NPH-1.
    Precyzja z nieparsowalnymi (definicja pilotażowa): przyjęte / (unikalne zgłoszone + odrzucone)."""
    from . import zamrozenie
    zamrozenie.sprawdz()
    sprawdz_kod()
    want = None
    if plan is not None:
        want = hash_z_planu(plan)
    rows = []
    for p in sorted(out_dir.glob("*.json")):
        if p.name.endswith(".bledy.json"):
            continue
        r = json.loads(p.read_text())
        if want is not None and r.get("etap3_sha256") != want:
            raise NaruszenieIntegralnosci(f"{p.name}: epizod z innego runnera niż zamrożony w planie")
        row = {k: r.get(k) for k in ("model", "arm", "class", "cost_usd", "usage", "item_errors",
                                     "rounds_no_json", "ended_early", "perm", "pozycja")}
        row["stop_reasons"] = [x["stop_reason"] for x in r["rounds"]]
        row["json_ok"] = [x["json_ok"] for x in r["rounds"]]
        row["rundy"] = len(r["rounds"])
        if r["class"] == "D2":
            fam = d2.make_family(r["seed"], wersja=2)
            if EpisodeD2(r["seed"]).fingerprint() != r["fingerprint"]:
                raise NaruszenieIntegralnosci(f"{p.name}: tabele uczące inne niż przy generowaniu")
            laws = [parse_law(s) for s in r["laws"] if s]
            rejected = sum(1 for s in r["laws"] if not s)
            s = _d2_score_z_limitem(fam, r["coefs"], laws)
            uniq = len({canonical(l) for l in laws})
            s["precyzja_z_odrzuconymi"] = s["prawa_przyjete"] / (uniq + rejected) if uniq + rejected else None
            row.update(seed=r["seed"], odrzucone=rejected, **s)
        else:
            F, H = d1prime.make_family(r["seed_F"]), d1prime.make_family(r["seed_H"])
            if EpisodeD1P(r["seed_F"], r["seed_H"]).fingerprint() != r["fingerprint"]:
                raise NaruszenieIntegralnosci(f"{p.name}: rodzina F inna niż przy generowaniu")
            its = [i for i in r["items"] if i]
            rejected = len(r["items"]) - len(its)
            cs = [parse_law(i["concept"]) for i in its]
            imps = [([parse_law(a) for a in i["if"]], parse_law(i["then"])) for i in its]
            uniq_c = {canonical(c) for c in cs}
            row.update(seed_F=r["seed_F"], seed_H=r["seed_H"], zgloszone=len(r["items"]), odrzucone=rejected,
                       pojecia_unikalne=len(uniq_c), pojecia_spoza_etp=sum(not etp.in_etp(c) for c in uniq_c))
            for wariant, vN in (("Z", False), ("N", True)):
                s = d1prime.score(cs, imps, F, H, variant_N=vN)
                s = {k: v for k, v in s.items() if not k.startswith("werdykty")}
                s["precyzja_implikacji"] = s["implikacje_dobre"] / len(r["items"]) if r["items"] else None
                row[wariant] = s
        rows.append(row)
    return rows


def _nph_w_procesie(q, acc):
    os.setpgrp()                    # własna grupa: przy limicie zabijamy też twee
    try:
        from .zamrozenie import nph_zamrozone
        q.put(("ok", nph_zamrozone(acc)))
    except BaseException as e:      # noqa: BLE001 – rodzic musi dostać odpowiedź
        q.put(("blad", f"{type(e).__name__}: {e}"[:300]))


def _d2_score_z_limitem(fam, coefs, laws, limit_s: float = None) -> dict:
    """d2.score z zamrożonym NPH-1 liczonym w osobnym procesie z limitem czasu (pilot 1: > 4 h na epizod,
    gdy model wypisuje dziesiątki podstawień jednej tożsamości). Po limicie: nph_lo = nph_hi = None
    i status „niepoliczone”; generalizacja i liczba przyjętych praw zawsze liczone."""
    import multiprocessing as mp
    limit_s = NPH_LIMIT_S if limit_s is None else limit_s
    stan = {}

    def nph(acc):
        ctx = mp.get_context("fork")
        q = ctx.Queue()
        pr = ctx.Process(target=_nph_w_procesie, args=(q, acc))
        pr.start()
        pr.join(limit_s)
        if pr.is_alive():
            import signal
            try:
                os.killpg(pr.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            pr.join()
            stan["nph_status"] = f"niepoliczone (limit {limit_s:.0f} s)"
            return None, None
        try:
            kind, val = q.get(timeout=5)
        except Exception:
            raise RuntimeError(f"NPH-1: proces zakończony bez wyniku (exitcode {pr.exitcode})") from None
        if kind != "ok":
            raise RuntimeError(f"NPH-1: błąd w procesie: {val}")
        stan["nph_status"] = "policzone"
        return tuple(val)

    s = d2.score(fam, coefs, laws, K_D2, nph=nph)
    s["nph_status"] = stan.get("nph_status", "policzone")
    return s


def kontrole(d1p_pairs: list, d2_seeds: list) -> dict:
    """C, E, R0 na TYCH SAMYCH ziarnach pilotowych (bez modelu, bez kosztu)."""
    # pilot 1b: pula N bez praw o głębokości 5 (model nie może ich zgłosić); nieporównywalne z pilotem 1
    pool_N = [l for l in d1prime.pool_variant_N() if max(depth(l[0]), depth(l[1])) <= MAX_DEPTH]
    d1 = []
    for f, h in d1p_pairs:
        F, H = d1prime.make_family(f), d1prime.make_family(h)
        rec = {"F": f, "H": h}
        for name, subs, vN in (("E", d1prime.arm_E(), False), ("R0", d1prime.arm_R0(f), False),
                               ("C", d1prime.arm_C(F), False), ("E_N", d1prime.arm_E(pool=pool_N), True),
                               ("R0_N", d1prime.arm_R0(f, pool=pool_N), True),
                               ("C_N", d1prime.arm_C(F, pool=pool_N), True)):
            s = d1prime.score([c for c, _ in subs], [imp for _, imp in subs], F, H, variant_N=vN)
            rec[name] = s["nph_star_reguly"]
        d1.append(rec)
    return {"D1'": d1, "D2": d2.run_pilot(d2_seeds, K=K_D2, wersja=2)}


def podsumuj(rows: list) -> dict:
    """Sparowane różnice ramion względem A (D1': nph_star_reguly w wariancie N i Z; D2: generalizacja,
    nph_hi), odsetek rund bez JSON wg stop_reason. Tylko pełne pary. Liczby do aneksu, nie test hipotez."""
    out = {}
    key = lambda r: (r.get("perm") or 0, r.get("seed_F", r.get("seed")))
    metrics = {"D1'": [("N", "nph_star_reguly"), ("Z", "nph_star_reguly")],
               "D2": [(None, "generalizacja"), (None, "nph_hi")]}
    for model in sorted({r["model"] for r in rows}):
        for klasa, ms in metrics.items():
            rr = [r for r in rows if r["model"] == model and r["class"] == klasa]
            arms = sorted({r["arm"] for r in rr})
            by = {(r["arm"], key(r)): r for r in rr}
            seeds = sorted({key(r) for r in rr})
            for arm in arms:
                ar = [r for r in rr if r["arm"] == arm]
                n_r = sum(r["rundy"] for r in ar)
                out[f"{model}|{klasa}|{arm}|format"] = {
                    "rundy": n_r, "bez_json": sum(r["rounds_no_json"] for r in ar),
                    "bez_json_max_tokens": sum(1 for r in ar for s, ok in zip(r["stop_reasons"], r["json_ok"])
                                               if s == "max_tokens" and not ok),
                    "odmowy": sum(1 for r in ar for s in r["stop_reasons"] if s == "refusal"),
                    "odrzucone_pozycje": sum(r["odrzucone"] for r in ar),
                    "koszt_usd": sum(r["cost_usd"] for r in ar)}
                for war, m in ms:
                    get = (lambda r, war=war, m=m: r[war][m]) if war else (lambda r, m=m: r[m])
                    vals = [get(by[(arm, s)]) for s in seeds if (arm, s) in by and get(by[(arm, s)]) is not None]
                    out[f"{model}|{klasa}|{arm}|{war or ''}{m}|srednia"] = float(np.mean(vals)) if vals else None
                    if arm == "A":
                        continue
                    d = [get(by[(arm, s)]) - get(by[("A", s)]) for s in seeds if (arm, s) in by and ("A", s) in by
                         and get(by[(arm, s)]) is not None and get(by[("A", s)]) is not None]
                    out[f"{model}|{klasa}|{arm}-A|{war or ''}{m}"] = {
                        "n_par": len(d), "wykluczone": len(seeds) - len(d),
                        "srednia": float(np.mean(d)) if d else None,
                        "sd": float(np.std(d, ddof=1)) if len(d) > 1 else None}
    return out


def aneks_d1p_N(rows: list, model: str = "claude-haiku-5-5", arm: str = "B1") -> dict:
    """Plan 1b §4: sd różnic arm − A w D1' wariant N. Para = (kolejność, rodzina). Główne: sd pojedynczej
    kolejności = sd z wszystkich par, przedział i liczba par z df = liczba rodzin − 1 (klastry rodzin).
    Obok (dolne oszacowanie): sd średnich rodzin z kolejności. Reguła podłogi: > 50% par z obiema
    wartościami 0 → liczby par nie podajemy. Osiągalność: odsetek epizodów z zaliczonym pojęciem N."""
    rr = [r for r in rows if r["model"] == model and r["class"] == "D1'"]
    by = {(r["arm"], r.get("perm") or 0, r["seed_F"]): r for r in rr}
    pary = sorted({(p, f) for (a, p, f) in by if a == arm and ("A", p, f) in by})
    out = {"model": model, "ramie": arm, "n_par": len(pary)}
    osi = {}
    for a in sorted({r["arm"] for r in rr}):
        ea = [r for r in rr if r["arm"] == a]
        osi[a] = {"epizody": len(ea),
                  "z_zaliczonym_pojeciem_N": sum(r["N"]["pojecia_zaliczone"] >= 1 for r in ea) / len(ea),
                  "z_NPH_N_dodatnim": sum(r["N"]["nph_star_reguly"] > 0 for r in ea) / len(ea),
                  "pojecia_spoza_etp": sum(r["pojecia_spoza_etp"] for r in ea),
                  "pojecia_unikalne": sum(r["pojecia_unikalne"] for r in ea)}
    out["osiagalnosc"] = osi
    if not pary:
        return out
    va = lambda a, p, f: by[(a, p, f)]["N"]["nph_star_reguly"]
    d = {(p, f): va(arm, p, f) - va("A", p, f) for p, f in pary}
    out["podloga"] = sum(va(arm, p, f) == 0 and va("A", p, f) == 0 for p, f in pary) / len(pary)
    rodziny = sorted({f for _, f in pary})
    sr = [float(np.mean([d[(p, f)] for p in sorted({p for p, ff in pary if ff == f})])) for f in rodziny]
    vals = list(d.values())
    out.update(srednia=float(np.mean(vals)), sd_pojedyncza_kolejnosc=float(np.std(vals, ddof=1)) if len(vals) > 1 else None,
               sd_srednich_rodzin=float(np.std(sr, ddof=1)) if len(sr) > 1 else None, n_rodzin=len(rodziny))
    if out["podloga"] > 0.5 or not out["sd_pojedyncza_kolejnosc"] or len(rodziny) < 4:
        out["liczba_par"] = None
        out["uwaga"] = "podłoga, sd = 0 albo < 4 rodziny: liczby par nie podajemy"
    else:
        out["liczba_par"] = liczba_par(out["sd_pojedyncza_kolejnosc"], len(rodziny))
        if out["sd_srednich_rodzin"]:
            out["liczba_par_dolna"] = liczba_par(out["sd_srednich_rodzin"], len(rodziny))
    pos = [(by[(arm, p, f)].get("pozycja"), d[(p, f)]) for p, f in pary]
    out["efekt_pozycji"] = {"pozycje_0_4": float(np.mean([x for q, x in pos if q is not None and q < 5] or [np.nan])),
                            "pozycje_5_9": float(np.mean([x for q, x in pos if q is not None and q >= 5] or [np.nan]))}
    return out


def liczba_par(sd: float, n_obs: int, efekt: float = 2.0) -> dict:
    """Aneks: n = ⌈((z_0,975 + z_0,8) · sd_górne / efekt)²⌉, sd_górne = górna granica 95% CI dla sd
    (kwantyl 0,025 rozkładu chi² z n_obs − 1 df: tablica dla df 3–30, dalej Wilson–Hilferty)."""
    if n_obs < 4:
        raise ValueError("liczba_par: potrzeba co najmniej 4 par")
    df = n_obs - 1
    if df in CHI2_0025:
        chi_lo = CHI2_0025[df]
    else:
        z = 1.959964
        chi_lo = df * (1 - 2 / (9 * df) - z * math.sqrt(2 / (9 * df))) ** 3
    sd_up = sd * math.sqrt(df / chi_lo)
    n = math.ceil(((1.959964 + 0.841621) * sd_up / efekt) ** 2)
    return {"sd": sd, "sd_gorne_95": sd_up, "n_par": n}


CHI2_0025 = {3: 0.2158, 4: 0.4844, 5: 0.8312, 6: 1.2373, 7: 1.6899, 8: 2.1797, 9: 2.7004, 10: 3.2470,
             11: 3.8157, 12: 4.4038, 13: 5.0088, 14: 5.6287, 15: 6.2621, 16: 6.9077, 17: 7.5642,
             18: 8.2307, 19: 8.9065, 20: 9.5908, 21: 10.2829, 22: 10.9823, 23: 11.6886, 24: 12.4012,
             25: 13.1197, 26: 13.8439, 27: 14.5734, 28: 15.3079, 29: 16.0471, 30: 16.7908}


# pilot 1b (PILOT_ETAP3B.md): Haiku D1' w 3 kolejnościach rodzin (cel główny: sd B1 − A w wariancie N),
# Haiku D2 w 2 kolejnościach, wycinek Sonnet w jednej. Kolejność w liście = priorytet przy cięciu budżetem.
PILOT_CONFIG = [
    {"model": "claude-haiku-5-5", "arms": ["A", "B0", "B1"],
     "d1p_pairs": [(2150 + 2 * i, 2151 + 2 * i) for i in range(10)], "d2_seeds": [],
     "perms_d1p": [0, 1, 2]},
    {"model": "claude-haiku-5-5", "arms": ["A", "B0", "B1"],
     "d1p_pairs": [], "d2_seeds": list(range(2290, 2310)), "perms_d1p": [], "perms_d2": [0, 1]},
    {"model": "claude-sonnet-5-5", "arms": ["A", "B1"],
     "d1p_pairs": [(2150 + 2 * i, 2151 + 2 * i) for i in range(5)], "d2_seeds": list(range(2290, 2295))},
]


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Pilot etapu 3 (model) – pomiar, generuj albo oceniaj")
    ap.add_argument("tryb", choices=["generuj", "oceniaj", "pomiar"])
    ap.add_argument("--out", default=str(Path(__file__).resolve().parents[1] / "wyniki" / "etap3_pilot1b"))
    ap.add_argument("--limit", type=float, default=5.0)
    a = ap.parse_args()
    plan = Path(__file__).resolve().parents[1] / "PILOT_ETAP3B.md"
    out = Path(a.out)
    if a.tryb == "pomiar":       # jeden epizod na model i klasę, ramię B1 (najdłuższy prompt)
        cfg = [{"model": c["model"], "arms": ["B1"], "d1p_pairs": c["d1p_pairs"][:1],
                "d2_seeds": c["d2_seeds"][:1]} for c in PILOT_CONFIG]
        print(json.dumps(generuj(cfg, out, a.limit, plan=plan), ensure_ascii=False))
    elif a.tryb == "generuj":
        print(json.dumps(generuj(PILOT_CONFIG, out, a.limit, plan=plan), ensure_ascii=False))
    else:
        rows = oceniaj(out, plan=plan)
        k = kontrole(PILOT_CONFIG[0]["d1p_pairs"], PILOT_CONFIG[1]["d2_seeds"])
        (out.parent / f"{out.name}_ocena.json").write_text(json.dumps(
            {"epizody": rows, "pary": podsumuj(rows), "aneks_N": aneks_d1p_N(rows), "kontrole": k},
            ensure_ascii=False, indent=1, default=str))
        print(f"ocenionych epizodów: {len(rows)}")
