#!/usr/bin/env python3
"""Karte für geschichte/erster-weltkrieg/landkrieg/ostfront/index.html.

Karte „Die Ostfront 1914–1918 und der Weg von Walter Flex“ zwischen <!-- karte-ostfront:anfang/ende -->.
Orte und Daten nach den Quellen der Seite (LeMO, Österreichische Mediathek, 1914-1918-online, NDB, Flex selbst).
Grundlagen: Natural Earth ne_50m_land (gemeinfrei, GeoJSON aus nvkelso/natural-earth-vector),
aourednik/historical-basemaps world_1914.geojson (GPL-3.0) für die Grenzen von 1914 (laut Projekt teils Näherungen).
Aufruf:  pip install shapely && python3 lh_karte.py <geo-ordner>/   (mit land.json, lakes.json und w1914.json)

Die Pfeile zeigen nur Richtungen großer Vorstöße, keine genauen Wege oder Frontverläufe. Der Weg von Flex verbindet nur
die Orte, die die Quellen nennen. Aufbau und Kartenklasse wie ../../kaiserreich/werkzeuge/lh_karte.py.
"""
import json, math, sys, re, pathlib, warnings
warnings.filterwarnings("ignore")
from shapely.geometry import shape, box
from shapely.ops import unary_union, transform
from shapely.validation import make_valid

G = sys.argv[1] if len(sys.argv) > 1 else "./"
SEITE = pathlib.Path(__file__).resolve().parent.parent / "ostfront" / "index.html"
LAND = [make_valid(shape(f["geometry"])) for f in json.load(open(G + "land.json"))["features"]]
SEEN = {f["properties"].get("name"): make_valid(shape(f["geometry"])) for f in json.load(open(G + "lakes.json"))["features"]}
H14 = json.load(open(G + "w1914.json"))["features"]


class Karte:
    """Projektion, Bildmaße und SVG-Hilfen für eine Karte."""
    def __init__(self, P, ecken, W=1000):
        self.P = P
        xs, ys = zip(*[P(a, b) for a, b in ecken])
        self.minx, self.maxx, self.miny, self.maxy = min(xs), max(xs), min(ys), max(ys)
        self.W = W; self.s = W / (self.maxx - self.minx); self.H = round((self.maxy - self.miny) * self.s)
        self.RECT = box(self.minx, self.miny, self.maxx, self.maxy)
    def proj(self, x, y, z=None):
        o = [self.P(a, b) for a, b in zip(x, y)]; return [a for a, _ in o], [b for _, b in o]
    def xy(self, lon, lat):
        x, y = self.P(lon, lat); return round((x - self.minx) * self.s, 1), round((self.maxy - y) * self.s, 1)
    def _pt(self, x, y):
        return round((x - self.minx) * self.s, 1), round((self.maxy - y) * self.s, 1)
    def pfad(self, g):
        if g.is_empty: return ""
        polys = [g] if g.geom_type == "Polygon" else [q for q in getattr(g, "geoms", []) if q.geom_type == "Polygon"]
        out = []
        for q in polys:
            for ring in [q.exterior] + list(q.interiors):
                pts = [self._pt(x, y) for x, y in ring.coords]
                if len(pts) < 4: continue
                out.append("M" + "L".join(f"{a},{b}" for a, b in pts[:-1]) + "Z")
        return "".join(out)
    def linie(self, g):
        ls = [g] if g.geom_type == "LineString" else [q for q in getattr(g, "geoms", []) if q.geom_type == "LineString"]
        out = []
        for q in ls:
            pts = [self._pt(x, y) for x, y in q.coords]
            if len(pts) > 1: out.append("M" + "L".join(f"{a},{b}" for a, b in pts))
        return "".join(out)
    def kurve(self, pts):
        """Glatte Linie durch die Punkte (Catmull-Rom als kubische Bézierkurven)."""
        p = [self.xy(a, b) for a, b in pts]
        if len(p) == 2: return "M%s,%sL%s,%s" % (*p[0], *p[1])
        d = "M%s,%s" % p[0]
        for i in range(len(p) - 1):
            p0 = p[i - 1] if i else p[i]; p1, p2 = p[i], p[i + 1]; p3 = p[i + 2] if i + 2 < len(p) else p2
            c1 = (round(p1[0] + (p2[0] - p0[0]) / 6, 1), round(p1[1] + (p2[1] - p0[1]) / 6, 1))
            c2 = (round(p2[0] - (p3[0] - p1[0]) / 6, 1), round(p2[1] - (p3[1] - p1[1]) / 6, 1))
            d += "C%s,%s %s,%s %s,%s" % (*c1, *c2, *p2)
        return d


def plattkarte(breite):
    """Plattkarte, längentreu am Breitenkreis `breite`."""
    c = math.cos(math.radians(breite))
    return lambda lon, lat: (lon * c, lat)


def flaechen(K, ausschnitt, seen):
    land = unary_union([g.intersection(ausschnitt) for g in LAND if g.intersects(ausschnitt)])
    wasser = unary_union([SEEN[s] for s in seen])
    land = transform(K.proj, land).intersection(K.RECT)
    return land.simplify(0.02), transform(K.proj, wasser).intersection(K.RECT).simplify(0.02), land


def kolonie(K, name, land, puffer=0.15, ohne=()):
    """Fläche einer Kolonie von 1914, leicht erweitert und auf die Küste von Natural Earth beschnitten."""
    g = unary_union([make_valid(shape(f["geometry"])) for f in H14 if f["properties"].get("NAME") == name]).buffer(puffer)
    for nb in ohne:
        g = g.difference(unary_union([make_valid(shape(f["geometry"])) for f in H14 if f["properties"].get("NAME") == nb]))
    return transform(K.proj, g).intersection(land).intersection(K.RECT).simplify(0.02)


def grenzen(K, ausschnitt, land):
    return unary_union([transform(K.proj, make_valid(shape(f["geometry"])).intersection(ausschnitt)).boundary for f in H14
                        if shape(f["geometry"]).intersects(ausschnitt)]).intersection(land.buffer(-0.02)).simplify(0.02)


def svg_karte(K, kennung, titel, beschr, land, seen, kolonien, besetzt, grenzlinien, pfeile, beschriftung, orte, ereignisse, massstab):
    t = [f'<svg class="kk-karte ka-karte" viewBox="0 0 {K.W} {K.H}" role="img" aria-labelledby="{kennung}-titel {kennung}-beschr">'
         f'<title id="{kennung}-titel">{titel}</title><desc id="{kennung}-beschr">{beschr}</desc>',
         f'<rect class="ka-meer" x="0" y="0" width="{K.W}" height="{K.H}"/>',
         f'<path class="ka-land" d="{K.pfad(land)}"/>']
    for kl, g in kolonien: t.append(f'<path class="{kl}" d="{K.pfad(g)}"/>')
    t.append('<g class="ka-besetzt">' + "".join(f'<path data-s="{st}" d="{K.pfad(g)}"/>' for st, g in besetzt) + '</g>')
    t.append(f'<path class="ka-grenzen" d="{K.linie(grenzlinien)}"/>')
    t.append(f'<path class="ka-see" d="{K.pfad(seen)}"/>')
    t.append(f'<defs><marker id="{kennung}-sp-ge" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="4" markerHeight="4" orient="auto">'
             f'<path class="sp-ge" d="M0,0L10,5L0,10z"/></marker><marker id="{kennung}-sp-pr" viewBox="0 0 10 10" refX="7" refY="5" '
             f'markerWidth="4" markerHeight="4" orient="auto"><path class="sp-pr" d="M0,0L10,5L0,10z"/></marker></defs>')
    pf = []
    for st, seite, pts, text, tpos, strich in pfeile:
        kl = "ge" if seite == "de" else "pr"
        da = ' stroke-dasharray="6 5"' if strich else ''
        pf.append(f'<g data-s="{st}"><path class="pf-{kl}{' luft' if strich else ''}" d="{K.kurve(pts)}" pathLength="1" marker-end="url(#{kennung}-sp-{kl})"{da}/>'
                  + (f'<text class="tx-{kl}" x="%s" y="%s">{text}</text>' % K.xy(*tpos) if text else '') + '</g>')
    t.append('<g class="kk-pfeile">' + "".join(pf) + '</g>')
    t.append('<g class="kk-landschaft">' + "".join(
        '<text class="%s" x="%s" y="%s">%s</text>' % (k, *K.xy(a, b), name) for name, a, b, k in beschriftung if k.startswith("meer")) + '</g>')
    t.append('<g class="ek-namen">' + "".join(
        '<text class="%s" x="%s" y="%s">%s</text>' % (k, *K.xy(a, b), name) for name, a, b, k in beschriftung if not k.startswith("meer")) + '</g>')
    o = []
    for nm, a, b, al in orte:
        x, y = K.xy(a, b); dx = 7 if al == "start" else -7
        o.append(f'<circle cx="{x}" cy="{y}" r="3.2"/><text class="klein" x="{x+dx}" y="{y+4}" text-anchor="{al}">{nm}</text>')
    t.append('<g class="ek-orte">' + "".join(o) + '</g>')
    e = []
    for nr, ziel, a, b, st, kl in ereignisse:
        x, y = K.xy(a, b)
        e.append(f'<a href="#{ziel}" data-s="{st}"><g class="kk-marke {kl}" transform="translate({x},{y})"><g class="kk-inhalt">'
                 f'<circle r="12"/><text y="4.5">{nr}</text></g></g></a>')
    t.append('<g class="kk-ereignisse">' + "".join(e) + '</g>')
    (la, lb), km, breite = massstab
    xa, ya = K.xy(la, lb)
    grad = km / (111.32 * math.cos(math.radians(breite)))
    xb = xa + abs(K.xy(la + grad, breite)[0] - K.xy(la, breite)[0])
    t.append(f'<g class="kk-massstab"><path d="M{xa},{ya}h{round(xb-xa,1)}M{xa},{ya-5}v5M{round(xb,1)},{ya-5}v5"/>'
             f'<text x="{xa}" y="{ya-9}">' + f'{km:,}'.replace(",", ".") + ' km</text></g>')
    t.append('</svg>')
    return "".join(t)





# ---------- Karte: Die Ostfront 1914–1918 und der Weg von Walter Flex ----------
K = Karte(plattkarte(53), [(12.2, 59.2), (30.6, 47.7)])
A = box(8, 44, 34, 62)
land, seen, land_roh = flaechen(K, A, [])
REICH = kolonie(K, "German Empire", land_roh, 0.0)
TANNENBERG, BOLIMOW, WARSCHAU, GORLICE = (20.09, 53.50), (20.08, 52.08), (21.01, 52.23), (21.16, 49.66)
LEMBERG, AUGUSTOW, SIMNO, WILNA, KOWNO = (24.03, 49.84), (22.98, 53.84), (23.51, 54.39), (25.28, 54.69), (23.90, 54.90)
RIGA, LUZK, BREST, POSEN, BERLIN = (24.11, 56.95), (25.33, 50.75), (23.69, 52.10), (16.93, 52.41), (13.40, 52.52)
LIBAU, TAGGA, PEUDE, ARENSBURG = (21.01, 56.51), (22.05, 58.48), (23.05, 58.50), (22.48, 58.25)
pfeile = [  # (Schritt, Seite, Punkte, Text, Textort, gestrichelt); Seite "de" = Mittelmächte, sonst Russland
    ("1", "ru", [(23.6, 54.55), (22.7, 54.6), (21.9, 54.55)], "1. russische Armee", (22.2, 55.05), False),
    ("1", "ru", [(20.9, 52.45), (20.55, 52.95), (20.3, 53.3)], "2. russische Armee", (20.75, 52.2), False),
    ("2", "de", [(21.3, 54.1), (22.3, 53.95), (23.4, 53.75)], "Winterschlacht in Masuren", (21.0, 54.55), False),
    ("3", "de", [(GORLICE[0] + 0.25, GORLICE[1] + 0.05), (22.7, 49.75), (LEMBERG[0] - 0.3, LEMBERG[1])], "Gorlice-Tarnów", (21.4, 49.25), False),
    ("3", "de", [(19.4, 51.6), (20.4, 52.05), (WARSCHAU[0] - 0.15, WARSCHAU[1])], "Warschau", (18.7, 51.35), False),
    ("3", "de", [(22.5, 51.2), (23.2, 51.7), (BREST[0] - 0.05, BREST[1] - 0.15)], "", None, False),
    ("3", "de", [(KOWNO[0] + 0.25, KOWNO[1] - 0.02), (24.6, 54.85), (WILNA[0] - 0.25, WILNA[1] + 0.03)], "Wilna", (25.0, 55.2), False),
    ("4", "ru", [(26.6, 50.7), (25.9, 50.75), (LUZK[0] - 0.5, LUZK[1] - 0.05)], "Brussilow-Offensive", (25.4, 51.25), False),
    ("4", "ru", [(26.9, 49.4), (25.9, 49.2), (24.9, 49.0)], "", None, False),
    ("5", "de", [(23.4, 56.75), (23.8, 56.85), (RIGA[0] - 0.15, RIGA[1] - 0.05)], "Riga", (22.6, 56.55), False),
    ("5", "de", [(LIBAU[0] - 0.1, LIBAU[1] + 0.2), (20.6, 57.6), (TAGGA[0] - 0.2, TAGGA[1] - 0.05)], "Landung auf Ösel", (18.4, 57.75), True),
]
FLEX = [  # (Schritte, Punkte, gestrichelt): Weg von Walter Flex, nur zwischen den genannten Orten
    ("2 3 4 5 6", [(12.25, 51.2), (14.6, 51.9), (POSEN[0] - 0.12, POSEN[1] - 0.02)], True),
    ("3 4 5 6", [(POSEN[0] + 0.12, POSEN[1] + 0.05), (19.5, 53.3), (AUGUSTOW[0] - 0.12, AUGUSTOW[1])], True),
    ("3 4 5 6", [(AUGUSTOW[0] + 0.08, AUGUSTOW[1] + 0.06), (23.2, 54.15), (SIMNO[0] - 0.05, SIMNO[1] - 0.06)], False),
    ("5 6", [(SIMNO[0] - 0.12, SIMNO[1] + 0.05), (18.0, 54.2), (BERLIN[0] + 0.15, BERLIN[1] + 0.05)], True),
    ("5 6", [(BERLIN[0] + 0.15, BERLIN[1] + 0.12), (17.5, 55.6), (LIBAU[0] - 0.12, LIBAU[1] - 0.02)], True),
    ("5 6", [(TAGGA[0] + 0.12, TAGGA[1]), (22.6, 58.55), (PEUDE[0] - 0.1, PEUDE[1])], False),
]
beschr = [("Ostsee", 18.4, 56.6, "meer"),
          ("Deutsches Reich", 15.2, 53.3, "gross"), ("Russisches Reich", 27.6, 53.4, "gross"),
          ("Österreich-Ungarn", 17.4, 48.6, "gross"), ("Schweden", 15.6, 58.6, "klein"),
          ("Ostpreußen", 20.6, 54.2, "klein"), ("Galizien", 23.4, 48.9, "klein"), ("Ösel", 21.5, 58.75, "klein")]
orte = [("Tannenberg", *TANNENBERG, "end"), ("Bolimów", *BOLIMOW, "end"), ("Warschau", *WARSCHAU, "start"),
        ("Gorlice", *GORLICE, "end"), ("Lemberg", *LEMBERG, "start"), ("Augustów", *AUGUSTOW, "end"),
        ("Simno", *SIMNO, "start"), ("Wilna", *WILNA, "start"), ("Kowno", *KOWNO, "end"), ("Riga", *RIGA, "start"),
        ("Luzk", *LUZK, "start"), ("Brest-Litowsk", *BREST, "start"), ("Posen", *POSEN, "start"),
        ("Berlin", *BERLIN, "end"), ("Libau", *LIBAU, "end"), ("Peude", *PEUDE, "start"), ("Arensburg", *ARENSBURG, "start")]
ereig = [(1, "e1", 19.45, 53.85, "1", "gefecht"), (2, "e2", 19.45, 52.35, "2", "gas"), (3, "e3", 20.4, 50.1, "3", "gefecht"),
         (4, "e4", 24.15, 54.15, "3", "flex"), (5, "e5", 25.55, 50.25, "4", "gefecht"), (6, "e6", 24.75, 57.3, "5", "gefecht"),
         (7, "e7", 23.55, 58.95, "5", "flex"), (8, "e8", 24.35, 52.4, "6", "beginn")]
svg = svg_karte(K, "of-k1", "Die Ostfront 1914–1918 und der Weg von Walter Flex",
                "Karte Ostmitteleuropas mit den Grenzen von 1914: die russischen Vorstöße nach Ostpreußen und die Schlacht bei "
                "Tannenberg 1914, der erste deutsche Gaseinsatz bei Bolimów und die Winterschlacht in Masuren Anfang 1915, der "
                "Durchbruch bei Gorlice-Tarnów und der Vormarsch bis Warschau und Wilna 1915, die Brussilow-Offensive 1916, die "
                "Einnahme Rigas und die Landung auf Ösel 1917 sowie Brest-Litowsk. Dazu der Weg von Walter Flex von Lothringen "
                "über Posen nach Augustów und Simno, 1917 über Berlin nach Ösel, wo er fiel.",
                land, seen, [("ka-dr", REICH)], [], grenzen(K, A, land_roh), pfeile, beschr, orte, ereig,
                ((26.6, 48.35), 200, 48.5))
weg = '<g class="fl-weg">' + "".join(
    f'<path data-s="{st}" class="{"gestr" if strich else ""}" d="{K.kurve(pts)}"/>' for st, pts, strich in FLEX) + \
    '<text data-s="2 3 4 5 6" class="fl-tx" x="%s" y="%s">aus Lothringen</text></g>' % K.xy(12.35, 50.95)
svg = svg.replace('<g class="kk-pfeile">', weg + '<g class="kk-pfeile">', 1)

html = SEITE.read_text(encoding="utf-8")
k = "karte-ostfront"
html, z = re.subn(rf"<!-- {k}:anfang -->.*?<!-- {k}:ende -->", lambda m: f"<!-- {k}:anfang -->\n" + svg + f"\n<!-- {k}:ende -->", html, flags=re.S)
if z != 1: raise SystemExit(f"Marken <!-- {k}:anfang/ende --> fehlen")
SEITE.write_text(html, encoding="utf-8")
print("Karte eingesetzt:", K.W, "x", K.H, len(svg) // 1024, "KB")
