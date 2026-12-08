/* FS-RMA-001 consultant console + respondent / executive pages. Operators' console in English.
   Session token in sessionStorage (cleared with the tab); magic link read from the URL fragment, then removed. */
(() => {
"use strict";
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = v => String(v ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const app = $("#app");
const ss = { get: k => { try { return sessionStorage.getItem(k); } catch { return null; } }, set: (k, v) => { try { v == null ? sessionStorage.removeItem(k) : sessionStorage.setItem(k, v); } catch { /* */ } } };
let LINK = null;
{ const m = location.hash.match(/link=([\w-]+)/); if (m) { LINK = m[1]; ss.set("rma.link", LINK); history.replaceState(null, "", location.pathname); } else LINK = ss.get("rma.link"); }
const toast = (t, bad) => { const el = $("#toast"); el.textContent = t; el.style.visibility = "visible"; el.style.borderColor = bad ? "var(--red)" : ""; clearTimeout(toast.t); toast.t = setTimeout(() => el.style.visibility = "hidden", 3500); };
async function api(path, opt = {}) {
  const h = { ...(opt.headers || {}) };
  const tok = ss.get("rma.session");
  if (tok) h.Authorization = "Bearer " + tok;
  if (LINK && !tok) h["X-RMA-Link"] = LINK;
  if (opt.json !== undefined) { h["content-type"] = "application/json"; opt.body = JSON.stringify(opt.json); }
  const r = await fetch(path, { ...opt, headers: h });
  if (!r.ok) { let d = ""; try { d = (await r.json()).detail; } catch { /* */ } throw new Error(d || r.statusText); }
  const ct = r.headers.get("content-type") || "";
  return ct.includes("json") ? r.json() : r.blob();
}
const run = fn => async (...a) => { try { await fn(...a); } catch (e) { toast(String(e.message || e), true); } };

/* ---------------------------------------------------------------- login */
function login() {
  app.innerHTML = `<div class="card login"><h1>Consultant sign-in</h1>
    <form id="lf"><label for="le">Email</label><input id="le" type="email" autocomplete="username" required>
    <label for="lp">Password</label><input id="lp" type="password" autocomplete="current-password" required>
    <p><button class="btn" type="submit">Sign in</button></p></form>
    <p class="muted small">Respondents and executives use the link they received by email.</p></div>`;
  $("#lf").onsubmit = run(async ev => { ev.preventDefault();
    const r = await api("/api/rma/login", { method: "POST", json: { email: $("#le").value, password: $("#lp").value } });
    ss.set("rma.session", r.token); ss.set("rma.link", null); LINK = null; route(); });
}
function nav(me) {
  $("#rma-nav").innerHTML = me ? `<span class="muted small">${esc(me.email)} · ${esc(me.link_role || me.role)}</span>
    <button class="btn btn-sm btn-ghost" id="out">Sign out</button>` : "";
  const o = $("#out"); if (o) o.onclick = () => { ss.set("rma.session", null); ss.set("rma.link", null); LINK = null; location.hash = ""; route(); };
}

/* ---------------------------------------------------------------- engagement list */
async function list() {
  const { items } = await api("/api/rma/engagements");
  app.innerHTML = `<h1>Engagements</h1>
    <div class="card"><h2>New engagement</h2><form id="nf" class="grid2">
      <div><label for="n-client">Client name</label><input id="n-client" required></div>
      <div><label for="n-sector">Sector</label><input id="n-sector" placeholder="e.g. financial_services_bank"></div>
      <div><label for="n-tmpl">Template</label><select id="n-tmpl"><option value="">(none)</option>${["sme", "charity", "bank", "insurer", "healthcare", "saas", "public", "enterprise"].map(t => `<option>${t}</option>`).join("")}</select></div>
      <div><label for="n-res">Data residency (fixed after creation)</label><select id="n-res"><option>EU</option><option>UK</option><option>CH</option><option>US</option></select></div>
      <div><label for="n-kind">Type</label><select id="n-kind"><option value="new">new</option><option value="re-assessment">re-assessment</option></select></div>
      <div><label for="n-target">Target completion</label><input id="n-target" type="date"></div>
      <div><button class="btn" type="submit">Create</button></div></form></div>
    <div class="tbl-wrap"><table class="t"><thead><tr><th>ID</th><th>Client</th><th>Type</th><th>Residency</th><th>Status</th><th>Owner</th></tr></thead>
    <tbody>${items.map(e => `<tr><td><a href="#/e/${esc(e.id)}">${esc(e.id)}</a></td><td>${esc(e.client)}</td><td>${esc(e.kind)}</td><td>${esc(e.residency)}</td><td>${esc(e.status)}</td><td>${esc(e.owner)}</td></tr>`).join("") || `<tr><td colspan="6" class="muted">No engagements yet.</td></tr>`}</tbody></table></div>`;
  $("#nf").onsubmit = run(async ev => { ev.preventDefault();
    const r = await api("/api/rma/engagements", { method: "POST", json: { client: $("#n-client").value, sector: $("#n-sector").value,
      template: $("#n-tmpl").value || undefined, residency: $("#n-res").value, kind: $("#n-kind").value, target: $("#n-target").value } });
    location.hash = `#/e/${r.id}`; });
}

/* ---------------------------------------------------------------- answering (consultant or respondent) */
function questionsHTML(qd, canAnswer) {
  const anchors = qd.anchors || {};
  return qd.groups.map(g => `<section class="card"><h2>${esc(g.title)}</h2>${g.questions.map(q => {
    const a = qd.answers[q.id] || {}, st = (qd.statuses[q.id] || {}).status || "";
    const pre = (qd.prefill || {})[q.id], changed = pre !== undefined && a.level !== undefined && pre !== a.level;
    if (g.section === "profile") return `<div class="q"><b>${esc(q.id)}</b> ${esc(q.text)} <span class="muted small">(profile - set by the consultant)</span></div>`;
    return `<div class="q" data-q="${esc(q.id)}"><div><b>${esc(q.id)}</b> ${esc(q.text)} ${st ? `<span class="pill ${esc(st)}">${esc(st)}</span>` : ""}${changed ? ` <span class="pill changed">changed from ${esc(pre ?? "N/A")}</span>` : ""}
      ${(qd.statuses[q.id] || {}).comment ? `<span class="warn small">${esc(qd.statuses[q.id].comment)}</span>` : ""}</div>
      <div class="lv" role="radiogroup" aria-label="${esc(q.text)}">${[0, 1, 2, 3, 4, 5].map(v => `<button type="button" role="radio" aria-checked="${a.level === v}" class="${a.level === v ? "sel" : ""}" data-v="${v}" ${canAnswer ? "" : "disabled"} title="${esc((q.anchors || anchors)[v] || "")}">${v}</button>`).join("")}
        ${q.na_allowed ? `<button type="button" role="radio" aria-checked="${!!a.na}" class="${a.na ? "sel" : ""}" data-v="na" ${canAnswer ? "" : "disabled"}>N/A</button>` : ""}</div>
      <label class="sr" for="r-${esc(q.id)}">Rationale</label><input id="r-${esc(q.id)}" data-rat placeholder="Rationale / evidence reference" value="${esc(a.rationale || "")}" ${canAnswer ? "" : "disabled"}>
      </div>`; }).join("")}</section>`).join("");
}
function bindAnswers(eid) {
  const QK = `rma.queue.${eid}`;
  const load = () => { try { return new Map(Object.entries(JSON.parse(localStorage.getItem(QK) || "{}"))); } catch { return new Map(); } };
  const keep = m => { try { m.size ? localStorage.setItem(QK, JSON.stringify(Object.fromEntries(m))) : localStorage.removeItem(QK); } catch { /* private mode */ } };
  const pending = load();                                                       // unsent answers survive a reload or a dropped line
  const flush = async () => {
    if (!pending.size) return;
    const items = [...pending.values()];
    try {
      await api(`/api/rma/engagements/${eid}/responses`, { method: "POST", json: { items } });
      items.forEach(i => pending.delete(i.qid)); keep(pending); toast(`Saved ${items.length}`);
    } catch (e) { keep(pending); toast(navigator.onLine ? String(e.message || e) : "Offline - answers kept and sent when you reconnect", true); }
  };
  addEventListener("online", flush);
  flush();
  $$(".q[data-q]").forEach(box => {
    const qid = box.dataset.q, rat = $("[data-rat]", box);
    const put = (lv, na) => { pending.set(qid, { qid, level: na ? null : lv, na, rationale: rat.value }); keep(pending); };
    $$(".lv button", box).forEach(b => b.onclick = () => { $$(".lv button", box).forEach(x => { x.classList.toggle("sel", x === b); x.setAttribute("aria-checked", x === b); });
      put(b.dataset.v === "na" ? null : +b.dataset.v, b.dataset.v === "na"); flush(); });
    rat.onblur = () => { const s = $(".lv .sel", box); if (s) { put(s.dataset.v === "na" ? null : +s.dataset.v, s.dataset.v === "na"); flush(); } };
  });
  clearInterval(bindAnswers.t); bindAnswers.t = setInterval(flush, 30000);                  // autosave every 30 s (FR-3.7.1)
}

/* ---------------------------------------------------------------- engagement detail */
const TABS = ["overview", "people", "answers", "review", "evidence", "overrides", "results", "exports", "audit"];
let tab_v = null;
async function detail(eid, tab) {
  tab_v = null;
  const d = await api(`/api/rma/engagements/${eid}`);
  const e = d.engagement, can = d.can;
  tab = TABS.includes(tab) ? tab : "overview";
  const tabs = `<div class="tabs" role="tablist">${TABS.filter(t => t !== "audit" || can.audit).map(t => `<button role="tab" aria-selected="${t === tab}" data-tab="${t}">${t}</button>`).join("")}</div>`;
  let body = "";
  if (tab === "overview") {
    const n = Object.keys(d.answers).length;
    const lv = d.live || {};
    body = `${lv.stale ? '<p class="warn">Live score is stale: the last recompute failed - showing the last good result.</p>' : ""}
      ${lv.version_outdated ? '<p class="warn">Inputs changed since the last version - compute a new version before exporting.</p>' : ""}
      <div class="kpi"><div><span class="muted">Live posture</span><b>${lv.posture ?? "–"}</b>${lv.provisional ? '<span class="warn small">provisional</span>' : ""}</div><div><span class="muted">Answers</span><b>${n}</b></div><div><span class="muted">Versions</span><b>${d.versions.length}</b></div>
      <div><span class="muted">Evidence</span><b>${d.evidence.length}</b></div><div><span class="muted">Overrides</span><b>${d.overrides.filter(o => o.active).length}</b></div></div>
      <div class="card"><b>Scope</b> tiers ${esc((d.scope.tiers || []).join(", "))} · domains ${esc((d.scope.domains || ["core"]).join(", "))} · template ${esc(d.scope.template || "-")} · scope version ${esc(d.scope.version)}
      <p class="muted small">Residency ${esc(e.residency)} (fixed) · confidentiality ${esc(e.confidentiality)} · retention until ${esc(new Date(e.retention_until * 1000).toISOString().slice(0, 10))} ${e.legal_hold ? '<span class="warn">legal hold</span>' : ""}</p>
      ${can.edit_scope ? `<p><button class="btn btn-sm" id="reassess">Start re-assessment (pre-filled)</button></p>` : ""}</div>
      ${can.edit_scope ? await profileForm(d.profile) : ""}
      <div class="card"><b>Respondent progress</b>${d.progress.map(p => `<div>${esc(p.email)} · ${esc(p.sections.join(", "))} · ${p.answered}/${p.total}<div class="bar"><i data-w="${p.total ? Math.round(100 * p.answered / p.total) : 0}"></i></div></div>`).join("") || '<p class="muted">No respondents assigned.</p>'}</div>`;
  } else if (tab === "people") {
    body = `<div class="card"><h2>Assign people</h2><form id="mf" class="grid2"><div><label for="m-email">Email</label><input id="m-email" type="email" required></div>
      <div><label for="m-role">Role</label><select id="m-role">${["respondent", "reviewer", "executive", "client_admin", "consultant"].map(r => `<option>${r}</option>`).join("")}</select></div>
      <div><label for="m-sec">Sections (respondents, comma separated, e.g. domain:A, foundation:policy, ai:governance)</label><input id="m-sec"></div>
      <div><button class="btn" type="submit">Assign and create link</button></div></form><p id="m-link" class="small"></p></div>
      <div class="tbl-wrap"><table class="t"><thead><tr><th>Email</th><th>Role</th><th>Sections</th><th></th></tr></thead><tbody>${d.members.map(m => `<tr><td>${esc(m.email)}</td><td>${esc(m.role)}</td><td>${esc(m.sections.join(", "))}</td>
      <td>${m.role !== "lead" ? `<button class="btn btn-sm btn-ghost" data-rm="${esc(m.email)}|${esc(m.role)}">Revoke</button>` : ""}</td></tr>`).join("")}</tbody></table></div>`;
  } else if (tab === "answers") {
    const qd = await api(`/api/rma/engagements/${eid}/questions`);
    body = questionsHTML(qd, can.respond) + `<p><button class="btn" id="submit">Submit for review</button></p>`;
  } else if (tab === "review") {
    const rows = Object.entries(d.answers).map(([q, a]) => ({ q, a, s: (d.statuses[q] || {}).status || "draft" }));
    body = `<div class="tbl-wrap"><table class="t"><thead><tr><th>Question</th><th>Level</th><th>Rationale</th><th>By</th><th>Status</th><th></th></tr></thead><tbody>
      ${rows.map(r => `<tr><td>${esc(r.q)}</td><td>${r.a.na ? "N/A" : esc(r.a.level)}</td><td>${esc(r.a.rationale)}</td><td>${esc(r.a.by)}</td><td><span class="pill ${esc(r.s)}">${esc(r.s)}</span></td>
      <td>${can.review ? `<button class="btn btn-sm" data-rv="${esc(r.q)}|approve">Approve</button> <button class="btn btn-sm btn-ghost" data-rv="${esc(r.q)}|reject">Reject</button> <button class="btn btn-sm btn-ghost" data-rv="${esc(r.q)}|clarify">Clarify</button>` : ""}</td></tr>`).join("")}</tbody></table></div>`;
  } else if (tab === "evidence") {
    body = `<div class="card"><form id="ef" class="grid2"><div><label for="e-q">Question</label><input id="e-q" placeholder="A.1" required></div>
      <div><label for="e-f">File (PDF, DOCX, XLSX, PNG, JPG, max 25 MB)</label><input id="e-f" type="file" accept=".pdf,.docx,.xlsx,.png,.jpg,.jpeg" required></div>
      <div><button class="btn" type="submit">Upload</button></div></form></div>
      <div class="tbl-wrap"><table class="t"><thead><tr><th>ID</th><th>Question</th><th>File</th><th>Scan</th><th>Review</th><th></th></tr></thead><tbody>
      ${d.evidence.map(x => `<tr><td>${esc(x.id)}</td><td>${esc(x.qid)}</td><td>${esc(x.name)}</td><td><span class="pill ${esc(x.scan)}" title="${esc(x.scan_detail)}">${esc(x.scan)}</span></td><td><span class="pill ${esc(x.review)}">${esc(x.review)}</span></td>
      <td>${["accepted", "insufficient"].map(s => `<button class="btn btn-sm btn-ghost" data-ev="${esc(x.id)}|${s}">${s}</button>`).join(" ")}</td></tr>`).join("")}</tbody></table></div>`;
  } else if (tab === "overrides") {
    body = `<div class="card"><form id="of" class="grid2"><div><label for="o-kind">Kind</label><select id="o-kind">${["answer", "domain_score", "weight", "target", "phase", "module", "branching"].map(k => `<option>${k}</option>`).join("")}</select></div>
      <div><label for="o-key">Key (question, domain or gap id)</label><input id="o-key" required></div><div><label for="o-val">Value (JSON)</label><input id="o-val" required></div>
      <div><label for="o-rat">Rationale (at least 20 characters, shown on every artefact)</label><input id="o-rat" minlength="20" required></div><div><button class="btn" type="submit">Add override</button></div></form></div>
      <div class="tbl-wrap"><table class="t"><thead><tr><th>Kind</th><th>Key</th><th>Value</th><th>Rationale</th><th>By</th><th>Active</th></tr></thead><tbody>
      ${d.overrides.map(o => `<tr><td>${esc(o.kind)}</td><td>${esc(o.key)}</td><td>${esc(JSON.stringify(o.value))}</td><td>${esc(o.rationale)}</td><td>${esc(o.by)}</td><td>${o.active ? "yes" : "no"}</td></tr>`).join("")}</tbody></table></div>`;
  } else if (tab === "results") {
    const v = d.versions.length ? await api(`/api/rma/engagements/${eid}/versions/0`) : null;
    body = `${can.compute ? `<p><button class="btn" id="compute">Compute new version</button></p>` : ""}${v ? resultsHTML(v) + '<h2>Dashboard</h2><div id="dash"></div>' : '<p class="muted">No version computed yet.</p>'}`;
    tab_v = v;
  } else if (tab === "exports") {
    body = `<div class="card">${["gaps.xlsx", "gaps.csv", "gaps.json", "roadmap.xlsx", "roadmap.xml", "gantt.pdf", "report.docx", "report.pdf"].map(f => `<button class="btn btn-sm" data-exp="${f}">${f}</button>`).join(" ")}
      <p class="muted small">Exports use the latest version; every export is audit-logged.</p></div>`;
  } else if (tab === "audit") {
    const a = await api(`/api/rma/engagements/${eid}/audit`);
    body = `<div class="tbl-wrap"><table class="t"><thead><tr><th>When</th><th>Actor</th><th>Action</th><th>Object</th><th>Hash</th></tr></thead><tbody>
      ${a.items.map(x => `<tr><td>${esc(x.at)}</td><td>${esc(x.actor)}</td><td>${esc(x.action)}</td><td>${esc(x.object)}</td><td class="small">${esc(x.hash.slice(0, 12))}</td></tr>`).join("")}</tbody></table></div>`;
  }
  app.innerHTML = `<p><a href="#/">← Engagements</a></p><h1>${esc(e.client)} <span class="muted">${esc(e.id)}</span></h1>${tabs}${body}`;
  $$("[data-tab]").forEach(b => b.onclick = () => { location.hash = `#/e/${eid}/${b.dataset.tab}`; });
  $$("[data-w]").forEach(i => { i.style.width = i.dataset.w + "%"; });             // CSSOM, allowed by the CSP
  if (tab === "answers") { bindAnswers(eid); const s = $("#submit"); if (s) s.onclick = run(async () => { const r = await api(`/api/rma/engagements/${eid}/submit`, { method: "POST", json: {} }); toast(`Submitted ${r.submitted}`); }); }
  const mf = $("#mf"); if (mf) mf.onsubmit = run(async ev => { ev.preventDefault();
    const r = await api(`/api/rma/engagements/${eid}/members`, { method: "POST", json: { email: $("#m-email").value, role: $("#m-role").value,
      sections: $("#m-sec").value.split(",").map(x => x.trim()).filter(Boolean) } });
    $("#m-link").innerHTML = r.link ? `Send this link (valid ${r.expires_hours} h, shown once): <code>${esc(location.origin + r.link)}</code>` : "Assigned."; });
  $$("[data-rm]").forEach(b => b.onclick = run(async () => { const [em, ro] = b.dataset.rm.split("|");
    await api(`/api/rma/engagements/${eid}/members?email=${encodeURIComponent(em)}&role=${encodeURIComponent(ro)}`, { method: "DELETE" }); detail(eid, tab); }));
  $$("[data-rv]").forEach(b => b.onclick = run(async () => { const [q, dec] = b.dataset.rv.split("|");
    const comment = dec === "approve" ? "" : (prompt("Comment for the respondent") || "");
    await api(`/api/rma/engagements/${eid}/review`, { method: "POST", json: { qid: q, decision: dec, comment } }); detail(eid, tab); }));
  const ef = $("#ef"); if (ef) ef.onsubmit = run(async ev => { ev.preventDefault(); const fd = new FormData(); fd.append("qid", $("#e-q").value); fd.append("file", $("#e-f").files[0]);
    const r = await api(`/api/rma/engagements/${eid}/evidence`, { method: "POST", body: fd }); toast(`Uploaded (${r.scan})`); detail(eid, tab); });
  $$("[data-ev]").forEach(b => b.onclick = run(async () => { const [id, st] = b.dataset.ev.split("|");
    await api(`/api/rma/engagements/${eid}/evidence/${id}/review`, { method: "POST", json: { state: st } }); detail(eid, tab); }));
  const of = $("#of"); if (of) of.onsubmit = run(async ev => { ev.preventDefault(); let val; try { val = JSON.parse($("#o-val").value); } catch { val = $("#o-val").value; }
    await api(`/api/rma/engagements/${eid}/overrides`, { method: "POST", json: { kind: $("#o-kind").value, key: $("#o-key").value, value: val, rationale: $("#o-rat").value } }); detail(eid, tab); });
  if (tab === "results" && tab_v) bindDashboard(tab_v, $("#dash"));
  const cp = $("#compute"); if (cp) cp.onclick = run(async () => { const r = await api(`/api/rma/engagements/${eid}/compute`, { method: "POST" }); toast(`Version ${r.version}`); detail(eid, tab); });
  const pfm = $("#pf"); if (pfm) pfm.onsubmit = run(async ev => { ev.preventDefault();
    const out = {};
    $$("[data-pq]", pfm).forEach(el => { const k = el.dataset.pq;
      if (el.multiple) { const v = [...el.selectedOptions].map(o => o.value); if (v.length) out[k] = v; }
      else if (el.value !== "") out[k] = el.type === "number" ? +el.value : el.value; });
    await api(`/api/rma/engagements/${eid}/profile`, { method: "PUT", json: out }); toast("Profile saved"); });
  const ra = $("#reassess"); if (ra) ra.onclick = run(async () => { const r = await api(`/api/rma/engagements/${eid}/reassess`, { method: "POST" }); location.hash = `#/e/${r.id}`; });
  $$("[data-exp]").forEach(b => b.onclick = run(async () => { const blob = await api(`/api/rma/engagements/${eid}/export/${b.dataset.exp}`);
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = `${eid}-${b.dataset.exp}`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); }));
}

let BANK = null;
async function profileForm(cur) {
  if (!BANK) BANK = await api(`/api/rma/bank`);
  return `<div class="card"><h2>Organisation profile (Tier 0)</h2><form id="pf" class="grid2">${BANK.tier0.map(q => {
    const id = `p-${q.id.replace(".", "-")}`, v = cur[q.id];
    let ctl;
    if (q.type === "number") ctl = `<input id="${id}" data-pq="${esc(q.id)}" type="number" min="0" value="${esc(v ?? "")}">`;
    else if (q.type === "text") ctl = `<input id="${id}" data-pq="${esc(q.id)}" value="${esc(v ?? "")}">`;
    else ctl = `<select id="${id}" data-pq="${esc(q.id)}" ${q.type === "multi" ? "multiple size=\"4\"" : ""}>${q.type === "multi" ? "" : '<option value="">-</option>'}${(q.options || []).map(o =>
      `<option ${(Array.isArray(v) ? v.includes(o) : v === o) ? "selected" : ""}>${esc(o)}</option>`).join("")}</select>`;
    return `<div><label for="${id}">${esc(q.id)} ${esc(q.text)}${q.required ? " *" : ""}</label>${ctl}</div>`; }).join("")}
    <div><button class="btn" type="submit">Save profile</button></div></form></div>`;
}

/* executive dashboard (FR-3.13.4): gauge, radar, heatmap, phase distribution, filters, drill-down - stored version only */
function gauge(score) {
  const v = Math.max(0, Math.min(5, score || 0)), a = Math.PI * (1 - v / 5), x = 100 + 80 * Math.cos(a), y = 100 - 80 * Math.sin(a);
  return `<svg viewBox="0 0 200 120" class="gauge" role="img" aria-label="Posture ${score ?? "n/a"} of 5"><path d="M20 100 A80 80 0 0 1 180 100" class="g-bg"/>
    <path d="M20 100 A80 80 0 0 1 ${x.toFixed(1)} ${y.toFixed(1)}" class="g-fg"/><text x="100" y="95" text-anchor="middle" class="g-t">${score ?? "–"}</text><text x="100" y="114" text-anchor="middle" class="g-s">of 5</text></svg>`;
}
function radar(all) {
  const doms = Object.fromEntries(Object.entries(all).filter(([, d]) => d.score != null));     // unanswered domains are not plotted as 0
  const ks = Object.keys(doms), n = ks.length;
  const skipped = Object.keys(all).filter(k => !(k in doms));
  if (n < 3) return `<p class="muted small">Radar needs at least 3 answered domains.</p>${Object.entries(doms).map(([k, d]) => `<div>${esc(k)} ${esc(d.name)}: ${d.score} / target ${d.target}</div>`).join("")}`;
  const pt = (i, r) => { const a = -Math.PI / 2 + 2 * Math.PI * i / n; return [150 + r * Math.cos(a), 150 + r * Math.sin(a)]; };
  const poly = f => ks.map((k, i) => pt(i, 110 * Math.max(0, f(doms[k])) / 5).map(z => z.toFixed(1)).join(",")).join(" ");
  return `<svg viewBox="0 0 300 300" class="radar" role="img" aria-label="Domain scores against targets">
    ${[1, 2, 3, 4, 5].map(l => `<polygon class="r-grid" points="${ks.map((k, i) => pt(i, 22 * l).map(z => z.toFixed(1)).join(",")).join(" ")}"/>`).join("")}
    <polygon class="r-tgt" points="${poly(d => d.target)}"/><polygon class="r-cur" points="${poly(d => d.score ?? 0)}"/>
    ${ks.map((k, i) => { const [x, y] = pt(i, 128); return `<text x="${x.toFixed(1)}" y="${y.toFixed(1)}" text-anchor="middle" class="r-l">${esc(k)}</text>`; }).join("")}</svg>
    ${skipped.length ? `<p class="muted small">Not answered yet: ${esc(skipped.join(", "))}</p>` : ""}`;
}
function dashboardHTML(v, f = {}) {
  const r = v.result, s = r.scores;
  const gaps = r.gaps.filter(g => (!f.domain || g.domain === f.domain) && (!f.phase || String(g.phase) === f.phase));
  const doms = Object.keys(s.domains);
  const heat = doms.map(d => { const row = [1, 2, 3, 4].map(p => r.gaps.filter(g => g.domain === d && g.phase === p).length);
    return `<tr><th scope="row">${esc(d)}</th>${row.map((n, i) => `<td class="hm h${Math.min(n, 4)}" data-drill="${esc(d)}|${i + 1}" tabindex="0" aria-label="${esc(d)} phase ${i + 1}: ${n} gaps">${n || ""}</td>`).join("")}</tr>`; }).join("");
  const dist = [1, 2, 3, 4].map(p => r.phase_distribution[String(p)] || 0), mx = Math.max(1, ...dist);
  return `<div class="dash"><div class="card">${gauge(s.posture.score)}${s.posture.provisional ? '<p class="warn small">Provisional: fewer than 80% of questions answered</p>' : ""}</div>
    <div class="card"><b>Domains vs target</b>${radar(s.domains)}<p class="small muted">Filled: current · outline: target</p></div>
    <div class="card"><b>Gaps by domain and phase</b><div class="tbl-wrap"><table class="t heat"><thead><tr><th></th><th>P1</th><th>P2</th><th>P3</th><th>P4</th></tr></thead><tbody>${heat}</tbody></table></div></div>
    <div class="card"><b>Phase distribution</b>${dist.map((n, i) => `<div class="pd"><span>Phase ${i + 1}</span><div class="bar"><i data-w="${Math.round(100 * n / mx)}"></i></div><b>${n}</b></div>`).join("")}</div></div>
    <div class="card"><form id="df" class="grid2"><div><label for="f-dom">Domain</label><select id="f-dom"><option value="">all</option>${doms.map(d => `<option ${f.domain === d ? "selected" : ""}>${esc(d)}</option>`).join("")}</select></div>
      <div><label for="f-ph">Phase</label><select id="f-ph"><option value="">all</option>${[1, 2, 3, 4].map(p => `<option ${f.phase === String(p) ? "selected" : ""}>${p}</option>`).join("")}</select></div></form>
      <div class="tbl-wrap"><table class="t"><thead><tr><th>Gap</th><th>Control</th><th>Now → target</th><th>Severity</th><th>Phase</th><th>Modules</th></tr></thead><tbody>
      ${gaps.slice(0, 50).map(g => `<tr><td>${esc(g.id)}</td><td>${esc(g.control)}<div class="small muted">${esc(g.phase_rationale)}</div></td><td>${g.current} → ${g.target}</td><td><span class="pill ${esc(g.severity)}">${esc(g.severity)}</span></td><td>${g.phase}</td><td>${esc(g.modules.join(", ") || "bespoke")}</td></tr>`).join("")}</tbody></table></div></div>`;
}
function bindDashboard(v, host) {
  const draw = f => { host.innerHTML = dashboardHTML(v, f); $$("[data-w]", host).forEach(i => { i.style.width = i.dataset.w + "%"; });
    const fd = $("#f-dom", host), fp = $("#f-ph", host);
    const go = () => draw({ domain: fd.value, phase: fp.value }); fd.onchange = go; fp.onchange = go;
    $$("[data-drill]", host).forEach(td => { const h = () => { const [d, p] = td.dataset.drill.split("|"); draw({ domain: d, phase: p }); };
      td.onclick = h; td.onkeydown = e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); h(); } }; }); };
  draw({});
}

function resultsHTML(v) {
  const r = v.result, s = r.scores, gid = Object.fromEntries(r.gaps.map(g => [g.id, g]));
  const j = r.journey || {};
  return `<div class="kpi"><div><span class="muted">Posture</span><b>${s.posture.score ?? "–"}</b>${s.posture.provisional ? '<span class="warn small">provisional</span>' : ""}</div>
    <div><span class="muted">Gaps</span><b>${r.gaps.length}</b></div><div><span class="muted">AI journey</span><b>S${esc(j.stage)}</b><span class="small">${esc(j.track_name || "")}</span></div>
    <div><span class="muted">Version</span><b>v${v.n}</b><span class="small muted">${esc(v.created)}</span></div></div>
    ${r.warnings.filter(w => !w.dismissed).length ? `<div class="card"><b>Validation warnings</b>${r.warnings.filter(w => !w.dismissed).slice(0, 20).map(w => `<div class="warn small">${esc(w.id)} ${esc(w.question || "")}: ${esc(w.message)}</div>`).join("")}</div>` : ""}
    <div class="card"><b>Domains</b><div class="tbl-wrap"><table class="t"><thead><tr><th>Domain</th><th>Score</th><th>Target</th><th>Weight</th></tr></thead><tbody>
    ${Object.entries(s.domains).map(([k, d]) => `<tr><td>${esc(k)} ${esc(d.name)}</td><td>${d.score ?? "–"}</td><td>${d.target}</td><td>${d.weight}</td></tr>`).join("")}</tbody></table></div></div>
    <div class="card"><b>Top 10 gaps</b><div class="tbl-wrap"><table class="t"><thead><tr><th>Gap</th><th>Control</th><th>Now → target</th><th>Severity</th><th>Phase</th><th>Modules</th><th>Why</th></tr></thead><tbody>
    ${r.top10.map(id => { const g = gid[id]; return `<tr><td>${esc(id)}</td><td>${esc(g.control)}</td><td>${g.current} → ${g.target}</td><td><span class="pill ${esc(g.severity)}">${esc(g.severity)}</span></td><td>${g.phase}</td><td>${esc(g.modules.join(", ") || "bespoke")}</td><td class="small">${esc(g.phase_rationale)}</td></tr>`; }).join("")}</tbody></table></div></div>
    ${r.overrides.length ? `<div class="card"><b>Overrides on this version</b>${r.overrides.map(o => `<div class="small">${esc(o.kind)} ${esc(o.key)} = ${esc(JSON.stringify(o.value))} - ${esc(o.rationale)} (${esc(o.by)})</div>`).join("")}</div>` : ""}`;
}

/* ---------------------------------------------------------------- respondent / executive via magic link */
async function linkPage(me) {
  if (me.link_role === "executive") {
    const v = await api(`/api/rma/engagements/${me.eid}/versions/0`).catch(() => null);
    app.innerHTML = `<h1>Risk maturity report</h1>${v ? `<p class="muted">Version ${v.n} · ${esc(v.created)}</p><div id="dash"></div>` : '<p class="muted">The report is not ready yet.</p>'}`;
    if (v) bindDashboard(v, $("#dash")); return;
  }
  const qd = await api(`/api/rma/engagements/${me.eid}/questions`);
  const total = qd.groups.reduce((n, g) => n + (g.section === "profile" ? 0 : g.questions.length), 0);
  app.innerHTML = `<h1>Your questions</h1><p class="muted">Answers save automatically. Scale: 0 = not in place ... 5 = optimised. Choose N/A only if it does not apply.</p>
    <p>${Object.keys(qd.answers).length} of ${total} answered</p>${questionsHTML(qd, true)}<p><button class="btn" id="submit">Submit my answers</button></p>`;
  bindAnswers(me.eid);
  $("#submit").onclick = run(async () => { const r = await api(`/api/rma/engagements/${me.eid}/submit`, { method: "POST", json: {} }); toast(`Submitted ${r.submitted}`); });
}

/* ---------------------------------------------------------------- router */
const route = run(async () => {
  let me = null;
  try { me = await api("/api/rma/me"); } catch { me = null; }
  nav(me);
  if (!me) { ss.set("rma.session", null); return login(); }
  if (me.kind === "link") return linkPage(me);
  const m = location.hash.match(/^#\/e\/([\w-]+)(?:\/(\w+))?/);
  return m ? detail(m[1], m[2]) : list();
});
addEventListener("hashchange", route);
route();
})();
