/* Einklappbare Abschnitte der Geschichtsseiten (Muster: Deutsch-Dänischer Krieg 1864).
   Jedes main section.klapp[aria-labelledby] wird zum Disclosure-Abschnitt: Die Überschrift
   bekommt einen Knopf (aria-expanded), der Inhalt liegt in div.klapp-inhalt und ist zu Beginn
   eingeklappt (hidden="until-found", damit die Browsersuche ihn findet). Abschnitte mit
   data-offen starten offen. Ohne JavaScript und beim Drucken bleibt alles sichtbar.
   Sprungmarken (Adresse, Links auf der Seite, „Link kopieren“) klappen den Zielabschnitt auf.
   Vor reiter.js laden, damit der Abschnitt offen ist, bevor reiter.js zum Ziel scrollt. */
(function () {
  var sections = document.querySelectorAll('main section.klapp[aria-labelledby]');
  if (!sections.length) return;
  var PFEIL = '<svg class="klapp-pfeil" viewBox="0 0 12 12" aria-hidden="true" focusable="false"><path d="M2 4l4 4 4-4"/></svg>';
  var bisSuche = 'onbeforematch' in document.body;
  var liste = [];
  var alle;

  function setze(ab, offen) {
    ab.knopf.setAttribute('aria-expanded', String(offen));
    ab.section.classList.toggle('zu', !offen);
    if (offen) ab.inhalt.removeAttribute('hidden');
    else if (bisSuche) ab.inhalt.setAttribute('hidden', 'until-found');
    else ab.inhalt.hidden = true;
  }
  function geoeffnet() { window.dispatchEvent(new Event('resize')); }
  function aktualisiere() {
    var offen = liste.every(function (ab) { return ab.knopf.getAttribute('aria-expanded') === 'true'; });
    alle.textContent = offen ? 'Alle einklappen' : 'Alle ausklappen';
    alle.setAttribute('data-offen', String(offen));
  }

  Array.prototype.forEach.call(sections, function (section) {
    var kopf = document.getElementById(section.getAttribute('aria-labelledby'));
    if (!kopf || kopf.parentNode !== section) return;
    var inhalt = document.createElement('div');
    inhalt.className = 'klapp-inhalt';
    inhalt.id = kopf.id + '-inhalt';
    while (kopf.nextSibling) inhalt.appendChild(kopf.nextSibling);
    section.appendChild(inhalt);
    var knopf = document.createElement('button');
    knopf.type = 'button';
    knopf.setAttribute('aria-controls', inhalt.id);
    var text = document.createElement('span');
    text.className = 'klapp-text';
    while (kopf.firstChild) text.appendChild(kopf.firstChild);
    knopf.appendChild(text);
    knopf.insertAdjacentHTML('beforeend', PFEIL);
    kopf.appendChild(knopf);
    kopf.classList.add('klapp-kopf');
    var ab = { section: section, knopf: knopf, inhalt: inhalt };
    knopf.addEventListener('click', function () {
      var offen = knopf.getAttribute('aria-expanded') !== 'true';
      setze(ab, offen);
      if (offen) geoeffnet();
      aktualisiere();
    });
    inhalt.addEventListener('beforematch', function () { setze(ab, true); geoeffnet(); aktualisiere(); });
    liste.push(ab);
    setze(ab, section.hasAttribute('data-offen'));
  });
  if (!liste.length) return;

  var leiste = document.createElement('div');
  leiste.className = 'klapp-alle';
  alle = document.createElement('button');
  alle.type = 'button';
  leiste.appendChild(alle);
  liste[0].section.parentNode.insertBefore(leiste, liste[0].section);
  alle.addEventListener('click', function () {
    var oeffnen = alle.getAttribute('data-offen') !== 'true';
    liste.forEach(function (ab) { setze(ab, oeffnen); });
    if (oeffnen) geoeffnet();
    aktualisiere();
  });
  aktualisiere();

  // Sprungmarken: Zielabschnitt vor dem Springen aufklappen
  function oeffneFuer(id) {
    var ziel = id && document.getElementById(id);
    if (!ziel) return false;
    var neu = false;
    liste.forEach(function (ab) {
      if (ab.section.contains(ziel) && ab.knopf.getAttribute('aria-expanded') !== 'true') { setze(ab, true); neu = true; }
    });
    if (neu) { geoeffnet(); aktualisiere(); }
    return neu;
  }
  function ausAdresse() { oeffneFuer(decodeURIComponent(location.hash.slice(1))); }
  ausAdresse();
  window.addEventListener('hashchange', ausAdresse);
  // Gleiche Sprungmarke erneut angeklickt: kein hashchange, daher hier aufklappen und hinspringen
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href^="#"]');
    if (!a) return;
    var id = decodeURIComponent(a.getAttribute('href').slice(1));
    if (oeffneFuer(id) && ('#' + id) === location.hash) document.getElementById(id).scrollIntoView();
  });
})();
