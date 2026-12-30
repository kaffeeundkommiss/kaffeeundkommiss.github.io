/* Lagebericht: markiert Datenstände, deren geplante Prüfung verstrichen ist („überfällig“).
   Ohne JavaScript bleibt das Datum der nächsten Prüfung sichtbar. */
(function () {
  var heute = new Date(); heute.setHours(0, 0, 0, 0);
  function vorbei(iso) { var d = new Date(iso + 'T23:59:59'); return d < heute; }
  [].forEach.call(document.querySelectorAll('.datenstand[data-naechste]'), function (p) {
    if (vorbei(p.getAttribute('data-naechste'))) {
      p.classList.add('ist-ueberfaellig');
      // Das Wort steht nicht im HTML, damit es ohne Skript oder in Textauszügen nicht fälschlich erscheint (30.12.2026).
      var s = document.createElement('span'); s.className = 'ueberfaellig'; s.textContent = ' · überfällig'; p.appendChild(s);
    }
  });
  [].forEach.call(document.querySelectorAll('.ds-naechste[data-naechste]'), function (s) {
    if (vorbei(s.getAttribute('data-naechste'))) { s.classList.add('ist-ueberfaellig'); s.insertAdjacentText('beforeend', ' (überfällig)'); }
  });
})();
