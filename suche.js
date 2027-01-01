/* Kaffee und Kommiss: ausklappbares Suchfeld in der Kopfleiste (Muster „Search Expand“, 21.12.2026).
   Original im Repo kaffeeundkommiss/kaffeeundkommiss.github.io. Alle Seiten aller Repos binden dieselbe Datei ein:
     <script src="https://kaffeeundkommiss.github.io/suche.js" defer></script>
   Das Skript setzt eine Lupe rechts in die Leiste (.kk-leiste .kk-in). Ein Klick klappt das Feld auf,
   Treffer erscheinen in einer Liste unter der Leiste. Der Index (suche.json) wird erst beim Öffnen geladen;
   er entsteht mit werkzeuge/suche.py aus den Live-Seiten der Sitemap.
   Bereich: Auf Bereichsseiten (Klasse kk-b-gesch/-sipo/-poli/-wirt am <html>) sucht das Feld zuerst im eigenen
   Bereich; über die Knöpfe darunter lässt sich auf „Alle“ oder einen anderen Bereich umschalten.
   Tasten: „/“ oder Strg/⌘+K öffnet, Pfeil hoch/runter wählt, Enter öffnet den Treffer, Esc schließt. */
(function () {
  "use strict";
  var in_ = document.querySelector(".kk-leiste .kk-in");
  if (!in_ || document.querySelector(".kk-suche")) return;
  var leiste = in_.parentNode;

  var skript = document.currentScript;
  var INDEX = new URL("suche.json", (skript && skript.src) || "https://kaffeeundkommiss.github.io/suche.js").href;
  var HOST = "https://kaffeeundkommiss.github.io";
  var BEREICHE = { g: "Geschichte", s: "Sicherheitspolitik", p: "Politik", w: "Wirtschaft" };
  var KLASSEN = { "kk-b-gesch": "g", "kk-b-sipo": "s", "kk-b-poli": "p", "kk-b-wirt": "w" };
  var MAX = 12; // Startwert: Treffer, die zuerst gezeigt werden

  var eigener = "";
  var hk = (document.documentElement.className + " " + (document.body ? document.body.className : "")).split(/\s+/);
  for (var k in KLASSEN) if (hk.indexOf(k) !== -1) eigener = KLASSEN[k];
  var filter = eigener; // "" = alle Bereiche

  /* ---------- Gestaltung ---------- */
  var css = [
    ".kk-leiste .kk-in>.kk-bereiche{margin-left:auto}",
    ".kk-suche{position:relative;display:flex;align-items:center;flex:none;margin-left:-4px}",
    ".kk-suche form{display:flex;align-items:center;margin:0}",
    ".kk-suche .kk-suche-knopf,.kk-suche .kk-suche-zu{all:unset;box-sizing:border-box;background:none;border:0;color:#BDBDBD;width:34px;height:34px;display:inline-flex;align-items:center;justify-content:center;cursor:pointer;padding:0;flex:none;border-radius:2px}",
    ".kk-suche-knopf:hover,.kk-suche-zu:hover{color:#fff}",
    ".kk-suche-knopf:focus-visible,.kk-suche-zu:focus-visible,.kk-suche input:focus-visible{outline:2px solid #fff;outline-offset:1px}",
    ".kk-suche svg{width:18px;height:18px;display:block}",
    ".kk-suche input{all:unset;appearance:none;-webkit-appearance:none;box-sizing:border-box;width:0;min-width:0;padding:0;border:1px solid transparent;background:#1c1c1c;color:#fff;font:400 14px/1.2 var(--kk-text,system-ui,sans-serif);height:32px;border-radius:2px;opacity:0;transition:width .22s ease,padding .22s ease,opacity .15s ease,border-color .22s ease}",
    ".kk-suche input::placeholder{color:#9a9a9a}",
    ".kk-suche input::-webkit-search-cancel-button{display:none}",
    ".kk-suche .kk-suche-zu{display:none}",
    ".kk-suche.offen input{width:min(260px,40vw);padding:0 10px;opacity:1;border-color:#555}",
    ".kk-suche.offen .kk-suche-zu{display:inline-flex}",
    ".kk-suche.offen .kk-suche-knopf{color:#fff;pointer-events:none}",
    "@media (max-width:640px){",
    "  .kk-suche.offen{position:absolute;inset:0;z-index:2;background:#000;margin:0;padding:0 max(10px,env(safe-area-inset-right,0px)) 0 max(10px,env(safe-area-inset-left,0px))}",
    "  .kk-suche.offen form{flex:1}",
    "  .kk-suche.offen input{flex:1;width:auto;font-size:16px}",
    "}",
    "@media (max-width:520px){.kk-leiste .kk-in{gap:8px}.kk-bereiche{gap:10px}}",
    "@media (max-width:520px){.kk-haus{position:relative}.kk-haus span{display:block;position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);clip-path:inset(50%);white-space:nowrap}}",
    "@media (max-width:360px){.kk-leiste .kk-in{gap:6px}.kk-bereiche{gap:8px}}",
    // Vier Bereiche in der Leiste (Wirtschaft ab 11.01.2027): Kurzform „Sicherheit“ bis 900 px, Seitenname bis 900 px nur für Screenreader,
    // auf dem Handy engere Abstände, unter 390 px 12 px Schrift, unter 360 px ohne Zurück/Vor. Startwerte, gemessen 30.12.2026 mit 320–1440 px.
    "@media (min-width:521px) and (max-width:900px){.kk-leiste .kk-lang{display:none}.kk-leiste .kk-kurz{display:inline}}",
    "@media (min-width:641px) and (max-width:900px){.kk-haus{position:relative}.kk-haus span{display:block;position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);clip-path:inset(50%);white-space:nowrap}}",
    "@media (max-width:430px){.kk-leiste .kk-in{gap:4px}.kk-bereiche{gap:8px}.kk-leiste .kk-in .kk-zv{margin-left:-8px}.kk-leiste .kk-in .kk-zv a,.kk-leiste .kk-in .kk-zv span{width:26px}}",
    "@media (max-width:389px){.kk-bereiche{gap:7px;font-size:12px}.kk-leiste .kk-in{padding-left:max(10px,env(safe-area-inset-left,0px));padding-right:max(10px,env(safe-area-inset-right,0px))}}",
    "@media (max-width:359px){.kk-leiste .kk-in .kk-zv{display:none}}",
    "@media (prefers-reduced-motion:reduce){.kk-suche input{transition:none}}",
    ".kk-suche-liste{position:absolute;top:100%;right:max(16px,calc((100% - var(--kk-max,960px))/2 + 16px));width:min(520px,calc(100vw - 32px));max-height:min(70vh,640px);overflow:auto;overscroll-behavior:contain;",
    "  background:var(--kk-papier,#FFFDF8);color:var(--kk-tinte,#23211C);border:1px solid var(--kk-linie,#DAD2C2);border-top:0;box-shadow:0 10px 28px rgba(0,0,0,.28);font:400 14px/1.45 var(--kk-text,system-ui,sans-serif);z-index:1000;text-align:left}",
    ".kk-suche-liste[hidden]{display:none}",
    "@media (max-width:640px){.kk-suche-liste{left:0;right:0;width:auto;max-height:calc(100vh - 46px);max-height:calc(100dvh - 46px);border-left:0;border-right:0}}",
    ".kk-suche-filter{display:flex;flex-wrap:wrap;gap:6px;padding:10px 14px;border-bottom:1px solid var(--kk-linie,#DAD2C2);position:sticky;top:0;background:var(--kk-papier,#FFFDF8)}",
    ".kk-suche-filter button{all:unset;box-sizing:border-box;display:inline-flex;align-items:center;font:500 12px/1 var(--kk-text,system-ui,sans-serif);padding:7px 10px;border:1px solid var(--kk-linie,#DAD2C2);background:transparent;color:var(--kk-grau,#625B4E);border-radius:2px;cursor:pointer;min-height:30px}",
    ".kk-suche-filter button[aria-pressed=true]{background:var(--kk-tinte,#23211C);border-color:var(--kk-tinte,#23211C);color:var(--kk-papier,#FFFDF8)}",
    ".kk-suche-filter button:focus-visible{outline:2px solid var(--kk-tinte,#23211C);outline-offset:1px}",
    ".kk-suche-filter .kk-suche-zahl{opacity:.7;margin-left:4px}",
    ".kk-suche-liste ol{list-style:none;margin:0;padding:4px 0}",
    ".kk-suche-liste li{margin:0;padding:0}",
    ".kk-suche-treffer{display:block;padding:10px 14px 10px 12px;border-left:3px solid var(--b,#999);color:inherit;text-decoration:none}",
    ".kk-suche-treffer:hover,.kk-suche-treffer.aktiv{background:var(--kk-akzent-hell,#EEE6D6)}",
    ".kk-suche-treffer:focus-visible{outline:2px solid var(--kk-tinte,#23211C);outline-offset:-2px}",
    ".kk-suche-treffer .kk-suche-tt{display:block;font-family:var(--kk-text,system-ui,sans-serif);text-transform:none;letter-spacing:normal;font-weight:600;font-size:15px;line-height:1.3}",
    ".kk-suche-treffer .kk-suche-tm{display:block;font-size:12px;color:var(--kk-grau,#625B4E);margin:2px 0 3px}",
    ".kk-suche-treffer .kk-suche-ts{display:block;font-size:13px;color:var(--kk-grau,#625B4E)}",
    ".kk-suche-ab{display:block;padding:3px 14px 3px 26px;font-size:13px;color:var(--kk-tinte,#23211C);text-decoration:none;border-left:3px solid var(--b,#999)}",
    ".kk-suche-ab::before{content:'↳ ';color:var(--kk-grau,#625B4E)}",
    ".kk-suche-ab:hover,.kk-suche-ab.aktiv{background:var(--kk-akzent-hell,#EEE6D6);text-decoration:underline}",
    ".kk-suche-liste mark{background:rgba(203,177,140,.45);background:color-mix(in srgb,var(--b,#CBB18C) 24%,transparent);color:inherit;font-weight:600;padding:0 1px;border-radius:1px}",
    ".kk-suche-hinweis{padding:12px 14px;color:var(--kk-grau,#625B4E);font-size:13px;margin:0}",
    ".kk-suche-hinweis button{all:unset;background:none;border:0;padding:0;font:inherit;color:var(--kk-tinte,#23211C);text-decoration:underline;cursor:pointer}",
    ".kk-suche-liste .kk-suche-mehr{all:unset;box-sizing:border-box;display:block;width:100%;background:none;border:0;border-top:1px solid var(--kk-linie,#DAD2C2);padding:10px 14px;font:500 13px var(--kk-text,system-ui,sans-serif);color:var(--kk-tinte,#23211C);cursor:pointer;text-align:left}",
    ".kk-suche-fuss{padding:8px 14px 10px;border-top:1px solid var(--kk-linie,#DAD2C2);font-size:11px;color:var(--kk-grau,#625B4E)}",
    ".kk-suche-liste [data-b=g]{--b:#AD281D}.kk-suche-liste [data-b=s]{--b:#4C5233}.kk-suche-liste [data-b=p]{--b:#1E4FD8}.kk-suche-liste [data-b=w]{--b:#1B7F5A}",
    "@media (prefers-color-scheme:dark){:root:not([data-theme=light]) .kk-suche-liste [data-b=g]{--b:#E4533F}:root:not([data-theme=light]) .kk-suche-liste [data-b=s]{--b:#A4AE7A}:root:not([data-theme=light]) .kk-suche-liste [data-b=p]{--b:#7C9BF0}:root:not([data-theme=light]) .kk-suche-liste [data-b=w]{--b:#6FC2A0}}",
    ":root[data-theme=dark] .kk-suche-liste [data-b=g]{--b:#E4533F}:root[data-theme=dark] .kk-suche-liste [data-b=s]{--b:#A4AE7A}:root[data-theme=dark] .kk-suche-liste [data-b=p]{--b:#7C9BF0}:root[data-theme=dark] .kk-suche-liste [data-b=w]{--b:#6FC2A0}",
    ".kk-suche-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}"
  ].join("\n");
  var stil = document.createElement("style");
  stil.textContent = css;
  document.head.appendChild(stil);

  /* ---------- Bausteine ---------- */
  var LUPE = '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21"/></svg>';
  var KREUZ = '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M6 6l12 12M18 6 6 18"/></svg>';

  function el(tag, attrs, kinder) {
    var e = document.createElement(tag);
    if (attrs) for (var a in attrs) {
      if (a === "text") e.textContent = attrs[a];
      else if (a === "html") e.innerHTML = attrs[a];
      else e.setAttribute(a, attrs[a]);
    }
    (kinder || []).forEach(function (c) { if (c) e.appendChild(typeof c === "string" ? document.createTextNode(c) : c); });
    return e;
  }

  var platzhalter = eigener ? "In " + BEREICHE[eigener] + " suchen …" : "Alle Seiten durchsuchen …";
  var wrap = el("div", { "class": "kk-suche" });
  var form = el("form", { role: "search", action: "#", "aria-label": "Website durchsuchen" });
  var knopf = el("button", { type: "button", "class": "kk-suche-knopf", "aria-expanded": "false", "aria-controls": "kk-suche-liste", "aria-label": "Suche öffnen", title: "Suchen (Taste /)", html: LUPE });
  var feld = el("input", { type: "search", id: "kk-suche-feld", placeholder: platzhalter, "aria-label": "Suchbegriff", autocomplete: "off", spellcheck: "false", enterkeyhint: "search", tabindex: "-1",
    role: "combobox", "aria-autocomplete": "list", "aria-expanded": "false", "aria-controls": "kk-suche-liste" });
  var zu = el("button", { type: "button", "class": "kk-suche-zu", "aria-label": "Suche schließen", html: KREUZ });
  form.appendChild(knopf); form.appendChild(feld); form.appendChild(zu);
  wrap.appendChild(form);
  in_.appendChild(wrap);

  var liste = el("div", { "class": "kk-suche-liste", id: "kk-suche-liste", hidden: "" });
  var ansage = el("div", { "class": "kk-suche-sr", role: "status", "aria-live": "polite" });
  leiste.appendChild(liste);
  leiste.appendChild(ansage);
  if (getComputedStyle(leiste).position === "static") leiste.style.position = "relative";
  if (!leiste.style.zIndex) leiste.style.zIndex = "60";

  /* ---------- Index ---------- */
  var seiten = null, laden = null;

  // Zeichenweise falten (Kleinbuchstaben, ohne Akzente), Länge bleibt gleich: Fundstellen passen zum Originaltext.
  function falten(s) {
    var r = "";
    for (var i = 0; i < s.length; i++) {
      var c = s.charAt(i), f = c.toLowerCase().normalize ? c.toLowerCase().normalize("NFD").charAt(0) : c.toLowerCase();
      r += f.length === 1 ? f : c;
    }
    return r;
  }

  function holen() {
    if (laden) return laden;
    laden = fetch(INDEX, { cache: "no-cache" }).then(function (r) {
      if (!r.ok) throw new Error(r.status);
      return r.json();
    }).then(function (d) {
      seiten = d.seiten.map(function (s) {
        return { u: s.u, t: s.t, d: s.d, b: s.b, q: s.q, p: s.p || "", h: s.h, x: s.x,
          ft: falten(s.t), fd: falten(s.d), fx: falten(s.x), fh: s.h.map(function (h) { return falten(h[1]); }) };
      });
      stand = d.stand;
      return seiten;
    }).catch(function (e) { laden = null; throw e; });
    return laden;
  }
  var stand = "";

  /* ---------- Suchen ---------- */
  function woerter(q) {
    return falten(q).split(/[\s,;:„“"'()]+/).filter(function (w) { return w.length >= 2; }).slice(0, 8);
  }
  function zaehle(text, w, max) {
    var n = 0, i = text.indexOf(w);
    while (i !== -1 && n < max) { n++; i = text.indexOf(w, i + w.length); }
    return n;
  }
  function wortanfang(text, w) {
    var i = text.indexOf(w);
    while (i !== -1) {
      if (i === 0 || /[^a-z0-9äöüß]/.test(text.charAt(i - 1))) return true;
      i = text.indexOf(w, i + 1);
    }
    return false;
  }

  function suchen(q) {
    var ws = woerter(q);
    if (!ws.length) return [];
    var fq = falten(q.trim());
    var erg = [];
    seiten.forEach(function (s) {
      var punkte = 0;
      for (var i = 0; i < ws.length; i++) {
        var w = ws[i], p = 0;
        if (s.ft.indexOf(w) !== -1) p += wortanfang(s.ft, w) ? 30 : 15;
        var hz = 0;
        s.fh.forEach(function (h) { if (h.indexOf(w) !== -1) hz++; });
        if (hz) p += 8 + Math.min(hz, 4) * 2;
        if (s.fd.indexOf(w) !== -1) p += 6;
        var n = zaehle(s.fx, w, 20);
        if (n) p += 1 + Math.log(1 + n) * 2 + (wortanfang(s.fx, w) ? 1 : 0);
        if (!p) return; // jedes Wort muss vorkommen
        punkte += p;
      }
      if (ws.length > 1 && (s.ft.indexOf(fq) !== -1 || s.fx.indexOf(fq) !== -1)) punkte += 10;
      if (s.q) punkte *= 0.35; // Quellenseiten nach hinten
      erg.push({ s: s, p: punkte });
    });
    erg.sort(function (a, b) { return b.p - a.p; });
    return erg;
  }

  /* ---------- Tippfehler: Ersatzvorschlag, wenn nichts gefunden wird ---------- */
  var wortschatz = null;
  function wortschatzAufbauen() {
    wortschatz = {};
    seiten.forEach(function (s) {
      (s.ft + " " + s.fh.join(" ")).split(/[^a-z0-9ß-]+/).forEach(function (w) {
        w = w.replace(/^-+|-+$/g, "");
        if (w.length < 3) return;
        if (!wortschatz[w]) wortschatz[w] = w;
        var t = w.split("-");
        if (t.length > 1) {
          var zwei = t[0] + "-" + t[1];
          // „uboot“ → „u-boot“, „ubootkrieg“ → „u-boot-krieg“
          if (!wortschatz[t[0] + t[1]]) wortschatz[t[0] + t[1]] = zwei;
          if (!wortschatz[t.join("")]) wortschatz[t.join("")] = w;
          t.forEach(function (x) { if (x.length >= 4 && !wortschatz[x]) wortschatz[x] = x; });
        }
      });
    });
  }
  function abstand(a, b, max) {
    if (Math.abs(a.length - b.length) > max) return max + 1;
    var v = [], i, j;
    for (j = 0; j <= b.length; j++) v[j] = j;
    for (i = 1; i <= a.length; i++) {
      var vorher = v[0], kleinste = i;
      v[0] = i;
      for (j = 1; j <= b.length; j++) {
        var t = v[j];
        v[j] = Math.min(v[j] + 1, v[j - 1] + 1, vorher + (a.charAt(i - 1) === b.charAt(j - 1) ? 0 : 1));
        vorher = t;
        if (v[j] < kleinste) kleinste = v[j];
      }
      if (kleinste > max) return max + 1;
    }
    return v[b.length];
  }
  function korrektur(q) {
    if (!wortschatz) wortschatzAufbauen();
    var geaendert = false;
    var neu = woerter(q).map(function (w) {
      if (wortschatz[w] === w) return w;
      if (wortschatz[w]) { geaendert = true; return wortschatz[w]; }
      if (w.length < 4) return w;
      var max = w.length >= 7 ? 2 : 1, best = null, bd = max + 1;
      for (var k in wortschatz) {
        var d = abstand(w, k, max);
        if (d < bd) { bd = d; best = wortschatz[k]; if (d === 1 && max === 1) break; }
      }
      if (best) { geaendert = true; return best; }
      return w;
    });
    return geaendert ? neu.join(" ") : null;
  }

  /* ---------- Anzeige ---------- */
  function markiert(text, ft, ws) {
    // Fundstellen sammeln und zusammenführen
    var st = [];
    ws.forEach(function (w) {
      var i = ft.indexOf(w);
      while (i !== -1) { st.push([i, i + w.length]); i = ft.indexOf(w, i + w.length); }
    });
    st.sort(function (a, b) { return a[0] - b[0]; });
    var frag = document.createDocumentFragment(), pos = 0;
    st.forEach(function (r) {
      if (r[0] < pos) { if (r[1] > pos) { frag.lastChild.textContent += text.slice(pos, r[1]); pos = r[1]; } return; }
      if (r[0] > pos) frag.appendChild(document.createTextNode(text.slice(pos, r[0])));
      frag.appendChild(el("mark", { text: text.slice(r[0], r[1]) }));
      pos = r[1];
    });
    if (pos < text.length) frag.appendChild(document.createTextNode(text.slice(pos)));
    return frag;
  }

  function auszug(s, ws) {
    var i = -1;
    for (var k = 0; k < ws.length && i === -1; k++) i = s.fx.indexOf(ws[k]);
    if (i === -1) {
      var t = s.d || s.x;
      var kurz = t.length > 170 ? t.slice(0, 170).replace(/\s+\S*$/, "") + " …" : t;
      return markiert(kurz, falten(kurz), ws);
    }
    var a = Math.max(0, i - 60), e = Math.min(s.x.length, i + 130);
    if (a > 0) { var l = s.x.lastIndexOf(" ", a + 12); if (l > a - 20 && l !== -1) a = l + 1; }
    if (e < s.x.length) { var r = s.x.indexOf(" ", e - 12); if (r !== -1 && r < e + 20) e = r; }
    var txt = (a > 0 ? "… " : "") + s.x.slice(a, e) + (e < s.x.length ? " …" : "");
    return markiert(txt, falten(txt), ws);
  }

  var treffer = [], gezeigt = MAX, aktiv = -1, letzte = "";

  function knopfFilter(code, name, zahl) {
    var b = el("button", { type: "button", "aria-pressed": String(filter === code), "data-f": code }, [name, el("span", { "class": "kk-suche-zahl", text: String(zahl) })]);
    b.addEventListener("click", function () { filter = code; gezeigt = MAX; zeigen(); feld.focus(); });
    return b;
  }

  function zeigen() {
    var q = feld.value;
    liste.textContent = "";
    aktiv = -1;
    if (!q.trim()) { schliesseListe(); return; }
    oeffneListe();
    if (!seiten) {
      liste.appendChild(el("p", { "class": "kk-suche-hinweis", text: "Suchindex wird geladen …" }));
      return;
    }
    var ws = woerter(q);
    if (!ws.length) {
      liste.appendChild(el("p", { "class": "kk-suche-hinweis", text: "Bitte mindestens zwei Zeichen eingeben." }));
      return;
    }
    var alle = suchen(q), ersatz = null;
    if (!alle.length) {
      ersatz = korrektur(q);
      if (ersatz) { alle = suchen(ersatz); if (alle.length) ws = woerter(ersatz); else ersatz = null; }
    }
    var zahl = { "": alle.length };
    alle.forEach(function (e) { zahl[e.s.b] = (zahl[e.s.b] || 0) + 1; });

    var leiste_ = el("div", { "class": "kk-suche-filter", role: "group", "aria-label": "Bereich" });
    leiste_.appendChild(knopfFilter("", "Alle", alle.length));
    ["p", "w", "s", "g"].forEach(function (b) {
      if (zahl[b] || b === filter) leiste_.appendChild(knopfFilter(b, BEREICHE[b], zahl[b] || 0));
    });
    liste.appendChild(leiste_);
    if (ersatz) liste.appendChild(el("p", { "class": "kk-suche-hinweis", text: "Keine Treffer für „" + q.trim() + "“. Gezeigt werden Treffer für „" + ersatz + "“." }));

    treffer = filter ? alle.filter(function (e) { return e.s.b === filter; }) : alle;
    ansage.textContent = treffer.length ? treffer.length + " Treffer" + (filter ? " in " + BEREICHE[filter] : "") : "Keine Treffer";

    if (!treffer.length) {
      var p = el("p", { "class": "kk-suche-hinweis" }, ["Keine Treffer" + (filter ? " in " + BEREICHE[filter] : "") + "."]);
      if (filter && alle.length) {
        var b = el("button", { type: "button", text: alle.length + " Treffer in allen Bereichen zeigen" });
        b.addEventListener("click", function () { filter = ""; zeigen(); feld.focus(); });
        p.appendChild(document.createTextNode(" "));
        p.appendChild(b);
      } else if (!alle.length) {
        p.appendChild(document.createTextNode(" Andere oder kürzere Begriffe versuchen; gesucht wird nach Wortteilen, alle Wörter müssen vorkommen. "));
        p.appendChild(el("a", { href: HOST + "/inhalt/", text: "Alle Seiten im Überblick" }));
      }
      liste.appendChild(p);
      return;
    }

    var ol = el("ol", { role: "listbox", "aria-label": "Treffer" });
    treffer.slice(0, gezeigt).forEach(function (e, n) {
      var s = e.s;
      var li = el("li", { "data-b": s.b, role: "presentation" });
      var a = el("a", { "class": "kk-suche-treffer", href: HOST + s.u, role: "option", id: "kk-st-" + n, "data-b": s.b });
      a.appendChild(el("span", { "class": "kk-suche-tt" }, [markiert(s.t, s.ft, ws)]));
      var meta = s.p || BEREICHE[s.b] || (s.u === "/" ? "Startseite" : "Kaffee und Kommiss");
      if (s.q) meta += " · Quellenverzeichnis";
      a.appendChild(el("span", { "class": "kk-suche-tm", text: meta }));
      a.appendChild(el("span", { "class": "kk-suche-ts" }, [auszug(s, ws)]));
      li.appendChild(a);
      // bis zu zwei passende Abschnitte mit Sprungmarke
      var ab = 0;
      s.h.forEach(function (h, j) {
        if (ab >= 2) return;
        var fh = s.fh[j];
        if (ws.some(function (w) { return fh.indexOf(w) !== -1; })) {
          ab++;
          li.appendChild(el("a", { "class": "kk-suche-ab", href: HOST + s.u + "#" + h[0], "data-b": s.b, role: "option" }, [markiert(h[1], fh, ws)]));
        }
      });
      ol.appendChild(li);
    });
    liste.appendChild(ol);
    if (treffer.length > gezeigt) {
      var mehr = el("button", { type: "button", "class": "kk-suche-mehr", text: "Weitere " + Math.min(MAX, treffer.length - gezeigt) + " von " + (treffer.length - gezeigt) + " Treffern zeigen" });
      mehr.addEventListener("click", function () { gezeigt += MAX; zeigen(); feld.focus(); });
      liste.appendChild(mehr);
    }
    if (stand) liste.appendChild(el("div", { "class": "kk-suche-fuss" }, ["Suchindex: " + treffer.length + " Treffer, Stand " + stand.split("-").reverse().join(".") + " · ", el("a", { href: HOST + "/inhalt/", style: "font-size:13px;color:var(--kk-tinte,#23211C)", text: "Alle Seiten im Überblick" })]));
  }

  function optionen() { return liste.querySelectorAll("[role=option]"); }
  function waehle(n) {
    var o = optionen();
    if (!o.length) return;
    if (aktiv >= 0 && o[aktiv]) o[aktiv].classList.remove("aktiv");
    aktiv = (n + o.length) % o.length;
    o[aktiv].classList.add("aktiv");
    if (!o[aktiv].id) o[aktiv].id = "kk-so-" + aktiv;
    feld.setAttribute("aria-activedescendant", o[aktiv].id);
    o[aktiv].scrollIntoView({ block: "nearest" });
  }

  function oeffneListe() { liste.hidden = false; feld.setAttribute("aria-expanded", "true"); }
  function schliesseListe() { liste.hidden = true; feld.setAttribute("aria-expanded", "false"); feld.removeAttribute("aria-activedescendant"); }

  function oeffnen() {
    if (wrap.classList.contains("offen")) { feld.focus(); return; }
    wrap.classList.add("offen");
    knopf.setAttribute("aria-expanded", "true");
    feld.tabIndex = 0;
    feld.focus();
    holen().then(function () { if (feld.value.trim()) zeigen(); }, function () {
      if (feld.value.trim()) { liste.textContent = ""; oeffneListe(); liste.appendChild(el("p", { "class": "kk-suche-hinweis", text: "Der Suchindex ließ sich nicht laden. Bitte später erneut versuchen." })); }
    });
  }
  function schliessen(fokus) {
    wrap.classList.remove("offen");
    knopf.setAttribute("aria-expanded", "false");
    feld.tabIndex = -1;
    schliesseListe();
    if (fokus) knopf.focus();
  }

  var warte;
  feld.addEventListener("input", function () {
    clearTimeout(warte);
    gezeigt = MAX;
    warte = setTimeout(function () {
      if (feld.value === letzte && !liste.hidden) return;
      letzte = feld.value;
      if (!seiten && feld.value.trim()) holen().then(zeigen, function () {});
      zeigen();
    }, 120);
  });
  feld.addEventListener("focus", function () { if (feld.value.trim() && liste.hidden && seiten) zeigen(); });
  feld.addEventListener("keydown", function (e) {
    if (e.key === "ArrowDown") { e.preventDefault(); waehle(aktiv + 1); }
    else if (e.key === "ArrowUp") { e.preventDefault(); waehle(aktiv - 1); }
    else if (e.key === "Escape") { e.preventDefault(); if (!liste.hidden && feld.value) { feld.value = ""; letzte = ""; schliesseListe(); } else schliessen(true); }
  });
  form.addEventListener("submit", function (e) {
    e.preventDefault();
    var o = optionen();
    var ziel = o[aktiv >= 0 ? aktiv : 0];
    if (ziel) location.href = ziel.href;
  });
  knopf.addEventListener("click", oeffnen);
  zu.addEventListener("click", function () { feld.value = ""; letzte = ""; schliessen(true); });
  knopf.addEventListener("pointerenter", function () { holen().catch(function () {}); }, { once: true });

  document.addEventListener("keydown", function (e) {
    var t = e.target, tippt = t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName));
    if ((e.key === "/" && !tippt && !e.ctrlKey && !e.metaKey && !e.altKey) || ((e.ctrlKey || e.metaKey) && (e.key === "k" || e.key === "K"))) {
      e.preventDefault();
      oeffnen();
    } else if (e.key === "Escape" && wrap.classList.contains("offen") && !wrap.contains(t) && !liste.contains(t)) {
      schliessen(false);
    }
  });
  document.addEventListener("pointerdown", function (e) {
    if (!wrap.classList.contains("offen") || wrap.contains(e.target) || liste.contains(e.target)) return;
    schliesseListe();
    if (!feld.value.trim()) schliessen(false);
  });
  liste.addEventListener("keydown", function (e) {
    if (e.key === "Escape") { e.preventDefault(); schliesseListe(); feld.focus(); }
  });
})();

/* Besucherzählung GoatCounter (Jan, 24.12.2026): lädt das selbst gehostete Zählskript zaehler.js
   (unverändertes count.js von GoatCounter, ISC-Lizenz). Keine Cookies; Datenschutz unter /kontakt/.
   Die Zieladresse steht in jeder CSP unter connect-src und img-src. */
(function () {
  if (document.querySelector("script[data-goatcounter]")) return;
  var z = document.createElement("script");
  z.async = true;
  z.src = "https://kaffeeundkommiss.github.io/zaehler.js";
  z.setAttribute("data-goatcounter", "https://kaffeeundkommiss.goatcounter.com/count");
  document.head.appendChild(z);
})();

/* Zurück und Vor in der Kopfleiste (Jan, 28.12.2026): eigener Verlauf auf der Website.
   Gemerkt werden nur Seiten von kaffeeundkommiss.github.io, je Browser-Tab (sessionStorage).
   Zurück führt zur zuletzt besuchten Seite; gibt es keine (Einstieg über Suche oder Link), zur übergeordneten
   Seite laut Pfadleiste (nav.kk-pfad), sonst zum Bereich bzw. zur Startseite. Die Website wird nie verlassen.
   Vor ist nur aktiv, wenn man vorher Zurück gegangen ist. Browser-Pfeile werden erkannt und mitgezählt.
   Klasse .kk-zv (nicht .kk-verlauf: so heißt der Ablauf-Block der Kartenseiten; Korrektur 30.12.2026). */
(function () {
  "use strict";
  var in_ = document.querySelector(".kk-leiste .kk-in");
  if (!in_ || in_.querySelector(".kk-zv")) return;
  var HOST = "https://kaffeeundkommiss.github.io";
  var START = HOST + "/";
  var SCHLUESSEL = "kk-verlauf", SPRUNG = "kk-verlauf-sprung";
  var MAX = 50; // Startwert: so viele Seiten merkt sich der Verlauf

  function norm(u) {
    try { var x = new URL(u, location.href); } catch (e) { return ""; }
    if (x.origin !== HOST && x.origin !== location.origin) return "";
    return x.origin + x.pathname.replace(/\/index\.html$/, "/") + x.search;
  }
  var hier = norm(location.href);
  var speicher = null;
  try { speicher = window.sessionStorage; speicher.setItem("kk-test", "1"); speicher.removeItem("kk-test"); } catch (e) { speicher = null; }

  function lade() {
    try { var v = JSON.parse(speicher.getItem(SCHLUESSEL)); if (v && v.l && v.l.length) return v; } catch (e) {}
    return { l: [], p: -1 };
  }
  function sichere(v) { try { speicher.setItem(SCHLUESSEL, JSON.stringify(v)); } catch (e) {} }

  function art() {
    var n = performance.getEntriesByType && performance.getEntriesByType("navigation")[0];
    return n ? n.type : "navigate";
  }

  function erfasse(bf) {
    if (!speicher) return { l: [hier], p: 0 };
    var v = lade(), sprung = speicher.getItem(SPRUNG);
    speicher.removeItem(SPRUNG);
    if (sprung !== null && v.l[+sprung] === hier) { v.p = +sprung; }
    else if (v.l[v.p] === hier) { /* neu geladen oder dieselbe Seite */ }
    else if ((bf || art() === "back_forward") && v.l[v.p - 1] === hier) { v.p -= 1; }
    else if ((bf || art() === "back_forward") && v.l[v.p + 1] === hier) { v.p += 1; }
    else {
      v.l = v.l.slice(0, v.p + 1); v.l.push(hier);
      if (v.l.length > MAX) v.l = v.l.slice(v.l.length - MAX);
      v.p = v.l.length - 1;
    }
    sichere(v);
    return v;
  }

  // Übergeordnete Seite, falls es keinen Vorgänger im Verlauf gibt
  function oben() {
    var pfad = document.querySelectorAll("nav.kk-pfad a[href]");
    for (var i = pfad.length - 1; i >= 0; i--) { var z = norm(pfad[i].href); if (z && z !== hier) return z; }
    var b = document.querySelector(".kk-bereiche a[aria-current]");
    if (b && norm(b.href) && norm(b.href) !== hier) return norm(b.href);
    return hier === START ? "" : START;
  }

  var css = [
    ".kk-leiste .kk-zv{display:flex;align-items:center;gap:2px;flex:none;margin-left:-8px}",
    ".kk-leiste .kk-zv a,.kk-leiste .kk-zv span{box-sizing:border-box;width:30px;height:32px;display:inline-flex;align-items:center;justify-content:center;color:#BDBDBD;text-decoration:none;border-radius:2px}",
    ".kk-leiste .kk-zv a:hover{color:#fff;background:#1c1c1c}",
    ".kk-leiste .kk-zv span{color:#555;cursor:default}",
    ".kk-leiste .kk-zv svg{width:18px;height:18px;display:block}",
    "@media (min-width:641px){.kk-leiste .kk-zv{gap:4px}.kk-leiste .kk-zv a,.kk-leiste .kk-zv span{width:38px;height:40px}.kk-leiste .kk-zv svg{width:22px;height:22px}",
    "  .kk-suche .kk-suche-knopf,.kk-suche .kk-suche-zu{width:42px;height:42px}.kk-suche svg{width:22px;height:22px}.kk-suche input{font-size:16px;height:38px}",
    "  .kk-suche-liste{right:max(24px,env(safe-area-inset-right,0px))}}",
    "@media (max-width:520px){.kk-leiste .kk-zv{gap:0;margin-left:-6px}.kk-leiste .kk-zv a,.kk-leiste .kk-zv span{width:28px}}",
    "@media print{.kk-leiste .kk-zv{display:none}}"
  ].join("\n");
  var stil = document.createElement("style");
  stil.textContent = css;
  document.head.appendChild(stil);

  var PFEIL = {
    z: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg>',
    v: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 5l7 7-7 7"/></svg>'
  };
  var gruppe = document.createElement("nav");
  gruppe.className = "kk-zv";
  gruppe.setAttribute("aria-label", "Verlauf auf der Website");
  in_.insertBefore(gruppe, in_.firstChild);

  function knopf(richtung, ziel, index, text) {
    var e;
    if (ziel) {
      e = document.createElement("a");
      e.href = ziel;
      e.title = text;
      e.setAttribute("aria-label", text);
      e.addEventListener("click", function (ev) {
        if (ev.ctrlKey || ev.metaKey || ev.shiftKey || ev.button) return; // neuer Tab: normaler Link
        if (speicher && index !== null) { try { speicher.setItem(SPRUNG, String(index)); } catch (x) {} }
      });
    } else {
      e = document.createElement("span");
      e.setAttribute("aria-hidden", "true");
    }
    e.innerHTML = PFEIL[richtung];
    return e;
  }

  function zeichne(bf) {
    var v = erfasse(bf);
    var zur = v.p > 0 ? v.l[v.p - 1] : oben();
    var zurText = v.p > 0 ? "Zurück zur vorigen Seite" : "Zurück zur übergeordneten Seite";
    var vor = v.p < v.l.length - 1 ? v.l[v.p + 1] : "";
    gruppe.innerHTML = "";
    gruppe.appendChild(knopf("z", zur, v.p > 0 ? v.p - 1 : null, zurText));
    gruppe.appendChild(knopf("v", vor, vor ? v.p + 1 : null, "Vor zur nächsten Seite"));
  }
  zeichne();
  // Rückkehr aus dem Browser-Cache (Browser-Pfeile): Stand neu bestimmen
  window.addEventListener("pageshow", function (e) { if (e.persisted) zeichne(true); });
})();
