/* Kachel-Video (17.12.2026, Jans Idee): Beim Antippen einer Kachel mit data-video spielt ein kurzer, stummer Clip,
   danach geht es zur Zielseite. Dort blendet die Kachel per View Transitions API in das Kopfbild über
   (gleicher view-transition-name; @view-transition in kriege.css). Erzeugt aus gliederung.py (Feld video).
   - Bewegung reduzieren: kein Clip, kein Übergang, normaler Link.
   - Ein weiteres Tippen oder eine Taste während des Clips bricht ihn ab und öffnet die Seite sofort.
   - Strg/Cmd/Umschalt/Mittelklick bleiben normale Links.
   Startwerte zum Anpassen: DAUER (Laufzeit des Clips vor dem Wechsel), WARTE_MAX (längste Wartezeit, bis der
   Clip anläuft; danach ohne Clip weiter). */
(function () {
  var DAUER = 1200, WARTE_MAX = 800;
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

  var kacheln = document.querySelectorAll('a[data-video]');
  Array.prototype.forEach.call(kacheln, function (a) {
    var k = kachelVon(a), v = k.querySelector('video.kachel-video'), band = k.querySelector('.band');
    if (!v || !band) return;
    function vorladen() { if (v.preload !== 'auto') { v.preload = 'auto'; v.load(); } }
    k.addEventListener('pointerenter', function () { if (!ruhig.matches) vorladen(); });
    k.addEventListener('touchstart', function () { if (!ruhig.matches) vorladen(); }, { passive: true });
    a.addEventListener('focus', function () { if (!ruhig.matches) vorladen(); });
    v.addEventListener('playing', function () {
      if (!aktiv || aktiv.a !== a) return;
      k.classList.add('laeuft');
      clearTimeout(aktiv.t2);
      aktiv.t1 = setTimeout(weiter, DAUER);
    });
    v.addEventListener('error', weiter, true);

    a.addEventListener('click', function (ev) {
      if (aktiv || ruhig.matches || ev.defaultPrevented) return;
      if (ev.button !== 0 || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
      ev.preventDefault();
      vorladen();
      band.style.viewTransitionName = a.getAttribute('data-video');
      k.classList.add('spielt');
      aktiv = { a: a, href: a.href };
      aktiv.t2 = setTimeout(weiter, WARTE_MAX);  // Clip lädt zu langsam: ohne Clip weiter
      var p = v.play();
      if (p && p.catch) p.catch(weiter);
    });
  });
  if (!kacheln.length) return;

  // Abbruch: weiteres Tippen irgendwo oder eine Taste -> sofort zur Zielseite
  document.addEventListener('click', function (ev) {
    if (aktiv) { ev.preventDefault(); ev.stopPropagation(); weiter(); }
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
