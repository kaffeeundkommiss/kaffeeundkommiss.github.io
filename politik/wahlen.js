/* Politik-Übersicht, Seitenleiste „Wahlen und Koalitionen“ (01.12.2026).
   Füllt die Liste der nächsten Wahlen aus koalitionen/data.json und rechnet je Wahl mit koalitionen.js
   (window.Koalitionen, dieselbe Rechnung wie der Koalitionsrechner) die Zweierbündnisse mit Mehrheit aus.
   Gleiche Datenquelle wie der Rechner (wöchentliche Routine). Ohne JS oder ohne Daten bleibt die Liste verborgen,
   Erklärung und Link zum Rechner bleiben stehen. */
(function () {
  'use strict';
  var feld = document.getElementById('naechste-wahlen');
  if (!feld || !window.fetch) return;
  var ANZAHL = 5;        // Startwert: so viele Wahlen zeigt die Leiste
  var BUENDNISSE = 3;    // Startwert: so viele Bündnisse je Wahl
  var K = window.Koalitionen;
  var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
    return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); };
  var kurzname = function (n) { return String(n).replace(/^(Landtagswahl|Bürgerschaftswahl|Abgeordnetenhauswahl) /, ''); };
  var datum = function (iso) { return String(iso).slice(0, 10).split('-').reverse().join('.'); };
  var zahl = function (x) { return String(x).replace('.', ','); };
  // Marke: festes Datum als TT.MM.JJJJ, sonst nur das Jahr (Termin noch nicht festgelegt)
  var marke = function (p) { return /^\d{4}-\d\d-\d\d$/.test(p.sortierung) ? datum(p.sortierung) : p.sortierung.slice(0, 4); };
  var d = new Date();
  var heute = new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);

  function inhalt(p, data) {
    var link = '<a href="koalitionen/#' + encodeURIComponent(p.id) + '">Alle Bündnisse →</a>';
    var termin = /^\d{4}-\d\d-\d\d$/.test(p.sortierung) ? '' : '<p class="sl-quelle">Termin: ' + esc(p.wahltermin) + '.</p>';
    if (!K) return termin + '<p class="sl-quelle">' + link + '</p>';
    var a = K.auswerten(p, p.umfragen, heute, data.regeln);
    if (a.status !== 'ok') return termin + '<p>Keine ausreichend aktuellen Umfragen.</p><p class="sl-quelle">' + link + '</p>';
    var zweier = a.koalitionen.filter(function (k) { return k.parteien.length === 2; });
    var liste = zweier.length
      ? '<ol>' + zweier.slice(0, BUENDNISSE).map(function (k) {
          return '<li>' + esc(k.parteien.join(' + ')) + ' <span class="sl-spanne">' + zahl(k.sitzanteil) + ' % der Sitze' +
            (k.knapp ? ', knapp' : '') + (k.gab_es ? '' : ', rein rechnerisch') + '</span></li>';
        }).join('') + '</ol>'
      : '<p>Kein Zweierbündnis hätte eine Mehrheit.</p>';
    var n = a.auswahl.length;
    var umfr = n === 1 ? 'Eine Umfrage vom ' + datum(a.auswahl[0].datum) : n + ' Umfragen, neueste vom ' + datum(a.auswahl[0].datum);
    return termin + liste + '<p class="sl-quelle">' + umfr + '. ' + link + '</p>';
  }

  fetch('koalitionen/data.json', { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (data) {
    if (!data || !data.parlamente) return;
    // "sortierung" ist JJJJ-MM-TT (fester Termin) oder JJJJ-MM (voraussichtlich); vergangene Termine fallen weg.
    var kommende = data.parlamente.filter(function (p) { return p.sortierung && p.sortierung >= heute.slice(0, p.sortierung.length); })
      .sort(function (a, b) { return a.sortierung < b.sortierung ? -1 : a.sortierung > b.sortierung ? 1 : 0; })
      .slice(0, ANZAHL);
    if (!kommende.length) return;
    feld.querySelector('.sl-wahlen').innerHTML = kommende.map(function (p) {
      return '<details class="sl-punkt sl-kurz"><summary><span class="sl-marke">' + esc(marke(p)) + '</span><span>' +
        esc(kurzname(p.name)) + '</span></summary>' + inhalt(p, data) + '</details>';
    }).join('');
    var stand = document.getElementById('wahlen-stand');
    if (stand && data.umfragen_stand) stand.innerHTML = ' Umfragen: <a href="https://dawum.de/" rel="noopener">dawum.de</a> (ODbL), gesichert am ' + esc(datum(data.umfragen_stand)) + '.';
    feld.hidden = false;
  }).catch(function () {});
})();
