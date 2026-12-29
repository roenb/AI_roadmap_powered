/* Homepage section, navigation link and admin panel of the petition. */
(function () {
  "use strict";
  const info = {}, g = () => window.DS.lang(), load = l => (info[l] = info[l] || fetch(`/api/petition/bundle?part=home&lang=${l}`).then(r => r.json()).catch(() => ({ enabled: false })));
  const esc = s => window.DS.esc(s);
  async function site() {
    const l = g(), d = await load(l); if (!d.enabled || l !== g()) return;
    const u = d.ui[l], nav = document.querySelector("header nav");
    if (nav && !nav.querySelector("[data-petition]")) nav.querySelector(".lang")?.insertAdjacentHTML("beforebegin", `<a href="/petition" data-petition>${esc(u.nav)}</a>`);
    const hero = document.querySelector("#app .hero"), t = d.home?.[l];
    if (!d.home_section || !hero || document.getElementById("petition-home")) return;
    hero.firstElementChild.insertAdjacentHTML("afterbegin", `<a class="p-pill" href="/petition/about"><i aria-hidden="true"></i>${esc(t.pill)}</a>`);
    hero.closest(".wrap").insertAdjacentHTML("afterend", `<section class="chapter" id="petition-home"><div class="wrap p-homegrid"><div><h2>${esc(t.h)}</h2><p class="muted">${esc(t.p)}</p><p class="muted">${esc(u.home_p)}</p>
      <div class="p-cta"><a class="btn" href="/petition">${esc(t.go)}</a><a class="btn btn-ghost" href="/petition/about">${esc(t.how)}</a></div></div><div id="petition-scene"></div></div></section>`);
    window.PetitionScene?.mount(document.getElementById("petition-scene"), { text: d.scene[l] });
  }
  let t = 0;
  new MutationObserver(() => { clearTimeout(t); t = setTimeout(() => window.DS && site(), 40); }).observe(document.body, { childList: true, subtree: true });

  async function render(el, H) {
    if (!el) return;
    const { api, toast } = window.DS, J = (m, b) => ({ method: m, headers: { ...H.headers, "Content-Type": "application/json" }, body: JSON.stringify(b) });
    let d; try { d = await api("/api/admin/petition", H); } catch (e) { el.innerHTML = `<div class="card">${esc(e.message)}</div>`; return; }
    const c = d.settings, chk = (k, l) => `<label><input type="checkbox" data-s="${k}" ${c[k] ? "checked" : ""}> ${l}</label>`, inp = (k, l, t = "text") => `<label>${l}<input type="${t}" data-s="${k}" value="${esc(c[k])}"></label>`;
    el.innerHTML = `<div class="card p-admin" style="margin-top:18px"><div class="kicker">Petition</div>
      <p>${d.totals.confirmed || 0} confirmed, ${d.totals.pending || 0} waiting for confirmation. Ledger ${d.ledger.ok ? "intact" : `<b style="color:var(--red)">broken at entry ${d.ledger.broken_at}</b>`} (${d.ledger.entries} entries). ${d.smtp ? "" : "<b>Email isn't set up: confirmation links can't reach signers.</b>"}</p>
      <div class="grid">${chk("enabled", "Petition is online")}${chk("home_section", "Show on the homepage")}${chk("signing", "Signing is open")}${chk("ai_helper", `Offer the on-device AI helper${d.ai_model_ready ? "" : " (model missing or gate not passed)"}`)}
      ${chk("auto_send", "Send to companies automatically")}
      ${inp("send_from", "Send from this many signatures", "number")}${inp("operator", "Responsible operator (name and address)")}${inp("privacy_url", "Privacy notice URL")}${inp("contact_email", "Contact email")}${inp("min_age", "Minimum age", "number")}${inp("show_count_from", "Show counts from", "number")}${inp("pending_days", "Delete unconfirmed after (days)", "number")}</div>
      <button class="btn btn-sm" data-save>Save petition settings</button>
      ${d.suggestions.length ? `<h3 style="margin:24px 0 8px">Suggested companies</h3><table class="t"><tbody>${d.suggestions.map(x => `<tr><td>${esc(x.brand)}</td><td><select data-sc="${x.id}">${Object.entries(d.categories).map(([k, v]) => `<option value="${k}">${esc(v.en)}</option>`).join("")}</select></td><td><button class="btn btn-sm btn-ghost" data-sy="${x.id}">Add</button> <button class="btn btn-sm btn-ghost" data-sn="${x.id}">Dismiss</button></td></tr>`).join("")}</tbody></table>` : ""}
      <h3 style="margin:24px 0 8px">Companies</h3><p class="muted" style="margin:0 0 10px">A company is due at ${c.send_from} signatures, and again after each further ${c.send_from}. ${c.auto_send ? "It is then emailed automatically, if its contact is a verified email address." : "Sending needs your click."}</p><input type="text" data-f placeholder="Search ${d.makers.length} companies" aria-label="Search makers"><div style="overflow:auto;max-height:460px;margin-top:10px"><table class="t"><thead><tr><th>Company</th><th>Signatures</th><th>Contact, and the page it came from</th><th></th></tr></thead><tbody data-rows></tbody></table></div></div>`;
    const q = s => el.querySelector(s), again = () => render(el, H), act = async (fn, ok) => { try { await fn(); if (ok) toast(ok); again(); } catch (e) { toast(e.message); } };
    q("[data-save]").onclick = () => act(() => { const b = {}; el.querySelectorAll("[data-s]").forEach(i => { b[i.dataset.s] = i.type === "checkbox" ? i.checked : i.type === "number" ? parseInt(i.value, 10) || 0 : i.value.trim(); }); return api("/api/admin/petition/settings", J("PUT", b)); }, "Petition settings saved");
    el.querySelectorAll("[data-sy],[data-sn]").forEach(b => { b.onclick = () => { const id = b.dataset.sy || b.dataset.sn; act(() => api(`/api/admin/petition/suggestions/${id}`, J("POST", { accept: !!b.dataset.sy, category: q(`[data-sc="${id}"]`).value }))); }; });
    const rows = () => {
      const f = q("[data-f]").value.trim().toLowerCase(), hit = d.makers.filter(m => !f || `${m.brand} ${m.category}`.toLowerCase().includes(f)).sort((a, b) => b.due - a.due || b.confirmed - a.confirmed || a.brand.localeCompare(b.brand)).slice(0, 60);
      q("[data-rows]").innerHTML = hit.map(m => `<tr data-id="${m.id}"><td><b>${esc(m.brand)}</b><div class="muted">${esc(d.categories[m.category].en)}${m.domain_checked ? "" : " · website not confirmed"}</div></td><td>${m.confirmed}${m.due ? "<div><b>due</b></div>" : ""}${m.delivered.length ? `<div class="muted">delivered ${esc(m.delivered.at(-1).date)} (${m.delivered.at(-1).signatures})</div>` : ""}${m.last_error ? `<div style="color:var(--red)">${esc(m.last_error)}</div>` : ""}</td>
        <td><input type="text" data-c value="${esc(m.contact)}" placeholder="Email or form address" aria-label="Contact"> <input type="text" data-u value="${esc(m.contact_source)}" placeholder="https:// page" aria-label="Source page"><div class="muted">${m.contact_verified ? `verified ${esc(m.contact_verified)}` : "not verified"}</div></td>
        <td style="white-space:nowrap"><button class="btn btn-sm btn-ghost" data-v>Save as verified</button> <button class="btn btn-sm btn-ghost" data-p ${m.confirmed && m.contact_verified ? "" : "disabled"}>Delivery pack</button> <button class="btn btn-sm" data-send-now ${m.due && m.contact_verified ? "" : "disabled"}>Send now</button> <button class="btn btn-sm btn-ghost" data-d ${m.confirmed ? "" : "disabled"}>Delivered by hand</button> <button class="btn btn-sm btn-ghost" data-h>${m.hidden ? "Show" : "Hide"}</button></td></tr>`).join("");
      el.querySelectorAll("tr[data-id]").forEach(tr => { const id = tr.dataset.id, u = `/api/admin/petition/makers/${id}`, m = d.makers.find(x => x.id === id);
        tr.querySelector("[data-v]").onclick = () => act(() => api(u, J("PUT", { contact: tr.querySelector("[data-c]").value, contact_source: tr.querySelector("[data-u]").value, verify: true })), "Contact verified");
        tr.querySelector("[data-h]").onclick = () => act(() => api(u, J("PUT", { hidden: !m.hidden })));
        tr.querySelector("[data-send-now]").onclick = () => { if (confirm(`Email the petition with ${m.confirmed} signatures to ${m.brand} at ${m.contact}? This can't be undone.`)) act(() => api(`${u}/send`, J("POST", {})), "Sent"); };
        tr.querySelector("[data-d]").onclick = () => { const how = prompt("How was it delivered?", "Email"); if (how) act(() => api(`${u}/delivered`, J("POST", { how })), "Delivery recorded"); };
        tr.querySelector("[data-p]").onclick = async () => { const r = await fetch(`${u}/pack?lang=${m.lang}`, H); if (!r.ok) return toast((await r.json()).error); const o = URL.createObjectURL(await r.blob()); Object.assign(document.createElement("a"), { href: o, download: `petition-${id}.zip` }).click(); setTimeout(() => URL.revokeObjectURL(o), 5000); }; });
    };
    q("[data-f]").oninput = rows; rows();
  }
  window.DSPetitionAdmin = { render };
})();
