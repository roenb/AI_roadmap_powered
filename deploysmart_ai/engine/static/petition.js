/* Petition wizard: maker -> what matters -> sign. The letter is composed here from fixed texts, without AI, by the same rules as
   engine/petition/core.py (tests compare both). Answers live in memory only: a reload clears them. */
(function (G) {
  "use strict";
  const word = (c, oem) => (c.for || {})[oem.category] || c;                      // the same point, worded for this kind of company
  function compose(D, oem, ch) {
    const g = ch.lang, t = D.letter[g], b = s => s.split("{brand}").join(oem.brand), pick = m => m[oem.category] || m.default, say = k => (t.for[oem.category] || {})[k] || t[k];
    const parts = [b(t.salutation), `${D.roles.find(r => r.id === ch.role).open[g]}${t.sp ?? " "}${pick(t.why)}`,
      [t.matters, ...D.concerns.filter(c => ch.concerns.includes(c.id)).map(c => `- ${word(c, oem).ask[g]}`)].join("\n"),
      [say("proposal"), ...say("pillars").map(p => `- ${p}`)].join("\n"), [t.asks_title, ...say("asks").map((a, i) => `${i + 1}. ${a}`)].join("\n")];
    const names = [...D.solutions.items.filter(x => ch.suggest.includes(x.id)).map(x => x.name), ...(ch.other ? [ch.other] : [])];
    if (names.length) parts.push(t.suggest.split("{list}").join(names.join(t.sep ?? ", ")));
    if (ch.suggest.includes("iaiso")) parts.push([t.iaiso, t.gap_for[oem.id] || t.gap_cat[oem.category] || t.gap.replace("{thing}", pick(t.thing)), t.links].join(t.sp ?? " "));
    if (ch.note) parts.push(`${t.note_title}\n${ch.note}`);
    parts.push(t.close, [t.sign, ch.name, [ch.place, ch.country ? D.countries[ch.country][g] : ""].filter(Boolean).join(", ")].filter(Boolean).join("\n"));
    return { subject: b(say("subject")), body: parts.join("\n\n") };
  }
  if (typeof module !== "undefined") { module.exports = { compose }; return; }

  const P = G.PetitionLang, demo = G.PETITION_DEMO, app = document.getElementById("p-app"), live = document.getElementById("p-live");
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const $ = q => app.querySelector(q), $$ = q => [...app.querySelectorAll(q)];
  const fold = s => s.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().replace(/ß/g, "ss").replace(/đ/g, "d").replace(/[^\p{L}\p{N}&+]+/gu, " ").trim();
  const ask = new URLSearchParams(location.search);
  const ERRORS = ["enter a valid email address", "enter your name", "tick the first box to sign", "too many requests - please try again later", "the confirmation email could not be sent - please try again later", "choose a country from the list"];
  let D, L, step = 0, worker = null, ai = "ask", aiMsg = "", sent = false;
  const S = { oem: ask.get("maker") || "", role: "", concerns: null, suggest: [], other: "", note: "", name: "", place: "", country: "", send: "", email: "", consent: false, share: false, updates: false };
  const T = (k, p) => { let v = D.ui[L][k] ?? k; for (const [a, b] of Object.entries(p || {})) v = v.split(`{${a}}`).join(b); return v; };
  const oem = () => D.oems.find(o => o.id === S.oem);
  const say = m => { live.textContent = ""; setTimeout(() => { live.textContent = m; }, 30); };
  const suits = x => (!x.only || x.only.includes(oem().category)) && !(x.not || []).includes(oem().category), points = () => D.concerns.filter(suits);
  const byCat = m => m[oem().category] || m.default;

  async function post(path, body) {
    if (demo) { await new Promise(r => setTimeout(r, 250)); return { ok: true }; }
    const r = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    const j = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(j.error || `HTTP ${r.status}`);
    return j;
  }
  const payload = () => ({ oem: S.oem, role: S.role, concerns: S.concerns, suggest: S.suggest, other: S.other.trim(), note: S.note.trim(), name: S.name.trim(), place: S.place.trim(), country: S.country, lang: L });
  const letter = l => compose(D, oem(), { ...payload(), lang: l || L });
  const reason = e => { const i = ERRORS.indexOf(e.message); return i < 0 ? e.message : D.ui[L].errors[i]; };      // the server answers in English

  /* ---------------------------------------------------------------- combobox: type, arrow keys, Enter, or browser autofill */
  function combo(input, items, onPick, max = 8) {
    const list = document.createElement("ul"); let hits = [], at = -1;
    list.id = `${input.id}-list`; list.className = "p-combo"; list.role = "listbox"; list.hidden = true; list.setAttribute("aria-label", input.getAttribute("aria-label") || input.labels?.[0]?.textContent || "");
    input.after(list); input.setAttribute("role", "combobox"); input.setAttribute("aria-autocomplete", "list"); input.setAttribute("aria-controls", list.id); input.setAttribute("aria-expanded", "false");
    const close = () => { list.hidden = true; at = -1; input.setAttribute("aria-expanded", "false"); input.removeAttribute("aria-activedescendant"); };
    const find = q => { const f = fold(q); if (!f) return items.slice(0, max);
      const rank = i => { const k = i.keys; if (k.some(x => x === f)) return 0; if (k[0].startsWith(f)) return 1; if (k.some(x => x.split(" ").some(w => w.startsWith(f)))) return 2; return k.some(x => x.includes(f)) ? 3 : i.more && i.more.split(" ").some(w => w.startsWith(f)) ? 4 : 9; };
      return items.map(i => [rank(i), i]).filter(x => x[0] < 9).sort((a, b) => a[0] - b[0]).slice(0, max).map(x => x[1]); };
    const mark = () => { [...list.children].forEach((li, i) => li.setAttribute("aria-selected", i === at)); const li = list.children[at]; if (li?.id) { input.setAttribute("aria-activedescendant", li.id); li.scrollIntoView({ block: "nearest" }); } };
    const open = () => { hits = find(input.value); at = hits.length && input.value.trim() ? 0 : -1;
      list.innerHTML = hits.map((h, i) => `<li role="option" id="${input.id}-o${i}" data-i="${i}"><span>${esc(h.label)}</span>${h.sub ? `<small>${esc(h.sub)}</small>` : ""}</li>`).join("") || (input.dataset.none ? `<li class="none">${input.dataset.none.replace("{q}", esc(input.value.trim()))}</li>` : "");
      list.hidden = !list.innerHTML; input.setAttribute("aria-expanded", !list.hidden); mark(); };
    const take = i => { const h = hits[i]; if (!h) return; input.value = h.label; close(); onPick(h); };
    input.addEventListener("input", () => { const exact = items.find(i => i.keys.includes(fold(input.value))); onPick(exact || null, true); open(); });
    input.addEventListener("focus", () => { if (!input.value) open(); else input.select(); });
    input.addEventListener("click", () => { if (list.hidden) open(); });
    input.addEventListener("blur", () => { if (!list.hidden && hits.length === 1 && input.value.trim() && !items.some(i => i.keys.includes(fold(input.value)))) { input.value = hits[0].label; onPick(hits[0], true); }      // only one match left: take it
      setTimeout(() => { if (document.activeElement !== input) close(); }, 150); });
    input.addEventListener("change", () => { const h = items.find(i => i.keys.includes(fold(input.value))); if (h) onPick(h, true); });      // autofill writes the value without typing
    input.addEventListener("keydown", e => {
      if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); if (list.hidden) return open(); at = (at + (e.key === "ArrowDown" ? 1 : -1) + hits.length) % (hits.length || 1); mark(); }
      else if (e.key === "Enter" && !list.hidden && at >= 0) { e.preventDefault(); take(at); }
      else if (e.key === "Escape") close();
    });
    list.addEventListener("pointerdown", e => { const li = e.target.closest("[data-i]"); if (li) { e.preventDefault(); take(+li.dataset.i); } });
    return { close };
  }
  const regions = () => [...new Set((navigator.languages || [navigator.language || ""]).map(l => { try { return new Intl.Locale(l).region; } catch { return ""; } }).filter(r => r && D.countries[r]))];

  /* ---------------------------------------------------------------- frame */
  function draw(focus) {
    P.show(L); document.title = T("title");
    const about = document.getElementById("p-aboutlink"); if (about) about.textContent = T("about");
    app.innerHTML = `${step === 0 ? `<div class="p-intro"><h1>${esc(T("title"))}</h1><p>${esc(T("lead"))}</p></div>` : ""}${demo ? `<p class="p-band">${esc(T("demo"))}</p>` : ""}
      <ol class="p-panel">${D.ui[L].steps.map((n, i) => `<li class="${i < step ? "done" : i === step ? "on" : ""}" ${i === step ? 'aria-current="step"' : ""}>${i < step ? `<button type="button" data-goto="${i}">${esc(n)}</button>` : esc(n)}</li>`).join("")}</ol>
      <section class="p-body"></section>${compare()}
      <div class="p-notes"><details><summary>${esc(T("limits_t"))}</summary><p>${esc(T("limits"))}</p></details>
      <details><summary>${esc(T("who_t"))}</summary><p>${esc(T("who", { brand_note: T("brand_note") }))}${D.operator ? ` ${esc(D.operator)}${D.contact_email ? `, ${esc(D.contact_email)}` : ""}.` : ""}${D.privacy_url ? ` <a href="${esc(D.privacy_url)}">${esc(T("privacy"))}</a>` : ""}</p></details></div>`;
    $$("[data-goto]").forEach(b => { b.onclick = () => go(+b.dataset.goto); });
    [s1, s2, s3][step]($(".p-body"));
    if (focus) { const h = $(".p-body h2"); h.tabIndex = -1; h.focus({ preventScroll: true }); scrollTo({ top: 0, behavior: "instant" }); }
  }
  const go = n => { step = n; draw(true); };
  function choose(id) {
    S.oem = id; sent = false;
    const role = D.roles.find(r => r.id === S.role);
    if (!role || !suits(role)) S.role = byCat(D.role_for);
    if (S.concerns) S.concerns = S.concerns.filter(i => points().some(c => c.id === i));
    if (!S.concerns?.length) S.concerns = [...byCat(D.start_points)];
    S.suggest = S.suggest.filter(i => fits(D.solutions.items.find(x => x.id === i)));
  }
  const fits = x => x.suggest !== false && !x.makers.includes(S.oem);                      // a maker isn't pointed to its own product

  /* ---------------------------------------------------------------- comparison */
  function compare() {
    const C = D.solutions, day = P.day(C.checked, L);
    return `<details class="p-cmp" id="p-compare"><summary>${esc(T("cmp_t"))}</summary><p>${esc(T("cmp_p", { d: day }))}</p>
      <div class="p-scroll" tabindex="0" role="region" aria-label="${esc(T("cmp_t"))}"><table><thead><tr><td></td>${C.columns.map(c => `<th scope="col">${esc(c[L])}</th>`).join("")}</tr></thead><tbody>${C.items.map(x => `<tr><th scope="row">${esc(x.title?.[L] || x.name)}<small>${esc(x[L])}. <a href="${esc(x.source)}" target="_blank" rel="noopener noreferrer">${esc(T("source"))}<span class="p-sr"> ${esc(x.name)}</span></a></small></th>${C.columns.map(c => `<td class="${x[c.id]}">${esc(T(x[c.id]))}</td>`).join("")}</tr>`).join("")}</tbody></table></div><p>${esc(T("cmp_who"))}</p></details>`;
  }

  /* ---------------------------------------------------------------- 1 maker: one field, or one tap */
  function s1(el) {
    const here = regions(), rows = D.segments.map(g => { const near = g.local ? D.oems.filter(o => o.category === g.local && here.includes(o.country)).map(o => o.id) : [];
      const first = [...g.quick.filter(i => near.includes(i)), ...near.filter(i => !g.quick.includes(i))].slice(0, 3);
      return [g[L], [...new Set([...first, ...g.quick])].slice(0, 6).map(i => D.oems.find(o => o.id === i)).filter(Boolean)]; });
    const known = id => D.segments.some(g => g.quick.includes(id));                  // well-known names come first when a word like "switch" matches many
    el.innerHTML = `<h2>${esc(T("s1"))}</h2><p class="p-help" id="p-h1">${esc(T("s1_help"))}</p>
      <div class="p-field"><input id="p-q" type="text" autocomplete="off" autocapitalize="none" spellcheck="false" enterkeyhint="go" aria-label="${esc(T("s1"))}" aria-describedby="p-h1" placeholder="${esc(T("search", { n: D.oems.length }))}"></div>
      <div id="p-none"></div><div class="p-segs">${rows.map(([n, l]) => `<div><p class="p-sub">${esc(n)}</p><div class="p-chips">${l.map(o => `<button type="button" data-oem="${o.id}">${esc(o.brand)}</button>`).join("")}</div></div>`).join("")}</div>`;
    const q = $("#p-q");
    combo(q, D.oems.map(o => ({ id: o.id, label: o.brand, sub: o.count ? T("count", { n: o.count }) : D.categories[o.category][L], keys: [fold(o.brand), fold(o.platform || "-"), fold(o.website.split(".")[0])], more: fold(Object.values(D.categories[o.category]).join(" ")) })).sort((a, b) => known(b.id) - known(a.id) || a.label.localeCompare(b.label)),
      (h, typing) => { if (h && !typing) { choose(h.id); go(1); } }, 40);
    q.addEventListener("input", () => {
      const f = fold(q.value), any = !f || !$("#p-q-list").hidden || D.oems.some(o => [o.brand, o.platform, o.website].some(x => fold(x || "").includes(f)));
      $("#p-none").innerHTML = any ? "" : `<p>${esc(T("none", { q: q.value.trim() }))}</p><button type="button" class="p-small" id="p-add">${esc(T("add"))}</button>`;
      const add = $("#p-add"); if (add) add.onclick = async () => { add.disabled = true; try { await post("/api/petition/suggest", { brand: q.value }); $("#p-none").textContent = T("added"); say(T("added")); } catch (e) { say(T("err", { e: reason(e) })); add.disabled = false; } };
    });
    $$("[data-oem]").forEach(b => { b.onclick = () => { choose(b.dataset.oem); go(1); }; });
  }

  /* ---------------------------------------------------------------- 2 what matters: sensible ticks, everything can be changed */
  function s2(el) {
    const roles = D.roles.filter(suits), sol = D.solutions.items.filter(fits);
    el.innerHTML = `<h2>${esc(T("s2"))}</h2><p class="p-help">${esc(T("s2_help"))}</p>${D.ai && ["en", "de"].includes(L) && ai !== "no" ? '<div class="p-ai"></div>' : ""}
      <fieldset class="p-list two"><legend class="p-sr">${esc(T("s2"))}</legend>${points().map(c => `<label class="p-pick"><input type="checkbox" name="c" value="${c.id}" ${S.concerns.includes(c.id) ? "checked" : ""}><span>${esc(word(c, oem())[L])}</span></label>`).join("")}</fieldset>
      <div class="p-role"><label for="p-role">${esc(T("you"))}</label><select id="p-role">${roles.map(r => `<option value="${r.id}" ${r.id === S.role ? "selected" : ""}>${esc(r[L])}</option>`).join("")}</select></div>
      <details class="p-sug" ${S.suggest.length || S.other ? "open" : ""}><summary>${esc(T("suggest_t"))}</summary><p class="p-help">${esc(T("suggest_p"))} <button type="button" class="p-link" data-cmp>${esc(T("compare"))}</button></p>
      <fieldset class="p-list two"><legend class="p-sr">${esc(T("suggest_t"))}</legend>${sol.map(x => `<label class="p-pick"><input type="checkbox" name="g" value="${x.id}" ${S.suggest.includes(x.id) ? "checked" : ""}><span>${esc(x.name)}<small>${esc(x[L])}</small></span></label>`).join("")}</fieldset>
      <label class="f" for="p-other">${esc(T("other"))}</label><input id="p-other" maxlength="60" value="${esc(S.other)}"></details>
      <div class="p-nav"><button type="button" class="btn btn-ghost" data-back>${esc(T("back"))}</button><button type="button" class="btn" data-next ${S.concerns.length ? "" : "disabled"}>${esc(T("next"))}</button></div>`;
    $$('[name="c"]').forEach(x => { x.onchange = () => {
      if (x.checked && S.concerns.length >= D.max_concerns) { x.checked = false; say(T("max")); $(".p-help").classList.add("warn"); return; }
      S.concerns = $$('[name="c"]:checked').map(y => y.value); $("[data-next]").disabled = !S.concerns.length;
    }; });
    $("#p-role").onchange = e => { S.role = e.target.value; };
    $$('[name="g"]').forEach(x => { x.onchange = () => { S.suggest = $$('[name="g"]:checked').map(y => y.value); }; });
    $("#p-other").oninput = e => { S.other = e.target.value; };
    $("[data-cmp]").onclick = () => { const c = $("#p-compare"); c.open = true; c.querySelector("summary").focus(); c.scrollIntoView({ block: "start" }); };
    $("[data-back]").onclick = () => go(0); $("[data-next]").onclick = () => go(2);
    if ($(".p-ai")) helper();
  }
  function helper() {
    const el = $(".p-ai"); if (!el) return;
    if (ai === "ask") {
      el.innerHTML = `<b>${esc(T("ai_t"))}</b><p>${esc(T("ai_off_p"))}</p><div class="row"><button type="button" class="p-small" data-yes>${esc(T("ai_allow"))}</button><button type="button" class="p-small" data-no>${esc(T("ai_no"))}</button></div>`;
      el.querySelector("[data-no]").onclick = () => { ai = "no"; el.remove(); };
      el.querySelector("[data-yes]").onclick = startAI;                       // nothing is downloaded before this click
    } else if (ai === "loading") el.innerHTML = `<b>${esc(T("ai_t"))}</b><p>${esc(T("ai_loading"))}</p><progress></progress>`;
    else if (ai === "failed") el.innerHTML = `<p style="margin:0">${esc(T("ai_fail"))}</p>`;
    else {
      el.innerHTML = `<label class="f" for="p-say">${esc(T("ai_t"))}</label><textarea id="p-say" maxlength="400" placeholder="${esc(T("ai_ph"))}"></textarea><p id="p-aimsg">${esc(aiMsg)}</p><div class="row"><button type="button" class="p-small" data-go>${esc(T("ai_go"))}</button><button type="button" class="p-small" data-stop>${esc(T("ai_stop"))}</button></div>`;
      el.querySelector("[data-go]").onclick = () => { const v = $("#p-say").value.trim(); if (v) worker.postMessage({ type: "suggest", text: v }); };
      el.querySelector("[data-stop]").onclick = () => { worker.terminate(); worker = null; ai = "ask"; aiMsg = ""; helper(); };
    }
  }
  function startAI() {
    ai = "loading"; helper(); const start = byCat(D.start_points).join();
    const fail = () => { if (worker) worker.terminate(); worker = null; ai = "failed"; helper(); say(T("ai_fail")); };
    try { worker = new Worker("/static/petition-worker.js", { type: "module" }); } catch { return fail(); }
    worker.onerror = fail;
    worker.onmessage = ({ data }) => {
      if (data.type === "error") return fail();
      if (data.type === "ready") { ai = "ready"; helper(); $("#p-say")?.focus(); return; }
      const ids = data.scores.map((s, i) => [s, D.ai.labels[i]]).filter(x => x[0] >= D.ai.threshold).sort((a, b) => b[0] - a[0]).map(x => x[1]).filter(i => points().some(c => c.id === i)).slice(0, 3);
      if (ids.length) {                                                         // replaces our own starting ticks, never a choice the person made
        const mine = S.concerns.join() === start ? [] : S.concerns;
        S.concerns = [...mine, ...ids.filter(i => !mine.includes(i))].slice(0, Math.max(D.max_concerns, mine.length)); $$('[name="c"]').forEach(x => { x.checked = S.concerns.includes(x.value); }); $("[data-next]").disabled = !S.concerns.length;
      }
      aiMsg = ids.length ? T("ai_done", { x: ids.map(i => word(D.concerns.find(c => c.id === i), oem())[L]).join("; ") }) : T("ai_nothing");
      const m = $("#p-aimsg"); if (m) m.textContent = aiMsg; say(aiMsg);
    };
    worker.postMessage({ type: "init", dim: D.ai.dim });
  }

  /* ---------------------------------------------------------------- 3 check and sign: every field works with browser autofill */
  const TYPO = { "gmial.com": "gmail.com", "gmai.com": "gmail.com", "gmail.co": "gmail.com", "gamil.com": "gmail.com", "gmail.de": "gmail.com", "hotmial.com": "hotmail.com", "outlok.com": "outlook.com", "yaho.com": "yahoo.com", "gmx.ed": "gmx.de", "web.ed": "web.de", "icloud.co": "icloud.com", "t-onlin.de": "t-online.de" };
  function s3(el) {
    const b = oem().brand, chk = (k, t, req) => `<label class="p-check"><input type="checkbox" data-c="${k}" ${S[k] ? "checked" : ""} ${req ? "required" : ""}><span>${esc(t)}</span></label>`;
    if (!S.country) S.country = regions()[0] || "";
    const cname = S.country ? D.countries[S.country][L] : "";
    el.innerHTML = `<h2>${esc(sent ? T("sent_t") : T("s3"))}</h2>${sent ? `<p class="p-help">${esc(T("sent_p"))}</p><button type="button" class="btn" data-restart>${esc(T("again"))}</button>` : `
      <div class="p-sum"><b>${esc(T("your", { brand: b }))}</b><ul>${S.concerns.map(i => `<li>${esc(word(D.concerns.find(c => c.id === i), oem())[L])}</li>`).join("")}</ul>
      <details><summary>${esc(T("read"))}</summary><div class="p-letter"></div></details><details ${S.note ? "open" : ""}><summary>${esc(T("edit"))}</summary><label class="p-sr" for="p-note">${esc(T("note"))}</label><textarea id="p-note" data-k="note" maxlength="${D.max_note}"></textarea></details></div>
      <form novalidate autocomplete="on"><div class="p-two"><div><label class="f" for="p-name">${esc(T("name"))}</label><input id="p-name" name="name" data-k="name" autocomplete="name" autocapitalize="words" maxlength="80" enterkeyhint="next"></div>
      ${D.signing ? `<div><label class="f" for="p-mail">${esc(T("email"))}</label><input id="p-mail" name="email" data-k="email" type="email" inputmode="email" autocomplete="email" maxlength="254" enterkeyhint="next"><p class="p-mean"></p></div>` : ""}
      <div class="p-field"><label class="f" for="p-country">${esc(T("country"))}</label><input id="p-country" name="country-name" autocomplete="country-name" value="${esc(cname)}" enterkeyhint="next"></div>
      <div><label class="f" for="p-place">${esc(T("place"))}</label><input id="p-place" name="city" data-k="place" autocomplete="address-level2" maxlength="60" enterkeyhint="done"></div></div>
      ${D.signing ? `<div class="p-hp" aria-hidden="true"><input name="website" tabindex="-1" autocomplete="off"></div>${chk("consent", T("c_sign", { brand: b, age: D.min_age }), 1)}${chk("share", T("c_share", { brand: b }))}${chk("updates", T("c_updates"))}
      <p class="p-err" role="alert"></p><button class="btn p-main">${esc(T("sign_b"))}</button><p class="p-help" style="margin:10px 0 0">${esc(T("typed"))} ${esc(T("sign_p", { brand: b, n: D.send_from }))}</p>` : `<p class="p-help">${esc(T("sign_closed"))}</p>`}</form>
      <div class="p-self"><h3>${esc(T("or"))}</h3><p class="p-help">${esc(T("self_p"))}</p>${L === "en" ? "" : `<div class="p-role"><label for="p-send">${esc(T("letter_lang"))}</label><select id="p-send">${[L, "en"].map(l => `<option value="${l}" ${l === (S.send || L) ? "selected" : ""}>${P.NAMES[l]}</option>`).join("")}</select></div>`}<div class="p-acts"><button type="button" class="p-small" data-copy>${esc(T("copy"))}</button>${demo ? "" : `<button type="button" class="p-small" data-pdf>${esc(T("pdf"))}</button><button type="button" class="p-small" data-mail>${esc(T("mail"))}</button>`}${oem().website ? `<a class="p-small" target="_blank" rel="noopener noreferrer" href="https://${encodeURI(oem().website)}">${esc(T("site", { brand: b }))}</a>` : ""}</div><p class="p-err" role="alert" data-e2></p></div>
      <div class="p-nav"><button type="button" class="btn btn-ghost" data-back>${esc(T("back"))}</button></div>`}`;
    const re = $("[data-restart]"); if (re) { re.onclick = () => { Object.assign(S, { oem: "", concerns: null, role: "", suggest: [], other: "", note: "", consent: false }); sent = false; go(0); }; return; }      // name, email and country stay for the next one
    const show = () => { const x = letter(); $(".p-letter").innerHTML = `<b>${esc(x.subject)}</b>${esc(x.body)}`; };
    $$("[data-k]").forEach(i => { i.value = S[i.dataset.k]; i.oninput = i.onchange = () => { S[i.dataset.k] = i.value; show(); }; });
    combo($("#p-country"), Object.entries(D.countries).map(([id, n]) => ({ id, label: n[L], keys: [...new Set([...Object.values(n).map(fold), id.toLowerCase()])] })).sort((a, z) => a.label.localeCompare(z.label, L)), h => { S.country = h ? h.id : ""; show(); });
    show(); $("[data-back]").onclick = () => go(1);
    const send = $("#p-send"); if (send) send.onchange = () => { S.send = send.value; };      // for companies that don't read this language; signatures always use the language that was read
    const e2 = e => { $("[data-e2]").textContent = T("err", { e: reason(e) }); };
    $("[data-copy]").onclick = async ev => { const btn = ev.currentTarget, x = letter(S.send); try { await navigator.clipboard.writeText(`${x.subject}\n\n${x.body}`); btn.textContent = T("copied"); say(T("copied")); setTimeout(() => { btn.textContent = T("copy"); }, 1800); } catch (e) { e2(e); } };
    const mail = $("[data-mail]"); if (mail) mail.onclick = () => { const x = letter(S.send); location.href = `mailto:?subject=${encodeURIComponent(x.subject)}&body=${encodeURIComponent(x.body.replace(/\n/g, "\r\n"))}`; };
    const pdf = $("[data-pdf]");
    if (pdf) pdf.onclick = async () => { pdf.disabled = true; try {
      const r = await fetch("/api/petition/letter.pdf", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ...payload(), lang: S.send || L }) });
      if (!r.ok) throw new Error((await r.json()).error);
      const u = URL.createObjectURL(await r.blob()); Object.assign(document.createElement("a"), { href: u, download: `request-${S.oem}.pdf` }).click(); setTimeout(() => URL.revokeObjectURL(u), 5000);
    } catch (e) { e2(e); } pdf.disabled = false; };
    if (!D.signing) return;
    const f = $("form"), m = $("#p-mail");
    for (const ev of ["input", "change"]) m.addEventListener(ev, () => { const [u, d] = m.value.trim().toLowerCase().split("@"), fix = TYPO[d], p = $(".p-mean"); if ((p.dataset.for || "") === (fix ? m.value : "")) return; p.dataset.for = fix ? m.value : ""; p.innerHTML = fix ? `<button type="button" class="p-link">${esc(T("mean", { x: `${u}@${fix}` }))}</button>` : ""; if (fix) p.firstChild.onclick = () => { m.value = S.email = `${u}@${fix}`; p.textContent = ""; p.dataset.for = ""; m.focus(); }; });
    $$("[data-c]").forEach(c => { c.onchange = () => { S[c.dataset.c] = c.checked; }; });
    f.onsubmit = async ev => { ev.preventDefault(); const btn = f.querySelector(".p-main"), err = f.querySelector(".p-err"); err.textContent = "";
      $$("[data-k]").forEach(i => { S[i.dataset.k] = i.value; });                                   // some browsers autofill without an event
      if ($("#p-country").value.trim() && !S.country) { err.textContent = T("choose_c"); $("#p-country").focus(); return; }
      btn.disabled = true;
      try { await post("/api/petition/sign", { ...payload(), email: S.email.trim(), consent: S.consent, share: S.share, updates: S.updates, website: f.website.value }); sent = true; draw(true); say(T("sent_t")); }
      catch (e) { err.textContent = T("err", { e: reason(e) }); btn.disabled = false; const bad = !S.name.trim() ? "#p-name" : !m.checkValidity() || !m.value ? "#p-mail" : !S.consent ? "[data-c=consent]" : ""; if (bad) $(bad).focus(); } };
  }

  /* ---------------------------------------------------------------- links from emails: a click is needed, so mail scanners can't confirm */
  function link(kind, tok) {
    history.replaceState(null, "", location.pathname + location.search);
    app.innerHTML = `<section class="p-body" style="border-top:1px solid var(--line);border-radius:16px"><h2>${esc(T(`${kind}_t`))}</h2><p class="p-err" role="alert"></p><div class="p-nav"><button class="btn">${esc(T(`${kind}_b`))}</button></div></section>`;
    $(".btn").onclick = async e => { e.target.disabled = true; try { await post(`/api/petition/${kind}`, { token: tok }); $(".p-body").innerHTML = `<h2>${esc(T(`${kind}_ok`))}</h2>`; say(T(`${kind}_ok`)); } catch { $(".p-err").textContent = T("bad_link"); } };
  }

  async function start() {
    L = P.pick();
    if (demo) D = demo;
    else {
      const [b, c] = await Promise.all([P.load(L), fetch("/api/config").then(r => r.json()).catch(() => ({}))]);
      D = b; if (c.theme) document.documentElement.dataset.theme = c.theme.id; if (c.brand) document.getElementById("p-brand").textContent = c.brand;
    }
    P.menu(L, async l => { try { if (!D.ui[l]) D = await P.load(l); } catch { P.show(L); return; } L = l; S.send = ""; if (D.enabled) draw(); });
    P.show(L);
    const m = /^#(confirm|withdraw)=([\w-]{20,60})$/.exec(location.hash);
    if (!D.enabled && !m) { app.innerHTML = `<h1 style="font-size:32px">${esc(D.ui[L].closed)}</h1>`; return; }
    if (m) { if (!D.ui[L].confirm_t) { app.textContent = D.ui[L].closed; return; } return link(m[1], m[2]); }
    if (demo && G.claude?.hot) {                                                  // the preview page keeps its place when it is updated
      G.claude.hot.snapshot(() => ({ v: 2, S: { ...S, email: "" }, step, L })); await new Promise(r => G.claude.hot.ready(d => { if (d?.v === 2) { Object.assign(S, d.S); step = d.step || 0; L = d.L || L; } r(); }));
    }
    if (oem()) { if (!S.concerns) { choose(S.oem); step = 1; } } else { S.oem = ""; step = 0; }       // ?maker=asus skips the first step
    draw();
  }
  start().catch(() => { app.textContent = "The petition can't be loaded right now. Please try again in a moment."; });
})(typeof window !== "undefined" ? window : globalThis);
