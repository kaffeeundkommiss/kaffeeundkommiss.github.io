/* Startseite, Politik- und Sicherheitspolitik-Übersicht (seit 30.12.2026): Stand-Angaben und Wochenpunkte aus vorhandenen Daten (28.12.2026).
   Quellen: Ukraine-Lage (lage.json, neu_seit_letzter_woche.csv) und data.json der Partei-Monitore und des Koalitionsrechners.
   Ohne JavaScript oder bei Fehlern bleibt der feste Text der Seite stehen. */
(function () {
  "use strict";
  var BASIS = "https://kaffeeundkommiss.github.io/";
  var FRISCH_TAGE = 8; // Startwert: grüner Punkt, solange der Stand höchstens so alt ist
  var MONITORE = ["fdp-monitor", "spd-monitor", "cducsu-monitor", "afd-monitor", "gruene-monitor", "linke-monitor"];

  function datum(text) {
    var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(text || "");
    return m ? new Date(+m[1], +m[2] - 1, +m[3]) : null;
  }
  function deutsch(d) {
    return ("0" + d.getDate()).slice(-2) + "." + ("0" + (d.getMonth() + 1)).slice(-2) + "." + d.getFullYear();
  }
  function setzeStand(name, d, vorsatz) {
    // Ein Stand kann mehrfach auf der Seite stehen (Aufmacher und Liste „Regelmäßig aktualisiert“).
    var els = document.querySelectorAll('[data-stand="' + name + '"]');
    if (!els.length || !d) return;
    var heute = new Date(); heute.setHours(0, 0, 0, 0);
    var frisch = (heute - d) / 864e5 <= FRISCH_TAGE;
    for (var i = 0; i < els.length; i++) {
      els[i].textContent = vorsatz + " " + deutsch(d);
      if (frisch) els[i].classList.add("frisch");
    }
  }
  function hole(pfad, art) {
    return fetch(BASIS + pfad, { cache: "no-cache" }).then(function (r) {
      if (!r.ok) throw new Error(pfad);
      return art === "text" ? r.text() : r.json();
    });
  }
  // CSV mit Anführungszeichen, wie sie lage.py schreibt
  function csv(text) {
    var zeilen = [], feld = "", zeile = [], q = false;
    for (var i = 0; i < text.length; i++) {
      var c = text[i];
      if (q) {
        if (c === '"' && text[i + 1] === '"') { feld += '"'; i++; }
        else if (c === '"') q = false;
        else feld += c;
      } else if (c === '"') q = true;
      else if (c === ",") { zeile.push(feld); feld = ""; }
      else if (c === "\n" || c === "\r") {
        if (c === "\r" && text[i + 1] === "\n") i++;
        zeile.push(feld); feld = ""; if (zeile.join("") !== "") zeilen.push(zeile); zeile = [];
      } else feld += c;
    }
    zeile.push(feld); if (zeile.join("") !== "") zeilen.push(zeile);
    var kopf = zeilen.shift() || [];
    return zeilen.map(function (z) {
      var o = {}; kopf.forEach(function (k, j) { o[k] = z[j] || ""; }); return o;
    });
  }

  // Lagebericht
  var LAGE = "sicherheitspolitik/ukraine-lage/daten/";
  hole(LAGE + "lage.json").then(function (lage) {
    var woche = document.querySelector('[data-lage="woche"]');
    if (woche && lage.berichtswoche) woche.textContent = " · Woche " + lage.berichtswoche;
    setzeStand("lage", datum(lage.stand), "Stand");
    var n = datum(lage.naechste_ausgabe), naechste = document.querySelector('[data-lage="naechste"]');
    if (n && naechste) naechste.textContent = "Nächste Ausgabe " + ["So", "Mo", "Di", "Mi", "Do", "Fr", "Sa"][n.getDay()] + " " + deutsch(n).slice(0, 6);
    return hole(LAGE + "neu_seit_letzter_woche.csv", "text");
  }).then(function (text) {
    var punkte = csv(text).filter(function (p) { return p.text; }).slice(0, 2);
    var ziel = document.querySelector('[data-lage="punkte"]');
    if (!ziel || !punkte.length) return;
    punkte.forEach(function (p) {
      var li = document.createElement("span");
      if (p.bereich) { var b = document.createElement("b"); b.textContent = p.bereich + ": "; li.appendChild(b); }
      li.appendChild(document.createTextNode(p.text));
      ziel.appendChild(li);
    });
    ziel.hidden = false;
    var t = document.querySelector('[data-lage="text"]');
    if (t) t.hidden = true;
  }).catch(function () {});

  // Umfragen: jüngster Stand aus Partei-Monitoren und Koalitionsrechner
  Promise.all(MONITORE.map(function (m) { return m + "/data.json"; }).concat(["politik/koalitionen/data.json"]).map(function (p) {
    return hole(p).then(function (d) { return datum(d.erstellt); }, function () { return null; });
  })).then(function (liste) {
    var neu = liste.filter(Boolean).sort(function (a, b) { return b - a; })[0];
    setzeStand("politik", neu, "Aktualisiert");
    // Politik-Übersicht: Stand je Monitor (data-stand="fdp-monitor" usw.)
    MONITORE.forEach(function (m, i) { setzeStand(m, liste[i], "Aktualisiert"); });
  });
})();
