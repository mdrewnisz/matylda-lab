"use strict";
// Panel rdzenia Matyldy: klient nad /api (matylda_rdzen.gui.serwer). Żadnej logiki badawczej po stronie przeglądarki.

const $ = (s) => document.querySelector(s);
const esc = (t) => String(t ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const chip = (t, cls) => t ? `<span class="chip ${esc(cls || t)}">${esc(t)}</span>` : "";
const st = { stan: null, sesja: null, dane: null, kolejka: null, tab: "cykl", raporty: null };

async function api(sciezka, dane) {
  const opt = dane === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json", "X-Matylda": "1" }, body: JSON.stringify(dane) };
  const r = await fetch("/api/" + sciezka, opt);
  const j = await r.json().catch(() => ({ blad: `HTTP ${r.status}` }));
  if (!r.ok) throw new Error(j.blad || `HTTP ${r.status}`);
  return j;
}
function toast(t, err) {
  const d = document.createElement("div");
  d.className = "toast" + (err ? " err" : "");
  d.textContent = t;
  $("#toasty").append(d);
  setTimeout(() => d.remove(), err ? 9000 : 4500);
}
const operator = () => $("#operator").value.trim();
try { $("#operator").value = localStorage.getItem("matylda.operator") || ""; } catch (e) { /* bez pamięci */ }
$("#operator").addEventListener("change", () => { try { localStorage.setItem("matylda.operator", operator()); } catch (e) { /* */ } });

// ── sesje ───────────────────────────────────────────────────────────────────
async function init() {
  st.stan = await api("stan");
  $("#nowa-prawo").innerHTML = st.stan.prawa.map((p) => `<option>${esc(p)}</option>`).join("");
  $("#nowa-rzad").innerHTML = st.stan.rzedy.map((r) => `<option value="${r}">${r}${r === "4S" ? " (U4 domknięte na izomorfizm)" : ""} · intuicja ${esc(st.stan.intuicja[r])}</option>`).join("");
  $("#ziarna-od").textContent = st.stan.ziarna_eksperymentow_od;
  $("#stan-praxis").innerHTML = st.stan.praxis ? `Praxis: połączony · sesje w <code>${esc(st.stan.katalog)}</code>`
    : `<b style="color:var(--bad)">Brak pakietu matylda_praxis</b> – zainstaluj go (instrukcja w GUI.md).`;
  await odswiezSesje();
  const ostatnia = (() => { try { return localStorage.getItem("matylda.sesja"); } catch (e) { return null; } })();
  const lista = await api("sesje");
  if (ostatnia && lista.some((s) => s.id === ostatnia)) wybierz(ostatnia); else if (lista.length) wybierz(lista[0].id);
}
async function odswiezSesje() {
  const lista = await api("sesje");
  $("#lista-sesji").innerHTML = lista.map((s) => `<li data-id="${esc(s.id)}" class="${s.id === st.sesja ? "active" : ""}">
      <b>${esc(s.id)}</b><small>H = ${esc(s.prawo)} · rząd ${esc(s.rzad)} · cykli ${s.cykli}</small></li>`).join("")
    || `<li class="hint">Brak sesji. Kliknij „+ Nowa”.</li>`;
}
$("#lista-sesji").addEventListener("click", (e) => { const li = e.target.closest("li[data-id]"); if (li) wybierz(li.dataset.id); });
$("#btn-nowa").onclick = () => $("#form-nowa").classList.toggle("hidden");
$("#btn-anuluj").onclick = () => $("#form-nowa").classList.add("hidden");
$("#form-nowa").onsubmit = async (e) => {
  e.preventDefault();
  try {
    const m = await api("sesje", { prawo: $("#nowa-prawo").value, rzad: $("#nowa-rzad").value, nazwa: $("#nowa-nazwa").value.trim() || null });
    $("#form-nowa").classList.add("hidden"); $("#nowa-nazwa").value = "";
    toast(`Utworzono sesję ${m.id}`);
    await odswiezSesje(); wybierz(m.id);
  } catch (err) { toast(err.message, true); }
};

async function wybierz(id) {
  st.sesja = id;
  try { localStorage.setItem("matylda.sesja", id); } catch (e) { /* */ }
  document.querySelectorAll("#lista-sesji li").forEach((li) => li.classList.toggle("active", li.dataset.id === id));
  await odswiezSesje();
  await zaladuj();
}
async function zaladuj() {
  if (!st.sesja) return;
  st.dane = await api(`sesje/${encodeURIComponent(st.sesja)}`);
  st.kolejka = await api(`sesje/${encodeURIComponent(st.sesja)}/kolejka`);
  const d = st.dane;
  $("#sesja-tytul").textContent = `H = ${d.prawo}, rząd ${d.rzad}`;
  $("#sesja-meta").textContent = `Sesja ${d.id} · intuicja: ${st.stan.intuicja[String(d.rzad)] || "?"}`;
  const n = st.kolejka.licznik.decyzji_czlowieka;
  $("#badge-kolejka").textContent = n ? String(n) : "";
  odswiezSesje();
  rysujCykl(); rysujKolejke(); rysujRejestr();
}

// ── zakładki ────────────────────────────────────────────────────────────────
document.querySelectorAll(".tab").forEach((b) => b.onclick = () => {
  st.tab = b.dataset.tab;
  document.querySelectorAll(".tab").forEach((x) => x.classList.toggle("active", x === b));
  document.querySelectorAll(".panel").forEach((p) => p.classList.toggle("hidden", p.id !== "tab-" + st.tab));
  if (st.tab === "wyniki" && !st.raporty) zaladujRaporty();
});

// ── cykl ────────────────────────────────────────────────────────────────────
$("#form-cykl").onsubmit = async (e) => {
  e.preventDefault();
  const b = $("#btn-cykl"); b.disabled = true; b.textContent = "Czuwanie… sen… przebudzenie…";
  try {
    const o = await api(`sesje/${encodeURIComponent(st.sesja)}/cykl`, { ziarno: Number($("#ziarno").value || 0), prowadz: $("#prowadz").checked });
    $("#uwagi").innerHTML = o.uwagi.map((u) => `<div class="banner">${esc(u)}</div>`).join("");
    toast(`Cykl ${o.wpis.nr}: ${o.wpis.seedy} seedów do Praxis` + (o.wpis.prowadzony ? `, ${o.wpis.doszlo_do_decyzji} czeka na decyzję` : ""));
    $("#ziarno").value = Number($("#ziarno").value || 0) + 1;
    await zaladuj();
  } catch (err) { toast(err.message, true); }
  b.disabled = false; b.textContent = "▶ Uruchom cykl";
};
$("#btn-prowadz").onclick = async () => {
  try { const c = await api(`sesje/${encodeURIComponent(st.sesja)}/prowadz`, {}); toast(`Operator: ${c.doszlo_do_decyzji}/${c.seedy} seedów czeka na decyzję`); await zaladuj(); }
  catch (err) { toast(err.message, true); }
};

function faza(cls, eyebrow, num, opis) {
  return `<div class="faza ${cls}"><span class="eyebrow">${eyebrow}</span><div class="num">${num}</div>${opis.map((o) => `<small>${o}</small>`).join("")}</div>`;
}
function rysujCykl() {
  const d = st.dane, p = d && d.przebudzenie;
  $("#cykl-pusty").classList.toggle("hidden", !!d);
  $("#cykl-tresc").classList.toggle("hidden", !d);
  if (!d) return;
  const h = d.historia[d.historia.length - 1];
  if (!p || !h) {
    $("#potok").innerHTML = `<div class="empty" style="grid-column:1/-1">Ta sesja nie ma jeszcze cyklu. Wybierz ziarno i kliknij „Uruchom cykl”.</div>`;
    $("#krzywa").innerHTML = ""; $("#seedy").innerHTML = ""; $("#historia").innerHTML = "";
    return;
  }
  const dz = p.dziennik || {}, f = p.filtr || {}, dd = h.decyzje_do_podjecia;
  $("#potok").innerHTML =
    faza("", "1 · Czuwanie", p.koniec_dnia1 ?? "–", ["wywołań weryfikatora w dniu 1", `pokrycie TR: ${p.pokrycie_TR}`]) +
    faza("sen", "2 · Sen", p.cykle, ["cykli snu (bez weryfikatora)", `ze snu sprawdzono ${dz.ze_snu_sprawdzone ?? "?"}, prawdziwych ${dz.ze_snu_prawdziwe ?? "?"}`]) +
    faza("", "3 · Przebudzenie", p.seedy, ["seedów do Praxis", `odfiltrowano: obalone ${f.ZNANA_OBALONA || 0}, neg. pamięć ${f.NEGATYWNA_PAMIEC || 0}, duplikaty ${f.DUPLIKAT || 0}`]) +
    faza("", "4 · Praxis (operator)", h.prowadzony ? h.doszlo_do_decyzji : "–", h.prowadzony
      ? ["dotarło do recenzji", `benchmark: ${Object.entries(h.werdykty_benchmarku || {}).map(([k, v]) => `${k.replace("_W_ZAKRESIE", "")} ${v}`).join(", ")}`]
      : ["nie prowadzono", "kliknij „Prowadź ponownie”"]) +
    faza("", "5 · Twoja decyzja", st.kolejka.licznik.decyzji_czlowieka, [`czeka ${st.kolejka.licznik.czeka} rekordów`, dd ? `${dd.TEST_grup} grup TEST + ${dd.pojedyncze_REJECT} pojedynczych` : ""]);
  $("#krzywa").innerHTML = wykres(p.krzywa || [], p.koniec_dnia1);
  $("#historia").innerHTML = `<table><tr><th>#</th><th>ziarno</th><th>wywołania</th><th>seedy</th><th>odfiltrowane</th><th>do decyzji</th></tr>` +
    d.historia.slice().reverse().map((x) => `<tr><td>${x.nr}</td><td>${x.ziarno}</td><td>${x.wywolania}</td><td>${x.seedy}</td>
      <td>${Object.values(x.odfiltrowane || {}).reduce((a, b) => a + b, 0)}</td><td>${x.prowadzony ? x.doszlo_do_decyzji : "–"}</td></tr>`).join("") + `</table>`;
  const wiersze = [...(p.wpisy || []), ...(p.odfiltrowane || [])];
  $("#seedy").innerHTML = `<table><tr><th>teza (A ⇒ B)</th><th>skąd (genealogia)</th><th>werdykt czuwania</th><th>los</th></tr>` +
    wiersze.map((w) => `<tr class="${w.praxis_id ? "klik" : ""}" data-id="${esc(w.praxis_id || "")}"><td>${esc(w.a)} ⇒ ${esc(w.b)}</td>
      <td>${esc(w.genealogia.zrodlo)} · cykl ${w.genealogia.cykl} · wsparcie ${w.genealogia.wsparcie}</td>
      <td>${chip(w.werdykt_weryfikatora)}</td>
      <td>${w.odfiltrowany ? chip(w.odfiltrowany) + " <small class='hint'>nie trafiła do Praxis</small>" : `<span class="mono">${esc(w.praxis_id)}</span>`}</td></tr>`).join("") + `</table>
    <p class="hint">Werdykt czuwania to stan pamięci rdzenia po następnym czuwaniu (NIEOBALONA_W_ZAKRESIE = tylko w tym świecie). Kliknij wiersz, aby zobaczyć rekord Praxis.</p>`;
}
$("#seedy").addEventListener("click", (e) => { const tr = e.target.closest("tr.klik"); if (tr && tr.dataset.id) pokazRekord(tr.dataset.id); });

function wykres(k, dzien1) {
  if (!k.length) return `<p class="hint">Brak krzywej (sesja z wersji bez zapisu krzywej).</p>`;
  const W = 560, H = 210, L = 36, B = 24, T = 10, R = 10;
  const maxX = Math.max(...k.map((r) => r[0])), maxY = Math.max(1, ...k.map((r) => r[1]));
  const x = (v) => L + (W - L - R) * v / maxX, y = (v) => H - B - (H - B - T) * v / maxY;
  const linia = (i) => k.map((r, j) => `${j ? "L" : "M"}${x(r[0]).toFixed(1)},${y(r[i]).toFixed(1)}`).join("");
  const osY = [0, Math.round(maxY / 2), maxY].map((v) => `<text x="${L - 6}" y="${y(v) + 4}" text-anchor="end">${v}</text><line x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}" stroke="var(--line)"/>`).join("");
  const d1 = dzien1 ? `<line x1="${x(dzien1)}" x2="${x(dzien1)}" y1="${T}" y2="${H - B}" stroke="var(--muted)" stroke-dasharray="4 4"/><text x="${x(dzien1) + 4}" y="${T + 10}">koniec dnia 1</text>` : "";
  return `<svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="Krzywa pokrycia">${osY}${d1}
    <path d="${linia(1)}" fill="none" stroke="var(--accent)" stroke-width="2"/>
    <path d="${linia(2)}" fill="none" stroke="var(--ok)" stroke-width="1.5" stroke-dasharray="3 2"/>
    <text x="${W - R}" y="${H - 6}" text-anchor="end">wywołania: ${maxX}</text></svg>
    <p class="hint"><span style="color:var(--accent)">━</span> pokrycie TR (prawdziwe relacje odkryte) · <span style="color:var(--ok)">┅</span> pokrycie relacji podłożonych</p>`;
}

// ── kolejka decyzji ─────────────────────────────────────────────────────────
const SKROT = { OBALONA: "obalona", NIEOBALONA_W_ZAKRESIE: "przeżyła", PUSTO_SPELNIONA: "A puste" };
function zakres(rz, w, n) {
  return `<span class="chip ${esc(w)}" title="${esc(w)}${n ? ` · |W_H| = ${n}` : ""}">${esc(rz)}: ${esc(SKROT[w] || w)}</span>`;
}
function opisRekordu(o) {
  if (!o.werdykt) return "";
  const poza = Object.entries(o.poza || {}).map(([k, v]) => zakres(k, v)).join(" ");
  return `<div class="zakresy">${chip(o.werdykt)} <span class="hint">→</span> ${zakres("rząd " + o.rzad, o.werdykt_w_zakresie, o.zakres)} ${poza}</div>`;
}
function rysujKolejke() {
  const k = st.kolejka;
  if (!k) { $("#kolejka").innerHTML = `<div class="empty">Wybierz sesję.</div>`; return; }
  const l = k.licznik;
  let h = `<div class="licznik"><div><b>${l.decyzji_czlowieka}</b>decyzji do podjęcia</div><div><b>${l.czeka}</b>rekordów czeka</div>
    <div><b>${l.zdecydowane}</b>zdecydowanych</div><div><b>${l.w_drodze}</b>w drodze (przed recenzją)</div></div>`;
  if (!l.czeka) h += `<div class="card empty">Nic nie czeka na decyzję. Uruchom cykl albo poprowadź seedy do recenzji.</div>`;
  for (const g of k.zbiorcze) {
    const n = g.do_zatwierdzenia.length;
    h += `<div class="card grupa"><h3><span>Grupa TEST · przesłanka <code>${esc(g.przeslanka)}</code> (${g.rekordy.length})</span>${chip("TEST")}</h3>
      ${g.puste_poza ? `<div class="banner">Dla ${g.puste_poza} z ${g.rekordy.length} tez przesłanka A jest PUSTA w co najmniej jednym zakresie poza zakresem (np. w grupach G5/G6): ten zakres nic o nich nie mówi.</div>` : ""}
      <table>${g.rekordy.map((o) => `<tr class="klik" data-id="${o.id}"><td>${esc(o.teza)}</td><td>${opisRekordu(o)}</td><td>${o.zbiorczo ? "" : chip("tylko pojedynczo", "neutral")}</td></tr>`).join("")}</table>
      ${n ? `<div class="zatw" data-a="${esc(g.przeslanka)}" data-ids="${esc(JSON.stringify(g.do_zatwierdzenia))}">
        <label>Uzasadnienie<input class="uz" value="Tezy przeżyły wyczerpujące sprawdzenie zadeklarowanych zakresów; kolejny test poza zakresem (wyższe rzędy lub dowód)."></label>
        <label style="max-width:170px">Przepisz <b>TEST ${n}</b><input class="pw" autocomplete="off"></label>
        <button class="btn primary zbiorczo">Zatwierdź TEST dla ${n}</button></div>` : ""}
      </div>`;
  }
  if (k.pojedyncze.length) {
    h += `<div class="card grupa rej"><h3>Decyzje pojedyncze (${k.pojedyncze.length})</h3><table><tr><th>teza</th><th>werdykt benchmarku (łączny → po zakresach)</th><th>recenzja</th><th>propozycja</th><th></th></tr>` +
      k.pojedyncze.map((o) => `<tr><td class="klik-teza" data-id="${o.id}" style="cursor:pointer">${esc(o.teza)}</td><td>${opisRekordu(o)}</td><td>${chip(o.rekomendacja)}</td>
        <td>${chip(o.propozycja.decyzja)}${o.propozycja.powod ? ` <small>${esc(o.propozycja.powod)}</small>` : ""}</td>
        <td><button class="btn small decyduj" data-id="${o.id}">Decyduj…</button></td></tr>`).join("") + `</table>
      <p class="hint">REJECT zawsze pojedynczo, bo trafia do negatywnej pamięci Praxis i blokuje tezę w kolejnych cyklach.</p></div>`;
  }
  if (k.w_drodze.length) {
    h += `<div class="card"><h3>W drodze lub zatrzymane przez protokół (${k.w_drodze.length})</h3><table>` +
      k.w_drodze.map((o) => `<tr class="klik" data-id="${o.id}"><td>${esc(o.teza)}</td><td>${chip(o.stan)}</td><td>${esc((o.preflight || []).join(", ") || o.blad_werdyktu || "")}</td></tr>`).join("") + `</table></div>`;
  }
  if (k.zdecydowane.length) {
    h += `<div class="card"><h3>Zdecydowane (${k.zdecydowane.length})</h3><table><tr><th>teza</th><th>decyzja</th><th>kto · kanał</th><th>kiedy</th></tr>` +
      k.zdecydowane.map((o) => `<tr class="klik" data-id="${o.id}"><td>${esc(o.teza)}</td><td>${chip(o.decyzja.decyzja)} <small>${esc(o.decyzja.powod || "")}</small></td>
        <td>${esc(o.decyzja.operator)} · <span class="mono">${esc(o.decyzja.kanal)}</span></td><td>${esc(o.decyzja.czas.slice(0, 16).replace("T", " "))}</td></tr>`).join("") + `</table></div>`;
  }
  $("#kolejka").innerHTML = h;
}
$("#kolejka").addEventListener("click", async (e) => {
  const tr = e.target.closest("tr.klik, td.klik-teza");
  if (tr && !e.target.closest("button")) return pokazRekord(tr.dataset.id);
  const b = e.target.closest("button");
  if (!b) return;
  if (b.classList.contains("decyduj")) return otworzDecyzje(st.kolejka.pojedyncze.find((o) => o.id === b.dataset.id));
  if (b.classList.contains("zbiorczo")) {
    const box = b.closest(".zatw");
    if (!operator()) return toast("Wpisz operatora (lewy dolny róg) – trafia do notatki decyzji.", true);
    b.disabled = true;
    try {
      const r = await api(`sesje/${encodeURIComponent(st.sesja)}/decyzja-zbiorcza`, {
        przeslanka: box.dataset.a, ids: JSON.parse(box.dataset.ids), uzasadnienie: box.querySelector(".uz").value,
        operator: operator(), potwierdzenie: box.querySelector(".pw").value });
      toast(`Zapisano TEST dla ${r.zapisane.length} rekordów` + (Object.keys(r.bledy).length ? `, błędy: ${Object.keys(r.bledy).length}` : ""), !!Object.keys(r.bledy).length);
      await zaladuj();
    } catch (err) { toast(err.message, true); b.disabled = false; }
  }
});

let decRekord = null;
function otworzDecyzje(o) {
  if (!operator()) return toast("Wpisz operatora (lewy dolny róg) – trafia do notatki decyzji.", true);
  decRekord = o;
  $("#dec-tytul").textContent = o.teza;
  $("#dec-opis").innerHTML = `<p>${opisRekordu(o)}</p><p class="hint"><b>Najmocniejszy zarzut recenzji:</b> ${esc(o.zarzut || "")}</p>
    <p class="hint">Propozycja operatora: <b>${esc(o.propozycja.decyzja)}${o.propozycja.powod ? "/" + esc(o.propozycja.powod) : ""}</b> · rekomendacja recenzji: <b>${esc(o.rekomendacja)}</b></p>`;
  $("#dec-decyzja").value = o.propozycja.decyzja;
  $("#dec-powod").value = o.propozycja.powod || "";
  $("#dec-uzasadnienie").value = o.propozycja.uzasadnienie;
  $("#dec-cel").value = o.propozycja.cel || "";
  $("#dec-potwierdzenie").value = "";
  zmienDecyzje();
  $("#dialog-decyzja").showModal();
}
function zmienDecyzje() {
  const d = $("#dec-decyzja").value;
  $("#dec-slowo").textContent = d;
  $("#dec-wait").classList.toggle("hidden", d !== "WAIT");
  $("#dec-pub").classList.toggle("hidden", d !== "PUBLISH");
}
$("#dec-decyzja").onchange = zmienDecyzje;
$("#form-decyzja").addEventListener("submit", async (e) => {
  if (e.submitter && e.submitter.value === "cancel") return;
  e.preventDefault();
  try {
    const r = await api(`sesje/${encodeURIComponent(st.sesja)}/decyzja`, {
      id: decRekord.id, decyzja: $("#dec-decyzja").value, powod: $("#dec-powod").value || null, uzasadnienie: $("#dec-uzasadnienie").value,
      operator: operator(), potwierdzenie: $("#dec-potwierdzenie").value, reentry_condition: $("#dec-reentry").value,
      review_date: $("#dec-data").value, publication_target: $("#dec-cel").value });
    $("#dialog-decyzja").close();
    toast(`Zapisano ${r.decyzja} (${r.kanal})`);
    await zaladuj();
  } catch (err) { toast(err.message, true); }
});

// ── rejestr i szuflada rekordu ──────────────────────────────────────────────
function rysujRejestr() {
  const k = st.kolejka; if (!k) return;
  const q = $("#szukaj").value.toLowerCase();
  const wszystkie = [...k.zbiorcze.flatMap((g) => g.rekordy), ...k.pojedyncze.filter((o) => !k.zbiorcze.some((g) => g.rekordy.includes(o))), ...k.w_drodze, ...k.zdecydowane];
  const uniq = [...new Map(wszystkie.map((o) => [o.id, o])).values()].filter((o) => !q || o.teza.toLowerCase().includes(q));
  $("#rejestr").innerHTML = `<table><tr><th>teza</th><th>stan Praxis</th><th>werdykt</th><th>recenzja</th><th>decyzja</th><th>id</th></tr>` +
    uniq.map((o) => `<tr class="klik" data-id="${o.id}"><td>${esc(o.teza)}</td><td>${chip(o.stan)}</td><td>${chip(o.werdykt)}</td><td>${chip(o.rekomendacja)}</td>
      <td>${o.decyzja ? chip(o.decyzja.decyzja) : `<small class="hint">czeka</small>`}</td><td class="mono">${esc(o.id)}</td></tr>`).join("") + `</table>`;
}
$("#szukaj").oninput = rysujRejestr;
$("#rejestr").addEventListener("click", (e) => { const tr = e.target.closest("tr.klik"); if (tr) pokazRekord(tr.dataset.id); });

async function pokazRekord(id) {
  try {
    const { opis: o, rekord: r } = await api(`sesje/${encodeURIComponent(st.sesja)}/rekord/${encodeURIComponent(id)}`);
    const v = r.versions[r.versions.length - 1].artifact;
    const b = (r.benchmark_results || []).slice(-1)[0], rv = (r.hostile_reviews || []).slice(-1)[0];
    const lista = (xs) => xs && xs.length ? `<ul>${xs.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : "—";
    $("#szuflada-tresc").innerHTML = `<span class="eyebrow">Rekord Praxis · ${esc(r.id)}</span><h2>${esc(o.teza)}</h2>
      <p>${chip(r.state)} ${o.decyzja ? chip(o.decyzja.decyzja) : ""} ${o.werdykt ? opisRekordu(o) : ""}</p>
      <dl>
        <dt>Genealogia (skąd przyszła intuicja)</dt><dd>${esc(o.genealogia || "—")}</dd>
        <dt>Zakres</dt><dd>${esc(v.scope || "—")}</dd>
        <dt>Założenia</dt><dd>${lista(v.assumptions)}</dd>
        <dt>Warunek falsyfikacji</dt><dd>${esc(v.falsification_condition || "—")}</dd>
        ${b ? `<dt>Benchmark (weryfikator rdzenia)</dt><dd><pre>${esc(b.result)}</pre><small class="hint">${esc(b.baseline)}</small></dd>
        <dt>Źródła i hashe</dt><dd>${lista(b.sources)}</dd>` : ""}
        ${rv ? `<dt>Recenzja (deterministyczna, z werdyktu)</dt><dd><b>${esc(rv.recommendation)}</b> · ${esc(rv.strongest_objection)}<br>
          <small class="hint">Test falsyfikujący: ${esc(rv.falsification_test)}</small></dd>` : ""}
        ${o.decyzja ? `<dt>Decyzja człowieka</dt><dd>${chip(o.decyzja.decyzja)} ${esc(o.decyzja.powod || "")} — ${esc(o.decyzja.uzasadnienie)}<br>
          <small class="hint">${esc(o.decyzja.operator)} · kanał ${esc(o.decyzja.kanal)} · ${esc(o.decyzja.czas)}</small></dd>` : ""}
        <dt>Historia wersji</dt><dd>${lista(r.versions.map((x) => `v${x.number}: ${x.reason} (${x.created_at.slice(0, 19).replace("T", " ")})`))}</dd>
      </dl>`;
    $("#szuflada").classList.remove("hidden");
  } catch (err) { toast(err.message, true); }
}
$("#zamknij-szuflade").onclick = () => $("#szuflada").classList.add("hidden");
document.addEventListener("keydown", (e) => { if (e.key === "Escape") $("#szuflada").classList.add("hidden"); });

// ── raporty ─────────────────────────────────────────────────────────────────
async function zaladujRaporty() {
  st.raporty = await api("raporty");
  let h = "", g = null;
  for (const r of st.raporty) {
    if (r.grupa !== g) { g = r.grupa; h += `<h4>${esc(g)}</h4>`; }
    h += `<a href="#" data-p="${esc(r.sciezka)}" title="${esc(r.sciezka)} · ${esc(r.zmieniony)}">${esc(r.nazwa)}</a>`;
  }
  $("#raporty").innerHTML = h;
}
$("#raporty").addEventListener("click", async (e) => {
  const a = e.target.closest("a[data-p]"); if (!a) return;
  e.preventDefault();
  document.querySelectorAll("#raporty a").forEach((x) => x.classList.toggle("active", x === a));
  try { const r = await api("raport?p=" + encodeURIComponent(a.dataset.p)); $("#raport").innerHTML = `<p class="eyebrow">${esc(r.sciezka)}</p>` + markdown(r.tresc); }
  catch (err) { toast(err.message, true); }
});

function inline(t) {
  return esc(t).replace(/`([^`]+)`/g, "<code>$1</code>").replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>")
    .replace(/(^|[^*])\*([^*\s][^*]*)\*/g, "$1<i>$2</i>").replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (m, t, u) => /^https?:\/\//i.test(u) ? `<a href="${u}" target="_blank" rel="noopener">${t}</a>` : `${t} (${u})`);
}
function markdown(src) {
  const L = src.replace(/\r/g, "").split("\n"), out = [];
  for (let i = 0; i < L.length; i++) {
    const l = L[i];
    if (l.startsWith("```")) { const buf = []; i++; while (i < L.length && !L[i].startsWith("```")) buf.push(L[i++]); out.push(`<pre>${esc(buf.join("\n"))}</pre>`); continue; }
    const hm = l.match(/^(#{1,6})\s+(.*)/); if (hm) { out.push(`<h${hm[1].length}>${inline(hm[2])}</h${hm[1].length}>`); continue; }
    if (/^\s*\|/.test(l) && i + 1 < L.length && /^\s*\|?\s*:?-{2,}/.test(L[i + 1])) {
      const cells = (s) => s.trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim());
      let h = `<table><tr>${cells(l).map((c) => `<th>${inline(c)}</th>`).join("")}</tr>`; i += 2;
      while (i < L.length && /^\s*\|/.test(L[i])) h += `<tr>${cells(L[i++]).map((c) => `<td>${inline(c)}</td>`).join("")}</tr>`;
      i--; out.push(h + "</table>"); continue;
    }
    if (/^\s*([-*]|\d+\.)\s+/.test(l)) {
      const ord = /^\s*\d+\./.test(l), buf = [];
      while (i < L.length && /^\s*([-*]|\d+\.)\s+/.test(L[i])) buf.push(`<li>${inline(L[i++].replace(/^\s*([-*]|\d+\.)\s+/, ""))}</li>`);
      i--; out.push(`<${ord ? "ol" : "ul"}>${buf.join("")}</${ord ? "ol" : "ul"}>`); continue;
    }
    if (l.startsWith(">")) { out.push(`<blockquote>${inline(l.replace(/^>\s?/, ""))}</blockquote>`); continue; }
    if (/^\s*$/.test(l)) continue;
    const buf = [l]; while (i + 1 < L.length && L[i + 1].trim() && !/^(#|```|\s*\||\s*[-*]\s|\s*\d+\.\s|>)/.test(L[i + 1])) buf.push(L[++i]);
    out.push(`<p>${inline(buf.join(" "))}</p>`);
  }
  return out.join("\n");
}

init().catch((err) => toast("Nie mogę połączyć się z serwerem panelu: " + err.message, true));
