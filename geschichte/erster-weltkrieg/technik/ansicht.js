/* Große Ansicht eines Modells (01.12.2026). Liest die <template>-Vorlage der Karte aus index.html,
   damit Bedienelemente und Texte nur an einer Stelle gepflegt werden, und lädt dann three.js und das Modellskript.
   Die Modellskripte passen die Zeichenfläche per ResizeObserver an; die Größe kommt allein aus technik.css. */
(function () {
  "use strict";
  var THREE_URL = "modell/vendor/three-0.159.0.min.js";
  var buehne = document.getElementById("mv-buehne");
  var titel = document.getElementById("mv-titel");
  var zurueck = document.getElementById("mv-zurueck");
  var id = new URLSearchParams(location.search).get("m") || "";

  function status(text) {
    var p = document.createElement("p");
    p.className = "mv-status";
    p.setAttribute("role", "status");
    p.textContent = text + " ";
    var a = document.createElement("a");
    a.href = "./";
    a.textContent = "Zurück zu „Technik im Modell“";
    p.appendChild(a);
    buehne.replaceChildren(p);
  }

  function skript(src) {
    return new Promise(function (ok, fehler) {
      var s = document.createElement("script");
      s.src = src;
      s.onload = ok;
      s.onerror = function () { fehler(new Error(src)); };
      document.head.appendChild(s);
    });
  }

  if (!/^[a-z0-9]+$/.test(id)) { status("Kein Modell angegeben."); return; }

  fetch("./", { credentials: "same-origin" })
    .then(function (r) { if (!r.ok) throw new Error(r.status); return r.text(); })
    .then(function (html) {
      var doc = new DOMParser().parseFromString(html, "text/html");
      var karte = doc.querySelector('article.modell[data-modell="' + id + '"]');
      var vorlage = karte && karte.querySelector("template");
      var src = karte && karte.getAttribute("data-skript");
      if (!vorlage || !src || !/^modell\/[a-z0-9]+\.js$/.test(src)) throw new Error("unbekannt");
      var name = karte.querySelector("h2").textContent.trim();
      titel.textContent = name;
      document.title = name + " · 3D-Modell · Technik im Modell · Kaffee und Kommiss";
      zurueck.href = "./#" + karte.id;

      var inhalt = document.importNode(vorlage.content, true);
      var fig = inhalt.querySelector("figure");
      /* Bedienelemente in eine Seitenspalte: Bühne links bzw. oben, Knöpfe und Daten rechts bzw. darunter */
      var steuer = document.createElement("div");
      steuer.className = "mv-steuer";
      Array.prototype.slice.call(fig.children).forEach(function (el) {
        if (!/-stage$/.test(el.className.split(" ")[0])) steuer.appendChild(el);
      });
      var weg = document.createElement("p");
      weg.className = "mv-weg";
      var a = document.createElement("a");
      a.href = "./#" + karte.id;
      a.textContent = "Beschreibung und Belegstand";
      weg.append("Zum Modell: ", a);
      steuer.appendChild(weg);
      fig.appendChild(steuer);
      return (window.THREE ? Promise.resolve() : skript(THREE_URL)).then(function () {
        buehne.replaceChildren(inhalt);
        return skript(src);
      });
    })
    .catch(function (e) {
      status(e && e.message === "unbekannt" ? "Dieses Modell gibt es nicht." : "Das 3D-Modell konnte nicht geladen werden. Bitte später erneut versuchen.");
    });

  /* Vollbild wie beim Schützengraben, nur wo der Browser es erlaubt (iPhone-Safari: nein) */
  var vb = document.getElementById("mv-vollbild");
  var de = document.documentElement;
  if (de.requestFullscreen) {
    vb.hidden = false;
    vb.addEventListener("click", function () {
      if (document.fullscreenElement) document.exitFullscreen(); else de.requestFullscreen().catch(function () {});
    });
    document.addEventListener("fullscreenchange", function () {
      vb.textContent = document.fullscreenElement ? "Vollbild beenden" : "Vollbild";
    });
  }
})();
