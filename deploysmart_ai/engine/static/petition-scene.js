/* The live picture of the petition: devices, the box in the middle (router, switch, host, car) and the services behind it.
   "Today" every light looks the same. "With controls" AI traffic is coral, everything else is blue, and a limit holds.
   Examples, not measurements. Runs only while visible; with reduced motion it stands still. */
(function () {
  "use strict";
  /* flow: [from, to, AI?, stopped?] */
  const P = {
    home: { flows: [[0, 0, 1], [1, 2], [2, 1, 1], [3, 1, 1, 1], [0, 2]] },
    work: { flows: [[0, 0, 1], [1, 0, 1, 1], [2, 1, 1], [3, 2], [0, 2]] },
    host: { hidden: "src", flows: [[0, 1, 1], [1, 0, 1], [1, 2, 1, 1], [2, 0], [3, 1]] },
    car: { flows: [[0, 0, 1], [1, 1, 1, 1], [2, 2], [3, 2]] } };
  const NS = "http://www.w3.org/2000/svg", calm = matchMedia("(prefers-reduced-motion: reduce)");
  const S = (n, a, kids) => { const e = document.createElementNS(NS, n); for (const k in a) e.setAttribute(k, a[k]); if (kids != null) (Array.isArray(kids) ? kids : [kids]).forEach(c => e.append(c)); return e; };

  /* long names take two lines, broken where the halves are most alike; what is still too wide gets smaller */
  function fit(x, room, two) {
    const wide = () => x.getBBox().width, name = x.textContent; if (!wide() || wide() <= room) return;
    const cuts = [...name.matchAll(/ |(?<=-)(?=\p{L})/gu)].map(m => m.index).sort((a, b) => Math.abs(a - name.length / 2) - Math.abs(b - name.length / 2));
    if (two && cuts.length) { const at = x.getAttribute("x"); x.textContent = ""; [name.slice(0, cuts[0]), name.slice(cuts[0]).trim()].forEach((q, j) => x.append(S("tspan", { x: at, dy: j ? 16 : -8 }, q))); }
    if (wide() > room) x.style.fontSize = `${Math.max(9.5, parseFloat(getComputedStyle(x).fontSize) * room / wide())}px`;
  }

  function mount(el, o) {
    const t = o.text;                                                                 // from petition/content
    const st = { place: o.place || "home", ctl: !!o.ctl, tall: null };
    el.classList.add("ps");
    el.innerHTML = `<div class="ps-bar"><div class="ps-seg" role="group" aria-label="${t.mode}"><button type="button" data-m="0">${t.today}</button><button type="button" data-m="1">${t.ctl}</button></div>
      <div class="ps-places" role="group" aria-label="${t.place}">${Object.keys(P).map(k => `<button type="button" data-p="${k}">${t.places[k]}</button>`).join("")}</div></div>
      <div class="ps-pic"></div><p class="ps-key"></p>
      <table class="ps-log"><thead><tr>${t.h.map(x => `<th scope="col">${x}</th>`).join("")}</tr></thead><tbody></tbody></table><p class="ps-eg">${t.eg}</p>`;
    const pic = el.querySelector(".ps-pic"); let packs = [], lights = [], raf = 0, seen = false, last = 0;

    function draw() {
      const p = { ...P[st.place], src: t.src[st.place], dst: t.dst[st.place] }, tall = st.tall, W = tall ? 340 : 720, Hh = tall ? 430 : 330;
      const svg = S("svg", { viewBox: `0 0 ${W} ${Hh}`, role: "img", "aria-label": t.alt });
      const nw = tall ? 142 : 158, nh = tall ? 40 : 46, dw = tall ? 106 : 166;
      const src = p.src.map((n, i) => tall ? { x: 22 + (i % 2) * 154, y: 6 + (i >> 1) * 50 } : { x: 6, y: 14 + i * 86 });
      const dst = p.dst.map((n, i) => tall ? { x: 4 + i * 113, y: 376 } : { x: W - dw - 6, y: 34 + i * 108 });
      const B = tall ? { x: 50, y: 178, w: 240, h: 108 } : { x: 268, y: 66, w: 184, h: 198 };
      const wires = S("g", { class: "ps-wires" }), dots = S("g"), names = S("g"), box = S("g");
      packs = []; lights = [];
      const curve = (a, b) => tall ? `M${a.x} ${a.y}C${a.x} ${(a.y + b.y) / 2} ${b.x} ${(a.y + b.y) / 2} ${b.x} ${b.y}` : `M${a.x} ${a.y}C${(a.x + b.x) / 2} ${a.y} ${(a.x + b.x) / 2} ${b.y} ${b.x} ${b.y}`;
      const n = p.flows.length;
      p.flows.forEach(([s, d, ai, stop], i) => {
        const u = (i + 1) / (n + 1), inn = tall ? { x: B.x + B.w * u, y: B.y } : { x: B.x, y: B.y + 24 + (B.h - 48) * u }, out = tall ? { x: B.x + B.w * u, y: B.y + B.h } : { x: B.x + B.w, y: inn.y };
        const from = tall ? { x: src[s].x + nw / 2, y: src[s].y + nh } : { x: src[s].x + nw, y: src[s].y + nh / 2 }, to = tall ? { x: dst[d].x + dw / 2, y: dst[d].y } : { x: dst[d].x, y: dst[d].y + nh / 2 };
        const side = s % 2 ? 1 : -1, ex = s % 2 ? 330 : 10, round = tall && s < 2;               // on a phone the upper row leaves sideways, so no line hides behind the row below
        const a = S("path", { d: round ? `M${src[s].x + (side > 0 ? nw : 0)} ${src[s].y + nh / 2}Q${ex} ${src[s].y + nh / 2} ${ex} ${src[s].y + nh}V${src[2].y + nh}C${ex} ${B.y - 10} ${inn.x} ${B.y - 34} ${inn.x} ${inn.y}` : curve(from, inn) }), b = S("path", { d: curve(out, to) }), halt = st.ctl && stop;
        if (halt) b.setAttribute("class", "cut");
        wires.append(a, b);
        const kind = st.ctl ? (ai ? "ai" : "ok") : "un";
        for (let k = 0; k < 2; k++) { const c = S("circle", { r: tall ? 5 : 6, class: `ps-dot ${kind}` }); dots.append(c); packs.push({ c, a, b, halt, i, off: (i * .37 + k * .5) % 1, sp: .17 + (i % 3) * .025 }); }
        const cols = Math.min(n, 5), lx = tall ? B.x + B.w * u : B.x + 28 + (B.w - 56) * i / (n - 1), ly = tall ? B.y + 80 : B.y + 130;
        const l = S("rect", { x: lx - 9, y: ly, width: 18, height: 10, rx: 3, class: `ps-light ${kind}` }); lights.push({ l, t: 0 }); box.append(l);
        if (halt) box.append(S("path", { class: "ps-gate", d: tall ? `M${out.x - 9} ${out.y + 5}h18` : `M${out.x + 5} ${out.y - 9}v18` }));
      });
      const ais = p.flows.filter(f => f[2]).length, cut = p.flows.filter(f => f[3]).length;
      box.prepend(S("rect", { x: B.x, y: B.y, width: B.w, height: B.h, rx: 12, class: "ps-box" }), S("text", { x: B.x + B.w / 2, y: B.y + (tall ? 32 : 52), class: "ps-name" }, t.box[st.place]),
        S("text", { x: B.x + B.w / 2, y: B.y + (tall ? 56 : 82), class: "ps-say" }, st.ctl ? t.sum.replace("{a}", ais).replace("{b}", cut) : t.busy));
      const node = (q, w, name, dark, cls) => names.append(S("g", { class: `ps-node ${dark ? "dark" : ""} ${cls || ""}` }, [S("rect", { x: q.x, y: q.y, width: w, height: nh, rx: 9 }), S("text", { x: q.x + w / 2, y: q.y + nh / 2 + 5 }, dark ? "?" : name)]));
      const aiEnd = (side, k) => p.flows.some(f => f[side] === k && f[2]) && (side === 1) === (p.hidden !== "src");
      p.src.forEach((x, k) => node(src[k], nw, x, !st.ctl && p.hidden === "src", st.ctl && aiEnd(0, k) ? "ai" : ""));
      p.dst.forEach((x, k) => node(dst[k], dw, x, !st.ctl && p.hidden !== "src", st.ctl && aiEnd(1, k) && p.hidden !== "src" ? "ai" : ""));
      svg.append(wires, dots, box, names); pic.replaceChildren(svg);
      names.querySelectorAll(".ps-node").forEach(g => fit(g.lastChild, +g.firstChild.getAttribute("width") - 12, true)); box.querySelectorAll("text").forEach(x => fit(x, B.w - 14));
      packs.forEach(q => { q.la = q.a.getTotalLength(); q.lb = q.b.getTotalLength(); });
      el.querySelectorAll("[data-m]").forEach(b => b.setAttribute("aria-pressed", (b.dataset.m === "1") === st.ctl));
      el.querySelectorAll("[data-p]").forEach(b => b.setAttribute("aria-pressed", b.dataset.p === st.place));
      el.querySelector(".ps-key").innerHTML = st.ctl ? `<span class="ai">${t.ai}</span><span class="ok">${t.other}</span>` : `<span class="un">${t.same}</span>`;
      el.querySelector("tbody").innerHTML = p.flows.filter(f => f[2]).slice(0, 3).map(([s, d, , no]) => { const h = !st.ctl; const q = `<i>${t.dark}</i>`;
        return `<tr><td>${h && p.hidden === "src" ? q : p.src[s]}</td><td>${h && p.hidden !== "src" ? q : p.dst[d]}</td><td class="${h ? "" : no ? "no" : "yes"}">${h ? q : no ? t.no : t.ok}</td></tr>`; }).join("");
      paint(0, true);
    }
    function paint(dt, still) {
      packs.forEach(q => {
        q.off = (q.off + dt * q.sp) % 1; const u = still && calm.matches ? (q.off < .5 ? .25 : .8) : q.off; let pt = null, op = 1;
        if (u < .42) pt = q.a.getPointAtLength(q.la * u / .42);
        else if (u > .58) { if (!q.halt) pt = q.b.getPointAtLength(q.lb * (u - .58) / .42); }
        else if (!q.lit) { q.lit = true; lights[q.i].t = 1; }
        if (u < .42) q.lit = false;
        if (u > .94) op = (1 - u) / .06; else if (u < .05) op = u / .05;
        q.c.setAttribute("opacity", pt ? op : 0); if (pt) { q.c.setAttribute("cx", pt.x); q.c.setAttribute("cy", pt.y); }
      });
      lights.forEach(x => { x.t = Math.max(0, x.t - dt * 2.2); x.l.style.opacity = calm.matches ? 1 : .35 + .65 * x.t; });
    }
    const loop = now => { raf = 0; if (!el.isConnected || !seen || calm.matches || document.hidden) return; paint(Math.min(.05, (now - last) / 1000)); last = now; raf = requestAnimationFrame(loop); };
    const wake = () => { if (!raf && seen) { last = performance.now(); raf = requestAnimationFrame(loop); } };
    el.addEventListener("click", e => { const b = e.target.closest("button"); if (!b) return; if (b.dataset.m) st.ctl = b.dataset.m === "1"; else if (b.dataset.p) st.place = b.dataset.p; else return; draw(); wake(); });
    new ResizeObserver(() => { const tall = el.clientWidth < 560; if (tall !== st.tall) { st.tall = tall; draw(); wake(); } }).observe(el);
    new IntersectionObserver(x => { seen = x[x.length - 1].isIntersecting; wake(); }).observe(el);
    document.addEventListener("visibilitychange", wake);
  }
  window.PetitionScene = { mount };
})();
