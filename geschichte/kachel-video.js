/* Kachel-Video (17.12.2026, Jans Idee): Beim Antippen einer Kachel mit data-video spielt ein kurzer, stummer Clip,
   danach geht es zur Zielseite. Dort blendet die Kachel per View Transitions API in das Kopfbild über
   (gleicher view-transition-name; Regeln inline im <head> der Zielseite). Erzeugt aus gliederung.py (Feld video).
   - Bewegung reduzieren: kein Clip, kein Übergang, normaler Link.
   - Ein Tippen startet den Clip. Solange er lädt, zeigt ein Balken, dass es weitergeht; weiteres Tippen in dieser
     Zeit wird ignoriert (18.12.2026: doppeltes Tippen übersprang sonst den Clip). Läuft der Clip, öffnet ein weiteres
     Tippen oder eine Taste die Seite sofort.
   - Strg/Cmd/Umschalt/Mittelklick bleiben normale Links.
   - Vorladen: Clip, sobald die Kachel zu großen Teilen sichtbar ist, beim Berühren oder bei Maus/Fokus;
     beim Antippen wird die Zielseite schon angefragt, damit der Wechsel nach dem Clip schneller geht.
   Startwerte zum Anpassen: DAUER (Laufzeit des Clips vor dem Wechsel), WARTE_MAX (längste Wartezeit, bis der
   Clip anläuft; danach ohne Clip weiter), SICHTBAR (Anteil der Kachel im Bild, ab dem der Clip vorlädt). */
(function () {
  var DAUER = 1200, WARTE_MAX = 1500, SICHTBAR = 0.6;
  var ruhig = window.matchMedia ? matchMedia('(prefers-reduced-motion: reduce)') : { matches: false };
  var aktiv = null, uebergang = false;

  function weiter() {
    if (!aktiv) return;
    var z = aktiv; aktiv = null;
    clearTimeout(z.t1); clearTimeout(z.t2);
    uebergang = true;
    location.href = z.href;
  }

  // Kachel = das Element mit Bild und Clip: der Link selbst (Kachel) oder die große Karte um den Titellink
  function kachelVon(a) { return a.closest('.projekt') || a; }

  function zuruecksetzen(a) {
    var k = kachelVon(a), v = k.querySelector('video.kachel-video'), band = k.querySelector('.band');
    k.classList.remove('spielt', 'laeuft');
    if (band) band.style.viewTransitionName = '';
    if (v) { v.pause(); try { v.currentTime = 0; } catch (e) {} }
  }

  var beobachter = ('IntersectionObserver' in window) ? new IntersectionObserver(function (eintraege) {
    eintraege.forEach(function (e) {
      if (e.isIntersecting && e.target.__vorladen) { e.target.__vorladen(); beobachter.unobserve(e.target); }
    });
  }, { threshold: SICHTBAR }) : null;

  var kacheln = document.querySelectorAll('a[data-video]');
  Array.prototype.forEach.call(kacheln, function (a) {
    var k = kachelVon(a), v = k.querySelector('video.kachel-video'), band = k.querySelector('.band');
    if (!v || !band) return;
    function vorladen() { if (!ruhig.matches && v.preload !== 'auto') { v.preload = 'auto'; v.load(); } }
    // Nur echte Maus: auf iPhone/iPad löst das Antippen zuerst ein Hover aus; Änderungen dabei können den Klick verschlucken
    k.addEventListener('pointerenter', function (ev) { if (ev.pointerType === 'mouse') vorladen(); });
    k.addEventListener('touchstart', vorladen, { passive: true });
    a.addEventListener('focus', vorladen);
    if (beobachter) { k.__vorladen = vorladen; beobachter.observe(k); }
    v.addEventListener('playing', function () {
      if (!aktiv || aktiv.a !== a) return;
      k.classList.add('laeuft');
      aktiv.laeuft = true;
      clearTimeout(aktiv.t2);
      aktiv.t1 = setTimeout(weiter, DAUER);
    });
    // Fehler: erst wenn auch die letzte Quelle scheitert oder das Video selbst einen Fehler meldet
    var quellen = v.querySelectorAll('source');
    if (quellen.length) quellen[quellen.length - 1].addEventListener('error', weiter);
    v.addEventListener('error', weiter);

    a.addEventListener('click', function (ev) {
      if (aktiv || ruhig.matches || ev.defaultPrevented) return;
      if (ev.button !== 0 || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
      ev.preventDefault();
      vorladen();
      band.style.viewTransitionName = a.getAttribute('data-video');
      k.classList.add('spielt');
      aktiv = { a: a, href: a.href, laeuft: false };
      aktiv.t2 = setTimeout(weiter, WARTE_MAX);  // Clip lädt zu langsam: ohne Clip weiter
      try { fetch(a.href, { credentials: 'same-origin' }).catch(function () {}); } catch (e) {}
      try { v.currentTime = 0; } catch (e) {}
      var p = v.play();
      if (p && p.catch) p.catch(weiter);
    });
  });
  if (!kacheln.length) return;

  // Abbruch während der Clip läuft: weiteres Tippen irgendwo oder eine Taste -> sofort zur Zielseite.
  // Während er noch lädt, wird ein weiteres Tippen nur abgefangen.
  document.addEventListener('click', function (ev) {
    if (!aktiv) return;
    ev.preventDefault(); ev.stopPropagation();
    if (aktiv.laeuft) weiter();
  }, true);
  document.addEventListener('keydown', function () { if (aktiv) weiter(); });

  // Seitenübergang nur nach dem Kachel-Clip, sonst normaler Seitenwechsel
  window.addEventListener('pageswap', function (ev) {
    if (ev.viewTransition && !uebergang) ev.viewTransition.skipTransition();
  });
  // Zurück-Taste (Seite aus dem Cache): Kachel wieder im Ruhezustand
  window.addEventListener('pageshow', function () {
    uebergang = false; aktiv = null;
    Array.prototype.forEach.call(kacheln, zuruecksetzen);
  });
})();
