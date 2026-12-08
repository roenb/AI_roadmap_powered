/* DeploySmart AI - assessment suite (security, sovereignty, governance, innovation).
 * No build step. The server owns the form: every change re-requests /api/suite/<id>/plan, which decides
 * the questions, their wording for your company size, the chip suggestions and the follow-ups.
 * The optional on-device model (ranker-worker.js) can only re-order chips the plan already allows. */
(() => {
"use strict";
const D = () => window.DS;
let SUITE = null;
const PROFILE_KEY = "ds.suite.profile.v1";          // shared across assessments: answer it once
const draftKey = (aid) => `ds.suite.${aid}.v1`;
const SVG = {
  lock: '<rect x="5" y="10" width="14" height="10" rx="2"/><path d="M8 10V7a4 4 0 018 0v3"/><circle cx="12" cy="15" r="1.4"/>',
  globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.6 3.8 5.6 3.8 9s-1.3 6.4-3.8 9c-2.5-2.6-3.8-5.6-3.8-9S9.5 5.6 12 3z"/>',
  shield: '<path d="M12 3l8 3v6c0 4.5-3.4 8.2-8 9-4.6-.8-8-4.5-8-9V6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>',
  spark: '<path d="M12 2v5M12 17v5M2 12h5M17 12h5M5 5l3.5 3.5M15.5 15.5L19 19M5 19l3.5-3.5M15.5 8.5L19 5"/>',
  compass: '<circle cx="12" cy="12" r="9"/><path d="M15.5 8.5l-2 5-5 2 2-5z"/>',
  people: '<circle cx="9" cy="8" r="3"/><path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6"/><circle cx="17" cy="9" r="2.4"/><path d="M16 14c3 0 5 2.2 5 5"/>',
};
const svg = (n, c = "currentColor", s = 22) =>
  `<svg width="${s}" height="${s}" viewBox="0 0 24 24" fill="none" stroke="${c}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${SVG[n] || ""}</svg>`;

let TIPN = 0;
/** Accessible info tooltip: a real button (keyboard focus shows it, Escape hides it) described by role=tooltip. */
function tipBtn(text) {
  const { esc } = D(); const id = `tp${++TIPN}`;
  return `<span class="tipwrap"><button type="button" class="tip" aria-label="${esc(S("info"))}" aria-describedby="${id}">i</button>`
    + `<span role="tooltip" id="${id}" class="tipbox">${esc(text)}</span></span>`;
}
const LETTER = /[\p{L}\p{N}]/u;
/** Escape `text` and mark the first occurrence of each glossary term as a focusable term with a tooltip. */
function glossify(text) {
  const { esc } = D();
  const g = SUITE?.glossary || [], low = text.toLocaleLowerCase(), hits = [];
  for (const t of g) {
    for (const a of [...t.aliases].sort((x, y) => y.length - x.length)) {
      let i = low.indexOf(a.toLocaleLowerCase());
      while (i >= 0) {
        const before = text[i - 1] || " ", after = text[i + a.length] || " ";
        const cjk = /[\u3040-\u9fff]/.test(a);
        if (cjk || (!LETTER.test(before) && !LETTER.test(after))) break;
        i = low.indexOf(a.toLocaleLowerCase(), i + 1);
      }
      if (i >= 0 && !hits.some(h => i < h.e && i + a.length > h.s)) { hits.push({ s: i, e: i + a.length, t }); break; }
    }
  }
  hits.sort((x, y) => x.s - y.s);
  let out = "", pos = 0;
  for (const h of hits) {
    const id = `gl${++TIPN}`;
    out += esc(text.slice(pos, h.s)) + `<span class="tipwrap glw"><span class="gl" tabindex="0" aria-describedby="${id}">${esc(text.slice(h.s, h.e))}</span>`
      + `<span role="tooltip" id="${id}" class="tipbox"><b>${esc(h.t.term)}</b> ${esc(h.t.def)}</span></span>`;
    pos = h.e;
  }
  return out + esc(text.slice(pos));
}
addEventListener("keydown", e => { if (e.key === "Escape" && document.activeElement?.closest?.(".tipwrap")) document.activeElement.blur(); });

async function loadSuite() {
  const lang = D().lang();
  if (!SUITE || SUITE._lang !== lang) { SUITE = await D().api(`/api/suite?lang=${encodeURIComponent(lang)}`); SUITE._lang = lang; }
  return SUITE;
}
const S = (k, p = {}) => String(SUITE?.ui?.[k] ?? SUITE?.report?.[k] ?? k).replace(/\{(\w+)\}/g, (_, n) => p[n] ?? `{${n}}`);
const debounce = (fn, ms) => { let h; return (...a) => { clearTimeout(h); h = setTimeout(() => fn(...a), ms); }; };

/* ------------------------------------------------------------------ front door (funnel), risk1 */
const FUNNEL_KEY = "ds.funnel.v1";
const FUNNEL_STAGES = [["not_started", "fn_s1_t", "fn_s1", "fn_s1_cta", "#0F9D8A"], ["started", "fn_s2_t", "fn_s2", "fn_s2_cta", "#6366F1"],
                       ["running", "fn_s3_t", "fn_s3", "fn_s3_cta", "#2563EB"]];
const FUNNEL_CONCERNS = ["governance", "security", "sovereignty", "innovation", "readiness"];
function funnelInner(stage) {
  const { esc, arrowFwd } = D();
  if (stage) {
    return `<div class="kicker">${esc(S("fn_kicker"))}</div><h3 id="fn-title" tabindex="-1">${esc(S("fn_pick_title"))}</h3>
      <div class="fn-concerns" role="group" aria-labelledby="fn-title">${FUNNEL_CONCERNS.map(c => `<button type="button" class="fn-concern" data-fn-concern="${c}">${esc(S("fn_c_" + c))}</button>`).join("")}</div>
      <button type="button" class="btn btn-ghost btn-sm" data-fn-back>${esc(S("fn_back"))}</button>`;
  }
  return `<div class="kicker">${esc(S("fn_kicker"))}</div><h3 id="fn-title">${esc(S("fn_title"))}</h3><p class="muted">${esc(S("fn_lead"))}</p>
    <div class="fn-stages" role="group" aria-labelledby="fn-title">${FUNNEL_STAGES.map(([id, t, b, cta, c]) => `<button type="button" class="fn-stage" data-fn-stage="${id}" style="--c:${c}"><b>${esc(S(t))}</b><span class="muted">${esc(S(b))}</span><span class="fn-go">${esc(S(cta))} <span aria-hidden="true">${arrowFwd()}</span></span></button>`).join("")}</div>`;
}
/** The server decides where a visitor goes; this only shows the choices. `done()` runs before navigating (closes the chooser). */
function funnelMount(box, done) {
  if (!box) return;
  const { api, store } = D();
  const render = (stage) => {
    box.innerHTML = funnelInner(stage);
    box.querySelectorAll("[data-fn-stage]").forEach(b => b.onclick = () => choose(b.dataset.fnStage));
    box.querySelectorAll("[data-fn-concern]").forEach(b => b.onclick = () => choose(stage, b.dataset.fnConcern));
    box.querySelector("[data-fn-back]")?.addEventListener("click", () => render(null));
    if (stage) box.querySelector("#fn-title")?.focus({ preventScroll: true });
  };
  const choose = async (stage, concern) => {
    let r = null;
    try { r = await api("/api/funnel/route", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ stage, concern }) }); } catch { /* stay */ }
    if (!r) return;
    if (r.path === "choose") return render(stage);
    try { store.set(FUNNEL_KEY, { stage, ...(concern ? { concern } : {}), to: r.assessment }); } catch { /* private mode */ }
    if (done) done();
    location.hash = r.href;
  };
  render(null);
}
const funnelEntry = (aid) => { try { const e = D().store.get(FUNNEL_KEY, null); return e && e.to === aid ? { stage: e.stage, concern: e.concern } : undefined; } catch { return undefined; } };

/* ------------------------------------------------------------------ business risk starter: who owns what + next steps */
const RISK_COL = ["var(--red)", "var(--red)", "var(--amber)", "var(--green)", "var(--green)"];
function riskExtra(a) {
  const r = a.result || {};
  if (a.assessment !== "risk" || !r.who_map) return "";
  queueMicrotask(() => fillRisk(a));
  return `<section class="block" id="risk-extra" aria-live="polite"></section>`;
}
async function fillRisk(a) {
  const el = document.getElementById("risk-extra"); if (!el) return;
  const { esc, api } = D(), r = a.result;
  let pl;
  try { await loadSuite(); pl = await api(`/api/suite/risk/plan?lang=${encodeURIComponent(D().lang())}`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ profile: {}, answers: {} }) }); } catch { return; }
  const meta = (SUITE.assessments || []).find(x => x.id === "risk") || {}, scale = meta.scale || [];
  const text = {}; pl.dimensions.forEach(d => d.questions.forEach(q => { text[q.id] = q.text; }));
  const dname = Object.fromEntries(pl.dimensions.map(d => [d.id, d.name]));
  const byDim = {}; r.who_map.forEach(w => { (byDim[w.dimension] = byDim[w.dimension] || []).push(w); });
  const title = (id) => id === "readiness" ? S("readiness_title") : ((SUITE.assessments || []).find(x => x.id === id) || {}).title || id;
  const nx = r.next_steps || {};
  const who = `<div class="kicker">${esc(S("who_kicker"))}</div><h2>${esc(S("who_title"))}</h2><p class="muted">${esc(S("who_lead"))}</p>
    <div class="who">${Object.entries(byDim).map(([d, rows]) => `<div class="who-dim"><h3>${esc(dname[d] || d)}</h3>${rows.map(w => `<div class="who-row"><span class="who-q">${esc(text[w.qid] || w.qid)}</span>
      <span class="who-a" style="--c:${RISK_COL[w.level]}" title="${esc((scale[w.level] || {}).hint || "")}"><i aria-hidden="true"></i>${esc((scale[w.level] || {}).label || String(w.level))}</span></div>`).join("")}</div>`).join("")}</div>`;
  const steps = (nx.assessments || []).map(s => `<a class="risk next-card" style="--c:var(--teal2)" href="${s.assessment === "readiness" ? "#/assess" : "#/suite/" + esc(s.assessment)}"><b>${esc(title(s.assessment))}</b>
      <div class="muted">${esc(dname[s.because] || "")}</div><span class="hub-go">${esc(S("next_start"))}</span></a>`).join("");
  const next = `<div class="kicker" style="margin-top:34px">${esc(S("next_kicker"))}</div><h2>${esc(S("next_title"))} <span class="tag">${esc(S("next_stage_" + (nx.level ?? 0)))}</span></h2>
    <p class="muted">${esc(nx.ready_for_ai ? S("next_ready") : nx.fix_first ? S("next_first") : S("next_lead"))}</p><div class="list">${steps}</div>`;
  el.innerHTML = who + next + '<div id="viz-stress"></div>';
  if (window.DSViz) { try { window.DSViz.stress(document.getElementById("viz-stress"), { who_map: r.who_map, scale }); } catch (e) { console.warn("viz", e); } }
}

/* ------------------------------------------------------------------ hub (front page) */
const hubCards = () => [{ id: "readiness", href: "#/assess", title: S("readiness_title"), subtitle: S("readiness_sub"), icon: "compass",
                           color: "#14B8A6", minutes: 10, questions: 24, standards: [] },
                         ...SUITE.assessments.map(a => ({ ...a, href: `#/suite/${a.id}` }))];

/* "Start assessment" opens this chooser wherever it is clicked (header, hero, footer, inside a form), so the
   button always does something visible, even when the page is already at #/assessments. Native <dialog>:
   Esc closes, focus is trapped and returned, the page behind is inert. */
async function picker(opener) {
  const { esc, arrowFwd } = D();
  try { await loadSuite(); } catch { location.hash = "#/assessments"; return; }
  let dlg = document.getElementById("pick-dlg");
  if (!dlg) { dlg = document.createElement("dialog"); dlg.id = "pick-dlg"; dlg.className = "pick-dlg"; document.body.appendChild(dlg); }
  dlg.setAttribute("aria-labelledby", "pick-title");
  dlg.innerHTML = `<div class="pick-head"><div><div class="kicker">${esc(S("hub_kicker"))}</div><h2 id="pick-title">${esc(S("hub_title"))}</h2></div>
      <button type="button" class="pick-x" data-pick-close aria-label="${esc(S("close"))}">✕</button></div>
    <p class="muted">${esc(S("hub_lead"))}</p>
    <div class="funnel-box" id="pick-funnel"></div>
    <div class="kicker pick-all">${esc(S("fn_all"))}</div>
    <div class="pick-grid">${hubCards().map(c => `
      <a class="pick-card" href="${c.href}" data-pick="${esc(c.id)}" style="--c:${c.color}">
        <span class="ic" style="background:${c.color}22">${svg(c.icon, c.color)}</span>
        <span class="pick-txt"><b>${esc(c.title)}</b><span class="muted">${esc(c.subtitle)}</span>
          <span class="pick-meta">${esc(S("minutes", { n: c.minutes }))} · ${esc(S("questions", { n: c.questions }))}</span></span>
        <span class="pick-go" aria-hidden="true">${arrowFwd()}</span></a>`).join("")}</div>`;
  const close = () => { if (dlg.open) dlg.close(); };
  dlg.querySelector("[data-pick-close]").onclick = close;
  dlg.onclick = e => { if (e.target === dlg) close(); };                      // click on the backdrop
  dlg.querySelectorAll("[data-pick]").forEach(a => a.onclick = () => close()); // the link itself navigates
  dlg.onclose = () => { try { opener?.focus(); } catch { /* opener gone */ } };
  if (!dlg.open) dlg.showModal();
  funnelMount(dlg.querySelector("#pick-funnel"), () => { if (dlg.open) dlg.close(); });
  (dlg.querySelector("[data-fn-stage]") || dlg.querySelector("[data-pick]"))?.focus();
}

async function hub(el) {
  if (!el) return;
  const { esc, T, arrowFwd } = D();
  try { await loadSuite(); } catch { el.innerHTML = ""; return; }
  const cards = hubCards();
  el.innerHTML = `<div class="funnel-box" id="funnel-box"></div><div class="kicker reveal">${esc(S("hub_kicker"))}</div>
    <h2 class="reveal d1">${esc(S("hub_title"))}</h2>
    <p class="muted reveal d2" style="max-width:720px">${esc(S("hub_lead"))}</p>
    <div class="hub-grid">${cards.map((c, i) => `
      <a class="card hub-card reveal d${(i % 3) + 1}" href="${c.href}" style="--c:${c.color}" data-hub="${esc(c.id)}">
        <div class="ic" style="background:${c.color}22">${svg(c.icon, c.color)}</div>
        <h3>${esc(c.title)}</h3><p class="muted">${esc(c.subtitle)}</p>
        <div class="hub-meta"><span>${esc(S("minutes", { n: c.minutes }))}</span><span>${esc(S("questions", { n: c.questions }))}</span></div>
        ${c.standards.length ? `<div class="hub-std" aria-label="${esc(S("standards_label"))}">${c.standards.slice(0, 6).map(x => `<span>${esc(x)}</span>`).join("")}</div>` : ""}
        <span class="hub-go">${esc(S("start"))} <span aria-hidden="true">${arrowFwd()}</span></span>
      </a>`).join("")}</div>`;
  funnelMount(el.querySelector("#funnel-box"));
}

/* ------------------------------------------------------------------ on-device / server ranker */
const Ranker = {
  worker: null, ready: null, seq: 0, pending: new Map(), status: "off",
  async start(onStatus) {
    const m = SUITE.ranker.model;
    if (!m) return false;
    if (!this.worker) {
      this.worker = new Worker("/static/ranker-worker.js", { type: "module" });
      this.worker.onmessage = ({ data }) => {
        if (data.type === "ranked" || data.type === "error") { const p = this.pending.get(data.reqId); if (p) { this.pending.delete(data.reqId); data.type === "ranked" ? p.res(data) : p.rej(data.error); } }
        else if (data.type === "progress" && data.total) onStatus?.(`${S("ranker_loading")} ${Math.round(100 * data.loaded / data.total)}%`);
      };
      this.ready = new Promise((res, rej) => {
        const h = ({ data }) => { if (data.type === "ready") { this.worker.removeEventListener("message", h); res(); } else if (data.type === "error" && !data.reqId) rej(data.error); };
        this.worker.addEventListener("message", h);
      });
      onStatus?.(S("ranker_loading"));
      this.worker.postMessage({ type: "init", id: m.id, dtype: m.dtype, tpl: m.template, externalData: m.external_data });
    }
    await this.ready; return true;
  },
  rank(profile, group) {
    const reqId = ++this.seq;
    return new Promise((res, rej) => {
      this.pending.set(reqId, { res, rej });
      this.worker.postMessage({ type: "rank", reqId, profile, group: group.id, groupLabelEn: group.label_en,
                                chips: group.chips.map(c => ({ id: c.id, name: c.name })) });
      setTimeout(() => { if (this.pending.delete(reqId)) rej("timeout"); }, 20000);
    });
  },
};

/* ------------------------------------------------------------------ wizard */
async function wizard(aid) {
  const { $, $$, esc, api, toast, store, reduced, rtl, T, app, fmtDate } = D();
  await loadSuite();
  const meta = SUITE.assessments.find(a => a.id === aid);
  if (!meta) { location.hash = "#/assessments"; return; }
  const shared = store.get(PROFILE_KEY, { employees: "", size_band: "", industry: "", region: "EU", ai_role: "deployer",
    residency: "cloud_ok", ai_uses: [], tools: [], custom_tools: [], names: {} });
  const d = store.get(draftKey(aid), { step: 0, answers: {}, followups: {}, contact: {}, consent: false, call: null });
  const sp = shared;
  const save = () => { store.set(PROFILE_KEY, sp); store.set(draftKey(aid), d); };
  const O = SUITE.options;
  let plan = null, planSeq = 0, rankerOn = store.get("ds.suite.ranker", false);
  const baseScale = D().cfg().questionnaire.scale; let scale = baseScale;

  const mappedSaas = () => (D().cfg().rma_saas || []).filter(x => (x.tool_ids || []).some(t => sp.tools.includes(t)));
  const spendBox = () => window.DSJourney ? `<div class="jr-spend" id="jr-spend"><h3 class="jr-h">${esc(S("sp_title"))}</h3>${window.DSJourney.spend({ ...sp, saas: mappedSaas().map(x => x.id) }, S, mappedSaas())}</div>` : "";
  const profilePayload = () => ({ employees: sp.employees, size_band: sp.size_band || undefined, industry: sp.industry || "Other",
    region: sp.region, ai_role: sp.ai_role, residency: sp.residency, ai_uses: sp.ai_uses, tools: sp.tools, custom_tools: sp.custom_tools });
  async function refreshPlan() {
    const my = ++planSeq;
    const p = await api(`/api/suite/${aid}/plan?lang=${encodeURIComponent(D().lang())}`, { method: "POST",
      headers: { "content-type": "application/json" }, body: JSON.stringify({ profile: profilePayload(), answers: d.answers, followups: d.followups }) });
    if (my !== planSeq) return false;                   // a newer request is in flight
    const changed = !plan || plan.plan_hash !== p.plan_hash;
    plan = p; scale = p.scale || baseScale; return changed;
  }
  // the chips always follow the server's plan, even when the plan did not change (a chip tapped and then a number
  // typed within the debounce window used to leave the tapped chip highlighted)
  const refreshSoon = debounce(async () => { const my = planSeq + 1; const changed = await refreshPlan(); if (changed) updateRail(); if (my === planSeq) updateProfileHints(); }, 220);

  const steps = () => [{ id: "profile", name: S("profile_title") }, ...(plan.tool_groups.length ? [{ id: "tools", name: S("tools_title") }] : []),
    ...plan.dimensions.map(x => ({ id: x.id, name: x.name, dim: x })),
    ...(plan.followups.length ? [{ id: "followups", name: S("followups_title") }] : []), { id: "details", name: S("details_title") }];

  function railHTML() {
    const st = steps(), total = plan.progress.visible, answered = plan.progress.answered, pct = total ? Math.round(answered / total * 100) : 0;
    const C = 2 * Math.PI * 26;
    return `<div class="rail">
      <div class="ringbox"><svg viewBox="0 0 62 62"><circle cx="31" cy="31" r="26" fill="none" style="stroke:var(--track)" stroke-width="6"/>
        <circle cx="31" cy="31" r="26" fill="none" stroke="${meta.color}" stroke-width="6" stroke-linecap="round" stroke-dasharray="${C}" stroke-dashoffset="${C * (1 - pct / 100)}" transform="rotate(-90 31 31)" style="transition:stroke-dashoffset .6s"/>
        <text x="31" y="36" text-anchor="middle" style="fill:var(--ink-strong)" font-size="14" font-weight="700">${pct}%</text></svg>
        <div><b>${esc(meta.title)}</b><div class="muted" style="font-size:13px">${esc(S("progress", { a: answered, b: total }))}</div></div></div>
      <ol>${st.map((s, i) => { const done = s.dim ? s.dim.questions.every(q => d.answers[q.id] !== undefined) : i < d.step;
        return `<li class="${i === d.step ? "on" : ""} ${done && i !== d.step ? "done" : ""}" data-go="${i}"><span class="dot">${done && i !== d.step ? "✓" : i + 1}</span><span class="lbl">${esc(s.name)}</span></li>`; }).join("")}</ol>
      <p class="muted rail-note">${esc(S("time_left", { n: Math.max(1, Math.ceil((total - answered) * 25 / 60)) }))}</p>
      ${plan.hidden.length ? `<p class="muted rail-note">${esc(S("skipped_lead", { n: plan.hidden.length }))}</p>` : ""}
      <p class="muted rail-note saved">✓ ${esc(S("autosave"))}</p>
      <a class="muted rail-note" href="#/assessments">← ${esc(S("all_assessments"))}</a></div>`;
  }
  function updateRail() { const r = $(".rail"); if (r) { r.outerHTML = railHTML(); bindRail(); } }

  // a chip chosen instead of typing shows up in its field: the size band in the employee box, tools in the tray
  const bandText = id => { const b = id && (SUITE.options?.bands || []).find(x => x.id === id); return b ? S("size_chosen", { band: b.label }) : ""; };
  const trayHTML = () => {
    const items = [...sp.tools.map(t => ({ k: "t", id: t, label: sp.names[t] || t })),
                   ...sp.custom_tools.map((c, i) => ({ k: "c", id: String(i), label: c, custom: true }))];
    return `<div class="tray-head">${esc(S("selection_title", { n: items.length }))}</div>` + (items.length
      ? `<div class="tray-items">${items.map(x => `<button type="button" class="token ${x.custom ? "custom" : ""}" data-untray="${x.k}:${esc(x.id)}" aria-label="${esc(S("remove"))} ${esc(x.label)}">${esc(x.label)}${x.custom ? ` <i class="bd">${esc(S("custom_tag"))}</i>` : ""}<span aria-hidden="true">✕</span></button>`).join("")}</div>`
      : `<p class="muted tray-empty">${esc(S("selection_empty"))}</p>`);
  };
  const chipBtn = (id, label, on, extra = "", attrs = "") =>
    `<button type="button" class="chip ${on ? "on" : ""}" aria-pressed="${on}" ${attrs} data-chip="${esc(id)}">${esc(label)}${extra}</button>`;
  const bd = (cls, label, tip) => `<i class="bd ${cls}" title="${esc(S(tip))}">${esc(S(label))}</i>`;
  const badges = (c) => [c.cloud_act ? bd("us", "badge_us", "tip_us") : "",
    c.jurisdiction === "eu" ? bd("eu", "badge_eu", "tip_eu") : c.jurisdiction === "europe" ? bd("eu", "badge_europe", "tip_europe") : "",
    c.self_hostable ? bd("self", "badge_self", "tip_self") : "", c.open_source ? bd("oss", "badge_oss", "tip_oss") : ""].join("");
  const opt = (list, cur) => list.map(o => `<option value="${esc(o.id)}" ${cur === o.id ? "selected" : ""}>${esc(o.label)}</option>`).join("");
  const nav = (back = true, next = S("next")) => `<div class="navrow">${back ? `<button class="btn btn-ghost" data-prev>${esc(S("back"))}</button>` : "<span></span>"}<button class="btn" data-next>${esc(next)}</button></div>`;
  const notice = () => plan.content_lang !== D().lang() ? `<p class="notice">${esc(S("content_en_notice"))}</p>` : "";

  function panelHTML() {
    const s = steps()[d.step];
    const head = `<div class="kicker" style="color:${meta.color}">${svg(meta.icon, meta.color, 16)} ${esc(meta.title)}</div>`;
    if (s.id === "profile") {
      const band = plan.profile.size_band;
      return `<div class="panel">${head}<h2>${esc(S("profile_title"))}</h2><p class="muted">${esc(S("profile_lead"))}</p>
        <ol class="tour" aria-label="${esc(S("tour_title"))}">${[1, 2, 3, 4].map(i => `<li><span>${i}</span>${esc(S(`tour_${i}`))}</li>`).join("")}</ol>
        <div class="form">
          <div><label for="s-emp">${esc(S("employees_label"))}</label><input id="s-emp" type="number" min="1" max="1000000" inputmode="numeric" value="${esc(sp.employees)}" placeholder="${esc(bandText(band))}" class="${!sp.employees && band ? "from-chip" : ""}"></div>
          <div><label for="s-ind">${esc(S("industry_label"))}</label><select id="s-ind"><option value="">—</option>${opt(O.industries, sp.industry)}</select></div>
          <div class="full"><span class="lbl" id="l-band">${esc(S("size_label"))}</span>${tipBtn(S("help_size"))}<div class="chips" role="radiogroup" aria-labelledby="l-band" id="bandchips">
            ${O.bands.map(b => `<button type="button" role="radio" class="chip ${band === b.id ? "on" : ""}" aria-checked="${band === b.id}" data-band="${b.id}">${esc(b.label)}</button>`).join("")}</div>
            <p class="muted hint" id="microhint" ${band === "micro" ? "" : "hidden"}>${esc(S("profile_hint_micro"))}</p></div>
          <div><label for="s-reg">${esc(S("region_label"))}</label><select id="s-reg">${opt(O.regions, sp.region)}</select></div>
          ${plan.light ? "" : `
          <div class="full"><span class="lbl" id="l-role">${esc(S("role_label"))}</span>${tipBtn(S("help_role"))}<div class="chips" role="radiogroup" aria-labelledby="l-role">
            ${O.roles.map(r => `<button type="button" role="radio" class="chip ${sp.ai_role === r.id ? "on" : ""}" aria-checked="${sp.ai_role === r.id}" data-role="${r.id}">${esc(r.label)}</button>`).join("")}</div></div>
          <div class="full"><span class="lbl" id="l-res">${esc(S("residency_label"))}</span>${tipBtn(S("help_residency"))}<div class="chips" role="radiogroup" aria-labelledby="l-res">
            ${O.residency.map(r => `<button type="button" role="radio" class="chip ${sp.residency === r.id ? "on" : ""}" aria-checked="${sp.residency === r.id}" data-res="${r.id}">${esc(r.label)}</button>`).join("")}</div></div>
          <div class="full"><span class="lbl" id="l-uses">${esc(S("uses_label"))}</span>${tipBtn(S("help_uses"))}<div class="chips" role="group" aria-labelledby="l-uses">
            ${O.uses.map(u => `<button type="button" class="chip ${sp.ai_uses.includes(u.id) ? "on" : ""}" aria-pressed="${sp.ai_uses.includes(u.id)}" data-use="${u.id}">${esc(u.label)}${u.high ? ' <i class="bd hr" title="EU AI Act Annex III">▲</i>' : ""}</button>`).join("")}</div></div>
          ${window.DSJourney ? window.DSJourney.fields(sp, S, []) : ""}
          `}
        </div>${nav(false)}</div>`;
    }
    if (s.id === "tools") {
      const sel = new Set(sp.tools), shown = new Set(plan.tool_groups.flatMap(g => g.chips.map(c => c.id)));
      return `<div class="panel">${head}<h2>${esc(S("tools_title"))}</h2><p class="muted">${esc(S("tools_lead"))} ${tipBtn(S("help_tools"))}</p>
        <dl class="legend-bd">${[["us", "badge_us", "tip_us"], ["eu", "badge_eu", "tip_eu"], ["eu", "badge_europe", "tip_europe"], ["self", "badge_self", "tip_self"], ["oss", "badge_oss", "tip_oss"]]
          .map(([c, b, t]) => `<div><dt><i class="bd ${c}">${esc(S(b))}</i></dt><dd>${esc(S(t))}</dd></div>`).join("")}</dl>
        ${SUITE.ranker.browser ? `<label class="check ranker"><input type="checkbox" id="rk" ${rankerOn ? "checked" : ""}><span>${esc(S("ranker_enable"))}</span></label>
          ${SUITE.ranker.verified ? "" : `<p class="notice" id="rkwarn">${esc(S("ranker_unverified"))}</p>`}` : ""}
        <p class="muted hint" id="rkstat" aria-live="polite">${esc(rankerOn ? S("ranker_loading") : S("ranker_off"))}</p>
        <div class="typed"><label for="s-typed" class="sr">${esc(S("custom_placeholder"))}</label>
          <input id="s-typed" maxlength="60" autocomplete="off" placeholder="${esc(S("custom_placeholder"))}"><button type="button" class="btn btn-sm" id="s-add">${esc(S("add_custom"))}</button></div>
        <div id="matches" aria-live="polite"></div>
        <div class="tray" id="tray" aria-live="polite">${trayHTML()}</div>
        ${plan.tool_groups.map(g => `<section class="tgroup"><h3 id="g-${g.id}">${esc(g.label)}</h3>
          <div class="chips" role="group" aria-labelledby="g-${g.id}" data-group="${g.id}">${g.chips.map(c => chipBtn(c.id, c.name, sel.has(c.id), badges(c), 'data-tool="1"')).join("")}</div></section>`).join("")}
        ${spendBox()}
        ${nav()}</div>`;
    }
    if (s.dim) {
      const dm = s.dim, first = plan.dimensions[0].id === dm.id;
      return `<div class="panel">${head}<h2>${esc(dm.name)}</h2><p class="muted">${esc(dm.story)}</p>${notice()}
        <details class="levels"><summary>${esc(S("levels_title"))}</summary><dl>${scale.map(o => `<div><dt><b>${o.v}</b> ${esc(o.label)}</dt><dd>${esc(o.hint)}</dd></div>`).join("")}
          <div><dt>${esc(S("na"))}</dt><dd>${esc(S("help_na"))}</dd></div></dl><p class="muted">${esc(S("kbd_hint"))}</p></details>
        ${dm.questions.map((q, qi) => `<div class="q ${d.answers[q.id] !== undefined ? "answered" : ""}" data-q="${q.id}">
          <div class="qt">${qi + 1}. ${glossify(q.text)}</div>${q.help ? `<div class="muted qh">${glossify(q.help)}</div>` : ""}
          <div class="scale" role="radiogroup" aria-label="${esc(q.text)}">${scale.map(o => `<button type="button" role="radio" aria-checked="${d.answers[q.id] === o.v}" class="${d.answers[q.id] === o.v ? "sel" : ""}" data-v="${o.v}" title="${esc(o.hint)}"><b>${o.v}</b>${esc(o.label)}</button>`).join("")}
          ${q.na_allowed ? `<button type="button" role="radio" aria-checked="${d.answers[q.id] === -1}" class="na ${d.answers[q.id] === -1 ? "sel" : ""}" data-v="-1">${esc(S("na"))}</button>` : ""}</div>
          <div class="std"><span class="tipwrap why"><button type="button" class="whybtn" aria-describedby="why-${q.id}">${esc(S("why_title"))}</button>
            <span role="tooltip" id="why-${q.id}" class="tipbox wide"><b>${esc(S("why_lead"))}</b>${(q.refs || []).map(r =>
              `<span class="ref"><em>${esc(r.standard)}${r.clause ? " · " + esc(r.clause) : ""}</em> ${esc(r.title)}</span>`).join("")}</span></span>
            ${(q.refs || []).map(r => `<span>${esc(r.standard)}${r.clause ? " " + esc(r.clause) : ""}</span>`).join("")}</div></div>`).join("")}
        ${first && plan.hidden.length ? `<details class="skipped"><summary>${esc(S("skipped_title"))} (${plan.hidden.length})</summary><ul>${plan.hidden.map(h => `<li>${esc(h.text)} <span class="muted">— ${esc(h.reason_text)}</span></li>`).join("")}</ul></details>` : ""}
        ${nav()}</div>`;
    }
    if (s.id === "followups") return `<div class="panel">${head}<h2>${esc(S("followups_title"))}</h2><p class="muted">${esc(S("followups_lead"))} ${tipBtn(S("help_followups"))}</p>${notice()}
      ${plan.followups.map(f => { const cur = d.followups[f.id]; const isOn = (o) => f.multi ? (cur || []).includes(o) : cur === o;
        return `<div class="q"><div class="qt" id="fu-${f.id}">${esc(f.text)}</div><div class="chips" role="${f.multi ? "group" : "radiogroup"}" aria-labelledby="fu-${f.id}">
        ${f.options.map(o => `<button type="button" class="chip ${isOn(o) ? "on" : ""}" ${f.multi ? `aria-pressed="${isOn(o)}"` : `role="radio" aria-checked="${isOn(o)}"`} data-fu="${f.id}" data-o="${esc(o)}" data-multi="${f.multi ? 1 : 0}">${esc(f.option_labels[o] || o)}</button>`).join("")}</div></div>`; }).join("")}
      ${nav()}</div>`;
    const c = d.contact;
    return `<div class="panel">${head}<h2>${esc(S("details_title"))}</h2>
      <div class="form">
        <div><label for="f-name">${esc(T("f_name"))}</label><input id="f-name" data-c="name" autocomplete="name" value="${esc(c.name)}"></div>
        <div><label for="f-email">${esc(T("f_email"))}</label><input id="f-email" data-c="email" type="email" dir="ltr" autocomplete="email" required value="${esc(c.email)}"></div>
        <div><label for="f-company">${esc(T("f_company"))}</label><input id="f-company" data-c="company" autocomplete="organization" required value="${esc(c.company)}"></div>
        <div><label for="f-role">${esc(T("f_role"))}</label><input id="f-role" data-c="role" value="${esc(c.role)}" placeholder="${esc(T("f_role_ph"))}"></div>
      </div>
      <div class="kicker" style="margin-top:22px">${esc(T("call_kicker"))}</div>
      <p class="muted">${esc(T("call_lead", { minutes: D().cfg().call.minutes, tz: Intl.DateTimeFormat().resolvedOptions().timeZone }))}</p>
      <div class="slots" id="slots"><div class="muted">${esc(T("slots_loading"))}</div></div>
      <label class="check"><input type="checkbox" id="consent" ${d.consent ? "checked" : ""}><span>${esc(T("consent"))}</span></label>
      <div class="navrow"><button class="btn btn-ghost" data-prev>${esc(S("back"))}</button><button class="btn" id="submit">${esc(S("submit"))}</button></div></div>`;
  }

  function render() {
    app.innerHTML = `<div class="wrap wiz suite" style="--accent:${meta.color}">${railHTML()}<div id="pane">${panelHTML()}</div></div>`;
    bind(); app.focus({ preventScroll: true });
  }
  async function go(i) {
    await refreshPlan().catch(() => {});
    d.step = Math.max(0, Math.min(steps().length - 1, i)); save();
    scrollTo({ top: 0, behavior: "auto" });               // jump first: no smooth scroll over the old, long panel
    requestAnimationFrame(render);
  }
  function bindRail() { $$("[data-go]").forEach(li => li.onclick = () => go(+li.dataset.go)); }
  function updateProfileHints() {
    const band = plan.profile.size_band;
    $$("[data-band]").forEach(b => { const on = b.dataset.band === band; b.classList.toggle("on", on); b.setAttribute("aria-checked", on); });
    const h = $("#microhint"); if (h) h.hidden = band !== "micro";
    const emp = $("#s-emp");
    if (emp) { const fromChip = !sp.employees && sp.size_band; emp.placeholder = fromChip ? bandText(sp.size_band) : ""; emp.classList.toggle("from-chip", !!fromChip); }
  }
  const toggleRadio = (sel, attr, key) => $$(sel).forEach(b => b.onclick = () => { sp[key] = b.dataset[attr]; save();
    $$(sel).forEach(x => { const on = x === b; x.classList.toggle("on", on); x.setAttribute("aria-checked", on); }); refreshSoon(); });

  async function applyRanking() {
    const stat = $("#rkstat");
    const setStat = (t) => { if (stat) stat.textContent = t; };
    const groups = plan.tool_groups;
    const reorder = (gid, order) => { const box = $(`[data-group="${gid}"]`); if (!box) return;
      const byId = new Map($$("[data-chip]", box).map(b => [b.dataset.chip, b]));
      order.forEach(id => { const b = byId.get(id); if (b) box.appendChild(b); }); };   // only chips already rendered move
    // Proof of where the order came from: the status line names the model, and the browser console logs every
    // ranked group ("[DeploySmart ranker] ..."), so DevTools shows whether the on-device ONNX model really ran.
    if (rankerOn && SUITE.ranker.browser) {
      try {
        const t0 = performance.now(); let n = 0;
        await Ranker.start(setStat);
        for (const g of groups) { if (g.chips.length > 1) { const t1 = performance.now(); const r = await Ranker.rank(plan.profile, g); reorder(g.id, r.order); n++;
          console.info(`[DeploySmart ranker] ${g.id}: ordered on-device by ${SUITE.ranker.model.id} (ONNX, this browser) in ${Math.round(performance.now() - t1)} ms`); } }
        setStat(`${S("ranker_on")} · ${SUITE.ranker.model.id} · ${n} × · ${Math.round(performance.now() - t0)} ms`);
      } catch (e) { console.warn("[DeploySmart ranker] on-device model failed, popularity order kept:", e); setStat(S("ranker_off")); }
    } else if (["server", "both"].includes(SUITE.ranker.mode)) {
      let model = "";
      for (const g of groups) {
        try { const r = await api("/api/suite/rank", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ group: g.id, profile: plan.profile }) });
              reorder(g.id, r.order); if (String(r.source || "").startsWith("model:")) model = r.source.slice(6).split("@")[0];
              console.info(`[DeploySmart ranker] ${g.id}: ${r.source || "prior"} (server)`); } catch { /* prior order stays */ }
      }
      setStat(model ? `${S("ranker_server")} · ${model}` : S("ranker_off"));
    }
  }

  function radioKeys() {
    // ARIA radio pattern: arrows move and select within a group (RTL aware), Home/End jump to the ends.
    $$('[role="radiogroup"]', app).forEach(g => g.addEventListener("keydown", e => {
      const items = $$('[role="radio"]', g); const i = items.indexOf(document.activeElement);
      if (i < 0) return;
      // visual direction: language direction, flipped again when the JV layout flow reverses the row
      const cs = getComputedStyle(g), vr = (cs.direction === "rtl") !== (cs.flexDirection === "row-reverse");
      const fwd = { ArrowRight: !vr, ArrowLeft: vr, ArrowDown: true, ArrowUp: false }[e.key];
      let j = null;
      if (fwd !== undefined) j = (i + (fwd ? 1 : -1) + items.length) % items.length;
      if (e.key === "Home") j = 0;
      if (e.key === "End") j = items.length - 1;
      if (j === null) return;
      e.preventDefault(); e.stopPropagation(); items[j].focus(); items[j].click();
    }));
    const roving = (g) => { const items = $$('[role="radio"]', g);
      const cur = items.find(x => x.getAttribute("aria-checked") === "true") || items[0];
      items.forEach(x => x.tabIndex = x === cur ? 0 : -1); };
    $$('[role="radiogroup"]', app).forEach(g => { roving(g); g.addEventListener("click", () => setTimeout(() => roving(g), 0)); });
  }
  function bind() {
    bindRail();
    radioKeys();
    $$("[data-prev]").forEach(b => b.onclick = () => go(d.step - 1));
    $$("[data-next]").forEach(b => b.onclick = () => {
      const s = steps()[d.step];
      if (s.dim && s.dim.questions.some(q => d.answers[q.id] === undefined)) toast(T("t_unanswered"));
      go(d.step + 1);
    });
    // profile
    const emp = $("#s-emp");
    if (emp) {
      emp.oninput = () => { sp.employees = emp.value; sp.size_band = ""; emp.placeholder = ""; emp.classList.remove("from-chip"); save(); refreshSoon(); };
      $("#s-ind").onchange = e => { sp.industry = e.target.value; save(); refreshSoon(); };
      $("#s-reg").onchange = e => { sp.region = e.target.value; save(); refreshSoon(); };
      $$("[data-band]").forEach(b => b.onclick = () => { sp.size_band = b.dataset.band; sp.employees = ""; emp.value = "";
        emp.placeholder = bandText(b.dataset.band); emp.classList.add("from-chip"); save(); refreshSoon();
        $$("[data-band]").forEach(x => { const on = x === b; x.classList.toggle("on", on); x.setAttribute("aria-checked", on); });
        $("#microhint").hidden = b.dataset.band !== "micro"; });
      toggleRadio("[data-role]", "role", "ai_role");
      toggleRadio("[data-res]", "res", "residency");
      $$("[data-use]").forEach(b => b.onclick = () => { const u = b.dataset.use, on = !sp.ai_uses.includes(u);
        sp.ai_uses = on ? [...sp.ai_uses, u] : sp.ai_uses.filter(x => x !== u); b.classList.toggle("on", on); b.setAttribute("aria-pressed", on); save(); refreshSoon(); });
    }
    // tools
    const bindTray = () => $$("[data-untray]").forEach(b => b.onclick = () => {
      const [k, id] = b.dataset.untray.split(/:(.*)/s);
      if (k === "c") sp.custom_tools.splice(+id, 1);
      else {
        sp.tools = sp.tools.filter(x => x !== id);
        $$("[data-tool]").forEach(c => { if (c.dataset.chip === id) { c.classList.remove("on"); c.setAttribute("aria-pressed", "false"); } });
      }
      save(); refreshTray(); refreshSoon();
    });
    const refreshSpend = () => { const b = $("#jr-spend"); if (b && window.DSJourney) { b.outerHTML = spendBox(); window.DSJourney.bindSpend(sp, save); } };
    const refreshTray = () => { const t = $("#tray"); if (t) { t.innerHTML = trayHTML(); bindTray(); } refreshSpend(); };
    if (window.DSJourney) window.DSJourney.bind(sp, save, S, []);
    bindTray();
    $$("[data-tool]").forEach(b => b.onclick = () => { const id = b.dataset.chip, on = !sp.tools.includes(id);
      sp.tools = on ? [...sp.tools, id] : sp.tools.filter(x => x !== id);
      if (on) sp.names[id] = b.childNodes[0].textContent;
      b.classList.toggle("on", on); b.setAttribute("aria-pressed", on); save(); refreshTray(); refreshSoon(); });
    const typed = $("#s-typed");
    if (typed) {
      let last = null;
      const showMatches = debounce(async () => {
        const v = typed.value.trim(); if (!v) { $("#matches").innerHTML = ""; return; }
        last = await api("/api/suite/match", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ text: v, profile: profilePayload() }) });
        $("#matches").innerHTML = last.matches.length ? `<span class="muted">${esc(S("match_hint"))}</span> <div class="chips">${last.matches.map(m => {
          const note = m.fit === "above_size" ? S("above_size") : m.fit === "below_size" ? S("below_size") : !m.cost_ok ? S("cost_flag") : "";
          return chipBtn(m.id, m.name, sp.tools.includes(m.id), badges(m) + (note ? ` <i class="bd warn" title="${esc(S("tip_size"))}">${esc(note)}</i>` : ""), `data-match="1"`); }).join("")}</div>` : "";
        $$("[data-match]").forEach(b => b.onclick = () => { const id = b.dataset.chip; if (!sp.tools.includes(id)) sp.tools.push(id);
          sp.names[id] = b.childNodes[0].textContent; typed.value = ""; save(); render(); });
      }, 250);
      typed.oninput = showMatches;
      const addCustom = () => { const v = typed.value.trim().slice(0, 60); if (!v) return;
        const exact = last && last.matches.length && !last.custom ? last.matches[0] : null;
        if (exact) { if (!sp.tools.includes(exact.id)) sp.tools.push(exact.id); sp.names[exact.id] = exact.name; }
        else if (sp.custom_tools.length < 10 && !sp.custom_tools.some(c => c.toLowerCase() === v.toLowerCase())) sp.custom_tools.push(v);
        typed.value = ""; save(); render(); };
      $("#s-add").onclick = addCustom;
      typed.onkeydown = e => { if (e.key === "Enter") { e.preventDefault(); addCustom(); } };
      $("#rk")?.addEventListener("change", e => { rankerOn = e.target.checked; store.set("ds.suite.ranker", rankerOn); applyRanking(); });
      applyRanking();
    }
    // questions
    $$(".q[data-q]").forEach(qel => $$("button", qel).forEach(b => {
      b.onclick = () => {
        d.answers[qel.dataset.q] = +b.dataset.v; save();
        $$("button", qel).forEach(x => { x.classList.toggle("sel", x === b); x.setAttribute("aria-checked", x === b); });
        qel.classList.add("answered"); refreshSoon();
        const next = qel.nextElementSibling;
        if (next && next.classList.contains("q") && !next.classList.contains("answered"))
          setTimeout(() => next.scrollIntoView({ behavior: reduced ? "auto" : "smooth", block: "center" }), 180);
      };
    }));
    // follow-ups
    $$("[data-fu]").forEach(b => b.onclick = () => { const id = b.dataset.fu, o = b.dataset.o;
      if (b.dataset.multi === "1") { const cur = d.followups[id] || []; d.followups[id] = cur.includes(o) ? cur.filter(x => x !== o) : [...cur, o]; }
      else d.followups[id] = o;
      save(); render(); });
    // details
    $$("[data-c]").forEach(inp => { const h = () => { d.contact[inp.dataset.c] = inp.value; save(); }; inp.oninput = h; inp.onchange = h; });
    if ($("#slots")) loadSlots();
    $("#consent")?.addEventListener("change", e => { d.consent = e.target.checked; save(); });
    $("#submit")?.addEventListener("click", submit);
  }
  async function loadSlots() {
    try {
      // a rep calendar (bridge / routing) answers per assessment and language; each slot carries an opaque token
      const { slots } = await api(`/api/slots?topic=${encodeURIComponent(aid)}&lang=${encodeURIComponent(D().lang())}`);
      if (d.call && !slots.some(s => s.start_utc === d.call)) { d.call = null; d.callToken = null; save(); }
      $("#slots").innerHTML = slots.map(s => `<button type="button" data-slot="${esc(s.start_utc)}" data-token="${esc(s.token || "")}" class="${d.call === s.start_utc ? "sel" : ""}">${esc(fmtDate(s.start_utc))}</button>`).join("")
        + `<button type="button" data-slot="" data-token="" class="${d.call === "" ? "sel" : ""}">${esc(T("slot_skip"))}</button>`;
      $$("[data-slot]").forEach(b => b.onclick = () => { d.call = b.dataset.slot; d.callToken = b.dataset.token || null; save(); $$("[data-slot]").forEach(x => x.classList.toggle("sel", x === b)); });
    } catch { $("#slots").innerHTML = `<div class="muted">${esc(T("slots_err"))}</div>`; d.call = ""; save(); }
  }
  async function submit() {
    const c = d.contact;
    if (!/^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$/.test(c.email || "")) return toast(T("t_email"));
    if (!(c.company || "").trim()) return toast(T("t_company"));
    if (!d.consent) return toast(T("t_consent"));
    if (d.call === null || d.call === undefined) return toast(T("t_pick_slot"));
    const btn = $("#submit"); btn.disabled = true; btn.innerHTML = `<span class="spinner"></span> ${esc(T("btn_sending"))}`;
    const fd = new FormData();
    fd.append("payload", JSON.stringify({ assessment: aid, profile: { ...c, industry: sp.industry || "Other", lang: D().lang(),
      data_residency: sp.residency === "local_only" ? "local_only" : "cloud_ok", timezone: Intl.DateTimeFormat().resolvedOptions().timeZone },
      suite_profile: profilePayload(), answers: d.answers, followups: d.followups, call_start: d.call || null,
      journey: window.DSJourney ? window.DSJourney.payload(sp) : undefined,
      entry: funnelEntry(aid),
      call_token: d.call ? (d.callToken || null) : null, consent: true }));
    try {
      const r = await api("/api/assessments", { method: "POST", body: fd });
      store.set("ds.last", r); store.del(draftKey(aid));
      location.hash = `#/live/${r.id}?t=${encodeURIComponent(r.token)}`;
    } catch (e) { btn.disabled = false; btn.textContent = S("submit"); toast(e.message, 5000); if (/slot/.test(e.message)) { d.call = null; d.callToken = null; save(); loadSlots(); } }
  }
  try { await refreshPlan(); } catch (e) { toast(e.message); return; }
  if (d.step >= steps().length) d.step = 0;
  render();
}

/* ------------------------------------------------------------------ results extras */
function resultsExtra(a) {   // a results link opened directly has not loaded the suite text yet: draw once it has (was showing raw keys)
  if (!SUITE || SUITE._lang !== D().lang()) {
    queueMicrotask(() => loadSuite().then(() => { const el = document.getElementById("suite-extra"); if (el) el.innerHTML = resultsBody(a); }).catch(() => {}));
    return '<div id="suite-extra"></div>';
  }
  return `<div id="suite-extra">${resultsBody(a)}</div>`;
}
function resultsBody(a) {
  const { esc } = D();
  const r = a.result || {};
  const std = (r.standards || []).filter(s => s.controls.length);
  const alts = r.alternatives || [];
  const tools = (r.tools || []).filter(t => !t.custom && (t.fit !== "ok" || t.cost_ok === false));
  const extra = riskExtra(a);
  return `${extra}${std.length ? `<section class="block"><div class="kicker">${esc(S("std_kicker"))}</div><h2>${esc(S("std_title"))}</h2><p class="muted">${esc(S("std_lead"))}</p>
    <div class="stdgrid">${std.map(s => { const n = s.controls.length; const w = (k) => (100 * k / n).toFixed(1);
      return `<div class="stdrow"><span>${esc(s.name)}</span><div class="stack" role="img" aria-label="${esc(`${s.gaps} ${S("th_gaps_n")}, ${s.partial} ${S("th_partial_n")}, ${s.in_place} ${S("th_inplace_n")}`)}">
        <i class="g" style="width:${w(s.gaps)}%"></i><i class="p" style="width:${w(s.partial)}%"></i><i class="ok" style="width:${w(s.in_place)}%"></i></div>
        <b>${s.gaps}/${s.partial}/${s.in_place}</b></div>`; }).join("")}</div>
    <div class="legend"><span><i class="g"></i>${esc(S("th_gaps_n"))}</span><span><i class="p"></i>${esc(S("th_partial_n"))}</span><span><i class="ok"></i>${esc(S("th_inplace_n"))}</span></div></section>` : ""}
    ${alts.length ? `<section class="block"><div class="kicker">${esc(S("tools_kicker"))}</div><h2>${esc(S("alt_title"))}</h2><p class="muted">${esc(S("alt_lead"))}</p>
      <div class="list">${alts.map(x => `<div class="risk" style="--c:var(--teal2)"><b>${esc(x.for)}</b><div class="muted">${x.options.map(o => esc(o.name)).join(" · ")}</div></div>`).join("")}</div></section>` : ""}
    ${tools.length ? `<section class="block"><div class="list">${tools.map(x => `<div class="risk" style="--c:var(--amber)"><b>${esc(x.name)}</b><div class="muted">${esc(x.fit === "above_size" ? S("above_size") : S("cost_flag"))}</div></div>`).join("")}</div></section>` : ""}
    <p class="muted notice">${esc(S("disclaimer"))}</p>`;
}

window.DSSuite = { hub, picker, wizard, resultsExtra, _loadSuite: loadSuite };
})();
