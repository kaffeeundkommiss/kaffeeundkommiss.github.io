/* Detailkarten Doggerbank und Skagerrak: abspielbarer Ablauf nach dem Muster der Richthofen-Karte.
   Daten und Grundkarte setzt ../werkzeuge/gefechtskarten.py in die Seite (script.gk-daten, svg.gk-svg).
   Ohne JavaScript bleibt die Liste aller Schritte (details.gk-chronik) die Darstellung. */
(function () {
  var NS = 'http://www.w3.org/2000/svg';
  var ruhig = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;

  function el(name, attrs, parent) {
    var e = document.createElementNS(NS, name);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  function uhr(min) {
    var m = ((min % 1440) + 1440) % 1440;
    return String(Math.floor(m / 60)).padStart(2, '0') + ':' + String(m % 60).padStart(2, '0');
  }
  function lerp(a, b, f) { return a + (b - a) * f; }

  Array.prototype.forEach.call(document.querySelectorAll('.gk'), function (box) {
    var D = JSON.parse(box.querySelector('.gk-daten').textContent);
    var svg = box.querySelector('.gk-svg');
    var gSpur = svg.querySelector('.gk-spuren'), gEr = svg.querySelector('.gk-ereignisse');
    var gWr = svg.querySelector('.gk-wracks'), gSch = svg.querySelector('.gk-schiffe');
    var fixe = Array.prototype.slice.call(svg.querySelectorAll('.gk-fix'));
    var grade = Array.prototype.slice.call(svg.querySelectorAll('.gk-grad'));
    var panel = box.querySelector('.gk-panel'), steuer = box.querySelector('.gk-steuer');
    var zoomBtn = box.querySelector('.gk-zoom'), playBtn = box.querySelector('.gk-play');
    var leiste = box.querySelector('.gk-leiste'), uhrEl = box.querySelector('.gk-uhr');
    var msT = box.querySelector('.gk-ms-t'), msB = box.querySelector('.gk-ms-b');
    var S = D.schritte, N = S.length;
    var GANZ = [0, 0, D.w, D.h];
    var T = S[0].t, cur = 0, view = GANZ.slice(), folgen = true, timer = null, anim = null, auswahl = null;

    panel.hidden = false; steuer.hidden = false; zoomBtn.hidden = false;
    box.querySelector('.gk-chronik').open = false;
    box.classList.add('aktiv');

    // ---------- Verbände: Spur, Schiff mit Kennzeichen (Eisernes Kreuz / Rundzeichen), Name ----------
    var V = D.verbaende.map(function (v) {
      var spur = el('path', { 'class': 'gk-spur f-' + v.farbe, 'vector-effect': 'non-scaling-stroke' }, gSpur);
      var g = el('g', { 'class': 'gk-schiff f-' + v.farbe, tabindex: '0', role: 'button' }, gSch);
      var titel = el('title', {}, g);
      var dreh = el('g', {}, g);
      el('use', { href: '#gk-schiff', 'class': 'rumpf' }, dreh);
      el('use', { href: v.seite === 'de' ? '#gk-ko-de' : '#gk-ko-gb', transform: 'translate(0,-13) scale(.55)', 'class': 'ko' }, g);
      var txt = el('text', { x: 15, y: v.unten ? 17 : -9, 'class': 'name' }, g);
      g.addEventListener('click', function () { zeigeInfo(v.name, v.info); });
      g.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); zeigeInfo(v.name, v.info); } });
      return { d: v, spur: spur, g: g, dreh: dreh, txt: txt, titel: titel };
    });
    // ---------- Untergänge: Kreuz mit Name ----------
    var W = D.wracks.map(function (w) {
      var g = el('g', { 'class': 'gk-wrack ' + (w.lage === 'quelle' ? 'q' : 'gesch'), tabindex: '0', role: 'button' }, gWr);
      el('title', {}, g).textContent = w.name + ', ' + uhr(w.t) + ' GMT: ' + w.text;
      el('use', { href: '#gk-kreuz' }, g);
      var t = el('text', w.links ? { x: -9, y: 4, 'text-anchor': 'end' } : { x: 9, y: 4 }, g); t.textContent = w.name;
      g.addEventListener('click', function () { zeigeInfo(w.name + ' (' + uhr(w.t) + ' GMT)', w.text); });
      g.addEventListener('keydown', function (e) { if (e.key === 'Enter') zeigeInfo(w.name, w.text); });
      return { d: w, g: g };
    });
    // ---------- Gefechte: Explosionssymbol ----------
    var E = D.ereignisse.map(function (e) {
      var g = el('g', { 'class': 'gk-knall' }, gEr);
      el('title', {}, g).textContent = e.text;
      el('use', { href: '#gk-knall' }, g);
      return { d: e, g: g };
    });

    // Verbände als Legende mit Kennzeichen und Linienfarbe
    var vl = document.createElement('ul'); vl.className = 'gk-verbaende'; vl.setAttribute('aria-label', 'Verbände auf der Karte');
    D.verbaende.forEach(function (v) {
      var li = document.createElement('li');
      var b = document.createElement('button'); b.type = 'button';
      b.innerHTML = '<svg viewBox="-12 -12 24 24" aria-hidden="true"><use href="' + (v.seite === 'de' ? '#gk-ko-de' : '#gk-ko-gb') + '"/></svg>' +
        '<span class="strich f-' + v.farbe + '"></span>';
      b.appendChild(document.createTextNode(v.name));
      b.addEventListener('click', function () { zeigeInfo(v.name, v.info); });
      li.appendChild(b); vl.appendChild(li);
    });
    box.querySelector('.gk-karte').after(vl);
    var info = document.createElement('p'); info.className = 'gk-info'; info.hidden = true;
    panel.appendChild(info);
    function zeigeInfo(kopf, text) {
      info.hidden = false; info.innerHTML = '';
      var b = document.createElement('b'); b.textContent = kopf + ': '; info.appendChild(b);
      info.appendChild(document.createTextNode(text));
    }

    // ---------- Zeitleiste ----------
    var t0 = S[0].t, t1 = S[N - 1].t, spanne = Math.max(1, t1 - t0);
    var prog = document.createElement('div'); prog.className = 'gk-prog'; leiste.appendChild(prog);
    var ticks = S.map(function (s, i) {
      var b = document.createElement('button'); b.type = 'button'; b.className = 'gk-tick';
      b.style.left = (100 * (s.t - t0) / spanne) + '%';
      b.setAttribute('aria-label', 'Schritt ' + (i + 1) + ': ' + uhr(s.t) + ' GMT, ' + s.titel);
      b.title = uhr(s.t) + ' GMT · ' + s.titel;
      b.addEventListener('click', function () { stopp(); geh(i); });
      leiste.appendChild(b); return b;
    });

    // ---------- Zeichnen zur Zeit T ----------
    function lage(pts, t) {
      if (t <= pts[0][0]) return { x: pts[0][1], y: pts[0][2], i: 0 };
      for (var i = 1; i < pts.length; i++) {
        if (t <= pts[i][0]) {
          var f = (t - pts[i - 1][0]) / Math.max(1, pts[i][0] - pts[i - 1][0]);
          return { x: lerp(pts[i - 1][1], pts[i][1], f), y: lerp(pts[i - 1][2], pts[i][2], f), i: i };
        }
      }
      var l = pts[pts.length - 1]; return { x: l[1], y: l[2], i: pts.length };
    }
    function kurs(pts, i) {
      var a = pts[Math.max(0, Math.min(i, pts.length - 1) - 1)], b = pts[Math.max(1, Math.min(i, pts.length - 1))];
      if (!a || !b || (a[1] === b[1] && a[2] === b[2])) return 0;
      return Math.atan2(b[2] - a[2], b[1] - a[1]) * 180 / Math.PI;
    }
    function zeichne() {
      var k = view[2] / Math.max(200, svg.clientWidth || D.w);
      svg.setAttribute('viewBox', view.map(function (v) { return v.toFixed(1); }).join(' '));
      V.forEach(function (o) {
        var p = o.d.pts, start = p[0][0];
        if (T < start) { o.spur.setAttribute('d', ''); o.g.style.display = 'none'; return; }
        var pos = lage(p, T), d = 'M' + p[0][1] + ',' + p[0][2];
        for (var i = 1; i < pos.i && i < p.length; i++) d += 'L' + p[i][1] + ',' + p[i][2];
        d += 'L' + pos.x.toFixed(1) + ',' + pos.y.toFixed(1);
        o.spur.setAttribute('d', d);
        var weg = o.d.ende != null && T >= o.d.ende;
        o.g.style.display = weg ? 'none' : '';
        if (weg) return;
        var name = o.d.name;
        (o.d.namen || []).forEach(function (n) { if (T >= n[0]) name = n[1]; });
        o.txt.textContent = name; o.titel.textContent = name + ': ' + o.d.info;
        o.g.setAttribute('transform', 'translate(' + pos.x.toFixed(1) + ',' + pos.y.toFixed(1) + ') scale(' + k.toFixed(4) + ')');
        var idx = pos.i >= p.length ? p.length - 1 : (pos.i === 0 ? 1 : pos.i);
        o.dreh.setAttribute('transform', 'rotate(' + kurs(p, idx).toFixed(1) + ')');
      });
      var st = S[cur];
      W.forEach(function (o) {
        var an = T >= o.d.t;
        o.g.style.display = an ? '' : 'none';
        o.g.classList.toggle('neu', an && o.d.t > (cur ? S[cur - 1].t : -1e9) && o.d.t <= st.t);
        o.g.setAttribute('transform', 'translate(' + o.d.xy[0] + ',' + o.d.xy[1] + ') scale(' + k.toFixed(4) + ')');
      });
      E.forEach(function (o) {
        var an = T >= o.d.t0 && T <= o.d.t1;
        o.g.style.display = an ? '' : 'none';
        o.g.setAttribute('transform', 'translate(' + o.d.xy[0] + ',' + o.d.xy[1] + ') scale(' + k.toFixed(4) + ')');
      });
      fixe.forEach(function (g) {
        g.setAttribute('transform', 'translate(' + g.dataset.x + ',' + g.dataset.y + ') scale(' + k.toFixed(4) + ')');
      });
      grade.forEach(function (t) {
        var breite = t.classList.contains('gk-breite');
        var x = breite ? view[0] + 4 * k : +t.dataset.x, y = breite ? +t.dataset.y - 3 * k : view[1] + 13 * k;
        t.setAttribute('transform', 'translate(' + x.toFixed(1) + ',' + y.toFixed(1) + ') scale(' + k.toFixed(4) + ')');
        t.setAttribute('text-anchor', breite ? 'start' : 'middle');
        var rand = breite ? (y - view[1]) / k : (x - view[0]) / k, max = breite ? view[3] / k : view[2] / k;
        t.style.display = rand < 24 || rand > max - 24 ? 'none' : '';
      });
      // Maßstab in Seemeilen
      var pxSm = D.pxSm / k, wahl = 1;
      [1, 2, 5, 10, 20, 25, 50, 100].some(function (n) { wahl = n; return n * pxSm >= 70; });
      msB.style.width = Math.round(wahl * pxSm) + 'px';
      msT.textContent = wahl + ' sm (' + (wahl * 1.852).toFixed(wahl < 10 ? 1 : 0).replace('.', ',') + ' km)';
      uhrEl.textContent = uhr(Math.round(T)) + ' GMT · ' + uhr(Math.round(T) + D.dz * 60) + ' ' + D.dzName;
      prog.style.width = (100 * Math.min(1, Math.max(0, (T - t0) / spanne))) + '%';
    }

    function zielBlick(i) {
      return folgen && S[i].blick ? S[i].blick.slice() : GANZ.slice();
    }
    function panelSetzen(i) {
      var s = S[i];
      panel.querySelector('.gk-count').textContent = 'Schritt ' + (i + 1) + ' / ' + N;
      panel.querySelector('.gk-titel').textContent = s.titel;
      panel.querySelector('.gk-zeit').textContent = s.zeit || (uhr(s.t) + ' GMT · ' + uhr(s.t + D.dz * 60) + ' ' + D.dzName);
      panel.querySelector('.gk-text').innerHTML = '<p>' + s.text + '</p>';
      info.hidden = true;
      ticks.forEach(function (b, j) { b.setAttribute('aria-current', j === i ? 'step' : 'false'); });
      box.querySelector('.gk-zur').disabled = i === 0;
      box.querySelector('.gk-vor').disabled = i === N - 1;
    }
    function geh(i, fertig) {
      i = Math.max(0, Math.min(N - 1, i));
      if (anim) cancelAnimationFrame(anim);
      var vonT = T, zuT = S[i].t, vonV = view.slice(), zuV = zielBlick(i);
      cur = i; panelSetzen(i);
      var dauer = ruhig ? 0 : Math.min(2600, Math.max(700, Math.abs(zuT - vonT) * 12));
      var beginn = null;
      function schritt(ts) {
        if (beginn === null) beginn = ts;
        var f = dauer ? Math.min(1, (ts - beginn) / dauer) : 1;
        var e = f < .5 ? 2 * f * f : 1 - Math.pow(-2 * f + 2, 2) / 2;
        T = lerp(vonT, zuT, f);
        view = vonV.map(function (v, j) { return lerp(v, zuV[j], e); });
        zeichne();
        if (f < 1) anim = requestAnimationFrame(schritt);
        else { anim = null; if (fertig) fertig(); }
      }
      anim = requestAnimationFrame(schritt);
    }
    function stopp() {
      if (timer) clearTimeout(timer);
      timer = null; playBtn.textContent = '▶ Abspielen'; playBtn.setAttribute('aria-pressed', 'false');
    }
    function weiter() {
      if (cur >= N - 1) { stopp(); return; }
      geh(cur + 1, function () { if (playBtn.getAttribute('aria-pressed') === 'true') timer = setTimeout(weiter, 3800); });
    }
    playBtn.addEventListener('click', function () {
      if (playBtn.getAttribute('aria-pressed') === 'true') { stopp(); return; }
      playBtn.textContent = '❚❚ Anhalten'; playBtn.setAttribute('aria-pressed', 'true');
      if (cur >= N - 1) geh(0, function () { timer = setTimeout(weiter, 1500); }); else weiter();
    });
    box.querySelector('.gk-zur').addEventListener('click', function () { stopp(); geh(cur - 1); });
    box.querySelector('.gk-vor').addEventListener('click', function () { stopp(); geh(cur + 1); });
    zoomBtn.addEventListener('click', function () {
      folgen = !folgen;
      zoomBtn.setAttribute('aria-pressed', folgen ? 'true' : 'false');
      zoomBtn.textContent = folgen ? 'Gesamtkarte' : 'Ausschnitt';
      var vonV = view.slice(), zuV = zielBlick(cur), beginn = null;
      function s(ts) {
        if (beginn === null) beginn = ts;
        var f = ruhig ? 1 : Math.min(1, (ts - beginn) / 600);
        view = vonV.map(function (v, j) { return lerp(v, zuV[j], f); }); zeichne();
        if (f < 1) requestAnimationFrame(s);
      }
      requestAnimationFrame(s);
    });
    box.addEventListener('keydown', function (e) {
      if (e.target.closest('.gk-chronik')) return;
      if (e.key === 'ArrowRight') { stopp(); geh(cur + 1); e.preventDefault(); }
      if (e.key === 'ArrowLeft') { stopp(); geh(cur - 1); e.preventDefault(); }
    });
    Array.prototype.forEach.call(box.querySelectorAll('.gk-chronik li'), function (li) {
      li.addEventListener('click', function () {
        stopp(); geh(+li.dataset.i - 1);
        box.querySelector('.gk-stage').scrollIntoView({ behavior: ruhig ? 'auto' : 'smooth', block: 'start' });
      });
    });
    // Der Reiter kann beim Laden verborgen sein: bei jeder Größenänderung (auch beim Einblenden) neu zeichnen
    if (window.ResizeObserver) new ResizeObserver(function () { if (!anim) zeichne(); }).observe(svg);
    else window.addEventListener('resize', function () { if (!anim) zeichne(); });
    // Anker auf einen Schritt (#gk-skag-5) wählt ihn
    function ausAdresse() {
      var m = decodeURIComponent(location.hash.slice(1)).match(/^(gk-[a-z]+)-(\d+)$/);
      if (m && m[1] === box.id) { stopp(); geh(+m[2] - 1); }
    }
    window.addEventListener('hashchange', ausAdresse);
    view = zielBlick(0); panelSetzen(0); zeichne(); ausAdresse();
  });
})();
