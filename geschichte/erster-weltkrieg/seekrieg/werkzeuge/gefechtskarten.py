#!/usr/bin/env python3
"""Zwei Detailkarten für geschichte/erster-weltkrieg/seekrieg/seeschlachten/index.html:
Doggerbank 24.1.1915 und Skagerrak 31.5./1.6.1916.

Das Skript zeichnet die Grundkarte (Küsten, Staaten 1914, Gradnetz, Orte, Maßstab) als SVG, rechnet Kurse,
Untergangsorte und Gefechtsorte in Kartenkoordinaten um und setzt beides mit der Chronik (Fallback ohne
JavaScript) zwischen die Marken <!-- gefecht-doggerbank:anfang/ende --> und <!-- gefecht-skagerrak:anfang/ende -->.
Die Bewegung der Schiffe, Kennzeichen (Eisernes Kreuz, Rundzeichen), Kreuze und Explosionen zeichnet ../seeschlachten/gefechtskarte.js.

Grundlagen: Natural Earth ne_10m_land und ne_10m_minor_islands (gemeinfrei), aourednik/historical-basemaps
world_1914.geojson (GPL-3.0) für die Grenzen von 1914.
Aufruf:  pip install shapely && python3 gefechtskarten.py <geo-ordner>/
         (mit ne_10m_land.json, ne_10m_minor_islands.json, w1914.json)

Alle Uhrzeiten in GMT (Greenwich Mean Time). Kurse sind schematisch: Sie verbinden die in den Quellen genannten
Stationen und Richtungen, sie sind nicht aus Logbüchern georeferenziert. Positionen mit lage="quelle" stammen aus
den angegebenen Quellen, alle anderen sind aus dem Gefechtsverlauf geschätzt.
"""
import json, math, sys, re, html, pathlib, warnings
warnings.filterwarnings("ignore")
from shapely.geometry import shape, box
from shapely.ops import unary_union, transform
from shapely.validation import make_valid

G = sys.argv[1] if len(sys.argv) > 1 else "./"
SEITE = pathlib.Path(__file__).resolve().parent.parent / "seeschlachten" / "index.html"
LAND = [make_valid(shape(f["geometry"])) for n in ("ne_10m_land.json", "ne_10m_minor_islands.json")
        for f in json.load(open(G + n))["features"]]
H14 = json.load(open(G + "w1914.json"))["features"]
Q = "quellen-seeschlachten.html#q"


def zeit(s):
    """'15:48' -> Minuten; '+01:45' zählt ab Mitternacht des Folgetags weiter."""
    plus = s.startswith("+"); h, m = s.lstrip("+").split(":")
    return int(h) * 60 + int(m) + (1440 if plus else 0)


def q(*nr):
    return '<span class="q">' + ",".join(f'<a href="{Q}{n}">{n}</a>' for n in nr) + "</span>"


def marke(text):
    return f' <span class="eine">{text}</span>'


class Karte:
    """Lambertsche Kegelprojektion um die Kartenmitte, Bildbreite W."""
    def __init__(self, lon0, lat0, lat1, lat2, ecke, W=1000):
        p1, p2, self.l0, f0 = map(math.radians, (lat1, lat2, lon0, lat0))
        self.n = math.log(math.cos(p1) / math.cos(p2)) / math.log(math.tan(math.pi/4 + p2/2) / math.tan(math.pi/4 + p1/2))
        self.F = math.cos(p1) * math.tan(math.pi/4 + p1/2) ** self.n / self.n
        self.r0 = self.F / math.tan(math.pi/4 + f0/2) ** self.n
        (a, b), (c, d) = ecke
        xs, ys = zip(*[self.P(x, y) for x, y in ((a, b), (a, d), (c, b), (c, d), ((a + c) / 2, d), ((a + c) / 2, b))])
        self.minx, self.maxx, self.miny, self.maxy = min(xs), max(xs), min(ys), max(ys)
        self.W = W; self.s = W / (self.maxx - self.minx); self.H = round((self.maxy - self.miny) * self.s)
        self.RECT = box(self.minx, self.miny, self.maxx, self.maxy)
        self.BB = box(a - 3, b - 2, c + 3, d + 2)
    def P(self, lon, lat):
        r = self.F / math.tan(math.pi/4 + math.radians(lat)/2) ** self.n; t = self.n * (math.radians(lon) - self.l0)
        return r * math.sin(t), self.r0 - r * math.cos(t)
    def proj(self, x, y, z=None):
        o = [self.P(a, b) for a, b in zip(x, y)]; return [a for a, _ in o], [b for _, b in o]
    def xy(self, lon, lat):
        x, y = self.P(lon, lat); return [round((x - self.minx) * self.s, 1), round((self.maxy - y) * self.s, 1)]
    def _pt(self, x, y):
        return round((x - self.minx) * self.s, 1), round((self.maxy - y) * self.s, 1)
    def pfad(self, g):
        if g.is_empty: return ""
        polys = [g] if g.geom_type == "Polygon" else [p for p in getattr(g, "geoms", []) if p.geom_type == "Polygon"]
        out = []
        for p in polys:
            for ring in [p.exterior] + list(p.interiors):
                pts = [self._pt(x, y) for x, y in ring.coords]
                if len(pts) >= 4: out.append("M" + "L".join(f"{a},{b}" for a, b in pts[:-1]) + "Z")
        return "".join(out)
    def linie(self, g):
        ls = [g] if g.geom_type == "LineString" else [p for p in getattr(g, "geoms", []) if p.geom_type == "LineString"]
        return "".join("M" + "L".join("%s,%s" % self._pt(x, y) for x, y in p.coords) for p in ls if len(p.coords) > 1)
    def land(self):
        g = unary_union([x.intersection(self.BB) for x in LAND if x.intersects(self.BB)])
        return transform(self.proj, g).intersection(self.RECT).simplify(0.00025)
    def staat(self, land, name, puffer, ohne=()):
        g = unary_union([make_valid(shape(f["geometry"])) for f in H14 if f["properties"].get("NAME") == name]).buffer(puffer)
        for nb in ohne:
            g = g.difference(unary_union([make_valid(shape(f["geometry"])) for f in H14 if f["properties"].get("NAME") == nb]))
        return transform(self.proj, g.intersection(self.BB)).intersection(land)
    def grenzen(self, land):
        ls = [transform(self.proj, make_valid(shape(f["geometry"])).intersection(self.BB)).boundary
              for f in H14 if shape(f["geometry"]).intersects(self.BB)]
        return unary_union(ls).intersection(land.buffer(-0.00015)).simplify(0.00025)


NACHBARN_DR = ("Denmark", "Netherlands", "Belgium", "Russian Empire", "Austro-Hungarian Empire", "France", "Switzerland", "Luxembourg")


def grundkarte(K, kennung, titel, beschr, namen, orte, gitter, massstab):
    land = K.land()
    t = [f'<svg class="gk-svg" viewBox="0 0 {K.W} {K.H}" role="img" aria-labelledby="{kennung}-t {kennung}-b" data-w="{K.W}" data-h="{K.H}">'
         f'<title id="{kennung}-t">{titel}</title><desc id="{kennung}-b">{beschr}</desc>',
         f'<rect class="ss-meer" x="-2000" y="-2000" width="{K.W + 4000}" height="{K.H + 4000}"/>']
    # Gradnetz
    (lo1, lo2, la1, la2, sch) = gitter
    gl, gt = [], []
    lon = lo1
    while lon <= lo2 + 1e-9:
        pts = [K.xy(lon, la1 - 1 + i * 0.05) for i in range(int((la2 - la1 + 2) / 0.05) + 1)]
        gl.append("M" + "L".join(f"{a},{b}" for a, b in pts))
        x, y = K.xy(lon, la1 - 5)
        lab = K.xy(lon, (la1 + la2) / 2)
        gt.append((lon, "E"))
        lon = round(lon + sch, 4)
    lat = la1
    while lat <= la2 + 1e-9:
        pts = [K.xy(lo1 - 2 + i * 0.05, lat) for i in range(int((lo2 - lo1 + 4) / 0.05) + 1)]
        gl.append("M" + "L".join(f"{a},{b}" for a, b in pts))
        lat = round(lat + sch, 4)
    t.append(f'<path class="gk-netz" d="{"".join(gl)}"/>')
    t.append(f'<path class="ss-land" d="{K.pfad(land)}"/>')
    t.append(f'<path class="ss-dr" d="{K.pfad(K.staat(land, "German Empire", 0.08, NACHBARN_DR))}"/>')
    uk = K.staat(land, "United Kingdom of Great Britain and Ireland", 0.6, ("France", "Belgium", "Netherlands", "Norway", "Denmark"))
    t.append(f'<path class="ss-uk" d="{K.pfad(uk)}"/>')
    t.append(f'<path class="ss-grenzen" d="{K.linie(K.grenzen(land))}"/>')
    # Gradbeschriftung am Rand (JS hält sie beim Zoomen am Bildrand)
    gb = []
    lon = lo1
    while lon <= lo2 + 1e-9:
        gb.append(f'<text class="gk-grad" data-lon="{lon}" data-x="{K.xy(lon, (la1 + la2) / 2)[0]}">{grad(lon, "O")}</text>')
        lon = round(lon + sch, 4)
    lat = la1
    while lat <= la2 + 1e-9:
        gb.append(f'<text class="gk-grad gk-breite" data-y="{K.xy((lo1 + lo2) / 2, lat)[1]}">{grad(lat, "N")}</text>')
        lat = round(lat + sch, 4)
    # Beschriftung: Meere, Länder, Orte (Gruppen mit data-x/y, JS skaliert sie gegen den Zoom)
    s = []
    for name, a, b, kl in namen:
        x, y = K.xy(a, b)
        s.append(f'<g class="gk-fix {kl}" transform="translate({x},{y})" data-x="{x}" data-y="{y}"><text>{name}</text></g>')
    for name, a, b, al, art in orte:
        x, y = K.xy(a, b); dx = 7 if al == "start" else -7
        form = ('<rect class="stuetz" x="-4" y="-4" width="8" height="8"/>' if art == "hafen" else
                '<path class="feuer" d="M0,-5L4,3H-4Z"/>' if art == "feuer" else '<circle r="3"/>')
        s.append(f'<g class="gk-fix gk-ort" transform="translate({x},{y})" data-x="{x}" data-y="{y}">{form}'
                 f'<text x="{dx}" y="4" text-anchor="{al}">{name}</text></g>')
    t.append('<g class="gk-namen">' + "".join(s) + '</g>')
    t.append('<g class="gk-spuren"></g><g class="gk-ereignisse"></g><g class="gk-wracks"></g><g class="gk-schiffe"></g>')
    t.append('<g class="gk-rand">' + "".join(gb) + '</g>')
    t.append('</svg>')
    return "".join(t)


def grad(v, h):
    g = int(v); m = round((v - g) * 60)
    return f"{g}°{m:02d}′ {h}" if m else f"{g}° {h}"


def daten(K, d):
    """Kurse, Wracks, Ereignisse und Schritte in Kartenkoordinaten (für gefechtskarte.js)."""
    out = {"w": K.W, "h": K.H, "dz": d["dz"], "dzName": d["dzName"]}
    # Maßstab: Bildpunkte je Seemeile an der Kartenmitte
    lat = d["mitte"][1]
    a = K.xy(d["mitte"][0], lat); b = K.xy(d["mitte"][0] + 1 / (60 * math.cos(math.radians(lat))), lat)
    out["pxSm"] = round(b[0] - a[0], 4)
    out["verbaende"] = [{**{k: v for k, v in v.items() if k != "pts"},
                         "pts": [[zeit(t)] + K.xy(lo, la) for t, lo, la in v["pts"]],
                         "namen": [[zeit(t), n] for t, n in v.get("namen", [])]} for v in d["verbaende"]]
    for v in out["verbaende"]:
        if "ende" in v: v["ende"] = zeit(v["ende"])
    out["wracks"] = [{**w, "t": zeit(w["t"]), "xy": K.xy(*w["ll"])} for w in d["wracks"]]
    for w in out["wracks"]: del w["ll"]
    out["ereignisse"] = [{"t0": zeit(e[0]), "t1": zeit(e[1]), "xy": K.xy(e[2], e[3]), "text": e[4]} for e in d["ereignisse"]]
    out["schritte"] = []
    for s in d["schritte"]:
        o = {"t": zeit(s["t"]), "titel": s["titel"], "text": s["text"]}
        if s.get("zeit"): o["zeit"] = s["zeit"]
        if s.get("blick"):
            (x1, y1), (x2, y2) = K.xy(s["blick"][0], s["blick"][3]), K.xy(s["blick"][2], s["blick"][1])
            o["blick"] = [x1, y1, round(x2 - x1, 1), round(y2 - y1, 1)]
        out["schritte"].append(o)
    return out


def chronik(kennung, d):
    """Liste aller Schritte; ohne JavaScript bleibt sie die Darstellung, mit JavaScript dient sie als Verzeichnis."""
    z = []
    for i, s in enumerate(d["schritte"], 1):
        m = zeit(s["t"]); dz = m + d["dz"] * 60
        uhr = s.get("zeit") or f'{(m // 60) % 24:02d}:{m % 60:02d} GMT · {(dz // 60) % 24:02d}:{dz % 60:02d} {d["dzName"]}'
        z.append(f'<li id="{kennung}-{i}" data-i="{i}"><span class="nr">{i}</span><div><span class="datum">{s["tag"]}, {uhr}</span>'
                 f'<strong>{s["titel"]}</strong><p>{s["text"]}</p></div></li>')
    return "".join(z)


def baustein(kennung, K, d, titel, beschr):
    svg = grundkarte(K, kennung, titel, beschr, d["namen"], d["orte"], d["gitter"], None)
    js = json.dumps(daten(K, d), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return (f'<div class="gk" id="{kennung}" data-dz="{d["dz"]}">\n'
            f'<div class="gk-stage"><div class="gk-karte">{svg}'
            f'<div class="gk-massstab" aria-hidden="true"><span class="gk-ms-t"></span><span class="gk-ms-b"></span></div>'
            f'<button type="button" class="gk-zoom" aria-pressed="true" hidden>Gesamtkarte</button></div>\n'
            f'<div class="gk-steuer" hidden><div class="gk-knoepfe"><button type="button" class="gk-zur" aria-label="Vorheriger Schritt">◀ Zurück</button>'
            f'<button type="button" class="gk-play primary">▶ Abspielen</button><button type="button" class="gk-vor" aria-label="Nächster Schritt">Weiter ▶</button></div>'
            f'<div class="gk-uhr" aria-live="off"></div><div class="gk-leiste" role="group" aria-label="Zeitleiste"></div></div>\n'
            f'<section class="gk-panel" aria-live="polite" hidden><div class="gk-count"></div><h3 class="gk-titel"></h3>'
            f'<div class="gk-zeit"></div><div class="gk-text"></div></section>\n'
            f'</div>\n<details class="gk-chronik" open><summary>Alle Schritte als Liste</summary><ol class="kk-chronik">{chronik(kennung, d)}</ol></details>\n'
            f'<script type="application/json" class="gk-daten">{js}</script>\n</div>')


# =====================================================================================================
# Doggerbank, 24. Januar 1915. GMT; deutsche Zeit damals MEZ = GMT + 1 Stunde.
# =====================================================================================================
BEATTY_D = [("05:30", 2.2, 55.55), ("07:00", 2.8, 55.25), ("07:30", 3.15, 55.05), ("08:52", 3.95, 54.76), ("09:45", 4.5, 54.62),
            ("10:48", 5.05, 54.47), ("10:54", 5.1, 54.46), ("11:05", 5.16, 54.53), ("11:30", 5.3, 54.53), ("12:00", 5.35, 54.47),
            ("12:20", 5.27, 54.55), ("13:30", 4.95, 54.92), ("15:00", 4.4, 55.3), ("17:00", 3.8, 55.55)]
DOGGER = {
    "dz": 1, "dzName": "MEZ", "mitte": (5.0, 54.6),
    "gitter": (1.0, 9.0, 53.0, 56.0, 0.5),
    "namen": [("Nordsee", 3.6, 55.75, "gk-meer"), ("Doggerbank", 2.3, 54.75, "gk-meer gk-klein"),
              ("Deutsche Bucht", 7.0, 54.55, "gk-meer gk-klein"), ("Deutsches Reich", 8.6, 53.25, "gk-land"),
              ("Niederlande", 6.4, 53.15, "gk-land"), ("Dänemark", 8.75, 55.75, "gk-land")],
    "orte": [("Wilhelmshaven", 8.12, 53.52, "end", "hafen"), ("Helgoland", 7.88, 54.18, "end", "ort"),
             ("Sylt", 8.30, 54.90, "end", "ort"), ("Terschelling", 5.30, 53.40, "end", "ort")],
    "verbaende": [
        {"id": "hipper", "seite": "de", "farbe": "de1", "name": "Hipper",
         "info": "I. Aufklärungsgruppe: Schlachtkreuzer Seydlitz (Flaggschiff), Moltke, Derfflinger; Kleine Kreuzer und Torpedoboote",
         "pts": [("05:30", 4.0, 54.70), ("07:00", 3.45, 54.85), ("07:15", 3.35, 54.90), ("07:35", 3.40, 54.86), ("08:52", 4.20, 54.66),
                 ("09:45", 4.75, 54.53), ("10:48", 5.55, 54.37), ("11:30", 6.15, 54.28), ("12:30", 6.95, 54.20), ("13:30", 7.55, 54.12),
                 ("15:00", 7.95, 53.85), ("16:30", 8.10, 53.62)]},
        {"id": "bluecher", "unten": True, "seite": "de", "farbe": "de2", "name": "Blücher", "ende": "12:13",
         "info": "Großer Kreuzer (Panzerkreuzer) Blücher, langsamstes Schiff der Gruppe, am Ende der Linie",
         "pts": [("05:30", 4.05, 54.69), ("07:00", 3.50, 54.84), ("07:15", 3.38, 54.89), ("07:35", 3.42, 54.85), ("08:52", 4.10, 54.68),
                 ("09:45", 4.60, 54.56), ("10:30", 5.05, 54.45), ("10:48", 5.25, 54.40), ("11:05", 5.30, 54.46), ("11:30", 5.38, 54.45),
                 ("12:13", 5.417, 54.417)]},
        {"id": "beatty", "seite": "gb", "farbe": "gb1", "name": "Beatty",
         "namen": [("10:54", "Moore")],
         "info": "Schlachtkreuzer Lion (Flaggschiff Beattys), Tiger, Princess Royal, New Zealand, Indomitable; ab 10:54 GMT ohne Lion, geführt von Konteradmiral Moore",
         "pts": BEATTY_D},
        {"id": "lion", "unten": True, "seite": "gb", "farbe": "gb2", "name": "Lion",
         "info": "Beattys Flaggschiff Lion, ab etwa 10:50 GMT schwer beschädigt, ab 15:38 von der Indomitable geschleppt",
         "pts": [("10:50", 5.07, 54.47), ("10:54", 5.06, 54.475), ("11:03", 5.02, 54.49), ("11:35", 4.92, 54.55), ("12:30", 4.62, 54.74),
                 ("15:38", 3.95, 55.08), ("17:00", 3.70, 55.20)]},
        {"id": "harwich", "seite": "gb", "farbe": "gb3", "name": "Tyrwhitt",
         "info": "Harwich Force: Kleine Kreuzer Arethusa, Aurora, Undaunted und Zerstörer (Kommodore Tyrwhitt)",
         "pts": [("05:00", 2.50, 54.55), ("07:00", 3.05, 54.85), ("07:15", 3.25, 54.92), ("08:00", 3.60, 54.92), ("08:52", 4.15, 54.83),
                 ("09:45", 4.70, 54.69), ("10:48", 5.20, 54.56), ("11:30", 5.36, 54.49), ("12:00", 5.43, 54.44), ("12:30", 5.33, 54.56),
                 ("14:00", 4.75, 54.92)]},
    ],
    "wracks": [
        {"name": "Blücher", "t": "12:13", "ll": (5.417, 54.417), "lage": "quelle",
         "text": "Gekentert um 12:13 GMT (13:13 Uhr MEZ, Groos) nach Torpedotreffern der Arethusa; 792 Tote (Abweichung: mindestens 750). Lage 54°25′ N, 5°25′ O nach Wikipedia, nur Abgleich; die genaue Wracklage hält das BSH als Seegrab geheim."},
    ],
    "ereignisse": [
        ("07:10", "07:40", 3.30, 54.91, "Aurora gerät ins Gefecht mit deutschen Kreuzern"),
        ("08:50", "09:40", 4.10, 54.72, "Lion eröffnet auf rund 20.000 Yards das Feuer"),
        ("09:40", "10:05", 4.75, 54.53, "Treffer auf der Seydlitz: beide hinteren Türme brennen aus"),
        ("10:30", "11:05", 5.25, 54.40, "Blücher schwer getroffen, fällt zurück"),
        ("10:45", "11:05", 5.05, 54.47, "Lion schwer getroffen"),
        ("11:10", "12:00", 5.40, 54.44, "Die britischen Schlachtkreuzer beschießen die Blücher"),
        ("12:00", "12:30", 5.43, 54.45, "L 5 und ein Wasserflugzeug werfen Bomben auf die Rettungsschiffe"),
    ],
    "schritte": [
        {"t": "05:30", "tag": "24.1.1915", "titel": "Ausgangslage am Morgen",
         "text": "Hipper ist mit der I. Aufklärungsgruppe (dem Schlachtkreuzerverband der Hochseeflotte) zur Doggerbank unterwegs, um britische Fischerboote und Vorposten anzugreifen. Die britische Funkaufklärung, der Room 40, hat das Unternehmen erkannt; Beattys Schlachtkreuzer aus Rosyth und Kommodore Tyrwhitts Harwich Force sollen ihn abfangen." + q(11, 27, 52)},
        {"t": "07:15", "tag": "24.1.1915", "titel": "Erste Berührung", "blick": (2.2, 54.35, 4.6, 55.55),
         "text": "Der britische Kleine Kreuzer Aurora trifft auf deutsche Kreuzer und gerät ins Gefecht. Beatty sieht um 07:25 GMT Mündungsfeuer im Süd-Südosten und lässt Kreuzer und Zerstörer aufschließen." + q(47, 52) + marke("Abweichung") + " Die Zeit der ersten Berührung schwankt zwischen etwa 07:05 und 07:25 GMT. Nach dem amtlichen deutschen Werk eröffnet die Kolberg um 08:10 Uhr MEZ, also 07:10 GMT, das Feuer auf die Aurora." + q(27, 52, 60)},
        {"t": "07:35", "tag": "24.1.1915", "titel": "Hipper dreht ab", "blick": (2.2, 54.35, 4.6, 55.55),
         "text": "Hipper erkennt eine überlegene Streitmacht und dreht nach Südosten, Richtung Deutsche Bucht. Beatty folgt parallel. Es beginnt eine Verfolgungsjagd, bei der die britischen Schlachtkreuzer bis 28,5 Knoten laufen." + q(47, 27, 51) + " Die langsamere Blücher bremst den deutschen Verband." + q(27, 52)},
        {"t": "08:52", "tag": "24.1.1915", "titel": "Lion eröffnet das Feuer", "blick": (3.0, 54.3, 5.3, 55.25),
         "text": "Auf rund 20.000 Yards (gut 18 Kilometer) feuert Beattys Flaggschiff Lion den ersten Schuss, er geht zu kurz." + q(47, 60) + " Um 09:09 GMT trifft die Lion zum ersten Mal die Blücher." + q(47, 51) + " Als erstes deutsches Schiff erwidert die Derfflinger um 09:11 GMT das Feuer, Blücher, Seydlitz und Moltke folgen bis 09:20." + q(60, 27) + marke("Abweichung") + " Beattys Bericht nennt etwa 09:14 GMT für das deutsche Feuer; Groos setzt den ersten Treffer der Lion auf die Blücher erst kurz nach 09:11 GMT." + q(47, 60)},
        {"t": "09:45", "tag": "24.1.1915", "titel": "Treffer auf der Seydlitz", "blick": (3.6, 54.2, 5.7, 55.05),
         "text": "Eine britische Granate durchschlägt auf Hippers Flaggschiff Seydlitz die Panzerung zwischen den hinteren Türmen. Die Ladungen fangen Feuer, beide Türme brennen aus; 159 Männer sterben." + q(51, 11, 12) + " Groos nennt für den Treffer 10:43 Uhr MEZ, also 09:43 GMT." + q(60)},
        {"t": "10:48", "tag": "24.1.1915", "titel": "Blücher fällt zurück, Lion wird getroffen", "blick": (4.4, 54.15, 6.1, 54.8),
         "text": "Die brennende Blücher schert mit Schlagseite nach Norden aus. Die drei deutschen Schlachtkreuzer konzentrieren ihr Feuer auf die Lion; sie fällt auf 15 Knoten zurück und verliert Strom und Funk." + q(47, 51, 52, 60) + " Den entscheidenden Treffer erhält sie nach Groos zwischen 10:49 und 10:52 GMT." + q(60)},
        {"t": "11:05", "tag": "24.1.1915", "titel": "Missverstandene Signale", "blick": (4.4, 54.15, 6.1, 54.8),
         "text": "Um 10:54 GMT meldet die Lion ein U-Boot; Beatty lässt nach Backbord abdrehen. Danach lässt er zwei Flaggensignale setzen: Kurs Nordost und Angriff auf das Ende des Gegners. Konteradmiral Moore liest beides zusammen als Befehl, die Blücher anzugreifen, die im Nordosten liegt. Die Verfolgung Hippers bricht ab." + q(47, 27, 52, 60)},
        {"t": "12:13", "tag": "24.1.1915", "titel": "Die Blücher sinkt", "blick": (4.8, 54.2, 6.0, 54.75),
         "text": "Von Granaten und zwei Torpedos der Arethusa getroffen, kentert die Blücher um 12:13 GMT (13:13 Uhr MEZ). 792 Seeleute sterben." + q(60, 27, 12, 13) + " Hipper hatte die Blücher um 11:12 GMT aufgegeben, um seine Schlachtkreuzer nicht zu gefährden." + q(60) + marke("eine Quelle") + " Britannica nennt „kurz nach Mittag“." + q(51) + " Ein deutsches Luftschiff und ein Wasserflugzeug werfen Bomben auf die britischen Schiffe, die Überlebende aufnehmen; die Briten brechen die Rettung ab." + q(47, 27)},
        {"t": "17:00", "tag": "24.1.1915", "titel": "Hipper entkommt, die Lion wird geschleppt",
         "text": "Seydlitz, Moltke und Derfflinger erreichen die Deutsche Bucht. Beatty steigt um 11:35 GMT auf den Zerstörer Attack und um 12:20 auf die Princess Royal um. Die beschädigte Lion nimmt ab 15:38 GMT die Indomitable in Schlepp." + q(47) + marke("eine Quelle") + " Auf britischer Seite sinkt kein Schiff." + q(27, 12)},
    ],
}

# =====================================================================================================
# Skagerrak, 31. Mai und 1. Juni 1916. GMT; deutsche Zeit wie bei Groos in MEZ = GMT + 1 Stunde
# (an Bord galt Sommerzeit, MESZ = GMT + 2; Groos rechnet alle Zeiten auf MEZ zurück).
# =====================================================================================================
SKAG = {
    "dz": 1, "dzName": "MEZ", "mitte": (6.0, 56.7),
    "gitter": (2.5, 9.0, 55.0, 58.5, 0.5),
    "namen": [("Nordsee", 3.6, 56.25, "gk-meer"), ("Skagerrak", 8.7, 57.95, "gk-meer gk-klein"),
              ("Jütland", 8.85, 56.35, "gk-land"), ("Dänemark", 8.95, 55.55, "gk-land"), ("Norwegen", 7.2, 58.35, "gk-land")],
    "orte": [("Horns Riff", 7.55, 55.50, "end", "feuer"), ("Thyborøn", 8.21, 56.70, "start", "ort"),
             ("Hanstholm", 8.62, 57.12, "start", "ort"), ("Esbjerg", 8.45, 55.47, "start", "ort"), ("Lindesnes", 7.05, 57.98, "end", "ort")],
    "verbaende": [
        {"id": "hipper", "seite": "de", "farbe": "de1", "name": "Hipper", "namen": [("18:45", "Hipper ohne Lützow")],
         "info": "I. Aufklärungsgruppe: Schlachtkreuzer Lützow (Flaggschiff), Derfflinger, Seydlitz, Moltke, Von der Tann; dazu Kleine Kreuzer und Torpedoboote",
         "pts": [("12:00", 6.80, 56.20), ("14:00", 6.30, 56.75), ("15:20", 6.00, 57.10), ("15:45", 5.93, 57.12), ("15:48", 5.93, 57.08),
                 ("16:02", 6.00, 56.93), ("16:26", 6.14, 56.73), ("16:45", 6.20, 56.60), ("16:55", 6.17, 56.63), ("17:10", 6.10, 56.78),
                 ("17:40", 6.03, 56.95), ("17:56", 6.06, 57.02), ("18:15", 6.12, 57.00), ("18:32", 6.18, 56.98), ("18:45", 6.05, 56.93),
                 ("19:00", 6.10, 56.94), ("19:15", 6.20, 56.96), ("19:35", 6.02, 56.86), ("20:20", 5.97, 56.60), ("21:00", 6.00, 56.46),
                 ("23:00", 6.40, 56.12), ("+01:00", 6.80, 55.88), ("+03:00", 7.30, 55.62), ("+04:00", 7.55, 55.42), ("+05:00", 7.85, 55.15)]},
        {"id": "luetzow", "unten": True, "seite": "de", "farbe": "de2", "name": "Lützow", "ende": "+01:45",
         "info": "Schlachtkreuzer Lützow, Hippers Flaggschiff, nach schweren Treffern ab etwa 18:45 GMT abgesetzt",
         "pts": [("18:45", 6.05, 56.93), ("19:30", 5.98, 56.82), ("21:00", 5.95, 56.62), ("23:00", 5.90, 56.42), ("+01:45", 5.883, 56.25)]},
        {"id": "scheer", "unten": True, "seite": "de", "farbe": "de3", "name": "Scheer",
         "info": "Hochseeflotte: 16 Großlinienschiffe des I. und III. Geschwaders, 6 ältere Linienschiffe des II. Geschwaders (darunter Pommern), Kreuzer und Torpedoboote",
         "pts": [("12:00", 7.20, 55.75), ("14:00", 6.75, 56.10), ("16:30", 6.30, 56.52), ("16:48", 6.25, 56.60), ("17:30", 6.15, 56.82),
                 ("18:15", 6.12, 56.92), ("18:33", 6.20, 56.95), ("18:55", 6.00, 56.88), ("19:15", 6.17, 56.92), ("19:20", 6.15, 56.91),
                 ("19:45", 5.95, 56.78), ("20:30", 5.86, 56.55), ("21:00", 5.90, 56.42), ("23:30", 6.30, 56.10), ("+01:00", 6.62, 55.92),
                 ("+02:10", 6.88, 55.80), ("+03:30", 7.40, 55.55), ("+04:30", 7.65, 55.30), ("+05:30", 7.90, 55.10)]},
        {"id": "beatty", "seite": "gb", "farbe": "gb1", "name": "Beatty",
         "info": "Schlachtkreuzer Lion (Flaggschiff), Princess Royal, Queen Mary, Tiger, New Zealand, Indefatigable; dazu leichte Kreuzer und Zerstörer",
         "pts": [("12:00", 3.40, 56.55), ("14:00", 4.40, 56.75), ("14:35", 4.90, 56.80), ("15:30", 5.45, 56.98), ("15:48", 5.62, 56.95),
                 ("16:02", 5.78, 56.84), ("16:26", 5.95, 56.67), ("16:40", 6.02, 56.55), ("16:50", 5.99, 56.59), ("17:10", 5.86, 56.78),
                 ("17:40", 5.73, 56.97), ("18:00", 5.79, 57.06), ("18:20", 6.05, 57.08), ("18:40", 6.32, 56.99), ("19:00", 6.38, 56.86),
                 ("19:30", 6.32, 56.62), ("20:20", 6.18, 56.42), ("21:00", 6.05, 56.30), ("23:00", 5.85, 55.95), ("+01:00", 5.75, 55.60),
                 ("+03:00", 5.85, 55.35), ("+04:30", 5.95, 55.65)]},
        {"id": "evan", "unten": True, "seite": "gb", "farbe": "gb2", "name": "Evan-Thomas",
         "info": "5. Schlachtgeschwader: schnelle Schlachtschiffe Barham, Valiant, Warspite, Malaya",
         "pts": [("12:00", 3.30, 56.45), ("14:00", 4.30, 56.63), ("14:40", 4.80, 56.74), ("15:48", 5.40, 56.88), ("16:08", 5.62, 56.82),
                 ("16:26", 5.80, 56.68), ("16:54", 5.95, 56.50), ("17:10", 5.88, 56.62), ("17:40", 5.72, 56.86), ("18:15", 5.76, 57.00),
                 ("18:19", 5.78, 57.02), ("18:40", 5.90, 57.12), ("19:15", 6.15, 57.07), ("19:40", 6.36, 56.92), ("21:00", 6.15, 56.40), ("23:30", 5.90, 55.75),
                 ("+02:30", 5.95, 55.25)]},
        {"id": "jellicoe", "seite": "gb", "farbe": "gb3", "name": "Jellicoe",
         "info": "Grand Fleet: 24 Großkampfschiffe in sechs Kolonnen, Flaggschiff Iron Duke; dazu Kreuzer und Zerstörer",
         "pts": [("12:00", 2.60, 57.85), ("15:00", 3.70, 57.62), ("16:00", 4.30, 57.50), ("17:00", 4.90, 57.38), ("18:00", 5.45, 57.25),
                 ("18:15", 5.72, 57.18), ("18:30", 6.00, 57.11), ("19:00", 6.25, 57.03), ("19:15", 6.38, 56.97), ("19:40", 6.42, 56.82),
                 ("20:00", 6.33, 56.70), ("21:00", 6.22, 56.38), ("23:30", 6.15, 55.70), ("+02:30", 6.25, 55.20), ("+04:30", 6.00, 55.45),
                 ("+06:00", 5.60, 55.95)]},
        {"id": "hood", "seite": "gb", "farbe": "gb4", "name": "Hood", "ende": "18:32",
         "info": "3. Schlachtkreuzergeschwader: Invincible (Flaggschiff von Konteradmiral Hood), Inflexible, Indomitable; nach dem Verlust der Invincible schließen sich die beiden anderen Beatty an",
         "pts": [("15:00", 4.30, 57.85), ("16:05", 4.90, 57.65), ("17:00", 5.60, 57.45), ("17:38", 6.00, 57.28), ("17:56", 6.15, 57.15),
                 ("18:10", 6.20, 57.08), ("18:20", 6.12, 57.06), ("18:32", 6.121, 57.044)]},
        {"id": "arbuthnot", "seite": "gb", "farbe": "gb5", "name": "Arbuthnot", "ende": "18:20",
         "info": "1. Kreuzergeschwader: Panzerkreuzer Defence (Flaggschiff von Konteradmiral Arbuthnot), Warrior, Duke of Edinburgh, Black Prince",
         "pts": [("15:00", 3.90, 57.55), ("17:00", 5.15, 57.30), ("17:45", 5.55, 57.15), ("18:05", 5.75, 57.05), ("18:16", 5.82, 56.99),
                 ("18:20", 5.833, 56.967)]},
        {"id": "warrior", "unten": True, "seite": "gb", "farbe": "gb5", "name": "Warrior", "ende": "+08:25",
         "info": "Panzerkreuzer Warrior, schwer beschädigt, ab etwa 20:00 GMT vom Flugzeugmutterschiff Engadine geschleppt",
         "pts": [("18:20", 5.85, 56.98), ("18:40", 5.70, 57.05), ("20:00", 5.35, 57.15), ("22:00", 4.70, 57.25), ("+02:00", 3.70, 57.35),
                 ("+08:25", 2.85, 57.42)]},
        {"id": "blackprince", "unten": True, "seite": "gb", "farbe": "gb5", "name": "Black Prince", "ende": "+00:10",
         "info": "Panzerkreuzer Black Prince, verlor im Hauptgefecht den Anschluss",
         "pts": [("17:30", 5.30, 57.00), ("18:30", 5.70, 56.85), ("21:00", 5.92, 56.50), ("+00:10", 6.32, 56.10)]},
        {"id": "wiesbaden", "seite": "de", "farbe": "de4", "name": "Wiesbaden", "ende": "+01:45",
         "info": "Kleiner Kreuzer Wiesbaden der II. Aufklärungsgruppe, ab etwa 17:56 GMT bewegungsunfähig",
         "pts": [("17:20", 6.35, 57.00), ("17:56", 6.20, 57.08), ("20:00", 6.18, 57.06), ("+01:45", 6.15, 57.03)]},
    ],
    "wracks": [
        {"name": "Indefatigable", "links": True, "t": "16:02", "ll": (5.70, 56.88), "lage": "geschaetzt", "seite": "gb",
         "text": "Schlachtkreuzer, explodiert nach Treffern der Von der Tann; von 1.019 Mann überleben 2 bis 3. Lage geschätzt: Das Wrack liegt rund fünf Seemeilen nordöstlich der 1927 berechneten Position. Beatty meldete am 1. Juni 56°49′ N, 5°32′ O (Funkspruch bei Groos)."},
        {"name": "Queen Mary", "t": "16:26", "ll": (5.90, 56.70), "lage": "quelle", "seite": "gb",
         "text": "Schlachtkreuzer, explodiert nach Treffern von Derfflinger und Seydlitz; 1.266 Tote. Lage 56°42′ N, 5°54′ O nach Wikipedia, nur Abgleich."},
        {"name": "Defence", "links": True, "t": "18:20", "ll": (5.833, 56.967), "lage": "quelle", "seite": "gb",
         "text": "Panzerkreuzer, Flaggschiff von Konteradmiral Arbuthnot, explodiert ohne Überlebende. Wrack bei 56°58′ N, 5°50′ O nach Wikipedia, nur Abgleich."},
        {"name": "Invincible", "links": True, "t": "18:30", "ll": (6.121, 57.044), "lage": "quelle", "seite": "gb",
         "text": "Schlachtkreuzer, Flaggschiff von Konteradmiral Hood, explodiert; sechs Überlebende. Wrack bei 57°02′40″ N, 6°07′15″ O nach Wikipedia, nur Abgleich."},
        {"name": "Frauenlob", "links": True, "t": "22:23", "ll": (6.12, 56.24), "lage": "geschaetzt", "seite": "de",
         "text": "Kleiner Kreuzer, von einem Torpedo der Southampton getroffen; nur neun Überlebende. Lage geschätzt."},
        {"name": "Black Prince", "t": "+00:10", "ll": (6.32, 56.10), "lage": "geschaetzt", "seite": "gb",
         "text": "Panzerkreuzer, gerät in der Nacht an die deutsche Linie und sinkt ohne Überlebende, nach Groos zwischen 00:10 und 00:20 GMT. Lage geschätzt."},
        {"name": "Lützow", "links": True, "t": "+01:45", "ll": (5.883, 56.25), "lage": "quelle", "seite": "de",
         "text": "Schlachtkreuzer, nach Abbergen der Besatzung von G 38 torpediert; nach Groos um 2:47 Uhr MEZ (01:47 GMT) gesunken, etwa 60 Seemeilen nordwestlich von Horns Riff. Geschätzte Lage 56°15′ N, 5°53′ O; das Wrack wurde 2015 rund acht Meilen davon entfernt gefunden."},
        {"name": "Wiesbaden", "t": "+01:45", "ll": (6.15, 57.03), "lage": "geschaetzt", "seite": "de",
         "text": "Kleiner Kreuzer, seit dem Nachmittag bewegungsunfähig, sinkt nach Groos fast zur selben Zeit wie die Lützow, also gegen 01:45 GMT; ein Heizer überlebt; unter den Toten ist Johann Kinau (Gorch Fock). Lage geschätzt."},
        {"name": "Elbing", "links": True, "t": "+02:00", "ll": (5.95, 55.86), "lage": "geschaetzt", "seite": "de",
         "text": "Kleiner Kreuzer, in der Nacht von der Posen gerammt, gegen 02:00 GMT (gegen 3 Uhr MEZ) von der eigenen Besatzung gesprengt. Lage geschätzt: nach Groos rund 30 Seemeilen südlich der Untergangsstelle der Lützow."},
        {"name": "Pommern", "links": True, "t": "+02:10", "ll": (6.74, 55.90), "lage": "geschaetzt", "seite": "de",
         "text": "Älteres Linienschiff, von einem Torpedo der Onslaught getroffen, explodiert ohne Überlebende (839 Mann). Zeit nach Groos und McCartney 02:10 GMT (3:10 Uhr MEZ); andere nennen 03:10 GMT. Lage geschätzt."},
        {"name": "Rostock", "links": True, "t": "+04:25", "ll": (7.00, 55.72), "lage": "geschaetzt", "seite": "de",
         "text": "Kleiner Kreuzer, in der Nacht torpediert, um 04:25 GMT (5:25 Uhr MEZ) von den eigenen Torpedobooten versenkt. Lage geschätzt."},
        {"name": "Warrior", "t": "+08:25", "ll": (2.85, 57.42), "lage": "geschaetzt", "seite": "gb",
         "text": "Panzerkreuzer, die Nacht über geschleppt und um 08:25 GMT von der Engadine aufgegeben. Lage geschätzt."},
    ],
    "ereignisse": [
        ("14:28", "15:20", 5.60, 57.05, "Erste Schüsse: Galatea und Phaeton gegen deutsche Torpedoboote, Elbing trifft Galatea"),
        ("15:48", "16:40", 5.85, 56.92, "Gefecht der Schlachtkreuzer"),
        ("16:08", "16:40", 5.90, 56.78, "Das 5. Schlachtgeschwader greift ein"),
        ("16:48", "17:45", 6.05, 56.66, "Die Hochseeflotte feuert auf Beatty und das 5. Schlachtgeschwader"),
        ("17:50", "18:15", 6.20, 57.10, "Hood trifft die Wiesbaden"),
        ("18:15", "18:35", 5.95, 57.02, "Defence und Warrior unter Feuer"),
        ("18:25", "18:40", 6.10, 57.05, "Hauptgefecht: die Briten „kreuzen das T“"),
        ("19:00", "19:35", 6.25, 56.95, "Vorstoß der deutschen Schlachtkreuzer, Torpedobootsangriffe"),
        ("20:15", "20:40", 6.10, 56.50, "Letztes Gefecht der Großkampfschiffe"),
        ("22:15", "22:35", 6.15, 56.26, "Nachtgefecht: Southampton gegen deutsche Kreuzer"),
        ("23:45", "+00:20", 6.32, 56.12, "Black Prince gerät an die deutsche Linie"),
        ("+01:50", "+03:20", 6.95, 55.75, "Britische Zerstörer greifen die deutsche Linie an"),
    ],
    "schritte": [
        {"t": "14:00", "tag": "31.5.1916", "titel": "Ausgangslage am Mittag",
         "text": "Hippers Schlachtkreuzer laufen der Hochseeflotte rund 40 Seemeilen voraus nach Norden. Gewarnt durch den Room 40 ist die Grand Fleet schon seit dem Vorabend in See: Jellicoe mit dem Gros aus Scapa Flow, Beatty mit den Schlachtkreuzern und dem 5. Schlachtgeschwader aus Rosyth." + q(14, 15, 53) + " Die Karte zeigt die Flotten je als ein Symbol; tatsächlich fuhren sie in langen Linien und Kolonnen."},
        {"t": "14:28", "tag": "31.5.1916", "titel": "Erste Schüsse", "blick": (4.3, 56.4, 6.9, 57.45),
         "text": "Leichte Kreuzer beider Seiten untersuchen denselben dänischen Dampfer und treffen aufeinander. Um 14:20 GMT meldet die Galatea Feindberührung, um 14:28 fallen die ersten Schüsse." + q(48, 53) + " Beatty dreht nach Osten und Nordosten, Hipper hält auf ihn zu." + q(48)},
        {"t": "15:48", "tag": "31.5.1916", "titel": "Gefecht der Schlachtkreuzer", "blick": (5.2, 56.45, 6.6, 57.25),
         "text": "Hipper wendet um 15:45 GMT nach Südosten, um Beatty auf die Hochseeflotte zu ziehen. Um 15:48 eröffnen beide Linien auf rund 18.500 Yards (knapp 17 Kilometer) das Feuer. Das ist der „Lauf nach Süden“." + q(48, 23, 49, 61)},
        {"t": "16:02", "tag": "31.5.1916", "titel": "Die Indefatigable explodiert", "blick": (5.2, 56.45, 6.6, 57.25),
         "text": "Treffer der Von der Tann bringen die Munition der Indefatigable zur Explosion; das Schiff bricht auseinander. Von 1.019 Mann überleben nur zwei bis drei." + q(23, 49) + marke("Abweichung") + " Die Überlebendenzahl schwankt zwischen zwei und drei; Groos nennt für die Explosion 16:03 GMT (17:03 Uhr MEZ)." + q(53, 61)},
        {"t": "16:26", "tag": "31.5.1916", "titel": "Die Queen Mary explodiert", "blick": (5.2, 56.45, 6.6, 57.25),
         "zeit": "16:25/16:26 GMT · 17:25/17:26 MEZ",
         "text": "Salven von Derfflinger und Seydlitz treffen die Queen Mary; beide vorderen Munitionskammern explodieren. Etwa 1.266 Männer sterben." + q(23, 49, 54, 61) + " Inzwischen beschießt das 5. Schlachtgeschwader Hippers Schiffe auf große Entfernung." + q(48, 53)},
        {"t": "16:48", "tag": "31.5.1916", "titel": "Lauf nach Norden", "blick": (5.2, 56.25, 6.8, 57.2),
         "text": "Um 16:30 GMT sieht die Hochseeflotte das Gefecht, um 16:40 dreht Beatty nach Norden: Jetzt zieht er die Deutschen auf Jellicoe zu. Ab 16:48 feuern Scheers Schlachtschiffe; das 5. Schlachtgeschwader wendet spät und deckt den Rückzug." + q(23, 48, 53)},
        {"t": "17:56", "tag": "31.5.1916", "titel": "Hood greift ein", "blick": (5.0, 56.65, 6.7, 57.55),
         "zeit": "17:55–17:58 GMT · 18:55–18:58 MEZ",
         "text": "Jellicoe hat Konteradmiral Hoods 3. Schlachtkreuzergeschwader vorausgeschickt. Es trifft auf deutsche Kreuzer und schießt den Kleinen Kreuzer Wiesbaden bewegungsunfähig." + q(53, 61) + " Hipper dreht zur Hochseeflotte zurück." + q(53, 61)},
        {"t": "18:20", "tag": "31.5.1916", "titel": "Aufmarsch der Grand Fleet, Defence explodiert", "blick": (5.3, 56.7, 6.55, 57.3),
         "text": "Um 18:15 GMT befiehlt Jellicoe, die sechs Kolonnen nach Osten in eine Linie zu entwickeln." + q(23, 53) + " Konteradmiral Arbuthnots Panzerkreuzer laufen dabei zwischen die Linien, um die Wiesbaden zu versenken. Die Defence explodiert um 18:20 ohne Überlebende, die Warrior wird schwer getroffen." + q(48, 23, 50) + marke("Abweichung") + " Groos nennt 18:16 GMT (19:16 Uhr MEZ)." + q(61)},
        {"t": "18:33", "tag": "31.5.1916", "titel": "Invincible explodiert, Scheer kehrt um", "blick": (5.5, 56.75, 6.6, 57.25),
         "text": "Die Grand Fleet liegt quer vor der Spitze der deutschen Linie („Crossing the T“). Um 18:30 GMT explodiert Hoods Flaggschiff Invincible nach Treffern von Lützow und Derfflinger; sechs Männer überleben." + q(23, 17, 16) + " Um 18:33 lässt Scheer die ganze Linie kehrtmachen, die Gefechtskehrtwendung, und verschwindet im Dunst." + q(23, 53) + marke("Abweichung") + " Groos nennt 18:33 GMT für die Explosion und 18:35 GMT für die Wende." + q(61) + marke("Widerspruch") + " Ob alle Schiffe zugleich oder nacheinander wendeten, beschreiben die Quellen verschieden." + q(14, 15)},
        {"t": "19:17", "tag": "31.5.1916", "titel": "Zweite Kehrtwendung", "blick": (5.6, 56.65, 6.7, 57.2),
         "text": "Um 18:55 GMT dreht Scheer wieder nach Osten und stößt erneut auf die Grand Fleet. Um 19:17 wendet er ein zweites Mal. Seine Schlachtkreuzer und Torpedoboote decken die Wende mit einem Vorstoß und Torpedoangriffen; Jellicoe dreht vor den Torpedos ab." + q(23, 53, 61) + " Die schwer beschädigte Lützow bleibt zurück." + q(53)},
        {"t": "20:30", "tag": "31.5.1916", "titel": "Letzte Gefechte bei Sonnenuntergang", "blick": (5.4, 56.2, 6.7, 57.0),
         "zeit": "20:19–20:35 GMT · 21:19–21:35 MEZ",
         "text": "Beattys Schlachtkreuzer treffen noch einmal auf die deutschen Schlachtkreuzer und die älteren Linienschiffe des II. Geschwaders. Gegen 21:00 GMT verlieren sich die Flotten; Jellicoe will ein Nachtgefecht vermeiden und fährt nach Süden." + q(53, 23) + marke("eine Quelle")},
        {"t": "22:23", "tag": "31.5.1916", "titel": "Nachtgefechte", "blick": (5.4, 55.8, 7.1, 56.85),
         "text": "Scheer steuert auf Horns Riff zu und kreuzt hinter der Grand Fleet. In der Dunkelheit stoßen britische Kreuzer und Zerstörer auf die deutsche Linie. Ein Torpedo der Southampton versenkt den Kleinen Kreuzer Frauenlob." + q(23, 53, 14) + marke("Abweichung") + " Groos setzt dieses Gefecht auf 22:35 GMT (23:35 Uhr MEZ)." + q(61)},
        {"t": "+01:45", "tag": "1.6.1916", "titel": "Black Prince und Lützow gehen verloren", "blick": (5.4, 55.8, 7.1, 56.85),
         "text": "Um Mitternacht gerät der Panzerkreuzer Black Prince an die deutsche Linie und sinkt ohne Überlebende; Groos nennt 00:10 bis 00:20 GMT." + q(23, 53, 61) + " Um 01:45 GMT lässt Kapitän von Harder die sinkende Lützow nach dem Abbergen der Besatzung von G 38 torpedieren, etwa 60 Seemeilen nordwestlich von Horns Riff." + q(23, 53, 57, 61) + " Fast zur selben Zeit sinkt die Wiesbaden." + q(61) + marke("eine Quelle") + " Die Elbing, von der Posen gerammt, wird gegen 02:00 GMT gesprengt." + q(61, 54)},
        {"t": "+02:10", "tag": "1.6.1916", "titel": "Durchbruch über Horns Riff", "blick": (5.5, 55.15, 8.3, 56.3),
         "text": "Britische Zerstörer greifen die deutsche Linie an. Um 02:10 GMT (3:10 Uhr MEZ) explodiert die Pommern nach einem Torpedotreffer, alle 839 Mann sterben." + q(61, 49, 23) + marke("Abweichung") + " Großbritanniens Gedenkprogramm und Wikipedia nennen 03:10 GMT; das ist vermutlich die deutsche Zeitangabe in MEZ ohne Umrechnung (Schlussfolgerung, nicht belegt)." + q(23, 53) + " Die Hochseeflotte erreicht Horns Riff und läuft in die Jade." + q(14, 17)},
        {"t": "+08:25", "tag": "1.6.1916", "titel": "Bilanz",
         "text": "Am Morgen sinkt die Warrior, nachdem die Engadine sie die Nacht über geschleppt hat; um 08:25 GMT gibt die Engadine sie auf." + q(23, 50, 61) + " Die Rostock wird um 04:25 GMT von den eigenen Torpedobooten versenkt." + q(61, 54) + " Insgesamt verlieren die Briten 14 Schiffe, die Deutschen 11." + q(14, 16, 18) + " 6.094 britische und 2.551 deutsche Seeleute fallen." + q(14, 15, 24) + marke("Abweichung") + " Auf der Karte stehen nur die großen Schiffe; dazu kommen acht britische Zerstörer und fünf deutsche Torpedoboote." + q(14)},
    ],
}

KD = Karte(5.0, 54.6, 54.0, 55.5, ((1.0, 53.25), (8.75, 55.95)))
KS = Karte(5.8, 56.7, 55.8, 57.8, ((2.55, 55.1), (9.1, 58.45)))
BAU = {
    "gefecht-doggerbank": baustein("gk-dogger", KD, DOGGER, "Gefecht auf der Doggerbank, 24. Januar 1915",
        "Detailkarte der südlichen Nordsee mit den Kursen der deutschen I. Aufklärungsgruppe und der Blücher, der britischen "
        "Schlachtkreuzer und der Harwich Force, den Gefechtsorten und dem Untergangsort der Blücher. Kurse schematisch."),
    "gefecht-skagerrak": baustein("gk-skag", KS, SKAG, "Skagerrakschlacht, 31. Mai und 1. Juni 1916",
        "Detailkarte der Nordsee vor Jütland mit den Kursen von Hochseeflotte, deutschen Schlachtkreuzern, britischen "
        "Schlachtkreuzern, 5. Schlachtgeschwader, Grand Fleet, 3. Schlachtkreuzergeschwader und 1. Kreuzergeschwader, "
        "den Gefechtsorten und den Untergangsorten der großen Schiffe. Kurse schematisch."),
}
seite = SEITE.read_text(encoding="utf-8")
for k, inhalt in BAU.items():
    seite, z = re.subn(rf"<!-- {k}:anfang -->.*?<!-- {k}:ende -->", lambda m: f"<!-- {k}:anfang -->\n{inhalt}\n<!-- {k}:ende -->", seite, flags=re.S)
    if z != 1: raise SystemExit(f"Marken <!-- {k}:anfang/ende --> fehlen")
SEITE.write_text(seite, encoding="utf-8")
print("Detailkarten eingesetzt:", KD.W, "x", KD.H, ";", KS.W, "x", KS.H, ";", len(seite) // 1024, "KB Seite")
