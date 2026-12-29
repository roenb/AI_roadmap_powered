/* Languages of the petition pages: which one to show, its texts, writing direction and the menu. Shared by the wizard and the information page. */
(function (G) {
  "use strict";
  const NAMES = { en: "English", de: "Deutsch", fr: "Français", es: "Español", vi: "Tiếng Việt", zh: "中文（简体）", ar: "العربية" };
  const LOCALE = { en: "en-GB", de: "de-DE", fr: "fr-FR", es: "es-ES", vi: "vi-VN", zh: "zh-CN", ar: "ar-EG-u-nu-latn" };
  const LABEL = { en: "Language", de: "Sprache", fr: "Langue", es: "Idioma", vi: "Ngôn ngữ", zh: "语言", ar: "اللغة" };
  const store = { get(k) { try { return localStorage.getItem(k); } catch { return null; } }, set(k, v) { try { localStorage.setItem(k, v); } catch { /* private mode */ } } };
  const pick = () => { for (const w of [new URLSearchParams(location.search).get("lang"), store.get("ds.lang"), ...(navigator.languages || [navigator.language])]) { const l = String(w || "").slice(0, 2).toLowerCase(); if (NAMES[l]) return l; } return "en"; };
  const load = l => fetch(`/api/petition/bundle?lang=${l}`).then(r => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json(); });
  function show(l) {
    document.documentElement.lang = l === "zh" ? "zh-Hans" : l; document.documentElement.dir = l === "ar" ? "rtl" : "ltr";
    const s = document.getElementById("p-lang"); if (s) { s.value = l; s.setAttribute("aria-label", LABEL[l]); }
  }
  function menu(l, change) {
    const s = document.getElementById("p-lang"); if (!s) return;
    s.innerHTML = Object.entries(NAMES).map(([k, n]) => `<option value="${k}" lang="${k}">${n}</option>`).join(""); s.value = l;
    s.onchange = () => { store.set("ds.lang", s.value); change(s.value); };
  }
  const day = (iso, l) => new Date(`${iso}T12:00:00Z`).toLocaleDateString(LOCALE[l], { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
  G.PetitionLang = { NAMES, pick, load, show, menu, day };
})(window);
