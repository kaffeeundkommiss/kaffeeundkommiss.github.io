#!/usr/bin/env python3
"""Erzeugt inhalt/index.html, die Inhaltsübersicht „Alle Seiten“, aus suche.json.

Titel, Beschreibung, Bereich und Pfad stammen aus dem Suchindex, also aus den Seiten selbst.
Das Skript schreibt keinen eigenen Inhaltstext. Gliederung: Bereich → Pfad (Brotkrumen) → Seite;
Quellenverzeichnisse stehen klein unter der Seite, zu der sie gehören.

Aufruf im Repo-Wurzelverzeichnis, immer nach suche.py:
    python3 werkzeuge/sitemap.py
    python3 werkzeuge/suche.py
    python3 werkzeuge/inhalt.py
Danach inhalt/index.html committen. Die Kopfleiste wird aus ueber/index.html übernommen.
"""
import html
import json
import re
import sys

QUELLE = "suche.json"
ZIEL = "inhalt/index.html"
HOST = "https://kaffeeundkommiss.github.io"
BEREICHE = [("p", "Politik", "/politik/", "kk-b-poli"), ("w", "Wirtschaft", "/wirtschaft/", "kk-b-wirt"),
            ("s", "Sicherheitspolitik", "/sicherheitspolitik/", "kk-b-sipo"), ("g", "Geschichte", "/geschichte/", "kk-b-gesch")]
TRENN = " › "


def e(t):
    return html.escape(t, quote=True)


def norm(t):
    return re.sub(r"[^a-z0-9äöüß]+", " ", t.lower()).strip()


def passt(segment, seite, gruppe):
    """Gehört die Pfadstufe `segment` zu dieser Seite? Titel gleich oder enthalten,
    sonst: alle Seiten der Stufe liegen unter der Adresse dieser Seite."""
    a, b = norm(segment), norm(seite["t"])
    if a == b or (len(a) > 5 and (b.startswith(a) or a in b)):
        return True
    return seite["u"] != "/" and bool(gruppe) and all(g["u"].startswith(seite["u"]) for g in gruppe)


def baue(seiten):
    namen = {b: n for b, n, _, _ in BEREICHE}
    uebersichten = {u for _, _, u, _ in BEREICHE}
    nach_pfad, angehaengt = {}, {}
    for s in seiten:
        if s["b"] and not s["p"] and s["u"] not in uebersichten:
            # Seite ohne Pfadzeile (z. B. ein 3D-Modell): unter die Seite mit der längsten passenden Adresse
            eltern = [x for x in seiten if x is not s and x["u"] != "/" and s["u"].startswith(x["u"])]
            if eltern:
                angehaengt.setdefault(max(eltern, key=lambda x: len(x["u"]))["u"], []).append(s)
                continue
        p = s["p"] or (namen.get(s["b"], "") if s["b"] else "")
        nach_pfad.setdefault(p, []).append(s)
    benutzt = set()

    def kinder_html(pfad, tiefe):
        """Liste aller Seiten mit genau diesem Pfad, je mit ihren Unterseiten."""
        eigene = [s for s in nach_pfad.get(pfad, []) if s["u"] not in benutzt]
        inhalt = [s for s in eigene if not s["q"]]
        quellen = [s for s in eigene if s["q"]]
        # Pfadstufen direkt unter diesem Pfad
        stufen = []
        for p in nach_pfad:
            if p.startswith(pfad + TRENN) and TRENN not in p[len(pfad) + len(TRENN):]:
                stufen.append(p[len(pfad) + len(TRENN):])
        zeilen = []
        for s in inhalt:
            benutzt.add(s["u"])
            unter = ""
            for st in list(stufen):
                if passt(st, s, nach_pfad.get(pfad + TRENN + st, [])):
                    stufen.remove(st)
                    unter += kinder_html(pfad + TRENN + st, tiefe + 1)
            zeilen.append(eintrag(s, unter))
        for st in stufen:  # Pfadstufe ohne eigene Seite in dieser Gruppe
            zeilen.append(f'<li><span class="ih-stufe">{e(st)}</span>{kinder_html(pfad + TRENN + st, tiefe + 1)}</li>')
        if quellen:
            links = " · ".join(f'<a href="{HOST}{e(s["u"])}">{e(re.sub(r"^Quellen:\s*", "", s["t"]))}</a>' for s in quellen)
            for s in quellen:
                benutzt.add(s["u"])
            zeilen.append(f'<li class="ih-quellen">Quellenverzeichnisse: {links}</li>')
        return f'<ul class="ih-liste ih-t{tiefe}">' + "".join(zeilen) + "</ul>" if zeilen else ""

    def eintrag(s, unter):
        extra = angehaengt.get(s["u"], [])
        if extra:
            for x in extra:
                benutzt.add(x["u"])
            unter = '<ul class="ih-liste">' + "".join(eintrag(x, "") for x in extra) + "</ul>" + unter
        return (f'<li><a class="ih-titel" href="{HOST}{e(s["u"])}">{e(s["t"])}</a>'
                + (f'<span class="ih-text">{e(s["d"])}</span>' if s.get("d") else "") + unter + "</li>")

    abschnitte, verzeichnis = [], []
    for b, name, url, klasse in BEREICHE:
        teil = [s for s in seiten if s["b"] == b]
        if not teil:
            continue
        start = next((s for s in teil if s["u"] == url), None)
        if start:
            benutzt.add(start["u"])
        liste = kinder_html(name, 1)
        zahl = len(teil)
        anker = "b-" + b
        verzeichnis.append(f'<a href="#{anker}">{e(name)}</a>')
        abschnitte.append(
            f'<section class="ih-bereich {klasse}" id="{anker}" aria-labelledby="h-{anker}">\n'
            f'<h2 id="h-{anker}"><a href="{HOST}{url}">{e(name)}</a> <span class="ih-zahl">{zahl} Seiten</span></h2>\n'
            + (f'<p class="ih-text">{e(start["d"])}</p>\n' if start and start.get("d") else "")
            + liste + "\n</section>")
    rest = [s for s in seiten if not s["b"] and s["u"] not in ("/", "/inhalt/")]
    if rest:
        verzeichnis.append('<a href="#b-ueber">Über die Seite</a>')
        abschnitte.append('<section class="ih-bereich" id="b-ueber" aria-labelledby="h-b-ueber">\n<h2 id="h-b-ueber">Über die Seite</h2>\n'
                          '<ul class="ih-liste ih-t1">' + "".join(eintrag(s, "") for s in rest) + "</ul>\n</section>")
        for s in rest:
            benutzt.add(s["u"])
    fehlend = [s["u"] for s in seiten if s["u"] not in benutzt and s["u"] not in ("/", "/inhalt/")]
    if fehlend:
        sys.exit("Nicht eingeordnet: " + ", ".join(fehlend))
    return verzeichnis, "\n\n".join(abschnitte)


def main():
    daten = json.load(open(QUELLE, encoding="utf-8"))
    seiten = daten["seiten"]
    stand = daten["stand"]
    stand_de = ".".join(reversed(stand.split("-")))
    verzeichnis, abschnitte = baue(seiten)
    zahl = len([s for s in seiten if s["u"] not in ("/inhalt/",)])
    vorlage = open(ZIEL, encoding="utf-8").read()
    neu = (f'<!-- INHALT-START -->\n<p class="ih-anzahl">{zahl} Seiten, Stand {stand_de} (aus dem Suchindex)</p>\n'
           f'<nav class="ih-sprung" aria-label="Bereiche auf dieser Seite">' + "".join(verzeichnis) + "</nav>\n\n"
           + abschnitte + "\n<!-- INHALT-ENDE -->")
    ergebnis, n = re.subn(r"<!-- INHALT-START -->.*?<!-- INHALT-ENDE -->", lambda m: neu, vorlage, flags=re.S)
    if n != 1:
        sys.exit("Markierung INHALT-START/-ENDE fehlt in " + ZIEL)
    # Kopfleiste wie auf /ueber/ übernehmen, damit neue Bereiche (z. B. Wirtschaft ab 11.01.2027) mitkommen
    leiste = re.search(r'<div class="kk-leiste">.*?</div></div>', open("ueber/index.html", encoding="utf-8").read(), re.S)
    if leiste:
        ergebnis = re.sub(r'<div class="kk-leiste">.*?</div></div>', lambda m: leiste.group(0), ergebnis, count=1, flags=re.S)
    ergebnis = re.sub(r'<time class="ih-stand" datetime="[^"]*">[^<]*</time>',
                      f'<time class="ih-stand" datetime="{stand}">{stand_de}</time>', ergebnis)
    open(ZIEL, "w", encoding="utf-8").write(ergebnis)
    print(ZIEL, zahl, "Seiten")


if __name__ == "__main__":
    main()
