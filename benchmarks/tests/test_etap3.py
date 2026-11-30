"""Pilot etapu 3: runner na atrapie modelu (bez sieci, bez kosztu).

Atrapa czyta WYŁĄCZNIE tekst promptu (tabele), więc test sprawdza też, że format zadania
przenosi pełną informację: z tabel w prompcie odtwarzamy rodzinę F i dane uczące D2.
"""
import json
import re

import numpy as np
import pytest

from lmm_bench import d1prime, d2, etap3
from lmm_bench.terms import show_law


def _tables(prompt, header):
    out = {}
    for block in prompt.split("\n\n"):
        lines = block.strip().split("\n")
        if lines and lines[0].startswith("Family F:") or lines[0].startswith("Training tables:"):
            lines = lines[1:]
        m = re.match(header, lines[0]) if lines else None
        if m:
            rows = [ln for ln in lines[1:] if "|" in ln]
            out[int(m.group(1))] = np.array([[int(v) for v in ln.split("|")[1].split()] for ln in rows])
    return out


_PN = []


def _pool_N():
    if not _PN:
        _PN.append(d1prime.pool_variant_N())
    return _PN[0]


class Atrapa:
    """Zwraca w 1. rundzie zgłoszenia ramienia C (D1') albo C' (D2) odtworzone z promptu."""

    def __init__(self, model, garbage=False):
        self.model, self.garbage, self.calls = model, garbage, 0

    def __call__(self, system, messages):
        self.calls += 1
        first = messages[0]["content"]
        usage = {"input_tokens": len(json.dumps(messages)) // 4, "output_tokens": 500}
        if self.garbage:
            return "no json here", usage, [{"type": "text", "text": "no json here"}], "end_turn"
        if len(messages) > 1:
            body = {"items": [], "laws": [], "notes": "nic"}
        elif "class D2" in first:
            train = _tables(first, r"n = (\d+)")
            co, laws = d2.arm_C(train, K=5)
            body = {"coefs": list(co), "laws": [show_law(l) for l in laws], "notes": "CRT"}
        else:
            F = _tables(first, r"magma (\d+) \(size")
            fam = [type("W", (), {"table": F[i], "n": F[i].shape[0]})() for i in sorted(F)]
            subs = d1prime.arm_C(fam, K=6, pool=_pool_N())   # pojęcia spoza ETP (wariant N)
            body = {"items": [{"concept": show_law(c), "if": [show_law(a) for a in imp[0]],
                               "then": show_law(imp[1])} for c, imp in subs], "notes": "z puli"}
        text = "```json\n" + json.dumps(body) + "\n```"
        return text, usage, [{"type": "text", "text": text}], "end_turn"


def test_prompt_przenosi_tabele():
    ep = etap3.EpisodeD1P(2150, 2151)
    F = _tables(ep.task_text("A", ""), r"magma (\d+) \(size")
    assert len(F) == 20 and all(np.array_equal(F[i], w.table) for i, w in enumerate(ep.F))
    e2 = etap3.EpisodeD2(2290)
    T = _tables(e2.task_text("A", ""), r"n = (\d+)")
    assert sorted(T) == list(d2.UCZACE) and all(np.array_equal(T[n], e2.train[n]) for n in T)


def test_A_bez_informacji_zwrotnej_i_narzedzi():
    txt = etap3.EpisodeD1P(2150, 2151).task_text("A", "notatka")
    assert "Tools" not in txt and "detector" not in txt and "notatka" not in txt
    txt1 = etap3.EpisodeD1P(2150, 2151).task_text("B1", "notatka")
    assert "Tools" in txt1 and "detector" in txt1 and "notatka" in txt1
    assert "notatka" not in etap3.EpisodeD1P(2150, 2151).task_text("B-KL", "notatka")


def test_epizod_i_ocena(tmp_path):
    cfg = [{"model": "claude-haiku-5-5", "arms": ["A", "B1"], "d1p_pairs": [(2150, 2151)], "d2_seeds": [2290]}]
    st = etap3.generuj(cfg, tmp_path, 1.0, model_factory=Atrapa)
    assert st["przerwane"] is None and not st["bledy_wykonania"]
    files = sorted(tmp_path.glob("*.json"))
    assert len(files) == 4
    rec = json.loads((tmp_path / "claude-haiku-5-5_A_D1P_p0_2150.json").read_text())
    assert len(rec["rounds"]) == etap3.ROUNDS and rec["item_errors"] == 0 and rec["rounds_no_json"] == 0
    assert all(not r["feedback"] for r in rec["rounds"])
    recb = json.loads((tmp_path / "claude-haiku-5-5_B1_D1P_p0_2150.json").read_text())
    assert any("counts on F" in f for f in recb["rounds"][0]["feedback"])
    assert (tmp_path / "koszty.jsonl").read_text().count("\n") == 4 * etap3.ROUNDS
    rows = etap3.oceniaj(tmp_path)
    d2row = next(r for r in rows if r["class"] == "D2")
    assert d2row["generalizacja"] == 1.0          # C' z promptu odzyskuje regułę
    d1 = next(r for r in rows if r["class"] == "D1'")
    assert d1["Z"]["implikacje_zgloszone"] == 6
    assert d1["N"]["nph_star_reguly"] > 0          # pilot 1b: wariant N osiągalny z promptu
    assert d1["perm"] == 0 and d1["pozycja"] == 0
    p = etap3.podsumuj(rows)
    assert p["claude-haiku-5-5|D2|B1-A|generalizacja"]["n_par"] == 1


def test_blad_formatu_i_wznowienie(tmp_path):
    cfg = [{"model": "claude-haiku-5-5", "arms": ["A+"], "d1p_pairs": [], "d2_seeds": [2291]}]
    etap3.generuj(cfg, tmp_path, 1.0, model_factory=lambda m: Atrapa(m, garbage=True))
    rec = json.loads(next(tmp_path.glob("*.json")).read_text())
    assert rec["rounds_no_json"] == etap3.ROUNDS and rec["coefs"] is None
    calls = []
    etap3.generuj(cfg, tmp_path, 1.0, model_factory=lambda m: calls.append(m) or Atrapa(m))
    assert len(list(tmp_path.glob("*.json"))) == 1     # epizod istnieje → bez nowych wywołań


def test_budzet_zatrzymuje(tmp_path):
    cfg = [{"model": "claude-sonnet-5-5", "arms": ["A"], "d1p_pairs": [], "d2_seeds": [2290, 2291]}]
    st = etap3.generuj(cfg, tmp_path, 0.05, model_factory=Atrapa)   # najgorsze wywołanie Sonnet ~0,17 USD
    assert st["przerwane"] and not list(tmp_path.glob("*.json"))


def test_ziarna_testu_zablokowane(tmp_path):
    with pytest.raises(etap3.NaruszenieIntegralnosci):
        etap3.generuj([{"model": "claude-haiku-5-5", "arms": ["A"], "d1p_pairs": [(3000, 3001)],
                        "d2_seeds": []}], tmp_path, 1.0, model_factory=Atrapa)
    with pytest.raises(etap3.NaruszenieIntegralnosci):
        etap3.generuj([{"model": "claude-haiku-5-5", "arms": ["A"], "d1p_pairs": [],
                        "d2_seeds": [2250]}], tmp_path, 1.0, model_factory=Atrapa)


def test_koszt():
    u = {"input_tokens": 1_000_000, "output_tokens": 1_000_000}
    assert etap3.Budzet.koszt("claude-haiku-5-5", u) == pytest.approx(0.60)
    assert etap3.Budzet.koszt("claude-sonnet-5-5", u) == pytest.approx(12.0)


class Skrypt:
    """Atrapa odtwarzająca zadane odpowiedzi tekstowe i zapisująca wysłane wiadomości."""

    def __init__(self, texts, stop="end_turn"):
        self.texts, self.stop, self.seen = list(texts), stop, []

    def __call__(self, system, messages):
        self.seen.append([dict(m) for m in messages])
        t = self.texts.pop(0) if self.texts else "{}"
        return t, {"input_tokens": 100, "output_tokens": 100}, [{"type": "text", "text": t}] if t else [], self.stop


def _ep(arm, texts, d2_=False, stop="end_turn"):
    ep = etap3.EpisodeD2(2290) if d2_ else etap3.EpisodeD1P(2150, 2151)
    m = Skrypt(texts, stop)
    return etap3.run_episode(ep, arm, m, "claude-haiku-5-5", etap3.Budzet(1.0)), m


def test_zle_wyjscie_nie_wywraca():
    bad = ['{"items": 5, "tools": 5}', '{"coefs": [Infinity,1,2,3,4,5]}', '{"coefs": "123456", "laws": 7}',
           '{"items": [{"concept": "x*y = y*x*w", "if": ["C"], "then": "G1"}], "tools": [{"name": "crt"}, 5]}',
           '{"coefs": [1.5, 2, 3, 4, 5, 6], "laws": ["x*(y*(z*(x*(y*x)))) = x"]}']
    for arm in ("A", "B1"):
        r, _ = _ep(arm, bad)
        assert len(r["rounds"]) == etap3.ROUNDS
        r2, _ = _ep(arm, bad, d2_=True)
        assert r2["coefs"] is None and r2["item_errors"] >= 3


def test_limit_zmiennych_i_duplikaty():
    with pytest.raises(Exception):
        etap3.law_checked("(x*y)*(z*w) = (x*z)*(y*w)")
    with pytest.raises(Exception):
        etap3.law_checked("C*x = x")
    law = '"x*(x*y) = x*y"'
    r, _ = _ep("A", ['{"laws": [' + law + ', ' + law + ']}', '{"laws": [' + law + ']}'], d2_=True)
    assert r["laws"] == ["x*(x*y) = x*y"]
    item = '{"concept": "x*(x*y) = x*y", "if": ["C"], "then": "G3"}'
    r, m = _ep("A", ['{"items": [' + item + ']}', '{"items": [' + item + ']}'])
    assert len(r["items"]) == 1
    assert "repeat" in m.seen[2][-1]["content"]       # księgowość widzi także A
    assert "Verifier" not in m.seen[2][-1]["content"] and "counts" not in m.seen[2][-1]["content"]


def test_odmowa_konczy_epizod():
    r, m = _ep("A", [""], stop="refusal")
    assert len(r["rounds"]) == 1 and r["ended_early"] and len(m.seen) == 1


def test_blad_api_trafia_do_rejestru_i_jest_powtarzany(tmp_path):
    class Pada(Atrapa):
        def __call__(self, system, messages):
            if len(messages) >= 3:
                raise ConnectionError("siec")
            return super().__call__(system, messages)
    cfg = [{"model": "claude-haiku-5-5", "arms": ["A"], "d1p_pairs": [], "d2_seeds": [2292]}]
    for i in range(3):
        st = etap3.generuj(cfg, tmp_path, 1.0, model_factory=Pada)
    assert len(st["wykluczone"]) == 1 and not list(tmp_path.glob("*_2272.json"))
    assert (tmp_path / "koszty.jsonl").read_text().count("\n") == 2      # 2 epizody × 1 udane wywołanie
    b = etap3.Budzet(1.0, tmp_path / "koszty.jsonl")
    assert b.spent_usd > 0


def test_liczba_par():
    r = etap3.liczba_par(4.0, 10)
    assert r["sd_gorne_95"] > 4.0 * 1.6 and r["n_par"] > 32


def test_rekurencja_i_dlugie_prawa_nie_wywracaja():
    deep = "x" + "*x" * 3000 + " = x"
    r, _ = _ep("B1", ['{"laws": ["' + deep + '"], "coefs": [0,0,0,1,1,0]}'], d2_=True)
    assert r["laws"] == [None] and r["item_errors"] == 1
    r, _ = _ep("B1", ['{"items": [{"concept": "x*x = x", "if": ["' + deep + '"], "then": "C"}]}'])
    assert r["items"] == [None]


def test_blad_trwaly_przerywa_bez_zapisu_bledu(tmp_path):
    def fab(m):
        def f(system, messages):
            raise etap3.BladTrwaly("HTTP 401")
        return f
    cfg = [{"model": "claude-haiku-5-5", "arms": ["A"], "d1p_pairs": [], "d2_seeds": [2293]}]
    st = etap3.generuj(cfg, tmp_path, 1.0, model_factory=fab)
    assert "trwały" in st["przerwane"] and not list(tmp_path.glob("*.bledy.json"))
    assert not list(tmp_path.glob("*.w_toku"))      # po naprawie klucza brak fałszywego „restartu”


def test_bledy_z_rzedu_przerywaja(tmp_path):
    def fab(m):
        def f(system, messages):
            raise ConnectionError("x")
        return f
    cfg = [{"model": "claude-haiku-5-5", "arms": ["A"], "d1p_pairs": [], "d2_seeds": [2294, 2295, 2296, 2297]}]
    st = etap3.generuj(cfg, tmp_path, 1.0, model_factory=fab)
    assert "z rzędu" in st["przerwane"] and len(st["bledy_wykonania"]) == etap3.MAX_BLEDOW_Z_RZEDU


def test_tablica_chi2_zgodna_z_przyblizeniem():
    import math
    for df, v in etap3.CHI2_0025.items():
        wh = df * (1 - 2 / (9 * df) - 1.959964 * math.sqrt(2 / (9 * df))) ** 3
        assert abs(wh - v) / v < (0.45 if df < 5 else 0.05)


# ---------- pilot 1b: poprawki z raportu ETAP3_PILOT_2026-11-30 §6 ----------
def test_prompt_d1p_mowi_o_etp_i_narzedzia():
    txt = etap3.EpisodeD1P(2150, 2151).task_text("B1", "")
    assert "Equational Theories" in txt and "at least 5" in txt and '"etp"' in txt and "EXACTLY max_ops" in txt
    ep = etap3.EpisodeD1P(2150, 2151)
    assert ep.run_tool({"name": "etp", "law": "x*y = y*x"}) == "in the ETP list"
    out5 = json.loads(ep.run_tool({"name": "enumerate", "max_ops": 5}))
    assert out5
    from lmm_bench import etp
    from lmm_bench.terms import parse_law
    for s_ in out5:
        law = parse_law(s_)
        assert not etp.in_etp(law)
        assert etap3._liczba_dzialan(law[0]) + etap3._liczba_dzialan(law[1]) == 5
    out2 = json.loads(ep.run_tool({"name": "enumerate", "max_ops": 2}))
    assert all(s_.count("*") == 2 for s_ in out2)


def test_feedback_d1p_odrzuca_pojecia_z_etp():
    ep = etap3.EpisodeD1P(2150, 2151)
    subs = d1prime.arm_C(ep.F, K=3)                 # pula ≤ 4 działań = ETP
    msg, ok = ep.feedback_item(*subs[0])
    assert "in the ETP list" in msg and not ok
    subsN = d1prime.arm_C(ep.F, K=3, pool=_pool_N())
    msg, ok = ep.feedback_item(*subsN[0])
    assert "outside ETP" in msg and ok


def test_wspolczynniki_spoza_zakresu_odrzucane():
    ep = etap3.EpisodeD2(2290)
    co = list(ep.fam.coefs)
    assert ep.check_coefs(co) == sorted(ep.train)
    zle = co[:2] + [co[2] + d2.L // 2] + co[3:]     # nierozróżnialne na n = 4..12, poza zakresem
    with pytest.raises(ValueError):
        ep.check_coefs(zle)
    r, _ = _ep("A", ['{"coefs": ' + json.dumps(zle) + '}'], d2_=True)
    assert r["coefs"] is None and r["item_errors"] == 1
    assert "outside the stated range" in r["rounds"][0]["bookkeeping"][0]


def test_restart_po_przerwaniu_to_blad_wykonania(tmp_path):
    cfg = [{"model": "claude-haiku-5-5", "arms": ["A"], "d1p_pairs": [], "d2_seeds": [2291]}]
    (tmp_path / "claude-haiku-5-5_A_D2_p0_2291.w_toku").write_text("123")
    st = etap3.generuj(cfg, tmp_path, 1.0, model_factory=Atrapa)
    assert any("restart" in b for b in st["bledy_wykonania"])
    errs = json.loads((tmp_path / "claude-haiku-5-5_A_D2_p0_2291.bledy.json").read_text())
    assert len(errs) == 1 and (tmp_path / "claude-haiku-5-5_A_D2_p0_2291.json").exists()
    assert not list(tmp_path.glob("*.w_toku"))


def test_permutacje_kolejnosci_rodzin(tmp_path):
    cfg = [{"model": "claude-haiku-5-5", "arms": ["A"], "d1p_pairs": [], "d2_seeds": [2292, 2293, 2294],
            "perms_d2": [0, 1]}]
    st = etap3.generuj(cfg, tmp_path, 1.0, model_factory=Atrapa)
    assert st["przerwane"] is None
    assert len(list(tmp_path.glob("*_D2_p0_*.json"))) == 3 and len(list(tmp_path.glob("*_D2_p1_*.json"))) == 3
    poz = {json.loads(p.read_text())["seed"]: json.loads(p.read_text())["pozycja"]
           for p in tmp_path.glob("*_D2_p1_*.json")}
    assert sorted(poz.values()) == [0, 1, 2]
    assert etap3.permutuj([2292, 2293, 2294], 1) == [s for s, _ in sorted(poz.items(), key=lambda kv: kv[1])]


def test_limit_nph_daje_niepoliczone():
    from lmm_bench.terms import parse_law
    fam = d2.make_family(2272, wersja=2)          # rodzina z pilota 1, w której zachodzi to prawo
    law = parse_law("(x*x)*(y*z) = (x*y)*(x*z)")
    assert d2.prawo_w_rodzinie(law, fam)
    s = etap3._d2_score_z_limitem(fam, list(fam.coefs), [law], limit_s=0.0)
    assert s["nph_hi"] is None and s["nph_status"].startswith("niepoliczone")
    assert s["generalizacja"] == 1.0 and s["prawa_przyjete"] == 1
    s1 = etap3._d2_score_z_limitem(fam, list(fam.coefs), [law], limit_s=600)
    assert s1["nph_status"] == "policzone" and s1["nph_hi"] >= 1
    s2 = etap3._d2_score_z_limitem(fam, list(fam.coefs), [], limit_s=0.0)
    assert s2["nph_hi"] == 0 and s2["nph_status"] == "policzone"


def test_podsumuj_pomija_brakujace_nph():
    base = {"model": "m", "class": "D2", "rundy": 1, "rounds_no_json": 0, "stop_reasons": ["end_turn"],
            "json_ok": [True], "odrzucone": 0, "cost_usd": 0.0, "perm": 0}
    rows = [dict(base, arm="A", seed=1, generalizacja=0.5, nph_hi=1),
            dict(base, arm="B1", seed=1, generalizacja=1.0, nph_hi=None)]
    p = etap3.podsumuj(rows)
    assert p["m|D2|B1-A|generalizacja"]["n_par"] == 1 and p["m|D2|B1-A|nph_hi"]["n_par"] == 0


def test_przyklad_z_promptu_nie_jest_pojeciem():
    from lmm_bench.terms import parse_law
    from lmm_bench import etp
    law = parse_law(etap3.PRZYKLAD_N)
    assert not etp.in_etp(law) and etap3._liczba_dzialan(law[0]) + etap3._liczba_dzialan(law[1]) == 5
    for f in range(2150, 2170, 2):
        v = d1prime.check_concept(law, d1prime.make_family(f), d1prime.make_family(f + 1))
        assert not v.ok_new


def test_nph_blad_w_procesie_nie_wisi(monkeypatch):
    from lmm_bench import zamrozenie
    from lmm_bench.terms import parse_law
    def zle(acc):
        raise ValueError("twee padło")
    monkeypatch.setattr(zamrozenie, "nph_zamrozone", zle)
    fam = d2.make_family(2272, wersja=2)
    with pytest.raises(RuntimeError, match="twee padło"):
        etap3._d2_score_z_limitem(fam, list(fam.coefs), [parse_law("(x*x)*(y*z) = (x*y)*(x*z)")], limit_s=60)


def test_hash_z_planu_dokladnie_jeden(tmp_path):
    p = tmp_path / "plan.md"
    h = "a" * 64
    p.write_text(f"tekst etap3.py {'b' * 64}\n| lmm_bench/etap3.py | {h} |\n")
    assert etap3.hash_z_planu(p) == h
    p.write_text(f"| lmm_bench/etap3.py | {h} |\n| lmm_bench/etap3.py | {h} |\n")
    with pytest.raises(etap3.NaruszenieIntegralnosci):
        etap3.hash_z_planu(p)


def test_aneks_N_i_podloga():
    def row(arm, perm, f, n, poz):
        return {"model": "claude-haiku-5-5", "class": "D1'", "arm": arm, "perm": perm, "seed_F": f, "pozycja": poz,
                "pojecia_spoza_etp": 1, "pojecia_unikalne": 2,
                "N": {"nph_star_reguly": n, "pojecia_zaliczone": int(n > 0)}}
    rows = []
    for perm in range(3):
        for i, f in enumerate(range(2150, 2170, 2)):
            rows += [row("A", perm, f, i % 2, i), row("B1", perm, f, (i + perm) % 4, i)]
    a = etap3.aneks_d1p_N(rows)
    assert a["n_par"] == 30 and a["n_rodzin"] == 10 and a["liczba_par"]["n_par"] >= a["liczba_par_dolna"]["n_par"]
    zera = [dict(r, N={"nph_star_reguly": 0, "pojecia_zaliczone": 0}) for r in rows]
    assert etap3.aneks_d1p_N(zera)["liczba_par"] is None


def test_model_uzywa_strumienia():
    """Pilot 1b: przy max_tokens 24 000 SDK wymaga strumienia (messages.create odmawia po stronie klienta)."""
    pytest.importorskip("anthropic")
    from types import SimpleNamespace as NS

    class Strumien:
        def __init__(self, kw):
            self.kw = kw
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False
        def get_final_message(self):
            blok = NS(type="text", text="```json\n{}\n```", model_dump=lambda **k: {"type": "text", "text": "x"})
            return NS(content=[blok], stop_reason="end_turn",
                      usage=NS(input_tokens=10, output_tokens=5, cache_creation_input_tokens=None,
                               cache_read_input_tokens=None))
    wyw = []
    def stream(**kw):
        wyw.append(kw)
        return Strumien(kw)
    def create(**kw):
        raise ValueError("Streaming is required for operations that may take longer than 10 minutes")
    m = etap3.ModelAnthropic.__new__(etap3.ModelAnthropic)
    m.model = "claude-haiku-5-5"
    m.client = NS(messages=NS(stream=stream, create=create))
    text, usage, content, stop = m("sys", [{"role": "user", "content": "hi"}])
    assert stop == "end_turn" and usage["output_tokens"] == 5 and wyw[0]["max_tokens"] == etap3.MAX_TOKENS
    m.client = NS(messages=NS(stream=lambda **kw: (_ for _ in ()).throw(ValueError("zły parametr"))))
    with pytest.raises(etap3.BladTrwaly):
        m("sys", [{"role": "user", "content": "hi"}])
