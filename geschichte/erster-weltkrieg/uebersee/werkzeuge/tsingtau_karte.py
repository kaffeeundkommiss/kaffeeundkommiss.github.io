#!/usr/bin/env python3
"""Karte für geschichte/erster-weltkrieg/uebersee/tsingtau/index.html.

Karte „Schantung 1914“ (Blockade, Landungen bei Longkou und in der Laoshan-Bucht, Schantungbahn, Belagerung und Fall
von Tsingtau) zwischen <!-- karte-tsingtau:anfang/ende -->.
Grundlage: Natural Earth ne_10m_land (gemeinfrei, GeoJSON aus nvkelso/natural-earth-vector). Grenzen von 1914 zeigt die
Karte nicht; für das Pachtgebiet Kiautschou liegen keine verlässlichen Geodaten vor.
Aufruf:  pip install shapely && python3 tsingtau_karte.py <geo-ordner>/   (mit land10.json)

Alle Wege sind schematisch und folgen nur den in den Quellen genannten Orten. Kartenklasse aus kolonien_karte.py.
"""
import json, math, sys, re, pathlib, warnings
warnings.filterwarnings("ignore")
from shapely.geometry import shape, box
from shapely.ops import unary_union, transform
from shapely.validation import make_valid

G = sys.argv[1] if len(sys.argv) > 1 else "./"
SEITE = pathlib.Path(__file__).resolve().parent.parent / "tsingtau" / "index.html"
LAND = [make_valid(shape(f["geometry"])) for f in json.load(open(G + "land10.json"))["features"]]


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


K = Karte(plattkarte(36.4), [(116.6, 38.3), (122.9, 34.3)])
A = box(115, 33, 124, 40)
land = unary_union([g.intersection(A) for g in LAND if g.intersects(A)])
land = transform(K.proj, land).intersection(K.RECT).simplify(0.004)

TSINGTAU, LONGKOU, LAOSHAN = (120.32, 36.07), (120.33, 37.64), (120.66, 36.36)
KIAUTSCHOU, WEIHSIEN, TSINANFU = (120.0, 36.29), (119.1, 36.71), (117.0, 36.67)
# Schantungbahn Tsingtau–Tsinanfu, schematisch über Kiautschou und Weihsien
BAHN = [TSINGTAU, (120.17, 36.21), KIAUTSCHOU, (119.75, 36.38), (119.4, 36.6), WEIHSIEN, (118.6, 36.82), (118.05, 36.8),
        (117.5, 36.7), TSINANFU]
BAHN_JP = [(119.95, 36.31), (119.75, 36.38), (119.4, 36.6), WEIHSIEN, (118.6, 36.82), (118.05, 36.8), (117.5, 36.7), TSINANFU]

AB = lambda s: " ".join(str(i) for i in range(int(s), 7))  # ab Schritt s bis zum letzten Schritt 6

# (Schritt, Seite, Punkte, Text, Textort, gestrichelt); Seite "jp" = Japaner und Briten, "de" = deutsche Seite
PFEILE = [
    ("1", "jp", [(121.55, 35.55), (121.0, 35.78), (120.52, 35.98)], "Blockade", (121.75, 35.4), False),
    ("2", "jp", [(120.75, 38.15), (120.5, 37.95), (120.37, 37.72)], "Landung", (121.25, 38.12), False),
    ("2", "jp", [(120.28, 37.55), (120.05, 37.15), (119.95, 36.78), (119.98, 36.42)], "Japaner", (119.45, 37.2), False),
    ("3", "jp", [(121.35, 36.62), (121.0, 36.5), (120.72, 36.39)], "Japaner und Briten", (121.6, 36.8), False),
    ("3", "jp", [(120.6, 36.32), (120.5, 36.22), (120.4, 36.14)], "", None, False),
    ("4", "jp", BAHN_JP[1:], "Schantungbahn", (118.2, 37.05), False),
    ("5", "jp", [(120.58, 36.27), (120.46, 36.16), (120.37, 36.1)], "", None, False),
    ("5", "jp", [(120.05, 36.33), (120.17, 36.2), (120.27, 36.11)], "", None, False),
    ("5", "jp", [(120.85, 35.86), (120.6, 35.97), (120.4, 36.04)], "", None, False),
    ("6", "de", [(120.28, 36.04), (119.95, 35.6), (119.6, 35.15), (119.3, 34.75)], "Plüschow", (119.25, 35.35), True),
]
BESCHRIFTUNG = [("Gelbes Meer", 122.0, 35.0, "meer"), ("Bohai", 119.6, 38.05, "meer klein"),
                ("Schantung", 118.3, 36.2, "gross"), ("China", 117.4, 35.0, "gross"),
                ("Laoshan-Bucht", 121.0, 36.22, "klein"), ("Halbinsel Liaodong", 121.6, 38.2, "klein")]
ORTE = [("Tsingtau", *TSINGTAU, "end"), ("Longkou", *LONGKOU, "end"), ("Kiautschou", *KIAUTSCHOU, "end"),
        ("Weihsien", *WEIHSIEN, "start"), ("Tsinanfu", *TSINANFU, "start")]
# (Nummer, Ziel im Verlauf, Länge, Breite, Schritt, Klasse)
EREIGNISSE = [(1, "e1", 121.2, 35.92, "1", "beginn"), (2, "e2", 120.72, 37.62, "2", "beginn"),
              (3, "e3", 120.98, 36.38, "3", "beginn"), (4, "e4", 120.95, 35.66, "5", "gefecht"),
              (5, "e5", 120.66, 36.05, "5", "gefecht"), (6, "e6", 120.06, 35.92, "6", "gefecht")]


def svg():
    t = [f'<svg class="kk-karte ko-karte ts-karte" viewBox="0 0 {K.W} {K.H}" role="img" aria-labelledby="ts-k1-titel ts-k1-beschr">'
         '<title id="ts-k1-titel">Schantung 1914: der Angriff auf Tsingtau</title><desc id="ts-k1-beschr">Karte der Halbinsel '
         'Schantung mit Tsingtau, Longkou, Kiautschou, Weihsien und Tsinanfu: japanische und britische Blockade ab dem 27. August '
         '1914, japanische Landung bei Longkou Anfang September, Landung in der Laoshan-Bucht im September, Besetzung der '
         'Schantungbahn bis Tsinanfu, Belagerung und Beschuss von Tsingtau im Oktober, Flug von Gunther Plüschow am 6. November '
         'und Kapitulation am 7. November 1914. Alle Wege schematisch.</desc>',
         f'<rect class="ko-meer" x="0" y="0" width="{K.W}" height="{K.H}"/>',
         f'<path class="ko-land" d="{K.pfad(land)}"/>',
         f'<path class="ts-bahn" d="{K.kurve(BAHN)}"/>',
         f'<g class="ko-besetzt ts-bahn-jp"><path data-s="{AB(4)}" d="{K.kurve(BAHN_JP)}"/></g>',
         '<defs><marker id="ts-k1-sp-ge" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="4" markerHeight="4" orient="auto">'
         '<path class="sp-ge" d="M0,0L10,5L0,10z"/></marker><marker id="ts-k1-sp-pr" viewBox="0 0 10 10" refX="7" refY="5" '
         'markerWidth="4" markerHeight="4" orient="auto"><path class="sp-pr" d="M0,0L10,5L0,10z"/></marker></defs>']
    pf = []
    for st, seite, pts, text, tpos, strich in PFEILE:
        kl = "ge" if seite == "de" else "pr"
        da = ' stroke-dasharray="6 5"' if strich else ''
        pf.append(f'<g data-s="{st}"><path class="pf-{kl}{" luft" if strich else ""}" d="{K.kurve(pts)}" pathLength="1" '
                  f'marker-end="url(#ts-k1-sp-{kl})"{da}/>'
                  + (f'<text class="tx-{kl}" x="%s" y="%s">{text}</text>' % K.xy(*tpos) if text else '') + '</g>')
    t.append('<g class="kk-pfeile">' + "".join(pf) + '</g>')
    t.append('<g class="kk-landschaft">' + "".join('<text class="%s" x="%s" y="%s">%s</text>' % (k, *K.xy(a, b), n)
                                                    for n, a, b, k in BESCHRIFTUNG if k.startswith("meer")) + '</g>')
    t.append('<g class="ek-namen">' + "".join('<text class="%s" x="%s" y="%s">%s</text>' % (k, *K.xy(a, b), n)
                                               for n, a, b, k in BESCHRIFTUNG if not k.startswith("meer")) + '</g>')
    o = []
    for nm, a, b, al in ORTE:
        x, y = K.xy(a, b); dx = 7 if al == "start" else -7
        kl = "" if nm == "Tsingtau" else ' class="klein"'
        o.append(f'<circle cx="{x}" cy="{y}" r="{4.2 if nm == "Tsingtau" else 3.2}"/><text{kl} x="{x+dx}" y="{y+4}" text-anchor="{al}">{nm}</text>')
    t.append('<g class="ek-orte">' + "".join(o) + '</g>')
    e = []
    for nr, ziel, a, b, st, kl in EREIGNISSE:
        x, y = K.xy(a, b)
        e.append(f'<a href="#{ziel}" data-s="{st}"><g class="kk-marke {kl}" transform="translate({x},{y})"><g class="kk-inhalt">'
                 f'<circle r="12"/><text y="4.5">{nr}</text></g></g></a>')
    t.append('<g class="kk-ereignisse">' + "".join(e) + '</g>')
    km, (la, lb) = 100, (121.6, 34.55)
    xa, ya = K.xy(la, lb)
    grad = km / (111.32 * math.cos(math.radians(lb)))
    xb = xa + abs(K.xy(la + grad, lb)[0] - K.xy(la, lb)[0])
    t.append(f'<g class="kk-massstab"><path d="M{xa},{ya}h{round(xb-xa,1)}M{xa},{ya-5}v5M{round(xb,1)},{ya-5}v5"/>'
             f'<text x="{xa}" y="{ya-9}">{km} km</text></g>')
    t.append('</svg>')
    return "".join(t)


s = svg()
html = SEITE.read_text(encoding="utf-8")
html, z = re.subn(r"<!-- karte-tsingtau:anfang -->.*?<!-- karte-tsingtau:ende -->",
                  lambda m: "<!-- karte-tsingtau:anfang -->\n" + s + "\n<!-- karte-tsingtau:ende -->", html, flags=re.S)
if z != 1: raise SystemExit("Marken <!-- karte-tsingtau:anfang/ende --> fehlen")
SEITE.write_text(html, encoding="utf-8")
print("Karte eingesetzt:", K.W, "x", K.H, len(s) // 1024, "KB")
