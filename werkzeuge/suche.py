#!/usr/bin/env python3
"""Erzeugt suche.json, den Suchindex für das Suchfeld in der Kopfleiste (suche.js).

Die Seiten liegen in 16 Repos, erscheinen aber alle unter https://kaffeeundkommiss.github.io/.
Das Skript liest deshalb die Adressen aus sitemap.xml und ruft die Live-Seiten ab.
Seiten mit noindex stehen nicht in der Sitemap und damit auch nicht im Index.

Je Seite: Adresse, Titel, Beschreibung, Bereich, Art (Seite oder Quellen), Zwischenüberschriften
mit Sprungmarke und gekürzter Fließtext.

Aufruf im Repo-Wurzelverzeichnis:
    python3 werkzeuge/sitemap.py   # falls Seiten hinzugekommen oder weggefallen sind
    python3 werkzeuge/suche.py
Danach suche.json committen. Neu erzeugen, wenn Seiten oder Texte sich wesentlich ändern.
"""
import json
import re
import sys
import urllib.request
from html.parser import HTMLParser

SITEMAP = "sitemap.xml"
ZIEL = "suche.json"
HOST = "https://kaffeeundkommiss.github.io"
TEXT_MAX = 40000  # Startwert: Zeichen Fließtext je Seite, begrenzt die Größe von suche.json

# Bereich aus der Klasse am <html> (kk-b-…), sonst aus dem Pfad.
KLASSE = {"kk-b-gesch": "g", "kk-b-sipo": "s", "kk-b-poli": "p", "kk-b-wirt": "w"}
PFAD = [
    (re.compile(r"^/(geschichte|erster-weltkrieg|stahlgewitter|bullecourt|luchmann187071)/", re.I), "g"),
    (re.compile(r"^/(sicherheitspolitik|bundeswehr-[^/]+)/", re.I), "s"),
    (re.compile(r"^/(politik|[a-z]+-monitor)/", re.I), "p"),
    (re.compile(r"^/wirtschaft/", re.I), "w"),
]
# Diese Bereiche zählen nicht als Inhalt (Kopfleiste, Pfad, Fuß, Skripte, versteckte Hilfsbausteine).
AUSLASSEN_TAGS = {"script", "style", "noscript", "svg", "template", "button", "select", "nav", "footer"}
AUSLASSEN_KLASSEN = re.compile(r"\b(kk-leiste|kk-pfad|kk-fuss|lt-knopf|sr-only)\b")
LEER = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
TITEL_ENDE = re.compile(r"\s*[·|–—-]\s*Kaffee und Kommiss\s*$")


class Leser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stapel = []  # (tag, auslassen, id)
        self.titel = self.beschreibung = self.klasse = None
        self.h1 = ""
        self.ueberschriften = []  # [id, text]
        self.text = []
        self._im_titel = False
        self._h = None  # [tag, id, teile]
        self.pfad = []  # Pfadleiste (nav.kk-pfad) ohne die aktuelle Seite
        self._pfad_tiefe = 0
        self._pfad_link = False

    def _aus(self):
        return any(s[1] for s in self.stapel)

    def _naechste_id(self):
        for s in reversed(self.stapel):
            if s[2]:
                return s[2]
        return None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.klasse = a.get("class") or ""
        elif tag == "meta" and (a.get("name") or "").lower() == "description":
            self.beschreibung = (a.get("content") or "").strip()
        elif tag == "title" and self.titel is None and not self._aus():
            self._im_titel = True  # nur der Seitentitel, nicht <title> in SVG-Grafiken
        if tag in LEER:
            return
        if self._pfad_tiefe:
            self._pfad_tiefe += 1
            self._pfad_link = tag == "a"
        elif tag == "nav" and "kk-pfad" in (a.get("class") or "").split():
            self._pfad_tiefe = 1
        aus = tag in AUSLASSEN_TAGS or bool(AUSLASSEN_KLASSEN.search(a.get("class") or "")) \
            or a.get("hidden") is not None and tag not in ("section", "div", "details") \
            or a.get("aria-hidden") == "true"
        self.stapel.append((tag, aus, a.get("id")))
        if self._h:
            self._h[2].append(" ")  # Tag-Grenze innerhalb einer Überschrift (z. B. Marke „Lesart“) als Leerzeichen
        if tag in ("h1", "h2", "h3") and not self._aus():
            self._h = [tag, a.get("id") or self._naechste_id(), []]

    def handle_endtag(self, tag):
        if self._pfad_tiefe and tag not in LEER:
            self._pfad_tiefe -= 1
            self._pfad_link = False
        if self._h and tag != self._h[0]:
            self._h[2].append(" ")
        if tag == "title":
            self._im_titel = False
        if self._h and tag == self._h[0]:
            text = " ".join("".join(self._h[2]).split())
            if text:
                if tag == "h1":
                    self.h1 = self.h1 or text
                elif self._h[1]:
                    self.ueberschriften.append([self._h[1], text])
            self._h = None
        # bis zum passenden Tag abbauen (HTML ohne saubere Schließtags verzeihen)
        for i in range(len(self.stapel) - 1, -1, -1):
            if self.stapel[i][0] == tag:
                del self.stapel[i:]
                break

    def handle_data(self, data):
        if self._pfad_link and data.strip():
            self.pfad.append(" ".join(data.split()))
        if self._im_titel:
            self.titel = (self.titel or "") + data
            return
        if self._aus():
            return
        if self._h:
            self._h[2].append(data)
        self.text.append(data)


def holen(url):
    anfrage = urllib.request.Request(url, headers={"User-Agent": "suchindex-skript"})
    with urllib.request.urlopen(anfrage, timeout=30) as antwort:
        return antwort.read().decode("utf-8", "replace")


def bereich(pfad, klasse):
    for k, b in KLASSE.items():
        if k in (klasse or "").split():
            return b
    for muster, b in PFAD:
        if muster.search(pfad):
            return b
    return ""


def main():
    with open(SITEMAP, encoding="utf-8") as f:
        adressen = re.findall(r"<loc>([^<]+)</loc>", f.read())
    eintraege = []
    for url in adressen:
        try:
            html = holen(url)
        except Exception as fehler:
            print("übersprungen:", url, fehler, file=sys.stderr)
            continue
        leser = Leser()
        leser.feed(html)
        pfad = url[len(HOST):] if url.startswith(HOST) else url
        titel = TITEL_ENDE.sub("", " ".join((leser.titel or "").split())) or leser.h1 or pfad
        text = " ".join(" ".join(leser.text).split())
        # Überschriften doppelt? Nur erste je Sprungmarke behalten.
        gesehen, hs = set(), []
        for hid, htext in leser.ueberschriften:
            if hid not in gesehen:
                gesehen.add(hid)
                hs.append([hid, htext[:120]])
        quellen = bool(re.search(r"/quellen[^/]*\.html$", pfad))
        eintraege.append({
            "u": pfad,
            "t": titel,
            "d": leser.beschreibung or "",
            "b": bereich(pfad, leser.klasse),
            "q": 1 if quellen else 0,
            "p": " › ".join(leser.pfad),
            "h": hs[:60],
            "x": text[:TEXT_MAX],
        })
        print(f"{len(eintraege):3d} {pfad}  {len(hs)} Überschriften, {len(text)} Zeichen")
    daten = {"stand": None, "seiten": eintraege}
    import datetime
    daten["stand"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    with open(ZIEL, "w", encoding="utf-8") as f:
        json.dump(daten, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    print(f"{len(eintraege)} Seiten in {ZIEL}")


if __name__ == "__main__":
    main()
