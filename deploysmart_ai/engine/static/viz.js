/* DeploySmart AI - result visuals: the readiness gravity well and the incident stress test.
 * Self-contained (canvas, no libraries, no network), deterministic (no Math.random), theme-aware (reads the CSS tokens),
 * honours prefers-reduced-motion (one still frame, no loop) and always comes with a text table of the same data.
 * Industry figures are drawn only when the server says a real benchmark exists; otherwise the page says so. */
(() => {
"use strict";
const D = () => window.DS;
const TT = (k, p) => D().T(k, p || {});
const READY = 75;                                     // the "Leading" level boundary used everywhere else on the page
const css = (n, f) => (getComputedStyle(document.documentElement).getPropertyValue(n) || "").trim() || f;
const hash = (s) => { let h = 2166136261; for (const c of String(s)) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } return (h >>> 0) / 4294967296; };
const short = (s) => String(s).split(/ &|,|、|与|和| و| y | et /)[0].trim();
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

/** Pure geometry, exported for the tests: distance from the core (0 = ready) for a score, as a fraction of the radius. */
function distance(score) { return clamp(1 - score / 100, 0, 1); }
function layout(dims, overall, bench) {
  const rows = {}; ((bench && bench.available && bench.rows) || []).forEach(r => { rows[r.dimension] = r.benchmark; });
  return {
    you: { score: overall, d: distance(overall), phase: -Math.PI / 4 },
    ring: distance(READY),
    dims: dims.map((d, i) => ({ id: d.id, name: d.name, color: d.color, score: d.score, d: distance(d.score),
      phase: (2 * Math.PI * i) / dims.length + hash(d.id) * 0.4, peer: rows[d.name] != null ? rows[d.name] : null })),
  };
}

function frame(host, label) {
  const cv = document.createElement("canvas");
  cv.setAttribute("role", "img"); cv.setAttribute("aria-label", label);
  cv.className = "viz-canvas"; host.appendChild(cv);
  return cv;
}
/** Run `draw(t, ctx, w, h)` on a loop that stops when hidden, offscreen or reduced-motion. Returns {play,pause,playing,redraw}. */
function loop(cv, draw, opts) {
  const ctx = cv.getContext("2d"); let w = 0, h = 0, raf = 0, t0 = 0, t = 0, on = !D().reduced, vis = true;
  const size = () => { const r = cv.getBoundingClientRect(); const dpr = Math.min(2, window.devicePixelRatio || 1);
    w = Math.max(240, Math.round(r.width)); h = opts.height(w); cv.style.height = h + "px"; cv.width = w * dpr; cv.height = h * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0); };
  const paint = () => { ctx.clearRect(0, 0, w, h); draw(t, ctx, w, h); };
  const tick = (now) => { raf = 0; if (!on || !vis || document.hidden) return; if (!t0) t0 = now; t += Math.min(0.05, (now - t0) / 1000); t0 = now; paint(); raf = requestAnimationFrame(tick); };
  const api = { playing: () => on, redraw: paint,
    play() { on = true; t0 = 0; if (!raf) raf = requestAnimationFrame(tick); opts.onstate && opts.onstate(true); },
    pause() { on = false; if (raf) cancelAnimationFrame(raf); raf = 0; opts.onstate && opts.onstate(false); paint(); },
    seek(v) { t = v; paint(); }, time: () => t };
  size(); paint();
  if (window.ResizeObserver) new ResizeObserver(() => { size(); paint(); }).observe(cv.parentElement);
  if (window.IntersectionObserver) new IntersectionObserver(es => { vis = es[0].isIntersecting; if (vis && on && !raf) { t0 = 0; raf = requestAnimationFrame(tick); } }).observe(cv);
  document.addEventListener("visibilitychange", () => { if (!document.hidden && on && !raf) { t0 = 0; raf = requestAnimationFrame(tick); } });
  if (on) raf = requestAnimationFrame(tick);
  return api;
}

/* ------------------------------------------------------------------ gravity well */
function well(a, host) {
  const { esc } = D(), r = a.result, dims = r.dimensions || [];
  if (!host || !dims.length) return;
  const bench = (r.journey_plan && r.journey_plan.benchmark) || null;
  const L = layout(dims, r.overall, bench);
  const weakest = [...L.dims].sort((x, y) => x.score - y.score)[0];
  const state = { lift: weakest.score };                         // what-if value for the weakest area only
  const gap = Math.max(0, READY - r.overall);
  host.innerHTML = `<div class="kicker">${esc(TT("viz_kicker"))}</div><h2>${esc(TT("viz_title"))}</h2><p class="muted">${esc(TT("viz_lead"))}</p>
    <div class="viz-card"><div class="viz-stage"></div>
    <div class="viz-bar"><button type="button" class="viz-btn viz-toggle" aria-pressed="false"></button>
      <span class="viz-gap" role="status">${esc(gap > 0 ? TT("viz_gap", { n: gap.toFixed(0) }) : TT("viz_inside"))}</span></div>
    <label class="viz-whatif"><span>${esc(TT("viz_whatif", { dim: weakest.name }))}</span>
      <input type="range" min="${Math.round(weakest.score)}" max="100" value="${Math.round(weakest.score)}" step="1" aria-valuetext="${esc(TT("viz_whatif_val", { dim: weakest.name, v: Math.round(weakest.score) }))}">
      <output>${esc(TT("viz_whatif_val", { dim: weakest.name, v: Math.round(weakest.score) }))}</output></label>
    <p class="muted viz-note">${esc(TT("viz_whatif_note"))}</p>
    <p class="muted viz-note">${esc(bench && bench.available ? "" : ((bench && bench.text) || TT("viz_nopeer")))}</p>
    <details class="viz-table"><summary>${esc(TT("viz_table"))}</summary><table><thead><tr><th>${esc(TT("viz_th_dim"))}</th><th>${esc(TT("viz_th_score"))}</th>${bench && bench.available ? `<th>${esc(TT("viz_th_peer"))}</th>` : ""}</tr></thead>
      <tbody>${L.dims.map(d => `<tr><td>${esc(d.name)}</td><td>${d.score.toFixed(0)}</td>${bench && bench.available ? `<td>${d.peer == null ? "–" : Number(d.peer).toFixed(0)}</td>` : ""}</tr>`).join("")}</tbody></table></details></div>`;
  const stage = host.querySelector(".viz-stage");
  const cv = frame(stage, TT("viz_aria", { score: r.overall.toFixed(0) }));
  const tg = host.querySelector(".viz-toggle"), rng = host.querySelector("input[type=range]"), out = host.querySelector("output");
  const rtl = D().rtl && D().rtl();
  const draw = (t, ctx, w, h) => {
    const ink = css("--ink", "#ddd"), ink2 = css("--ink2", "#999"), track = css("--track", "rgba(128,128,128,.3)"), green = css("--green", "#22C55E"),
      core = css("--teal", "#14B8A6"), ac = css("--viz-a", "#5EEAD4"), tilt = 0.52;
    const cx = w / 2, cy = h * 0.5, R = Math.min(w * 0.46, h * 0.9 / (2 * tilt) * 0.98), c0 = 16;
    const rad = (d) => c0 + (R - c0) * d;
    const well = (rr) => 46 * Math.exp(-Math.pow(rr / (0.34 * R), 2));                // depth of the funnel at screen radius rr
    const P = (rr, th) => [cx + rr * Math.cos(th), cy + rr * Math.sin(th) * tilt + well(rr)];
    ctx.lineWidth = 1; ctx.strokeStyle = track; ctx.fillStyle = "transparent";
    for (let k = 1; k <= 9; k++) { const rr = (R * k) / 9; ctx.beginPath(); for (let s = 0; s <= 72; s++) { const [x, y] = P(rr, (s / 72) * 2 * Math.PI); s ? ctx.lineTo(x, y) : ctx.moveTo(x, y); } ctx.stroke(); }
    for (let k = 0; k < 24; k++) { const th = (k / 24) * 2 * Math.PI; ctx.beginPath(); for (let s = 0; s <= 24; s++) { const [x, y] = P((R * s) / 24, th); s ? ctx.lineTo(x, y) : ctx.moveTo(x, y); } ctx.stroke(); }
    // ready ring
    ctx.setLineDash([6, 5]); ctx.strokeStyle = green; ctx.lineWidth = 1.6; ctx.beginPath();
    for (let s = 0; s <= 96; s++) { const [x, y] = P(rad(L.ring), (s / 96) * 2 * Math.PI); s ? ctx.lineTo(x, y) : ctx.moveTo(x, y); } ctx.stroke(); ctx.setLineDash([]);
    ctx.font = "600 11px system-ui, sans-serif"; ctx.fillStyle = green; ctx.textAlign = "center";
    const [rx, ry] = P(rad(L.ring), -Math.PI / 2); ctx.fillText(TT("viz_ring", { n: READY }), rx, ry - 6);
    // core
    const [ox, oy] = P(0, 0); const g = ctx.createRadialGradient(ox, oy, 2, ox, oy, 26); g.addColorStop(0, core); g.addColorStop(1, "transparent");
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(ox, oy, 26, 0, 7); ctx.fill(); ctx.fillStyle = core; ctx.beginPath(); ctx.arc(ox, oy, 7, 0, 7); ctx.fill();
    ctx.fillStyle = ink2; ctx.font = "600 10px system-ui, sans-serif"; ctx.fillText(TT("viz_core"), ox, oy - 14);
    // bodies (Kepler-ish: nearer = faster; the angle is fixed in the still frame)
    const spin = (d, ph, k) => ph + (D().reduced ? 0 : t * k / Math.sqrt(0.25 + d));
    const pos = L.dims.map(d => { const dd = d.id === weakest.id ? distance(state.lift) : d.d; const th = spin(dd, d.phase, 0.16); const [x, y] = P(rad(dd), th); return { d, x, y, th, dd }; });
    pos.forEach(p => {
      if (p.d.peer != null) { const [px, py] = P(rad(distance(p.d.peer)), p.th); ctx.strokeStyle = ink2; ctx.lineWidth = 1; ctx.setLineDash([2, 3]); ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(px, py); ctx.stroke(); ctx.setLineDash([]);
        ctx.strokeStyle = ink; ctx.beginPath(); ctx.moveTo(px, py - 5); ctx.lineTo(px + 5, py); ctx.lineTo(px, py + 5); ctx.lineTo(px - 5, py); ctx.closePath(); ctx.stroke(); }
    });
    // you: trail then marker
    const yth = spin(L.you.d, L.you.phase, 0.1); ctx.lineWidth = 2;
    for (let k = 10; k >= 1; k--) { const [x, y] = P(rad(L.you.d), yth - k * 0.05 * (D().reduced ? 0 : 1)); ctx.globalAlpha = 0.04 * (11 - k); ctx.fillStyle = ac; ctx.beginPath(); ctx.arc(x, y, 9, 0, 7); ctx.fill(); }
    ctx.globalAlpha = 1;
    pos.forEach(p => { ctx.fillStyle = p.d.color; ctx.beginPath(); ctx.arc(p.x, p.y, 6, 0, 7); ctx.fill(); ctx.strokeStyle = css("--card", "#fff"); ctx.lineWidth = 1.5; ctx.stroke(); });
    const [yx, yy] = P(rad(L.you.d), yth); ctx.strokeStyle = ac; ctx.lineWidth = 3; ctx.fillStyle = css("--card", "#0b1220"); ctx.beginPath(); ctx.arc(yx, yy, 11, 0, 7); ctx.fill(); ctx.stroke();
    ctx.fillStyle = ink; ctx.font = "700 10px system-ui, sans-serif"; ctx.fillText(L.you.score.toFixed(0), yx, yy + 3.5);
    ctx.font = "600 11px system-ui, sans-serif";
    // labels last so they stay readable; nudge those that would collide
    const placed = [];
    [...pos.map(p => ({ x: p.x, y: p.y - 12, txt: short(p.d.name) + " " + (p.d.id === weakest.id ? state.lift : p.d.score).toFixed(0), c: ink2 })), { x: yx, y: yy - 18, txt: TT("viz_you"), c: ink }].forEach(l => {
      const hw = ctx.measureText(l.txt).width / 2, x = clamp(l.x, hw + 4, w - hw - 4); let y = l.y;
      for (let n = 0; n < 6 && placed.some(q => Math.abs(q.x - x) < q.hw + hw + 2 && Math.abs(q.y - y) < 13); n++) y += n % 2 ? -14 * (n + 1) / 2 * 2 : 14 * (n + 2) / 2;
      placed.push({ x, y, hw }); ctx.fillStyle = l.c; ctx.fillText(l.txt, x, y); });
  };
  const sync = (on) => { tg.textContent = on ? TT("viz_pause") : TT("viz_play"); tg.setAttribute("aria-pressed", String(!on)); };
  const L2 = loop(cv, draw, { height: w => clamp(Math.round(w * 0.62), 300, 440), onstate: sync });
  sync(L2.playing()); if (D().reduced) tg.hidden = true;
  tg.onclick = () => (L2.playing() ? L2.pause() : L2.play());
  rng.oninput = () => { state.lift = Number(rng.value); const txt = TT("viz_whatif_val", { dim: weakest.name, v: state.lift }); out.textContent = txt; rng.setAttribute("aria-valuetext", txt); L2.redraw(); };
  return L2;
}

/* ------------------------------------------------------------------ incident stress test */
const SCEN = [["rsk_a1", "rsk_s2"], ["rsk_a2", "rsk_r1"], ["rsk_a3", "rsk_d1"], ["rsk_r1", "rsk_d3", "rsk_s1"], ["rsk_s3", "rsk_r3"]];
const klass = (lv) => (lv <= 1 ? "fail" : lv === 2 ? "slow" : "hold");
/** Pure: the verdict of every incident from the who-map (the weakest owner decides). Exported for the tests. */
function verdicts(who) {
  const lv = {}; (who || []).forEach(w => { lv[w.qid] = w.level; });
  return SCEN.map((qs, i) => { const owners = qs.map(q => ({ qid: q, level: lv[q] == null ? 0 : lv[q] })); const worst = owners.reduce((m, o) => (o.level < m.level ? o : m), owners[0]);
    return { id: i + 1, owners, weakest: worst, result: klass(worst.level) }; });
}
function stress(host, ctx) {
  if (!host || !ctx || !ctx.who_map || !ctx.who_map.length) return;
  const { esc } = D(), V = verdicts(ctx.who_map), scale = ctx.scale || [];
  const label = (lv) => (scale[lv] || {}).label || String(lv);
  const N = V.length, BEAT = 4.2;                                    // seconds per incident at 1x
  const holds = V.filter(v => v.result === "hold").length;
  host.innerHTML = `<div class="kicker" style="margin-top:34px">${esc(TT("st_kicker"))}</div><h2>${esc(TT("st_title"))}</h2><p class="muted">${esc(TT("st_lead"))}</p>
    <div class="viz-card"><div class="viz-stage"></div>
    <div class="viz-bar" role="group"><button type="button" class="viz-btn viz-btn-main st-play"></button><button type="button" class="viz-btn st-step">${esc(TT("st_step"))}</button>
      <button type="button" class="viz-btn st-reset">${esc(TT("st_reset"))}</button><span class="viz-gap" role="status" aria-live="polite">${esc(TT("st_ready"))}</span></div>
    <div class="st-strip">${V.map(v => `<button type="button" class="st-cell" data-i="${v.id - 1}" data-r="idle"><b>${esc(TT("st_sc_" + v.id))}</b><i></i></button>`).join("")}</div>
    <details class="viz-table"><summary>${esc(TT("st_th_result"))}</summary><table><thead><tr><th>${esc(TT("st_th_inc"))}</th><th>${esc(TT("st_th_result"))}</th><th>${esc(TT("st_th_weak"))}</th></tr></thead>
    <tbody>${V.map(v => `<tr><td>${esc(TT("st_sc_" + v.id))}</td><td>${esc(TT("st_s_" + v.result))}</td><td>${esc(label(v.weakest.level))}</td></tr>`).join("")}</tbody></table></details>
    <p class="viz-sum"><b>${esc(TT("st_sum", { n: holds, m: N }))}</b></p></div>`;
  const cv = frame(host.querySelector(".viz-stage"), TT("st_aria"));
  const btn = host.querySelector(".st-play"), say = host.querySelector(".viz-gap"), cells = [...host.querySelectorAll(".st-cell")];
  const col = { hold: () => css("--green", "#22C55E"), slow: () => css("--amber", "#F59E0B"), fail: () => css("--red", "#EF4444") };
  let ready = false, last = "";                                       // last = what the outcome strip currently shows
  const draw = (t, c, w, h) => {
    const ink = css("--ink", "#ddd"), ink2 = css("--ink2", "#999"), track = css("--track", "rgba(128,128,128,.4)"), acc = css("--viz-a", "#5EEAD4"), card = css("--card", "#111");
    const idx = Math.min(N - 1, Math.floor(t / BEAT)), ph = ready ? (t - idx * BEAT) / BEAT : 0, v = V[idx];
    const xs = [w * 0.1, w * 0.5, w * 0.9], k = v.owners.length, ys = v.owners.map((_, i) => h * (0.2 + 0.6 * (k === 1 ? 0.5 : i / (k - 1))));
    const ease = (x) => clamp(x, 0, 1), segA = ease(ph / 0.35), segB = ease((ph - 0.3) / 0.35), segC = ease((ph - 0.62) / 0.3);
    const failed = v.owners.map(o => klass(o.level) === "fail");
    // links: trigger -> owners -> business
    c.lineWidth = 2; c.lineCap = "round";
    v.owners.forEach((o, i) => {
      const cl = col[klass(o.level)]();
      [[xs[0], h / 2, xs[1], ys[i], segA, acc], [xs[1], ys[i], xs[2], h / 2, segB, cl]].forEach(([x1, y1, x2, y2, f, cc]) => {
        c.strokeStyle = track; c.beginPath(); c.moveTo(x1, y1); c.lineTo(x2, y2); c.stroke();
        if (ready && f > 0) { c.strokeStyle = cc; c.beginPath(); c.moveTo(x1, y1); c.lineTo(x1 + (x2 - x1) * f, y1 + (y2 - y1) * f); c.stroke(); } });
    });
    const node = (x, y, r, fill, txt, sub, broken) => { c.fillStyle = card; c.strokeStyle = fill; c.lineWidth = 3; c.beginPath(); c.arc(x, y, r, 0, 7); c.fill(); c.stroke();
      if (broken) { c.strokeStyle = fill; c.lineWidth = 2; c.beginPath(); c.moveTo(x - r * 0.5, y - r * 0.5); c.lineTo(x + r * 0.5, y + r * 0.5); c.moveTo(x + r * 0.5, y - r * 0.5); c.lineTo(x - r * 0.5, y + r * 0.5); c.stroke(); }
      c.fillStyle = ink; c.font = "600 11px system-ui, sans-serif"; c.textAlign = "center"; c.fillText(txt, clamp(x, 56, w - 56), y + r + 15); if (sub) { c.fillStyle = ink2; c.font = "11px system-ui, sans-serif"; c.fillText(sub, clamp(x, 56, w - 56), y + r + 29); } };
    node(xs[0], h / 2, 15, css("--teal", "#14B8A6"), TT("st_trigger"), short(TT("st_sc_" + v.id)).slice(0, 34), false);
    v.owners.forEach((o, i) => { const kl = klass(o.level), shown = ready && segA > 0.9; node(xs[1], ys[i], 13, shown ? col[kl]() : track, TT("st_owner"), shown ? label(o.level) : "", shown && kl === "fail" && segB > 0.4); });
    const biz = ready && segC > 0 ? col[v.result]() : track; node(xs[2], h / 2, 17, biz, TT("st_biz"), ready && segC > 0.5 ? TT("st_s_" + v.result) : "", ready && segC > 0.5 && v.result === "fail");
    if (ready && segC > 0.2 && failed.some(Boolean)) { c.strokeStyle = col.fail(); c.globalAlpha = 0.35 * (1 - segC); c.lineWidth = 3; c.beginPath(); c.arc(xs[2], h / 2, 17 + 26 * segC, 0, 7); c.stroke(); c.globalAlpha = 1; }
    // outcome strip progress is in the DOM; keep it in step with the canvas
    const key = `${ready}:${idx}:${ph > 0.9}`; if (key !== last) { last = key; mark(idx, ph > 0.9); }
  };
  const mark = (idx, done) => cells.forEach((el, i) => { el.dataset.r = i < idx || (i === idx && done) ? V[i].result : (i === idx && ready ? "run" : "idle"); el.setAttribute("aria-current", i === idx && ready ? "step" : "false"); });
  const sync = (on) => { btn.textContent = on ? TT("st_pause") : TT("st_play"); btn.setAttribute("aria-pressed", String(on)); };
  const L2 = loop(cv, draw, { height: w => clamp(Math.round(w * 0.42), 230, 320), onstate: sync });
  L2.pause(); sync(false);                                            // never starts by itself: the visitor presses play
  const say1 = (i) => { say.textContent = `${TT("st_sc_" + (i + 1))}: ${TT("st_out_" + V[i].result)}`; };
  const at = (i, fin) => { ready = true; L2.seek(i * BEAT + (fin ? BEAT * 0.97 : 0.01)); mark(i, !!fin); say1(i); };
  btn.onclick = () => { if (L2.playing()) { L2.pause(); return; } if (!ready || L2.time() >= N * BEAT) { ready = true; L2.seek(0); } ready = true; last = ""; say1(Math.min(N - 1, Math.floor(L2.time() / BEAT))); L2.play(); };
  host.querySelector(".st-step").onclick = () => { L2.pause(); const cur = ready ? Math.floor(L2.time() / BEAT) : -1; at(Math.min(N - 1, cur + 1), true); };
  host.querySelector(".st-reset").onclick = () => { L2.pause(); ready = false; L2.seek(0); mark(0, false); say.textContent = TT("st_ready"); };
  cells.forEach(el => { el.onclick = () => { L2.pause(); at(Number(el.dataset.i), true); }; });
  if (D().reduced) { host.querySelector(".st-play").hidden = true; at(0, true); }
  const iv = setInterval(() => { if (!cv.isConnected) { clearInterval(iv); return; } if (L2.playing()) say1(Math.min(N - 1, Math.floor(L2.time() / BEAT))); }, 1500);
  return L2;
}

window.DSViz = { well, stress, layout, distance, verdicts, READY };
})();
