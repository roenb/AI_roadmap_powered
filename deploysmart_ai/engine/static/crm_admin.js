/* DeploySmart admin: CRM connectors, outbox, reps & routing (rep calendars), journey preview, erasure.
   Rendered below the assessments table by admin() in app.js. English only, like the rest of the admin console. */
(() => {
"use strict";
const DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"];
const ZONES = ["Europe/Berlin", "Europe/Vienna", "Europe/Zurich", "Europe/London", "Europe/Paris", "Europe/Madrid", "Europe/Amsterdam",
  "Asia/Dubai", "Asia/Riyadh", "Asia/Qatar", "Asia/Ho_Chi_Minh", "Asia/Shanghai", "Asia/Singapore", "America/New_York", "America/Chicago",
  "America/Los_Angeles", "UTC"];

async function render(root, H) {
  const { $, $$, esc, api, toast } = window.DS;
  root.innerHTML = `<div class="card crm-admin" style="margin-top:18px" id="crm-status"><div class="kicker">CRM & bookings</div><div class="muted">Loading…</div></div>
    <div class="card crm-admin" style="margin-top:18px" id="crm-routing"><div class="kicker">Reps & routing</div><div class="muted">Loading…</div></div>
    <div class="card crm-admin" style="margin-top:18px" id="crm-journey"></div>
    <div class="card crm-admin" style="margin-top:18px" id="crm-erase"></div>`;

  // ── status
  let st;
  try { st = await api("/api/admin/crm", H); } catch (e) { $("#crm-status").innerHTML += `<p>${esc(e.message)}</p>`; return; }
  const dot = ok => `<span class="dotok ${ok ? "ok" : ""}"></span>`;
  const jobs = st.outbox.jobs || [];
  $("#crm-status").innerHTML = `<div class="kicker">CRM & bookings</div>
    <p>Connectors: <b>${esc(st.connectors.join(", ") || "none (DS_CRM is empty)")}</b> · booking: <b>${esc(st.booking)}</b> · evidence: <b>${esc(st.evidence)}</b></p>
    ${(st.health || []).map(h => `<div class="crm-row">${dot(h.ok)}<b>${esc(h.name)}</b> <span class="muted">${esc(typeof h.detail === "string" ? h.detail : h.ok ? "connected" : "")}</span>
      ${h.name === "bridge" && h.ok && h.detail ? `<div class="muted" style="font-size:13px">routing v${esc(h.detail.routing?.version)} · ${esc(h.detail.routing?.active)} active rep(s) · journey runs ${esc(JSON.stringify(h.detail.journeys?.runs || {}))} · bookings ${esc(JSON.stringify(h.detail.bookings || {}))}${h.detail.contract?.file ? ` · CRM contract ${Object.keys(h.detail.contract.missing || {}).length ? "<b style='color:var(--red)'>missing fields</b>" : "OK"} (SuiteCRM ${esc(h.detail.contract.suitecrm)}, schema v${esc(h.detail.contract.schema_version)})` : ""}</div>` : ""}</div>`).join("")}
    ${st.origins ? `<p class="muted" style="margin-top:10px">Evidence delivery: ${Object.entries(st.origins).map(([k, o]) => `<b>${esc(k)}</b> ${esc(o.mode)}${o.reachable === true ? " (reachable → link)" : o.reachable === false ? " (not reachable → attach)" : ""}`).join(" · ")}</p>` : ""}
    <div class="kicker" style="margin-top:14px">Outbox ${esc(JSON.stringify(st.outbox.stats))}</div>
    <table class="t"><thead><tr><th>Updated</th><th>Connector</th><th>Job</th><th>Assessment</th><th>Status</th><th>Tries</th><th>Last error</th><th></th></tr></thead><tbody>
    ${jobs.map(j => `<tr><td>${esc(new Date(j.updated * 1000).toLocaleString())}</td><td>${esc(j.connector)}</td><td>${esc(j.op)}</td><td><code>${esc(j.ref)}</code></td>
      <td><span class="badge ${j.status === "done" ? "done" : j.status === "dead" ? "failed" : "queued"}">${esc(j.status)}</span></td><td>${esc(j.attempts)}</td>
      <td class="muted" style="max-width:280px">${esc((j.last_error || "").slice(0, 160))}</td>
      <td>${j.status !== "done" ? `<button class="btn btn-sm btn-ghost" data-retry="${j.id}">Retry now</button>` : ""}</td></tr>`).join("") || `<tr><td colspan="8" class="muted">No CRM jobs yet.</td></tr>`}
    </tbody></table>`;
  $$("[data-retry]").forEach(b => b.onclick = async () => { await api(`/api/admin/crm/outbox/${b.dataset.retry}/retry`, { method: "POST", ...H }); toast("Queued"); setTimeout(() => render(root, H), 1200); });

  // ── routing editor
  const loadRouting = async () => {
    let R;
    try { R = await api("/api/admin/routing", H); } catch (e) { $("#crm-routing").innerHTML = `<div class="kicker">Reps & routing</div><p class="muted">${esc(e.message)}</p>`; return; }
    const doc = JSON.parse(JSON.stringify(R.routing));
    const users = R.users || [];
    const hoursText = h => (h || []).map(p => `${p[0]}-${p[1]}`).join(", ");
    const repCard = (r, i) => `<fieldset class="rep" data-i="${i}"><legend>${esc(r.display_name || "New rep")}</legend>
      <div class="grid2">
        <label>Key <input data-f="id" value="${esc(r.id)}" maxlength="64" placeholder="anna"></label>
        <label>${R.source === "bridge" ? "SuiteCRM user" : "CRM owner / user id"} ${users.length ? `<select data-f="crm_user_id"><option value="">Choose…</option>${users.map(u => `<option value="${esc(u.id)}" ${u.id === r.crm_user_id ? "selected" : ""}>${esc(u.name)}${u.title ? " – " + esc(u.title) : ""}</option>`).join("")}</select>` : `<input data-f="crm_user_id" value="${esc(r.crm_user_id || "")}">`}</label>
        <label>Display name (shown to the customer) <input data-f="display_name" value="${esc(r.display_name || "")}" maxlength="60"></label>
        <label>Calendar e-mail (Google / Microsoft 365) <input data-f="email" type="email" dir="ltr" value="${esc(r.email || "")}"></label>
        <label>Time zone <input data-f="timezone" list="tzs" value="${esc(r.timezone || "Europe/Berlin")}"></label>
        <label>Priority (lower first) / max calls a day <span style="display:flex;gap:8px"><input data-f="priority" type="number" min="0" max="1000" value="${esc(r.priority ?? 100)}"><input data-f="max_per_day" type="number" min="0" max="50" value="${esc(r.max_per_day ?? doc.defaults.max_per_day)}"></span></label>
      </div>
      <div class="kicker" style="margin-top:8px">Working hours (local time, e.g. 09:00-12:00, 13:00-17:00)</div>
      <div class="days">${DAYS.map(d => `<label>${d}<input data-day="${d}" value="${esc(hoursText((r.hours || {})[d]))}" placeholder="—"></label>`).join("")}</div>
      <label>Holidays (YYYY-MM-DD, comma separated) <input data-f="holidays" value="${esc((r.holidays || []).join(", "))}"></label>
      <div class="kicker" style="margin-top:8px">Topics (assessments)</div>
      <div class="chk">${["*", ...R.topics].map(t => `<label><input type="checkbox" data-topic="${esc(t)}" ${(r.topics || ["*"]).includes(t) ? "checked" : ""}> ${t === "*" ? "all" : esc(t)}</label>`).join("")}</div>
      <div class="kicker">Languages</div>
      <div class="chk">${["*", ...R.languages].map(t => `<label><input type="checkbox" data-lang="${esc(t)}" ${(r.languages || ["*"]).includes(t) ? "checked" : ""}> ${t === "*" ? "all" : esc(t)}</label>`).join("")}</div>
      <div class="kicker">Busy time from</div>
      <div class="chk">${R.sources.map(t => `<label><input type="checkbox" data-src="${esc(t)}" ${(r.sources || [R.sources[0]]).includes(t) ? "checked" : ""}> ${esc(t)}</label>`).join("")}
        <label style="margin-left:auto"><input type="checkbox" data-f="active" ${r.active !== false ? "checked" : ""}> bookable</label>
        <button type="button" class="btn btn-sm btn-ghost" data-del="${i}">Remove</button></div>
    </fieldset>`;
    const box = $("#crm-routing");
    const draw = () => {
      box.innerHTML = `<div class="kicker">Reps & routing <span class="muted">(${R.source === "bridge" ? "stored in the SmartTasks bridge; calendars read there" : "stored in DeploySmart"} · version ${R.version})</span></div>
        <p class="muted">Customers choose a time; the system picks a free rep for the assessment and language, with the fewest calls that day. A rep whose calendar cannot be read is not offered.</p>
        <datalist id="tzs">${ZONES.map(z => `<option value="${z}">`).join("")}</datalist>
        <div class="grid3">${Object.entries(doc.defaults).map(([k, v]) => `<label>${esc(k.replace(/_/g, " "))} <input type="number" data-def="${esc(k)}" value="${esc(v)}"></label>`).join("")}</div>
        ${doc.reps.map(repCard).join("") || `<p class="muted">No reps yet.</p>`}
        <div class="navrow"><button class="btn btn-ghost" id="rep-add">Add rep</button><button class="btn" id="rep-save">Save routing</button></div>`;
      $("#rep-add").onclick = () => { collect(); doc.reps.push({ id: "", crm_user_id: "", display_name: "", email: "", timezone: "Europe/Berlin",
        hours: { mon: [["09:00", "17:00"]], tue: [["09:00", "17:00"]], wed: [["09:00", "17:00"]], thu: [["09:00", "17:00"]], fri: [["09:00", "15:00"]] },
        topics: ["*"], languages: ["*"], sources: [R.sources[0]], active: true, priority: 100 }); draw(); };
      $$("[data-del]", box).forEach(b => b.onclick = () => { collect(); doc.reps.splice(+b.dataset.del, 1); draw(); });
      $("#rep-save").onclick = async () => {
        collect();
        try { const r = await api("/api/admin/routing", { method: "PUT", ...H, headers: { ...H.headers, "Content-Type": "application/json" },
            body: JSON.stringify({ routing: doc, base_version: R.version }) }); toast(`Saved · version ${r.version}`); loadRouting(); }
        catch (e) { toast(e.message, 7000); if (/changed meanwhile|stale/.test(e.message)) loadRouting(); }
      };
    };
    const collect = () => {
      $$("[data-def]", box).forEach(i => doc.defaults[i.dataset.def] = parseInt(i.value, 10) || 0);
      $$("fieldset.rep", box).forEach(fs => {
        const r = doc.reps[+fs.dataset.i];
        $$("[data-f]", fs).forEach(i => {
          const f = i.dataset.f;
          if (f === "active") r.active = i.checked;
          else if (f === "priority" || f === "max_per_day") r[f] = parseInt(i.value, 10) || 0;
          else if (f === "holidays") r.holidays = i.value.split(",").map(x => x.trim()).filter(Boolean);
          else r[f] = i.value.trim();
        });
        r.hours = {};
        $$("[data-day]", fs).forEach(i => { const spans = i.value.split(",").map(x => x.trim()).filter(Boolean).map(x => x.split("-").map(y => y.trim()));
          if (spans.length) r.hours[i.dataset.day] = spans; });
        const pick = attr => { const all = $$(`[${attr}]`, fs).filter(i => i.checked).map(i => i.getAttribute(attr)); return all.includes("*") ? ["*"] : all; };
        r.topics = pick("data-topic"); r.languages = pick("data-lang");
        r.sources = $$("[data-src]", fs).filter(i => i.checked).map(i => i.dataset.src);
        if (!r.email) delete r.email;
      });
    };
    draw();
  };
  loadRouting();

  // ── journey preview (bridge)
  if (st.connectors.includes("bridge")) {
    $("#crm-journey").innerHTML = `<div class="kicker">Journey preview (nothing is written)</div>
      <div class="grid3"><label>Journey <select id="jr"><option>assessment_follow_up</option><option>booking</option><option>booking_cancelled</option><option>insight_matched</option></select></label>
      <label>Assessment <input id="jr-a" value="governance"></label><label>Language <input id="jr-l" value="en"></label>
      <label>Company <input id="jr-c" value="Example GmbH"></label><label>Score <input id="jr-s" type="number" value="32"></label><label>Level <input id="jr-v" value="Developing"></label></div>
      <label>Top gaps (comma separated) <input id="jr-g" value="Risk register, AI literacy training"></label>
      <div class="navrow"><span></span><button class="btn btn-ghost" id="jr-go">Preview</button></div><div id="jr-out"></div>`;
    $("#jr-go").onclick = async () => {
      try {
        const r = await api("/api/admin/journeys/dry-run", { method: "POST", ...H, headers: { ...H.headers, "Content-Type": "application/json" }, body: JSON.stringify({
          journey: $("#jr").value, ctx: { assessment: $("#jr-a").value, assessment_title: $("#jr-a").value, lang: $("#jr-l").value, company: $("#jr-c").value,
            score: parseFloat($("#jr-s").value), level: $("#jr-v").value, gaps: $("#jr-g").value.split(",").map(x => x.trim()).filter(Boolean), topics: [] } }) });
        $("#jr-out").innerHTML = `<table class="t"><thead><tr><th>Step</th><th>Action</th><th>Would</th><th>Detail</th></tr></thead><tbody>${r.steps.map(x =>
          `<tr><td>${esc(x.step)}</td><td>${esc(x.action)}</td><td>${esc(x.status)}</td><td class="muted" style="white-space:pre-wrap">${esc(x.title ? x.title + "\n" + x.body : x.why || x.reason || x.stage || (x.suggestions ? `${x.suggestions.length} suggestion(s)` : ""))}</td></tr>`).join("")}</tbody></table>`;
      } catch (e) { toast(e.message, 6000); }
    };
  }

  // ── erasure
  $("#crm-erase").innerHTML = `<div class="kicker">Erase a person (GDPR)</div>
    <p class="muted">Deletes their assessments, reports and uploads here, and queues erasure in every connected CRM (shown in the outbox).</p>
    <div style="display:flex;gap:10px"><input id="er-mail" type="email" dir="ltr" placeholder="person@example.com"><button class="btn btn-ghost" id="er-go">Erase</button></div>`;
  $("#er-go").onclick = async () => {
    const email = $("#er-mail").value.trim();
    if (!email || !confirm(`Erase everything about ${email}? This cannot be undone.`)) return;
    try { const r = await api("/api/admin/erase", { method: "POST", ...H, headers: { ...H.headers, "Content-Type": "application/json" }, body: JSON.stringify({ email }) });
      toast(`Deleted ${r.assessments_deleted} assessment(s); CRM erasure queued: ${(r.queued || []).join(", ") || "none"}`, 7000); render(root, H); }
    catch (e) { toast(e.message, 6000); }
  };
}
// ── design (CI) switcher: three live previews, saved for everyone (data/ui_settings.json)
const TILE = {
  deploysmart: { bg: "#060F1F", card: "#0F2547", ink: "#E6EDF7", sub: "#9FB0C8", a1: "#14B8A6", a2: "#6366F1", btn: "#14B8A6", btnInk: "#04211d", head: "#0B1B34",
    mark: `<rect width="32" height="32" rx="8" fill="#0B1B34" stroke="#1f3a63"/><path d="M8 22l6-12 4 8 3-5 3 9" stroke="#14B8A6" stroke-width="2.6" fill="none" stroke-linecap="round" stroke-linejoin="round"/>` },
  jv: { bg: "#F4ECDF", card: "#FFFDF8", ink: "#2A241C", sub: "#6E6250", a1: "#0F766E", a2: "#A8742A", pc: "#8A5E1E", btn: "#0F766E", btnInk: "#fff", head: "#F4ECDF",
    mark: `<rect width="32" height="32" rx="8" fill="#3B2F22"/><path d="M8 22l6-12 4 8 3-5 3 9" stroke="#E8D3A9" stroke-width="2.6" fill="none" stroke-linecap="round" stroke-linejoin="round"/>` },
  st: { bg: "#F7F4EF", card: "#FFFFFF", ink: "#1F2433", sub: "#5F6472", a1: "#E5484D", a2: "#2563EB", pc: "#8A5E1E", btn: "#2563EB", btnInk: "#fff", head: "#FFFFFF",
    mark: `<circle cx="16" cy="16" r="15" fill="#fff" stroke="#1F2433" stroke-width="1.2"/><path d="M16 1.5a14.5 14.5 0 0 0 0 29z" fill="#E5484D"/><path d="M16 1.5a14.5 14.5 0 0 1 0 29z" fill="#2563EB"/><path d="M21.5 9.6c-1.7-1.9-6.4-2.3-7.6.4-1.3 2.9 2.6 4.2 4.8 5.2 2.5 1.1 3.3 4.1.6 5.9-2.2 1.5-6 .8-8-1.4" stroke="#fff" stroke-width="2.6" fill="none" stroke-linecap="round"/>` },
};
async function renderDesign(root, H) {
  const { $, $$, esc, api, toast } = window.DS;
  let d;
  try { d = await api("/api/admin/design", H); } catch (e) { root.innerHTML = `<div class="card">${esc(e.message)}</div>`; return; }
  const tile = (t, sel) => { const c = TILE[t.id]; const partner = t.id === "deploysmart" ? "" : (d.partner || "tok ai");
    return `<label class="ci-tile ${sel ? "on" : ""}" style="--bg:${c.bg};--card:${c.card};--ink:${c.ink};--sub:${c.sub};--a1:${c.a1};--a2:${c.a2};--btn:${c.btn};--btnInk:${c.btnInk};--head:${c.head};--pc:${c.pc || c.a2}">
      <input type="radio" name="ci" value="${t.id}" ${sel ? "checked" : ""}>
      <div class="ci-prev" aria-hidden="true"><div class="ci-head"><svg viewBox="0 0 32 32" width="16" height="16">${c.mark}</svg><b>DeploySmart AI</b>${partner ? `<span class="ci-x">×</span><span class="ci-p">${esc(partner)}</span>` : ""}<i class="ci-btn">Start</i></div>
        <div class="ci-body"><div class="ci-h">AI Security <span>Maturity</span></div><div class="ci-cards"><div><em></em><em class="s"></em></div><div><em></em><em class="s"></em></div><div><em></em><em class="s"></em></div></div>
        <div class="ci-bar"><span></span></div></div></div>
      <div class="ci-name">${esc(t.name)}</div><div class="muted" style="font-size:12px">${esc(t.about)}</div></label>`; };
  root.innerHTML = `<div class="card ci-admin" style="margin-top:18px"><div class="kicker">Design (CI) - switch for everyone, no restart</div>
    <div class="ci-grid">${d.themes.map(t => tile(t, t.id === d.theme)).join("")}</div>
    <div class="ci-opts"><label>Layout flow <select id="ci-flow">${["auto", "ltr", "rtl"].map(v => `<option ${v === d.flow ? "selected" : ""}>${v}</option>`).join("")}</select></label>
      <label>Answer scales <select id="ci-scale">${["follow", "reading"].map(v => `<option ${v === d.scale ? "selected" : ""}>${v}</option>`).join("")}</select></label>
      <label>Partner name <input id="ci-partner" maxlength="40" value="${esc(d.partner || "")}" placeholder="tok ai"></label></div>
    <p class="muted" style="font-size:13px">auto flow = mirrored right-to-left frame for DeploySmart × tok ai only; ltr keeps the reading order everywhere. Visitors get the new design on their next page load; PDFs and e-mails from the next report.
      Preview on this device only: <a href="/?theme=deploysmart#/">DeploySmart</a> · <a href="/?theme=jv#/">× tok ai</a> · <a href="/?theme=st#/">SmartTasks × tok ai</a> · <a href="/?theme=server#/">back to the saved design</a></p>
    <div class="navrow"><span class="muted" id="ci-now">Live now: <b>${esc(d.display_brand)}</b> · ${esc(d.theme)} · flow ${esc(d.effective_flow)}</span><button class="btn" id="ci-save">Use this design</button></div></div>`;
  $$("input[name=ci]", root).forEach(r => r.onchange = () => $$(".ci-tile", root).forEach(t => t.classList.toggle("on", t.querySelector("input").checked)));
  $("#ci-save").onclick = async () => {
    const theme = $("input[name=ci]:checked", root).value;
    try { const r = await api("/api/admin/design", { method: "PUT", ...H, headers: { ...H.headers, "Content-Type": "application/json" },
        body: JSON.stringify({ theme, flow: $("#ci-flow").value, scale: $("#ci-scale").value, partner: $("#ci-partner").value }) });
      toast(`Design switched: ${r.display_brand}`); store.del("ds.theme"); store.del("ds.flow"); store.del("ds.scale"); setTimeout(() => location.reload(), 600); }
    catch (e) { toast(e.message, 6000); }
  };
}
const store = { del: k => { try { localStorage.removeItem(k); } catch { /* storage may be off */ } } };
window.DSCrmAdmin = { render, renderDesign };
})();
