/* Leserführung (Phase 4, 29.12.2026): breite Tabellen auf schmalen Bildschirmen.
   Macht seitlich verschiebbare Tabellen erkennbar (Hinweiszeile, ausgeblendeter Rand in leserfuehrung.css)
   und per Tastatur erreichbar (tabindex, role="region", Name). Keine Animation, keine externen Dienste. */
(function () {
  "use strict";
  function behaelter(t) {
    for (let e = t.parentElement; e && e !== document.body; e = e.parentElement) {
      const o = getComputedStyle(e).overflowX;
      if (o === "auto" || o === "scroll") return e;
      if (e.tagName === "MAIN" || e.tagName === "SECTION" || e.tagName === "ARTICLE") break;
    }
    return null;
  }
  function name(t, b) {
    const c = t.querySelector("caption");
    if (c && c.textContent.trim()) return c.textContent.trim();
    let e = b;
    while (e) {
      let p = e.previousElementSibling;
      while (p) {
        if (/^H[2-4]$/.test(p.tagName)) return p.textContent.trim();
        const h = p.querySelector && p.querySelector("h2,h3,h4");
        if (h) return h.textContent.trim();
        p = p.previousElementSibling;
      }
      e = e.parentElement;
      if (!e || e.tagName === "MAIN") break;
    }
    return "Tabelle";
  }
  function rand(b) {
    b.classList.toggle("kk-mehr-links", b.scrollLeft > 2);
    b.classList.toggle("kk-mehr-rechts", b.scrollLeft + b.clientWidth < b.scrollWidth - 2);
  }
  function pruefen() {
    document.querySelectorAll("main table").forEach(function (t) {
      const b = behaelter(t);
      if (!b) return;
      const breit = b.scrollWidth > b.clientWidth + 2;
      const hin = b.previousElementSibling && b.previousElementSibling.classList.contains("kk-tabelle-hinweis") ? b.previousElementSibling : null;
      if (breit) {
        b.classList.add("kk-tabelle");
        if (!b.hasAttribute("tabindex")) b.setAttribute("tabindex", "0");
        if (!b.hasAttribute("role")) b.setAttribute("role", "region");
        if (!b.hasAttribute("aria-label")) b.setAttribute("aria-label", name(t, b) + ", seitlich verschiebbar");
        rand(b);
        if (!b.dataset.kkRand) { b.dataset.kkRand = "1"; b.addEventListener("scroll", function () { rand(b); }, { passive: true }); }
        if (!hin) {
          const p = document.createElement("p");
          p.className = "kk-tabelle-hinweis";
          p.setAttribute("aria-hidden", "true");
          p.textContent = "Tabelle seitlich verschiebbar \u2192";
          b.parentNode.insertBefore(p, b);
        }
      } else if (b.classList.contains("kk-tabelle")) {
        b.classList.remove("kk-tabelle", "kk-mehr-links", "kk-mehr-rechts");
        if (hin) hin.remove();
      }
    });
  }
  let z = 0;
  function spaeter() { clearTimeout(z); z = setTimeout(pruefen, 150); }
  function start() {
    pruefen();
    window.addEventListener("resize", spaeter);
    const m = document.querySelector("main");
    if (m && window.MutationObserver) new MutationObserver(function (l) {
      if (l.some(function (x) { return !(x.target.classList && x.target.classList.contains("kk-tabelle-hinweis")); })) spaeter();
    }).observe(m, { childList: true, subtree: true });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();
