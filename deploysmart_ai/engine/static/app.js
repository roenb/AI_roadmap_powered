/* DeploySmart AI — readiness experience. No build step, no dependencies. Fully localised (see /api/config?lang=). */
(() => {
"use strict";
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const app = $("#app");
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const store = {
  get(k, d) { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* private mode */ } },
  del(k) { try { localStorage.removeItem(k); } catch { /* ignore */ } },
};
const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
let CFG = null;
let stopFn = null;
const LANGS = ["en", "de", "fr", "es", "vi", "zh", "ar"];
const LOCALE = { en: "en-GB", de: "de-DE", fr: "fr-FR", es: "es-ES", vi: "vi-VN", zh: "zh-CN", ar: "ar" };

/* ------------------------------------------------------------------ i18n */
function pickLang() {
  const q = new URLSearchParams(location.search).get("lang");
  if (q && LANGS.includes(q)) { store.set("ds.lang", q); return q; }
  const saved = store.get("ds.lang", "");
  if (LANGS.includes(saved)) return saved;
  const nav = (navigator.language || "en").slice(0, 2).toLowerCase();
  return LANGS.includes(nav) ? nav : "en";
}
let LANG = pickLang();
const T = (k, p = {}) => String((CFG && CFG.ui[k]) ?? k).replace(/\{(\w+)\}/g, (_, n) => p[n] ?? `{${n}}`);
const fmtDate = (iso, opts = { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) => {
  try { return new Intl.DateTimeFormat(LOCALE[LANG] || undefined, opts).format(new Date(iso)); } catch { return iso; }
};
const rtl = () => CFG && CFG.dir === "rtl";
const arrowFwd = () => (rtl() ? "←" : "→");

function toast(msg, ms = 3500) {
  const t = $("#toast"); t.textContent = msg; t.classList.add("show");
  clearTimeout(t._h); t._h = setTimeout(() => t.classList.remove("show"), ms);
}
async function api(path, opts = {}) {
  const r = await fetch(path, opts);
  const isJson = (r.headers.get("content-type") || "").includes("json");
  const body = isJson ? await r.json() : await r.text();
  if (!r.ok) throw new Error((body && body.error) || `HTTP ${r.status}`);
  return body;
}
const ICONS = {
  compass: '<circle cx="12" cy="12" r="9"/><path d="M15.5 8.5l-2 5-5 2 2-5z"/>',
  database: '<ellipse cx="12" cy="6" rx="7" ry="3"/><path d="M5 6v12c0 1.7 3.1 3 7 3s7-1.3 7-3V6M5 12c0 1.7 3.1 3 7 3s7-1.3 7-3"/>',
  cpu: '<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>',
  users: '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c.8-3.5 3.4-5.5 6.5-5.5s5.7 2 6.5 5.5M16 4.8a3.4 3.4 0 010 6.4M18 14.8c2 .7 3.2 2.5 3.5 5.2"/>',
  shield: '<path d="M12 3l8 3v6c0 4.5-3.4 8.2-8 9-4.6-.8-8-4.5-8-9V6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>',
  rocket: '<path d="M5 15c-1.5 1.5-2 4-2 6 2 0 4.5-.5 6-2M14 4c3-1 6-1 6-1s0 3-1 6l-6 6-5-5z"/><circle cx="15" cy="9" r="1.6"/>',
  globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.6 3.8 5.6 3.8 9s-1.3 6.4-3.8 9c-2.5-2.6-3.8-5.6-3.8-9S9.5 5.6 12 3z"/>',
};
const icon = (n, c = "currentColor", s = 22) =>
  `<svg width="${s}" height="${s}" viewBox="0 0 24 24" fill="none" stroke="${c}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[n] || ""}</svg>`;

function chrome() {
  document.documentElement.lang = CFG.lang; document.documentElement.dir = CFG.dir;
  applyTheme();
  document.title = `${CFG.brand} — ${T("hero_kicker")}`;
  $("nav").innerHTML = `
    <a href="#/" data-nav="home">${esc(T("nav_why"))}</a>
    <a href="#/how" data-nav="how">${esc(T("nav_how"))}</a>
    <label class="lang">${icon("globe", "currentColor", 16)}<span class="sr">${esc(T("lang_label"))}</span>
      <select id="langsel" aria-label="${esc(T("lang_label"))}">${CFG.languages.map(l => `<option value="${l.code}" ${l.code === CFG.lang ? "selected" : ""}>${esc(l.name)}</option>`).join("")}</select></label>
    <a class="btn btn-sm" href="#/assessments" data-start>${esc(T("nav_start"))}</a>`;
  $("#langsel").onchange = e => setLang(e.target.value);
}
async function loadConfig() {
  CFG = await api(`/api/config?lang=${encodeURIComponent(LANG)}`);
  LANG = CFG.lang; chrome();
}
async function setLang(l) {
  LANG = l; store.set("ds.lang", l);
  const u = new URL(location.href); u.searchParams.set("lang", l); history.replaceState(null, "", u);
  await loadConfig(); route();
}

/* ------------------------------------------------------------------ background field */
const FIELD = { line: "94,234,212", dot: "165,180,252", alpha: .22 };
const VIZ = () => { const cs = getComputedStyle(document.documentElement); return ["--viz-a", "--viz-b", "--ph3", "--ph4"].map(v => cs.getPropertyValue(v).trim() || "#5EEAD4"); };
function applyTheme() {
  /* Server sets the CI (admin console or DS_THEME / DS_LAYOUT_FLOW); ?theme=st&flow=rtl previews it on this device. */
  const q = new URLSearchParams(location.search);
  for (const k of ["theme", "flow", "scale"]) { const v = q.get(k); if (v) store.set(`ds.${k}`, v === "server" ? "" : v); }
  const th = CFG.theme || { id: "deploysmart", flow: "ltr" };
  const ids = th.ids || ["deploysmart", "jv", "st", "ta", "tb", "tc"], partnerThemes = ["jv", "st", "ta", "tb", "tc"];
  const id = ids.includes(store.get("ds.theme", "")) ? store.get("ds.theme") : th.id;
  const preview = ids.includes(store.get("ds.theme", "")) && store.get("ds.theme") !== th.id;   // a design other than the saved one
  const flow = ["ltr", "rtl"].includes(store.get("ds.flow", "")) ? store.get("ds.flow")
    : preview ? (id === "jv" ? "rtl" : "ltr") : th.flow;             // only the jv design mirrors the frame by default
  const scale = ["follow", "reading"].includes(store.get("ds.scale", "")) ? store.get("ds.scale") : (th.scale || "follow");
  const root = document.documentElement; root.dataset.theme = id; root.dataset.flow = flow; root.dataset.scale = scale;
  const cs = getComputedStyle(root);
  FIELD.line = cs.getPropertyValue("--field-line").trim() || FIELD.line;
  FIELD.dot = cs.getPropertyValue("--field-dot").trim() || FIELD.dot;
  FIELD.alpha = parseFloat(cs.getPropertyValue("--field-alpha")) || FIELD.alpha;
  const partner = !partnerThemes.includes(id) ? "" : ((preview ? "" : th.partner) || (["ta", "tb", "tc"].includes(id) ? "TORK" : "tok ai"));
  const tork = ["ta", "tb", "tc"].includes(id), wm = id === "ta" ? "onyx" : "white";
  $("#brand").innerHTML = esc(CFG.brand) + (partner ? `<span class="x" aria-hidden="true">×</span>` + (tork
    ? `<span class="tork-lock"><img class="ti" src="/static/brand/tork-icon.png" alt="" width="26" height="26"><img class="tw" src="/static/brand/tork-word-${wm}.png" alt="${esc(partner)}"></span>`
    : `<span class="partner">${esc(partner)}</span>`) : "");
  $("#brand").setAttribute("aria-label", partner ? `${CFG.brand} × ${partner}` : CFG.brand);
}
(function field() {
  const cv = $("#field"); const ctx = cv.getContext("2d"); let W, H, pts = [], mouse = { x: -999, y: -999 };
  const resize = () => {
    W = cv.width = innerWidth * devicePixelRatio; H = cv.height = innerHeight * devicePixelRatio;
    const n = Math.min(90, Math.floor(innerWidth * innerHeight / 16000));
    pts = Array.from({ length: n }, () => ({ x: Math.random() * W, y: Math.random() * H, vx: (Math.random() - .5) * .25, vy: (Math.random() - .5) * .25 }));
  };
  addEventListener("resize", resize); resize();
  addEventListener("pointermove", e => { mouse = { x: e.clientX * devicePixelRatio, y: e.clientY * devicePixelRatio }; });
  const link = 150 * devicePixelRatio;
  function tick() {
    ctx.clearRect(0, 0, W, H);
    for (const p of pts) {
      p.x += p.vx; p.y += p.vy;
      if (p.x < 0 || p.x > W) p.vx *= -1; if (p.y < 0 || p.y > H) p.vy *= -1;
      const dm = Math.hypot(p.x - mouse.x, p.y - mouse.y);
      if (dm < 140 * devicePixelRatio && dm > 0) { p.x += (p.x - mouse.x) / dm * .8; p.y += (p.y - mouse.y) / dm * .8; }
    }
    for (let i = 0; i < pts.length; i++) for (let j = i + 1; j < pts.length; j++) {
      const a = pts[i], b = pts[j], d = Math.hypot(a.x - b.x, a.y - b.y);
      if (d < link) { ctx.strokeStyle = `rgba(${FIELD.line},${(1 - d / link) * FIELD.alpha})`; ctx.lineWidth = devicePixelRatio; ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke(); }
    }
    ctx.fillStyle = `rgba(${FIELD.dot},.7)`;
    for (const p of pts) { ctx.beginPath(); ctx.arc(p.x, p.y, 1.6 * devicePixelRatio, 0, 6.3); ctx.fill(); }
    if (!reduced) requestAnimationFrame(tick);
  }
  tick();
})();

function reveal() {
  const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); } }), { threshold: .14 });
  $$(".reveal").forEach(el => io.observe(el));
}
function countUp(el, to, ms = 1400) {
  if (reduced) { el.textContent = to.toFixed(0); return; }
  const t0 = performance.now();
  const f = now => { const k = Math.min(1, (now - t0) / ms), e = 1 - Math.pow(1 - k, 3); el.textContent = (to * e).toFixed(0); if (k < 1) requestAnimationFrame(f); };
  requestAnimationFrame(f);
}

/* ------------------------------------------------------------------ home / story */
function home(scrollTo) {
  const dims = CFG.questionnaire.dimensions;
  app.innerHTML = `
  <div class="wrap">
    <section class="hero">
      <div>
        <div class="kicker reveal">${esc(T("hero_kicker"))}</div>
        <h1 class="reveal d1">${esc(T("hero_title_1"))}<br><span class="grad">${esc(T("hero_title_2"))}</span></h1>
        <p class="lead reveal d2">${esc(T("hero_lead"))}</p>
        <div class="cta reveal d3">
          <a class="btn" href="#/assessments" data-start>${esc(T("hero_cta"))} <span aria-hidden="true">${arrowFwd()}</span></a>
          <a class="btn btn-ghost" href="#/how">${esc(T("hero_how"))}</a>
        </div>
        <div class="meta reveal d4"><div><b>${esc(T("meta_min"))}</b>${esc(T("meta_min_l"))}</div><div><b>6</b>${esc(T("meta_dims_l"))}</div><div><b>PDF</b>${esc(T("meta_pdf_l"))}</div></div>
      </div>
      <div class="orb reveal d2 float" aria-hidden="true">${orbSVG(dims)}</div>
    </section>
  </div>
  <section class="chapter hub" id="hub"><div class="wrap" id="hubwrap"></div></section>
  <section class="chapter"><div class="wrap">
    <div class="kicker reveal">${esc(T("ch1_kicker"))}</div>
    <h2 class="reveal d1">${esc(T("ch1_title"))}</h2>
    <p class="muted reveal d2" style="max-width:700px">${esc(T("ch1_body"))}</p>
    <div class="stat-row">
      <div class="card stat reveal d1"><div class="n" style="color:var(--amber)">${esc(T("ch1_s1_t"))}</div><p class="muted">${esc(T("ch1_s1"))}</p></div>
      <div class="card stat reveal d2"><div class="n" style="color:var(--red)">${esc(T("ch1_s2_t"))}</div><p class="muted">${esc(T("ch1_s2"))}</p></div>
      <div class="card stat reveal d3"><div class="n" style="color:var(--teal2)">${esc(T("ch1_s3_t"))}</div><p class="muted">${esc(T("ch1_s3"))}</p></div>
    </div>
  </div></section>
  <section class="chapter"><div class="wrap">
    <div class="kicker reveal">${esc(T("ch2_kicker"))}</div>
    <h2 class="reveal d1">${esc(T("ch2_title"))}</h2>
    <div class="dims">${dims.map((d, i) => `
      <div class="card dim reveal d${(i % 3) + 1}" style="--c:${d.color}">
        <div class="ic" style="background:${d.color}22">${icon(d.icon, d.color)}</div>
        <h3>${esc(d.name)}</h3><p class="muted" style="margin:0">${esc(d.story)}</p>
      </div>`).join("")}</div>
  </div></section>
  <section class="chapter" id="how"><div class="wrap">
    <div class="kicker reveal">${esc(T("ch3_kicker"))}</div>
    <h2 class="reveal d1">${esc(T("ch3_title"))}</h2>
    <div class="steps">${[1, 2, 3, 4].map(i => `<div class="card step reveal d${i}"><h3>${esc(T(`st${i}_t`))}</h3><p class="muted">${esc(T(`st${i}`))}</p></div>`).join("")}</div>
  </div></section>
  <section class="chapter"><div class="wrap private">
    <div>
      <div class="kicker reveal">${esc(T("ch4_kicker"))}</div>
      <h2 class="reveal d1">${esc(T("ch4_title"))}</h2>
      <p class="muted reveal d2">${esc(T("ch4_body"))}</p>
    </div>
    <div class="flow reveal d2">${[["", 1], ["var(--amber)", 2], ["var(--indigo)", 3], ["", 4], ["var(--green)", 5]].map(([c, i], k) =>
      `${k ? '<div class="arrow"></div>' : ""}<div class="node"><i ${c ? `style="background:${c}"` : ""}></i>${esc(T(`flow${i}`))}</div>`).join("")}</div>
  </div></section>
  <section class="final"><div class="wrap">
    <div class="kicker reveal">${esc(T("final_kicker"))}</div>
    <h2 class="reveal d1" style="font-size:clamp(32px,4.5vw,54px);font-weight:800;max-width:780px">${esc(T("final_title"))}</h2>
    <a class="btn reveal d2" href="#/assessments" data-start>${esc(T("final_cta"))} <span aria-hidden="true">${arrowFwd()}</span></a>
  </div></section>`;
  if (window.DSSuite) window.DSSuite.hub($("#hubwrap")).then(() => { reveal();
    if (scrollTo === "hub") $("#hub")?.scrollIntoView({ behavior: reduced ? "auto" : "smooth" }); });
  reveal();
  if (scrollTo && scrollTo !== "hub") setTimeout(() => $("#" + scrollTo)?.scrollIntoView({ behavior: reduced ? "auto" : "smooth" }), 60);
}

function orbSVG(dims) {
  const n = dims.length, cx = 200, cy = 200;
  const node = (i, r) => { const a = (Math.PI * 2 * i / n) - Math.PI / 2; return [cx + r * Math.cos(a), cy + r * Math.sin(a)]; };
  const sample = [62, 48, 70, 41, 55, 66];
  const poly = sample.map((v, i) => node(i, 150 * v / 100).join(",")).join(" ");
  return `<svg viewBox="0 0 400 400">
    <defs><radialGradient id="og"><stop offset="0" style="stop-color:var(--viz-a);stop-opacity:.35"/><stop offset="1" style="stop-color:var(--viz-c);stop-opacity:0"/></radialGradient>
    <linearGradient id="lg" x1="0" x2="1"><stop offset="0" style="stop-color:var(--viz-a)"/><stop offset="1" style="stop-color:var(--viz-b)"/></linearGradient></defs>
    <circle cx="200" cy="200" r="190" fill="url(#og)" class="pulse"/>
    <g class="spin" style="transform-origin:200px 200px"><circle class="ring" cx="200" cy="200" r="175" stroke="url(#lg)" stroke-dasharray="4 14" opacity=".6"/></g>
    <g class="spin2" style="transform-origin:200px 200px"><circle class="ring" cx="200" cy="200" r="120" style="stroke:var(--line-strong)" stroke-dasharray="60 30"/></g>
    ${[.33, .66, 1].map(k => `<polygon points="${dims.map((_, i) => node(i, 150 * k).join(",")).join(" ")}" fill="none" style="stroke:var(--track)"/>`).join("")}
    <polygon points="${poly}" style="fill:var(--viz-fill);stroke:var(--viz-a)" stroke-width="2"/>
    ${dims.map((d, i) => { const [x, y] = node(i, 150 * sample[i] / 100); const [lx, ly] = node(i, 172);
      return `<circle cx="${x}" cy="${y}" r="5" fill="${d.color}"/><g transform="translate(${lx - 13},${ly - 13})">${icon(d.icon, d.color, 26)}</g>`; }).join("")}
  </svg>`;
}

/* ------------------------------------------------------------------ assessment wizard */
const DRAFT = "ds.draft.v1";
const files = [];
function assess() {
  const Q = CFG.questionnaire, dims = Q.dimensions, scale = Q.scale;
  const d = store.get(DRAFT, { step: 0, answers: {}, profile: { data_residency: "cloud_ok" }, call: null });
  const steps = [{ id: "profile", name: T("step_about") }, ...dims.map(x => ({ id: x.id, name: x.name, dim: x })),
    { id: "data", name: T("step_data") }, { id: "call", name: T("step_call") }];
  const total = dims.reduce((a, x) => a + x.questions.length, 0);
  const save = () => store.set(DRAFT, d);
  const back = `<button class="btn btn-ghost" data-prev>${esc(T("btn_back"))}</button>`;

  function rail() {
    const answered = Object.keys(d.answers).length, pct = Math.round(answered / total * 100);
    const C = 2 * Math.PI * 26;
    return `<div class="rail">
      <div class="ringbox"><svg viewBox="0 0 62 62"><circle cx="31" cy="31" r="26" fill="none" style="stroke:var(--track)" stroke-width="6"/>
        <circle cx="31" cy="31" r="26" fill="none" style="stroke:var(--viz-a)" stroke-width="6" stroke-linecap="round" stroke-dasharray="${C}" stroke-dashoffset="${C * (1 - pct / 100)}"
        transform="rotate(-90 31 31)" style="transition:stroke-dashoffset .6s"/><text x="31" y="36" text-anchor="middle" style="fill:var(--ink-strong)" font-size="14" font-weight="700">${pct}%</text></svg>
        <div><b>${esc(T("wiz_answered", { n: answered, total }))}</b><div class="muted" style="font-size:13px">${esc(T("wiz_answered_l"))}</div></div></div>
      <ol>${steps.map((s, i) => {
        const done = s.dim ? s.dim.questions.every(q => d.answers[q.id] !== undefined) : (s.id === "profile" ? !!(d.profile.email && d.profile.company) : i < d.step);
        return `<li class="${i === d.step ? "on" : ""} ${done && i !== d.step ? "done" : ""}" data-go="${i}"><span class="dot">${done && i !== d.step ? "✓" : i + 1}</span><span class="lbl">${esc(s.name)}</span></li>`; }).join("")}</ol></div>`;
  }
  const opt = (list, labels, cur) => list.map((v, i) => `<option value="${esc(v)}" ${cur === v ? "selected" : ""}>${esc(labels ? labels[i] : v)}</option>`).join("");

  function panel() {
    const s = steps[d.step];
    if (s.id === "profile") return `<div class="panel">
      <div class="kicker">${esc(T("p_kicker"))}</div><h2>${esc(T("p_title"))}</h2>
      <p class="muted">${esc(T("p_lead"))}</p>
      <div class="form">
        <div><label for="f-name">${esc(T("f_name"))}</label><input id="f-name" data-p="name" autocomplete="name" value="${esc(d.profile.name)}"></div>
        <div><label for="f-email">${esc(T("f_email"))}</label><input id="f-email" data-p="email" type="email" dir="ltr" autocomplete="email" required value="${esc(d.profile.email)}"></div>
        <div><label for="f-company">${esc(T("f_company"))}</label><input id="f-company" data-p="company" autocomplete="organization" required value="${esc(d.profile.company)}"></div>
        <div><label for="f-role">${esc(T("f_role"))}</label><input id="f-role" data-p="role" value="${esc(d.profile.role)}" placeholder="${esc(T("f_role_ph"))}"></div>
        <div><label for="f-ind">${esc(T("f_industry"))}</label><select id="f-ind" data-p="industry"><option value="">${esc(T("f_select"))}</option>${opt(Q.industries, Q.industry_labels, d.profile.industry)}</select></div>
        <div><label for="f-size">${esc(T("f_size"))}</label><select id="f-size" data-p="size"><option value="">${esc(T("f_select"))}</option>${opt(Q.sizes, null, d.profile.size)}</select></div>
        ${journeyFields(d.profile, T, CFG.rma_saas || [])}
        <div class="full"><label for="f-goals">${esc(T("f_goals"))}</label><textarea id="f-goals" data-p="goals" placeholder="${esc(T("f_goals_ph"))}">${esc(d.profile.goals)}</textarea></div>
        <div class="full"><label>${esc(T("f_where"))}</label><div class="choice">
          <button type="button" data-res="cloud_ok" class="${d.profile.data_residency !== "local_only" ? "sel" : ""}"><b>${esc(T("res_cloud_t"))}</b><span>${esc(T("res_cloud"))}</span></button>
          <button type="button" data-res="local_only" class="${d.profile.data_residency === "local_only" ? "sel" : ""}"><b>${esc(T("res_local_t"))}</b><span>${esc(T("res_local"))}</span></button>
        </div></div>
      </div>${nav(false)}</div>`;
    if (s.dim) {
      const dm = s.dim;
      return `<div class="panel">
        <div class="kicker" style="color:${dm.color}">${icon(dm.icon, dm.color, 16)} ${esc(dm.name)}</div>
        <h2>${esc(dm.story)}</h2><p class="muted">${esc(T("dim_lead"))}</p>
        ${dm.questions.map((q, qi) => `<div class="q ${d.answers[q.id] !== undefined ? "answered" : ""}" data-q="${q.id}">
          <div class="qt">${qi + 1}. ${esc(q.text)}</div>
          <div class="scale" role="radiogroup" aria-label="${esc(q.text)}">${scale.map(o => `<button type="button" role="radio" aria-checked="${d.answers[q.id] === o.v}" class="${d.answers[q.id] === o.v ? "sel" : ""}" data-v="${o.v}" title="${esc(o.hint)}"><b>${o.v}</b>${esc(o.label)}</button>`).join("")}</div>
        </div>`).join("")}${nav(true)}</div>`;
    }
    if (s.id === "data") return `<div class="panel">
      <div class="kicker">${esc(T("data_kicker"))}</div><h2>${esc(T("data_title"))}</h2>
      <p class="muted">${esc(T("data_lead", { max_files: CFG.max_files, max_mb: CFG.max_upload_mb }))}</p>
      <div class="drop" id="drop" tabindex="0" role="button" aria-label="${esc(T("drop_aria"))}"><div style="font-size:34px">⇪</div><b>${esc(T("drop_t"))}</b><div class="muted">${esc(T("drop_s"))}</div>
        <input type="file" id="fin" multiple hidden accept=".csv,.tsv,.xlsx,.json,.txt,.md,.pdf"></div>
      <div class="files" id="flist"></div>${nav(true)}</div>`;
    return `<div class="panel">
      <div class="kicker">${esc(T("call_kicker"))}</div><h2>${esc(T("call_title"))}</h2>
      <p class="muted">${esc(T("call_lead", { minutes: CFG.call.minutes, tz: Intl.DateTimeFormat().resolvedOptions().timeZone }))}</p>
      <div class="slots" id="slots"><div class="muted">${esc(T("slots_loading"))}</div></div>
      <label class="check"><input type="checkbox" id="consent" ${d.consent ? "checked" : ""}><span>${esc(T("consent"))}</span></label>
      <div class="navrow">${back}<button class="btn" id="submit">${esc(T("btn_submit"))}</button></div></div>`;
  }
  function nav(withBack) {
    return `<div class="navrow">${withBack ? back : "<span></span>"}<button class="btn" data-next>${esc(T("btn_continue"))}</button></div>`;
  }
  function render() {
    app.innerHTML = `<div class="wrap wiz">${rail()}<div id="pane">${panel()}</div></div>`;
    bind();
    app.focus({ preventScroll: true });
  }
  function go(i) {
    if (i > 0 && !(d.profile.email && d.profile.company)) { toast(T("t_need_profile")); i = 0; }
    d.step = Math.max(0, Math.min(steps.length - 1, i)); save(); render(); scrollTo({ top: 0, behavior: reduced ? "auto" : "smooth" });
  }
  function bindRail() { $$("[data-go]").forEach(li => li.onclick = () => go(+li.dataset.go)); }
  function bind() {
    bindRail();
    $$("[data-prev]").forEach(b => b.onclick = () => go(d.step - 1));
    $$("[data-next]").forEach(b => b.onclick = () => {
      const s = steps[d.step];
      if (s.id === "profile") {
        if (!/^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$/.test(d.profile.email || "")) return toast(T("t_email"));
        if (!(d.profile.company || "").trim()) return toast(T("t_company"));
      }
      if (s.dim && s.dim.questions.some(q => d.answers[q.id] === undefined)) toast(T("t_unanswered"));
      go(d.step + 1);
    });
    $$("[data-p]").forEach(inp => { const h = () => { d.profile[inp.dataset.p] = inp.value; save(); }; inp.oninput = h; inp.onchange = h; });
    bindJourney(d.profile, save, T, CFG.rma_saas || []);
    $$("[data-res]").forEach(b => b.onclick = () => { d.profile.data_residency = b.dataset.res; save(); $$("[data-res]").forEach(x => x.classList.toggle("sel", x === b)); });
    $$(".q").forEach(qel => $$("button", qel).forEach(b => {
      b.onclick = () => {
        d.answers[qel.dataset.q] = +b.dataset.v; save();
        $$("button", qel).forEach(x => { x.classList.toggle("sel", x === b); x.setAttribute("aria-checked", x === b); });
        qel.classList.add("answered");
        $(".rail").outerHTML = rail(); bindRail();
        const next = qel.nextElementSibling;
        if (next && next.classList.contains("q") && !next.classList.contains("answered"))
          setTimeout(() => next.scrollIntoView({ behavior: reduced ? "auto" : "smooth", block: "center" }), 180);
      };
      b.onkeydown = e => {
        if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
          e.preventDefault();
          const cs = getComputedStyle(b.parentElement), vr = (cs.direction === "rtl") !== (cs.flexDirection === "row-reverse");
          const fwd = (e.key === "ArrowRight") !== vr;
          const sib = fwd ? b.nextElementSibling : b.previousElementSibling; sib?.focus(); sib?.click();
        }
      };
    }));
    const drop = $("#drop");
    if (drop) {
      const fin = $("#fin");
      const list = () => { $("#flist").innerHTML = files.map((f, i) => `<div class="file"><span>📄 ${esc(f.name)} <span class="muted">· ${(f.size / 1024).toFixed(0)} KB</span></span><button data-rm="${i}" aria-label="${esc(T("remove"))} ${esc(f.name)}">✕</button></div>`).join("");
        $$("[data-rm]").forEach(b => b.onclick = () => { files.splice(+b.dataset.rm, 1); list(); }); };
      const add = fl => { for (const f of fl) { if (files.length >= CFG.max_files) { toast(T("t_max_files", { n: CFG.max_files })); break; }
        if (f.size > CFG.max_upload_mb * 1048576) { toast(T("t_too_big", { name: f.name, mb: CFG.max_upload_mb })); continue; } files.push(f); } list(); };
      drop.onclick = () => fin.click(); drop.onkeydown = e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); fin.click(); } };
      fin.onchange = () => add(fin.files);
      ["dragenter", "dragover"].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.add("over"); }));
      ["dragleave", "drop"].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.remove("over"); }));
      drop.addEventListener("drop", e => add(e.dataTransfer.files));
      list();
    }
    if ($("#slots")) loadSlots();
    $("#consent")?.addEventListener("change", e => { d.consent = e.target.checked; save(); });
    $("#submit")?.addEventListener("click", submit);
  }
  async function loadSlots() {
    try {
      const { slots } = await api(`/api/slots?topic=readiness&lang=${encodeURIComponent(LANG)}`);
      if (d.call && !slots.some(s => s.start_utc === d.call)) { d.call = null; d.callToken = null; save(); }
      $("#slots").innerHTML = slots.length ? slots.map(s => `<button type="button" data-slot="${esc(s.start_utc)}" data-token="${esc(s.token || "")}" class="${d.call === s.start_utc ? "sel" : ""}">${esc(fmtDate(s.start_utc))}</button>`).join("")
        + `<button type="button" data-slot="" data-token="" class="${d.call === "" ? "sel" : ""}">${esc(T("slot_skip"))}</button>` : `<div class="muted">${esc(T("slots_none"))}</div>`;
      $$("[data-slot]").forEach(b => b.onclick = () => { d.call = b.dataset.slot; d.callToken = b.dataset.token || null; save(); $$("[data-slot]").forEach(x => x.classList.toggle("sel", x === b)); });
      if (!slots.length) { d.call = ""; save(); }
    } catch { $("#slots").innerHTML = `<div class="muted">${esc(T("slots_err"))}</div>`; d.call = ""; save(); }
  }
  async function submit() {
    if (!d.consent) return toast(T("t_consent"));
    if (d.call === null || d.call === undefined) return toast(T("t_pick_slot"));
    const btn = $("#submit"); btn.disabled = true; btn.innerHTML = `<span class="spinner"></span> ${esc(T("btn_sending"))}`;
    const fd = new FormData();
    fd.append("payload", JSON.stringify({ profile: { ...d.profile, lang: LANG, timezone: Intl.DateTimeFormat().resolvedOptions().timeZone },
      answers: d.answers, journey: journeyPayload(d.profile), call_start: d.call || null, call_token: d.call ? (d.callToken || null) : null, consent: true }));
    files.forEach(f => fd.append("files", f, f.name));
    try {
      const r = await api("/api/assessments", { method: "POST", body: fd });
      store.set("ds.last", r); store.del(DRAFT); files.length = 0;
      location.hash = `#/live/${r.id}?t=${encodeURIComponent(r.token)}`;
    } catch (e) {
      btn.disabled = false; btn.textContent = T("btn_submit"); toast(e.message, 5000);
      if (/slot/.test(e.message)) { d.call = null; d.callToken = null; save(); loadSlots(); }
    }
  }
  render();
}

/* ------------------------------------------------------------------ live analysis */
const STAGES = ["ingest", "score", "route", "council", "report", "email"];
function live(id, t) {
  app.innerHTML = `<div class="wrap live">
    <div><div class="kicker">${esc(T("live_kicker"))}</div><h1>${esc(T("live_title_1"))} <span class="grad">${esc(T("live_title_2"))}</span></h1>
      <p class="muted">${esc(T("live_lead"))}</p>
      <div class="stages">${STAGES.map(k => `<div class="stage" data-st="${k}"><div class="bullet">•</div><div><h4>${esc(T(`stage_${k}`))}</h4><div class="sub">${esc(T(`stage_${k}_s`))}</div></div></div>`).join("")}</div>
    </div>
    <div class="card"><div class="kicker">${esc(T("live_label"))}</div><div class="council" id="council"></div><div class="feed" id="feed" aria-live="polite"></div></div>
  </div>`;
  let cur = -1; const seen = new Set();
  const setStage = k => {
    const i = STAGES.indexOf(k); if (i < 0 || i < cur) return; cur = i;
    $$(".stage").forEach((el, j) => { el.classList.toggle("done", j < i); el.classList.toggle("active", j === i); if (j < i) $(".bullet", el).textContent = "✓"; });
  };
  const line = (msg, sub) => { const f = $("#feed"); if (!f) return; const el = document.createElement("div"); el.className = "line";
    el.innerHTML = `${esc(msg)}${sub ? `<small>${esc(sub)}</small>` : ""}`; f.appendChild(el); while (f.children.length > 9) f.firstChild.remove(); };
  const es = new EventSource(`/api/assessments/${id}/events?t=${encodeURIComponent(t)}`);
  stopFn = () => es.close();
  es.addEventListener("progress", ev => {
    const e = JSON.parse(ev.data);
    if (e.stage === "failed") { line(e.message); toast(e.message, 6000); return; }
    if (STAGES.includes(e.stage)) setStage(e.stage);
    if (e.stage === "route" || e.stage === "score") { const sub = $(`[data-st="${e.stage}"] .sub`); if (sub) sub.textContent = e.message; }
    if (e.stage === "council" && e.data.who && !seen.has(e.data.who)) {
      seen.add(e.data.who); const av = document.createElement("div"); av.className = "avatar"; av.title = e.data.who;
      av.textContent = [...e.data.who].filter(ch => /\p{L}/u.test(ch))[0] || "•"; $("#council").appendChild(av);
    }
    if (e.stage === "council" && e.data.who) $$(".avatar").forEach(a => a.classList.toggle("lit", a.title === e.data.who));
    const msg = e.stage === "council" && e.data.step && !e.data.who && !e.data.status ? (CFG.council_steps[e.data.step] || e.message) : e.message;
    line(msg, new Date(e.ts * 1000).toLocaleTimeString(LOCALE[LANG]));
  });
  es.addEventListener("end", ev => {
    es.close(); const st = JSON.parse(ev.data).status;
    if (st === "failed") return;
    $$(".stage").forEach(el => { el.classList.add("done"); el.classList.remove("active"); $(".bullet", el).textContent = "✓"; });
    setTimeout(() => { location.hash = `#/results/${id}?t=${encodeURIComponent(t)}`; }, 1100);
  });
  es.onerror = () => { /* EventSource retries on its own */ };
}

/* ------------------------------------------------------------------ results */
async function results(id, t) {
  app.innerHTML = `<div class="wrap" style="padding:80px 0"><div class="muted">${esc(T("r_loading"))}</div></div>`;
  let a;
  try { a = await api(`/api/assessments/${id}?t=${encodeURIComponent(t)}`); } catch (e) { app.innerHTML = `<div class="wrap" style="padding:80px 0"><h2>${esc(T("r_notfound"))}</h2><p class="muted">${esc(e.message)}</p></div>`; return; }
  if (!a.result) { live(id, t); return; }
  if (a.lang && a.lang !== LANG && !new URLSearchParams(location.search).get("lang")) { await setLang(a.lang); return; }
  const r = a.result, dims = r.dimensions;
  const C = 2 * Math.PI * 100, col = r.overall < 25 ? "#EF4444" : r.overall < 50 ? "#F59E0B" : r.overall < 75 ? "#14B8A6" : "#22C55E";
  const pdfUrl = `/api/assessments/${id}/report.pdf?t=${encodeURIComponent(t)}`;
  const routeTxt = { lan: T("tag_lan"), cloud: T("tag_cloud"), offline: T("tag_offline") }[a.route?.route] || "";
  const weakest = [...dims].sort((x, y) => x.score - y.score)[0];
  const title = esc(T("r_title", { level: "\u0000" })).replace("\u0000", `<span class="grad">${esc(r.level.name)}</span>`);
  const lead = esc(T("r_lead", { desc: r.level.description, dim: "\u0000" })).replace("\u0000", `<b style="color:var(--ink-strong)">${esc(weakest.name)}</b>`);
  const stepTitle = s => CFG.council_steps[s.step] || s.title;
  app.innerHTML = `<div class="wrap">
    <section class="res-hero">
      <svg class="gauge" viewBox="0 0 240 240" role="img" aria-label="${esc(T("r_aria", { score: r.overall.toFixed(0) }))}">
        <circle cx="120" cy="120" r="100" fill="none" style="stroke:var(--track)" stroke-width="16"/>
        <circle id="garc" cx="120" cy="120" r="100" fill="none" stroke="${col}" stroke-width="16" stroke-linecap="round" stroke-dasharray="${C}" stroke-dashoffset="${C}" transform="rotate(-90 120 120)" style="transition:stroke-dashoffset 1.6s cubic-bezier(.2,.8,.2,1)"/>
        <text x="120" y="132" text-anchor="middle" class="val" id="gval">0</text><text x="120" y="160" text-anchor="middle" style="fill:var(--ink2)" font-size="13" letter-spacing="2">${esc(T("r_out_of"))}</text></svg>
      <div><div class="kicker">${esc(r.assessment_title ? `${a.company} · ${r.assessment_title}` : T("r_kicker", { company: a.company }))}</div>
        <h1>${title}</h1>
        <p class="muted" style="font-size:18px;max-width:640px">${lead}</p>
        <div class="tags">${routeTxt ? `<span class="tag ok">${esc(routeTxt)}</span>` : ""}${a.council?.ran ? `<span class="tag ok">${esc(T("tag_council"))}</span>` : ""}
          ${a.email?.sent ? `<span class="tag ok">${esc(T("tag_emailed", { to: a.email.to }))}</span>` : a.status === "review" ? `<span class="tag">${esc(T("tag_review"))}</span>` : a.email?.smtp ? `<span class="tag">${esc(T("tag_saved"))}</span>` : ""}
          ${a.call ? `<span class="tag ok">${esc(T("tag_call", { when: fmtDate(a.call_start) }))}</span>` : ""}</div>
        <div class="cta-bar">${a.has_pdf ? `<a class="btn" href="${pdfUrl}" target="_blank" rel="noopener">${esc(T(a.full_released ? "r_download" : "lite_dl"))}</a>` : ""}<a class="btn btn-ghost" href="#roadmap" data-scroll>${esc(T("r_see_roadmap"))}</a></div>
      </div>
    </section>
    <div class="grid2">
      <div class="card bars"><div class="kicker">${esc(T("r_scorecard"))}</div>${dims.map(d => `<div class="row"><span>${esc(d.name)}</span><div class="track"><div class="fill" style="background:${d.color}" data-w="${d.score}"></div></div><b>${d.score.toFixed(0)}</b></div>`).join("")}</div>
      <div class="card radar"><div class="kicker">${esc(r.assessment_title || T("r_shape"))}</div>${radarSVG(dims)}</div>
    </div>
    <section class="block" id="viz-well"></section>
    ${r.quick_wins.length ? `<section class="block"><div class="kicker">${esc(T("r_qw_kicker"))}</div><h2>${esc(T("r_qw"))}</h2><div class="list">${r.quick_wins.map(q => `<div class="risk" style="--c:var(--green)"><b>${esc(q.title)}</b><div class="muted">${esc(q.action)}</div></div>`).join("")}</div></section>` : ""}
    <section class="block" id="roadmap"><div class="kicker">${esc(T("r_rm_kicker"))}</div><h2>${esc(T("r_rm"))}</h2><p class="muted">${esc(T("r_rm_lead"))}</p>
      <div class="timeline">${r.roadmap.map((p, i) => `<div class="phase" style="animation:enter .6s ${i * .12}s both cubic-bezier(.2,.8,.2,1);"--pc:var(--ph${i + 1})"><div class="w">${esc(p.window)}</div><h3>${p.n}. ${esc(p.name)}</h3><div class="muted" style="font-size:14px">${esc(p.goal)}</div>
        <ul>${p.items.slice(0, 5).map(it => `<li><b>${esc(it.title)}</b></li>`).join("") || `<li>${esc(T("r_keep"))}</li>`}</ul></div>`).join("")}</div></section>
    ${r.risks.length ? `<section class="block"><div class="kicker">${esc(T("r_risk_kicker"))}</div><h2>${esc(T("r_risk"))}</h2><div class="list">${r.risks.map(k => `<div class="risk" style="--c:${k.severity === "high" ? "var(--red)" : "var(--amber)"}"><b>${esc(k.title)}</b><div class="muted">${esc(k.detail)}</div></div>`).join("")}</div></section>` : ""}
    ${iaiso5Block(r.iaiso5)}
    ${journeyBlock(r.journey_plan)}
    ${a.council?.ran ? `<section class="block"><div class="kicker">${esc(T("r_council_kicker", { model: a.council.model }))}</div><h2>${esc(T("r_council"))}</h2>
      ${a.council.sections.map(s => `<div class="voice"><b>${esc(stepTitle(s))}</b><p>${esc(s.summary || s.detail.slice(0, 600))}</p>${s.next_steps.length ? `<ul class="muted">${s.next_steps.map(x => `<li>${esc(x)}</li>`).join("")}</ul>` : ""}</div>`).join("")}</section>` : ""}
    ${a.assessment && a.assessment !== "readiness" && window.DSSuite ? window.DSSuite.resultsExtra(a) : ""}
    ${a.full_released || !a.has_pdf ? "" : `<section class="block"><div class="viz-card"><h2 style="margin-top:0">${esc(T("viz_unlock_t"))}</h2><p class="muted">${esc(T("viz_unlock_b"))}</p></div></section>`}
    <section class="block final" style="padding:70px 0 110px"><h2>${esc(a.call ? T("r_see_you") : T("r_talk"))}</h2>
      <p class="muted">${esc(a.call ? T("r_call_line", { display: fmtDate(a.call_start, { dateStyle: "full", timeStyle: "short" }), minutes: a.call.minutes }) : T("r_no_call"))}</p>
      ${a.has_pdf ? `<a class="btn" href="${pdfUrl}" target="_blank" rel="noopener">${esc(T(a.full_released ? "r_download_pdf" : "lite_dl2"))}</a>` : ""}</section>
  </div>`;
  $("[data-scroll]").onclick = e => { e.preventDefault(); $("#roadmap").scrollIntoView({ behavior: reduced ? "auto" : "smooth" }); };
  requestAnimationFrame(() => {
    setTimeout(() => { $("#garc").style.strokeDashoffset = C * (1 - r.overall / 100); countUp($("#gval"), r.overall); $$(".fill").forEach(f => f.style.width = f.dataset.w + "%"); }, 120);
  });
  reveal();
  if (window.DSViz) { try { window.DSViz.well(a, document.getElementById("viz-well")); } catch (e) { console.warn("viz", e); } }
  if (!reduced && r.overall >= 60) confetti();
}
function radarSVG(dims) {
  const n = dims.length, cx = 220, cy = 190, R = 140;
  const p = (i, k) => { const a = Math.PI * 2 * i / n - Math.PI / 2; return [cx + R * k * Math.cos(a), cy + R * k * Math.sin(a)]; };
  const short = s => s.split(/ &|,|、|与|和| و| y | et /)[0];
  return `<svg viewBox="0 0 440 390" direction="ltr">${[.25, .5, .75, 1].map(k => `<polygon points="${dims.map((_, i) => p(i, k).join(",")).join(" ")}" fill="none" style="stroke:var(--track)"/>`).join("")}
    ${dims.map((_, i) => `<line x1="${cx}" y1="${cy}" x2="${p(i, 1)[0]}" y2="${p(i, 1)[1]}" style="stroke:var(--track)"/>`).join("")}
    <polygon class="shape" style="transform-origin:${cx}px ${cy}px" points="${dims.map((d, i) => p(i, Math.max(.04, d.score / 100)).join(",")).join(" ")}" style="fill:var(--viz-fill);stroke:var(--viz-a)" stroke-width="2.5"/>
    ${dims.map((d, i) => { const [x, y] = p(i, Math.max(.04, d.score / 100)), [lx, ly] = p(i, 1.2);
      const anchor = Math.abs(lx - cx) < 8 ? "middle" : lx > cx ? "start" : "end";
      return `<circle cx="${x}" cy="${y}" r="5" fill="${d.color}"/><text x="${lx}" y="${ly}" text-anchor="${anchor}" style="fill:var(--ink)" font-size="12" font-weight="600">${esc(short(d.name))}</text>
      <text x="${lx}" y="${ly + 15}" text-anchor="${anchor}" style="fill:var(--ink2)" font-size="11">${d.score.toFixed(0)}</text>`; }).join("")}</svg>`;
}
// IAIso Framework v5.0: containment layers + core invariants (server-side, deterministic, localised)
const I5_COL = { in_place: "var(--green)", partial: "var(--amber)", gap: "var(--red)", not_covered: "var(--ink2)", not_applicable: "var(--ink2)" };
function iaiso5Block(x) {
  if (!x || !x.layers) return "";
  const L = x.labels || {};
  const row = u => `<div class="i5-row"><div class="i5-name"><b>${u.id.startsWith("I") ? "" : esc(u.id) + " "}${esc(u.name)}</b><span class="muted">${esc(u.desc)}</span></div>
    <div class="i5-meter">${u.score == null ? `<span class="muted">–</span>` : `<div class="track"><div class="fill" style="background:${I5_COL[u.status]}" data-w="${u.score}"></div></div><b>${Math.round(u.score)}</b><span class="muted i5-n">${esc(L.basis || "")}: ${u.n ?? (u.questions || []).length}</span>`}</div>
    <div class="i5-st"><span class="dot" style="background:${I5_COL[u.status]}"></span>${esc(u.status_label)}</div>
    <div class="i5-weak muted">${esc(u.weakest_text || u.note || "")}</div></div>`;
  return `<section class="block i5" id="iaiso5"><div class="kicker">${esc(L.kicker || "IAIso Framework v5.0")}</div><h2>${esc(L.title || "IAIso 5")}</h2>
    <p class="muted">${esc(L.lead || "")}</p>
    <div class="card i5-card"><div class="i5-overall"><span class="kicker">${esc(L.overall || "")}</span><b>${x.overall == null ? "–" : Math.round(x.overall) + "/100"}</b><span class="tag" style="--c:${I5_COL[x.overall_status]}">${esc(x.overall_label)}</span></div>
      <div class="i5-head muted"><span>${esc(L.layer)}</span><span>${esc(L.score)}</span><span>${esc(L.status)}</span><span>${esc(L.weakest)}</span></div>
      ${x.layers.map(row).join("")}
      <h3 class="i5-sub">${esc(L.inv_title || "")}</h3>
      ${x.invariants.map(row).join("")}</div>
    <p class="muted small i5-disc">${esc(L.disclaimer || "")}</p></section>`;
}

/* ------------------------------------------------------------------ 1.4.0 journey, solution, savings */
const JR_STAGES = ["explore", "document_plan", "pilot", "integrate", "scale"];
function journeyFields(p, T, saas) {
  const o = (v, lab, cur) => `<option value="${esc(v)}" ${cur === v ? "selected" : ""}>${esc(lab)}</option>`;
  const picked = new Set(p.saas || []);
  return `<div class="full jr-fields"><h3 class="jr-h">${esc(T("jr_title"))}</h3>
    <div class="form jr-grid"><div><label for="f-jr">${esc(T("jr_q"))}</label><select id="f-jr" data-jr="journey_stage"><option value="">${esc(T("f_select"))}</option>${JR_STAGES.map(s => o(s, T("jr_" + s), p.journey_stage)).join("")}</select></div>
    <div><label for="f-ks">${esc(T("ks_q"))}</label><select id="f-ks" data-jr="knows_solution"><option value="">${esc(T("f_select"))}</option>${["yes", "partly", "no"].map(s => o(s, T("ks_" + s), p.knows_solution)).join("")}</select></div></div>
    ${saas.length ? `<label class="jr-l">${esc(T("sp_pick"))}</label><div class="chips jr-saas" role="group" aria-label="${esc(T("sp_pick"))}">${saas.map(x => `<button type="button" class="chip ${picked.has(x.id) ? "on" : ""}" aria-pressed="${picked.has(x.id)}" data-saas="${esc(x.id)}">${esc(x.product + " " + x.plan)}</button>`).join("")}</div>
    <div class="jr-spend" id="jr-spend">${spendRows(p, T, saas)}</div>` : ""}</div>`;
}
function spendRows(p, T, saas) {
  const sel = saas.filter(x => (p.saas || []).includes(x.id));
  if (!sel.length) return "";
  const sp = p.saas_spend || {};
  return `<p class="muted small">${esc(T("sp_lead"))}</p>${sel.map(x => `<div class="jr-row"><label for="sp-${esc(x.id)}">${esc(x.product + " " + x.plan)}</label>
    <span class="jr-in"><input id="sp-${esc(x.id)}" type="number" min="0" step="1" inputmode="numeric" dir="ltr" data-spend="${esc(x.id)}" value="${esc(sp[x.id] ?? "")}"><span class="muted">${esc(T("sp_year"))}</span></span></div>`).join("")}
    <div class="jr-row"><label for="sp-ccy">${esc(T("sp_ccy"))}</label><span class="jr-in"><select id="sp-ccy" data-ccy="1">${["EUR", "USD", "GBP", "CHF"].map(c => `<option ${(p.spend_currency || "EUR") === c ? "selected" : ""}>${c}</option>`).join("")}</select></span></div>
    <div class="jr-row"><label for="sp-seats">${esc(T("sp_seats"))}</label><span class="jr-in"><input id="sp-seats" type="number" min="1" step="1" inputmode="numeric" dir="ltr" data-seats="1" value="${esc(p.seats ?? "")}"></span></div>`;
}
function bindSpend(p, save) {
  $$("[data-spend]").forEach(i => i.oninput = () => { p.saas_spend = { ...(p.saas_spend || {}) }; if (i.value === "") delete p.saas_spend[i.dataset.spend]; else p.saas_spend[i.dataset.spend] = i.value; save(); });
  $$("[data-seats]").forEach(i => i.oninput = () => { p.seats = i.value; save(); });
  $$("[data-ccy]").forEach(i => i.onchange = () => { p.spend_currency = i.value; save(); });
}
function bindJourney(p, save, T, saas) {
  $$("[data-jr]").forEach(s => s.onchange = () => { p[s.dataset.jr] = s.value; save(); });
  $$("[data-saas]").forEach(b => b.onclick = () => {
    const id = b.dataset.saas, on = !(p.saas || []).includes(id);
    p.saas = on ? [...(p.saas || []), id] : (p.saas || []).filter(x => x !== id);
    b.classList.toggle("on", on); b.setAttribute("aria-pressed", on); save();
    const box = $("#jr-spend"); if (box) { box.innerHTML = spendRows(p, T, saas); bindSpend(p, save); }
  });
  bindSpend(p, save);
}
const journeyPayload = p => ({ journey_stage: p.journey_stage || undefined, knows_solution: p.knows_solution || undefined,
  saas_confirmed: p.saas || [], saas_spend: p.saas_spend || {}, seats: p.seats || undefined,
  spend_currency: Object.keys(p.saas_spend || {}).length ? (p.spend_currency || "EUR") : undefined });
const money = (v, c) => `${Number(v).toLocaleString(LANG, { maximumFractionDigits: 0 })} ${c || ""}`.trim();
function journeyBlock(x) {
  if (!x || !x.journey) return "";
  const L = x.labels, j = x.journey, sol = x.solution || {}, sv = x.savings || {}, b = x.benchmark || {};
  const yn = v => v === true ? L.yes : v === false ? L.no : v == null ? "–" : String(v);
  const steps = [1, 2, 3, 4, 5].map(n => `<li class="${n === j.stage ? "cur" : n < j.stage ? "done" : ""}" ${n === j.stage ? 'aria-current="step"' : ""}><b>S${n}</b><span>${esc(L["s" + n])}</span></li>`).join("");
  const crit = j.criteria.map(c => `<tr><td>S${c.stage}</td><td>${esc(c.label)}</td><td>${typeof c.threshold === "boolean" ? esc(yn(c.threshold)) : "≥ " + c.threshold}</td><td>${esc(yn(c.value))}</td><td class="${c.met ? "ok" : ""}">${esc(c.met ? L.yes : L.no)}</td></tr>`).join("");
  const mods = (sol.modules || []).map(m => `<div class="jr-mod"><span class="tag">${esc((sol.phase_labels || {})[m.phase] || m.phase)}</span><div><b>${esc(m.name)}</b><div class="muted small">${esc(m.description)}</div>
    ${m.addresses.length ? `<div class="small"><span class="muted">${esc(L.addresses)}:</span> ${esc(m.addresses.slice(0, 4).join("; "))}</div>` : ""}</div></div>`).join("");
  const lines = (sv.lines || []).map(l => `<tr><td>${esc(l.product + " " + l.plan)}</td><td>${esc(l.basis_label)} (${l.quantity})</td><td class="num">${money(l.current_annual, l.currency)}</td><td>${esc(l.replaced_by.join(", "))}</td><td><a href="${esc(l.source)}" target="_blank" rel="noopener noreferrer">${esc(l.checked)}</a></td></tr>`).join("");
  return `<section class="block jr" id="journey"><div class="kicker">${esc(L.kicker)}</div><h2>${esc(L.title)}</h2>
    <ol class="jr-steps">${steps}</ol>
    <div class="card jr-card ${j.disagreement ? "warn" : ""}"><div class="kicker">${esc(L.track)}</div><h3>${esc(j.track_label)}</h3><p>${esc(j.track_lead)}</p>
      ${j.disagreement_text ? `<p class="jr-dis">${esc(j.disagreement_text)}</p>` : ""}
      <div class="small muted">${esc(L.deliverables)}: ${esc((x.deliverable_labels || []).join(" · "))}</div></div>
    <details class="jr-why"><summary>${esc(L.criteria)}</summary><p class="muted small">${esc(L.rule)}</p>
      <div class="tbl-wrap"><table class="t"><thead><tr><th>${esc(L.stage)}</th><th>${esc(L.criteria)}</th><th>${esc(L.c_needed)}</th><th>${esc(L.c_yours)}</th><th>${esc(L.c_met)}</th></tr></thead><tbody>${crit}</tbody></table></div></details>
    ${mods ? `<h3>${esc(L.sol_title)}</h3><p class="muted">${esc(L.sol_lead)} ${esc(sol.mode_text || "")}</p><div class="jr-mods">${mods}</div><p class="muted small">${esc(L.draft_note)}</p>` : ""}
    <h3>${esc(L.sav_title)}</h3>
    ${lines ? `<div class="tbl-wrap"><table class="t"><thead><tr><th>${esc(L.sav_tool)}</th><th>${esc(L.sav_basis)}</th><th>${esc(L.sav_current)}</th><th>${esc(L.sav_by)}</th><th>${esc(L.sav_source)}</th></tr></thead><tbody>${lines}</tbody></table></div>` : ""}
    ${sv.status === "ok" ? `<div class="card jr-save"><div>${esc(L.sav_total_now)}: <b>${money(sv.current_total, sv.currency)}</b> · ${esc(L.sav_total_new)}: <b>${money(sv.new_total, sv.currency)}</b></div>
      <div class="jr-big">${esc(L.sav_saving)}: ${money(sv.annual_saving, sv.currency)}</div><div class="muted">${esc(L.sav_3y)}: ${money(sv.three_year_saving, sv.currency)}</div></div>` : `<p class="muted">${esc(sv.status_text || "")}</p>`}
    <p class="muted small">${esc(sv.assumption_text || "")}</p>
    <h3>${esc(L.bench_title)}</h3><p class="muted">${esc(b.text || "")}</p>
    ${b.available ? `<div class="tbl-wrap"><table class="t"><thead><tr><th></th><th>${esc(L.bench_you)}</th><th>${esc(L.bench_peer)}</th></tr></thead><tbody>${b.rows.map(r => `<tr><td>${esc(r.dimension)}</td><td class="num">${r.score == null ? "–" : Math.round(r.score)}</td><td class="num">${r.benchmark == null ? "–" : Math.round(r.benchmark)}</td></tr>`).join("")}</tbody></table></div>` : ""}
  </section>`;
}
window.DSJourney = { fields: journeyFields, bind: bindJourney, payload: journeyPayload, spend: spendRows, bindSpend };

function confetti() {
  const cv = document.createElement("canvas"); cv.style.cssText = "position:fixed;inset:0;pointer-events:none;z-index:40"; document.body.appendChild(cv);
  const c = cv.getContext("2d"); cv.width = innerWidth; cv.height = innerHeight;
  const ps = Array.from({ length: 140 }, () => ({ x: innerWidth / 2, y: innerHeight / 3, vx: (Math.random() - .5) * 12, vy: Math.random() * -12 - 2, c: VIZ()[Math.random() * 4 | 0], s: Math.random() * 6 + 3 }));
  let f = 0; (function tick() { c.clearRect(0, 0, cv.width, cv.height); ps.forEach(p => { p.x += p.vx; p.y += p.vy; p.vy += .35; c.fillStyle = p.c; c.fillRect(p.x, p.y, p.s, p.s * .6); });
    if (++f < 140) requestAnimationFrame(tick); else cv.remove(); })();
}

/* ------------------------------------------------------------------ admin (operators; English) */
async function admin() {
  const tok = store.get("ds.admin", "");
  const login = (msg = "") => {
    app.innerHTML = `<div class="wrap admin" style="max-width:520px"><div class="kicker">Admin</div><h2 style="margin:10px 0 16px">Sign in</h2>
      <p class="muted">Paste the admin token (in <code>engine/data/admin_token.txt</code>, or DS_ADMIN_TOKEN).</p>${msg ? `<p style="color:var(--red)">${esc(msg)}</p>` : ""}
      <input id="tok" type="password" autocomplete="off" placeholder="Admin token" dir="ltr"><div class="navrow"><span></span><button class="btn" id="go">Sign in</button></div></div>`;
    $("#go").onclick = () => { store.set("ds.admin", $("#tok").value.trim()); admin(); };
    $("#tok").onkeydown = e => { if (e.key === "Enter") $("#go").click(); };
  };
  if (!tok) return login();
  const H = { headers: { "X-Admin-Token": tok } };
  let ov;
  try { ov = await api("/api/admin/overview", H); } catch (e) { store.del("ds.admin"); return login(e.message); }
  const when = ts => new Date(ts * 1000).toLocaleString();
  app.innerHTML = `<div class="wrap admin" dir="ltr">
    <div class="kicker">Admin console</div><h2 style="font-size:34px;margin:8px 0">Assessments & models</h2>
    <div class="health" id="health"><div class="card"><div class="muted">Checking models…</div></div></div>
    <div id="design-admin"></div>
    <div class="card" style="margin-top:18px"><div class="kicker">Settings</div><pre class="code">${esc(JSON.stringify(ov.settings, null, 2))}</pre></div>
    <div class="card" style="margin-top:18px;overflow:auto"><div class="kicker">${ov.assessments.length} assessment(s)</div>
    <table class="t"><thead><tr><th>Created</th><th>Company</th><th>Contact</th><th>Lang</th><th>Score</th><th>Route</th><th>Status</th><th>Email</th><th>Call</th><th></th></tr></thead><tbody>
    ${ov.assessments.map(a => `<tr><td>${esc(when(a.created))}</td><td><b>${esc(a.company)}</b></td><td>${esc(a.name)}<div class="muted">${esc(a.email)}</div></td><td>${esc(a.lang)}</td>
      <td>${a.score != null ? `<b>${a.score.toFixed(0)}</b> <span class="muted">${esc(a.level)}</span>` : "—"}</td>
      <td>${esc(a.route || "—")}${a.council ? " · council" : ""}${a.cost ? `<div class="muted">$${a.cost.toFixed(4)}</div>` : ""}</td>
      <td><span class="badge ${esc(a.status)}">${esc(a.status)}</span>${a.error ? `<div class="muted" style="max-width:220px">${esc(a.error.slice(0, 120))}</div>` : ""}</td>
      <td>${a.email ? (a.email.sent ? "sent" : esc(a.email.smtp || a.email.held || "")) : "—"}</td>
      <td>${a.call_start ? esc(new Date(a.call_start).toLocaleString()) : "—"}${a.booking ? `<div class="muted">${esc(a.booking.rep ? "with " + a.booking.rep : "")} ${esc(a.booking.status || a.booking.via || "")}</div>` : ""}
        ${a.booking && a.booking.booking_id && a.booking.status !== "cancelled" ? `<button class="btn btn-sm btn-ghost" data-cancel="${a.id}">Cancel call</button>` : ""}</td>
      <td style="white-space:nowrap"><a class="btn btn-sm btn-ghost" href="?lang=${esc(a.lang)}#/results/${a.id}?t=${encodeURIComponent(a.token)}">View</a>
        <button class="btn btn-sm btn-ghost" data-send="${a.id}">${a.status === "review" ? "Approve & send" : "Resend"}</button>
        <button class="btn btn-sm btn-ghost" data-rerun="${a.id}">Re-run</button></td></tr>`).join("") || `<tr><td colspan="10" class="muted">No assessments yet.</td></tr>`}
    </tbody></table></div>
    <div id="petition-admin"></div>
    <div id="crm-admin"></div>
    <div class="navrow"><button class="btn btn-ghost" id="out">Sign out</button><button class="btn btn-ghost" id="ref">Refresh</button></div></div>`;
  if (window.DSCrmAdmin) { window.DSCrmAdmin.renderDesign($("#design-admin"), H); window.DSCrmAdmin.render($("#crm-admin"), H); }
  if (window.DSPetitionAdmin) window.DSPetitionAdmin.render($("#petition-admin"), H);
  $$("[data-cancel]").forEach(b => b.onclick = async () => { if (!confirm("Cancel this review call? The rep and the CRM are updated.")) return;
    b.disabled = true; try { await api(`/api/admin/assessments/${b.dataset.cancel}/cancel-call`, { method: "POST", ...H }); toast("Call cancelled"); admin(); } catch (e) { toast(e.message); b.disabled = false; } });
  $("#out").onclick = () => { store.del("ds.admin"); admin(); };
  $("#ref").onclick = admin;
  $$("[data-send]").forEach(b => b.onclick = async () => { b.disabled = true; try { const r = await api(`/api/admin/assessments/${b.dataset.send}/send`, { method: "POST", ...H }); toast(r.sent ? `Sent to ${r.to}` : `Saved to outbox: ${r.smtp}`); admin(); } catch (e) { toast(e.message); b.disabled = false; } });
  $$("[data-rerun]").forEach(b => b.onclick = async () => { b.disabled = true; try { await api(`/api/admin/assessments/${b.dataset.rerun}/rerun`, { method: "POST", ...H }); toast("Re-run started"); setTimeout(admin, 1500); } catch (e) { toast(e.message); } });
  try {
    const m = await api("/api/admin/models", H);
    $("#health").innerHTML = `
      <div class="card"><div class="kicker">Private LAN model</div><p><span class="dotok ${m.lan.ok ? "ok" : ""}"></span>${m.lan.ok ? `Reachable · ${m.lan.latency_ms} ms` : "Unreachable"}</p><div class="muted" style="font-size:13px;word-break:break-all">${esc(m.lan.url)}<br>${esc(m.lan.ok ? (m.lan.models || []).join(", ") : m.lan.error)}</div></div>
      <div class="card"><div class="kicker">Cloud model</div><p><span class="dotok ${m.cloud.ok ? "ok" : ""}"></span>${esc(m.cloud.provider)} · ${esc(m.cloud.model)}</p><div class="muted" style="font-size:13px">${esc(m.cloud.detail)}</div></div>
      <div class="card"><div class="kicker">Routing now (setting: ${esc(m.route_setting)})</div><p class="muted" style="font-size:14px">Cloud-allowed customers → <b style="color:var(--ink-strong)">${esc(m.plan_cloud_ok.route)}</b><br>On-prem-only customers → <b style="color:var(--ink-strong)">${esc(m.plan_local_only.route)}</b></p><div class="muted" style="font-size:12px">${esc(m.plan_cloud_ok.reason)}</div></div>
      ${rankerCard(m.ranker)}`;
  } catch (e) { $("#health").innerHTML = `<div class="card">${esc(e.message)}</div>`; }
}

function rankerCard(r) {
  if (!r) return "";
  const g = r.gate || {}, f = v => (typeof v === "number" ? v.toFixed(3) : "–");
  const where = r.browser ? `offered in the browser: <b style="color:var(--ink-strong)">${esc(r.model.id)}</b> (ONNX, ${esc(r.model.dtype)})`
    : r.mode === "off" ? "off - chips use the popularity order (DS_SUITE_RANKER=off)"
    : r.mode === "server" ? "server only (CPU) - the browser does not download a model"
    : "set to browser, but NOT offered: no model installed, gate not passed, or files failed their checksum";
  return `<div class="card"><div class="kicker">Chip ranker (setting: ${esc(r.mode)})</div><p><span class="dotok ${r.browser || r.mode === "server" ? "ok" : ""}"></span>${where}</p>
    <div class="muted" style="font-size:13px">Gate on ${esc(String(g.cases ?? "–"))} labelled cases: model nDCG ${f(g.model_ndcg)} vs popularity ${f(g.prior_ndcg)} - ${g.passed ? "passed" : "not passed"}${r.browser && !r.verified ? " (served unverified: DS_SUITE_RANKER_FORCE=1)" : ""}.<br>
    To see it run: open a suite assessment, tick "Use on-device AI", and watch the status line under the chips and the browser console ([DeploySmart ranker]).</div></div>`;
}

/* ------------------------------------------------------------------ shared helpers for suite.js */
window.DS = { T, $, $$, esc, api, toast, store, icon, reduced, rtl, arrowFwd, reveal, fmtDate,
  T: (k, p) => T(k, p), lang: () => LANG, cfg: () => CFG, app };

/* ------------------------------------------------------------------ router */
function route() {
  if (stopFn) { stopFn(); stopFn = null; }
  const h = location.hash || (location.pathname === "/admin" ? "#/admin" : "#/");
  const [path, qs] = h.slice(1).split("?"); const q = new URLSearchParams(qs || ""); const parts = path.split("/").filter(Boolean);
  $$("nav a[data-nav]").forEach(a => a.classList.toggle("on", (parts[0] || "home") === a.dataset.nav));
  scrollTo(0, 0);
  if (!parts.length) return home();
  if (parts[0] === "how") return home("how");
  if (parts[0] === "assess") return assess();
  if (parts[0] === "suite" && window.DSSuite) return window.DSSuite.wizard(parts[1]);
  if (parts[0] === "assessments" && window.DSSuite) return home("hub");
  if (parts[0] === "live") return live(parts[1], q.get("t") || "");
  if (parts[0] === "results") return results(parts[1], q.get("t") || "");
  if (parts[0] === "admin") return admin();
  home();
}
loadConfig().then(route).catch(() => {
  app.innerHTML = '<div class="wrap" style="padding:80px 0"><h2>Service unavailable</h2><p class="muted">Please try again in a moment.</p></div>';
});
addEventListener("hashchange", route);
// every "Start assessment" button opens the chooser (falls back to the #/assessments section without the suite)
document.addEventListener("click", e => {
  const a = e.target.closest?.("[data-start]");
  if (!a || !window.DSSuite?.picker || e.ctrlKey || e.metaKey || e.shiftKey || e.button) return;
  e.preventDefault(); window.DSSuite.picker(a);
});
})();
