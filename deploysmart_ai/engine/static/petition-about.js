/* "What the petition asks for": the live scene, three demos to operate, the product chart and the path of a signature.
   All texts, the product data and the sending threshold come from the petition bundle, so this page can't drift from the petition. */
(function () {
  "use strict";
  const P = window.PetitionLang, app = document.getElementById("a-app"), calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`), $ = (s, r = app) => r.querySelector(s), fill = (s, o) => s.replace(/\{(\w+)\}/g, (_, k) => o[k]);
  let D, L, tick = 0;
  /* a small mixing function, enough to show how a seal depends on everything before it (the product itself uses SHA-256) */
  const seal = s => { let h = 2166136261; for (const c of s) { h ^= c.codePointAt(0); h = Math.imul(h, 16777619); } h ^= h >>> 13; h = Math.imul(h, 1540483477); return ((h ^ (h >>> 15)) >>> 0).toString(16).padStart(8, "0").slice(0, 6); };
  const chain = list => { let p = ""; return list.map(e => (p = seal(p + e))); };

  function draw() {
    clearInterval(tick);
    const t = D.about[L], u = D.ui[L], X = D.solutions, F = ["see", "limit", "agent", "log", "open"], yes = i => F.filter(f => i[f] === "yes").length, k = Math.max(...X.items.map(yes));
    const date = P.day(X.checked, L);
    P.show(L); document.title = t.doc;
    const go = `<a class="btn" href="/petition">${esc(t.go)}</a>`;
    app.innerHTML = `
    <section class="a-hero"><h1>${esc(t.h1)}</h1><p>${esc(t.lead)}</p><div id="a-scene"></div><div class="a-go">${go}${D.signing ? "" : `<p>${esc(t.closed)}</p>`}</div></section>
    <section class="a-sec"><h2>${esc(t.ask_h)}</h2><p class="a-lead">${esc(t.ask_p)}</p>
      <div class="a-row"><div><h3>${esc(t.see_h)}</h3><p>${esc(t.see_p)}</p></div><div class="a-demo" id="d-see"><div class="ps-seg" role="group" aria-label="${esc(t.see_h)}"><button type="button" data-v="0" aria-pressed="true">${esc(t.see_a)}</button><button type="button" data-v="1" aria-pressed="false">${esc(t.see_b)}</button></div>
        <ul class="a-devs">${t.dev.map((d, i) => `<li class="${i < 4 ? "on" : ""}">${esc(d)}</li>`).join("")}</ul><p class="a-out" role="status"></p></div></div>
      <div class="a-row"><div><h3>${esc(t.log_h)}</h3><p>${esc(t.log_p)}</p></div><div class="a-demo" id="d-log"><ol class="a-chain"></ol><p class="a-out" role="status"></p><button type="button" class="p-small"></button></div></div>
      <div class="a-row"><div><h3>${esc(t.stop_h)}</h3><p>${esc(t.stop_p)}</p></div><div class="a-demo" id="d-stop"><label class="a-limit"><input type="checkbox" checked> ${esc(t.stop_l)}</label>
        <div class="a-run"><div class="a-track" aria-hidden="true"><i></i><b></b></div><div class="a-num"><span>0</span> ${esc(t.stop_n)}</div></div><p class="a-out" role="status">${esc(t.stop_0)}</p><button type="button" class="p-small">${esc(t.stop_g)}</button></div></div>
    </section>
    <section class="a-sec"><h2>${esc(t.cmp_h)}</h2><p class="a-lead">${esc(fill(t.cmp_p, { n: X.items.length, d: date, k }))}</p>
      <table class="a-mx"><thead><tr><td></td>${t.cmp_c.map(c => `<th scope="col"><span>${esc(c)}</span></th>`).join("")}</tr></thead>
        <tbody>${X.items.map(i => `<tr><th scope="row"><a href="${esc(i.source)}" target="_blank" rel="noopener noreferrer">${esc(i.title?.[L] || i.name)}</a><small>${esc(i[L])}</small></th>${F.map(f => `<td><i class="m-${i[f]}" title="${esc(t[i[f]])}"></i><span class="p-sr">${esc(t[i[f]])}</span></td>`).join("")}</tr>`).join("")}</tbody>
        <tfoot><tr><th scope="row">${esc(t.cmp_want)}</th>${F.map(() => `<td><i class="m-yes"></i><span class="p-sr">${esc(t.yes)}</span></td>`).join("")}</tr></tfoot></table>
      <p class="a-key"><span><i class="m-yes"></i>${esc(t.yes)}</span><span><i class="m-part"></i>${esc(t.part)}</span><span><i class="m-no"></i>${esc(t.no)}</span></p><p class="a-note">${esc(t.cmp_note)}</p></section>
    <section class="a-sec"><h2>${esc(t.way_h)}</h2><div class="a-way"><ol>${t.way.map(([a, b]) => `<li><h3>${esc(fill(a, { k: D.send_from }))}</h3><p>${esc(fill(b, { n: D.oems.length }))}</p></li>`).join("")}</ol>
      <div class="a-sheet"><div class="a-dots" aria-hidden="true">${"<i></i>".repeat(100)}</div><p class="a-out"></p><button type="button" class="p-small">${esc(t.again)}</button></div></div></section>
    <section class="a-sec a-facts"><div><h3>${esc(t.priv_h)}</h3><p>${esc(t.priv)}</p></div><div><h3>${esc(u.limits_t)}</h3><p>${esc(u.limits)}</p></div><div><h3>${esc(u.who_t)}</h3><p>${esc(u.who.replace("{brand_note}", u.brand_note))}</p></div></section>
    <section class="a-end"><h2>${esc(t.end)}</h2>${go}</section>`;
    window.PetitionScene.mount($("#a-scene"), { text: D.scene[L] });

    const see = $("#d-see"), cover = v => { see.querySelectorAll("li").forEach((li, i) => { li.style.transitionDelay = calm ? "0s" : `${v ? i * 45 : 0}ms`; li.classList.toggle("on", !!v || i < 4); }); $(".a-out", see).textContent = fill(t.see_n, { a: v ? 12 : 4, b: 12 }); see.querySelectorAll("button").forEach(b => b.setAttribute("aria-pressed", +b.dataset.v === v)); };
    see.querySelectorAll("button").forEach(b => { b.onclick = () => cover(+b.dataset.v); }); cover(0);

    const log = $("#d-log"), good = chain(t.log_e); let bad = false;
    const rec = () => { const now = bad ? t.log_e.map((e, i) => i === 2 ? t.log_x : e) : t.log_e, s = chain(now);
      $("ol", log).innerHTML = now.map((e, i) => `<li class="${s[i] === good[i] ? "" : "bad"}"><span>${esc(e)}</span><code>${s[i]}</code></li>`).join("");
      $(".a-out", log).textContent = bad ? t.log_bad : t.log_ok; $(".a-out", log).classList.toggle("warn", bad); $("button", log).textContent = bad ? t.log_r : t.log_b; };
    $("button", log).onclick = () => { bad = !bad; rec(); }; rec();

    const run = $("#d-stop"), lim = $("input", run), btn = $("button", run), out = $(".a-out", run), num = $(".a-num span", run), bar = $(".a-track i", run); let n = 0;
    const show = () => { num.textContent = n; bar.style.width = `${n / 4}%`; bar.classList.toggle("over", n > 20); $(".a-track b", run).hidden = !lim.checked; };
    const halt = m => { clearInterval(tick); tick = 0; out.textContent = fill(m, { n }); btn.textContent = t.stop_g; lim.disabled = false; };
    btn.onclick = () => { if (tick) return halt(t.stop_4); n = 0; lim.disabled = true; out.textContent = t.stop_1; btn.textContent = t.stop_s; show();
      tick = setInterval(() => { n += lim.checked ? 1 : n < 40 ? 1 : 4; show(); if (lim.checked && n >= 20) halt(t.stop_2); else if (n >= 400) halt(t.stop_3); }, 60); };
    lim.onchange = () => { n = 0; show(); out.textContent = t.stop_0; }; show();

    const sheet = $(".a-sheet"), dots = [...sheet.querySelectorAll(".a-dots i")], cap = $(".a-out", sheet); let raf = 0;
    const set = m => { dots.forEach((d, i) => d.classList.toggle("on", i < m)); sheet.classList.toggle("sent", m >= 100); cap.textContent = m >= 100 ? t.way_s : fill(t.way_c, { n: Math.round(m * D.send_from / 100), k: D.send_from }); };
    const play = () => { cancelAnimationFrame(raf); if (calm) return set(100); const t0 = performance.now(), f = now => { const m = Math.min(100, Math.floor((now - t0) / 32)); set(m); if (m < 100 && sheet.isConnected) raf = requestAnimationFrame(f); }; f(t0); };
    $("button", sheet).onclick = play; set(0); const io = new IntersectionObserver(e => { if (e[0].isIntersecting) { io.disconnect(); play(); } }, { threshold: .5 }); io.observe(sheet);
  }
  (async () => {
    L = P.pick();
    const [b, c] = await Promise.all([P.load(L), fetch("/api/config").then(r => r.json()).catch(() => ({}))]);
    D = b; if (c.theme) document.documentElement.dataset.theme = c.theme.id; if (c.brand) document.getElementById("p-brand").textContent = c.brand;
    P.menu(L, async l => { try { if (!D.ui[l]) D = await P.load(l); } catch { P.show(L); return; } L = l; if (D.enabled) draw(); });
    P.show(L);
    if (!D.enabled) { app.innerHTML = `<h1 class="a-off">${esc(D.ui[L].closed)}</h1>`; return; }
    draw();
  })().catch(() => { app.textContent = "This page can't be loaded right now. Please try again in a moment."; });
})();
