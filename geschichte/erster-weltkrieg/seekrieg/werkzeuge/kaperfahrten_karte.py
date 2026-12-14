#!/usr/bin/env python3
"""Zwei Karten für geschichte/erster-weltkrieg/seekrieg/kaperfahrten/index.html.

Karte „Überblick“ (sechs Kaperfahrten 1914 bis 1918, je Schiff ein Schritt) zwischen <!-- karte-uebersicht:anfang/ende -->,
Karte „Emden“ (Fahrt der Emden und Weg des Landungszugs unter Mücke, August 1914 bis Mai 1915) zwischen <!-- karte-emden:anfang/ende -->.
Grundlage: Natural Earth ne_50m_land (gemeinfrei, GeoJSON aus nvkelso/natural-earth-vector).
Aufruf:  pip install shapely && python3 kaperfahrten_karte.py <geo-ordner>/   (mit land.json)

Alle Kurse sind schematisch: Die Quellen nennen Daten und Orte, aber kaum Positionen auf See.
Kartenklasse und SVG-Aufbau wie luckner_karte.py (Klassen kf- statt lu-).
"""
import json, math, sys, re, pathlib, warnings
warnings.filterwarnings("ignore")
from shapely.geometry import shape, box
from shapely.ops import unary_union, transform
from shapely.affinity import translate
from shapely.validation import make_valid

G = sys.argv[1] if len(sys.argv) > 1 else "./"
SEITE = pathlib.Path(__file__).resolve().parent.parent / "kaperfahrten" / "index.html"
LAND = [make_valid(shape(f["geometry"])) for f in json.load(open(G + "land.json"))["features"]]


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
    c = math.cos(math.radians(breite))
    return lambda lon, lat: (lon * c, lat)


def land_in(K, ausschnitte, toleranz=0.02):
    """Land in einem oder mehreren Ausschnitten; ein Ausschnitt ist (Kasten, Verschiebung in Grad Länge)."""
    teile = []
    for kasten, dx in ausschnitte:
        for g in LAND:
            if g.intersects(kasten): teile.append(translate(g.intersection(kasten), dx, 0))
    return transform(K.proj, unary_union(teile)).intersection(K.RECT).simplify(toleranz)


def svg_karte(K, kennung, titel, beschr, land, pfeile, beschriftung, orte, ereignisse, massstab):
    t = [f'<svg class="kk-karte kf-karte" viewBox="0 0 {K.W} {K.H}" role="img" aria-labelledby="{kennung}-titel {kennung}-beschr">'
         f'<title id="{kennung}-titel">{titel}</title><desc id="{kennung}-beschr">{beschr}</desc>',
         f'<rect class="kf-meer" x="0" y="0" width="{K.W}" height="{K.H}"/>',
         f'<path class="kf-land" d="{K.pfad(land)}"/>',
         f'<defs><marker id="{kennung}-sp-ge" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="4" markerHeight="4" orient="auto">'
         f'<path class="sp-ge" d="M0,0L10,5L0,10z"/></marker><marker id="{kennung}-sp-pr" viewBox="0 0 10 10" refX="7" refY="5" '
         f'markerWidth="4" markerHeight="4" orient="auto"><path class="sp-pr" d="M0,0L10,5L0,10z"/></marker></defs>']
    pf = []
    for st, seite, pts, text, tpos, strich in pfeile:
        kl = "ge" if seite == "de" else "pr"
        da = ' stroke-dasharray="6 5"' if strich else ''
        pf.append(f'<g data-s="{st}"><path class="pf-{kl}{" luft" if strich else ""}" d="{K.kurve(pts)}" pathLength="1" marker-end="url(#{kennung}-sp-{kl})"{da}/>'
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


# ---------- Karte 1: Überblick, sechs Kaperfahrten 1914 bis 1918 ----------
K1 = Karte(plattkarte(15), [(-172.0, 67.0), (180.0, -60.0)])
land1 = land_in(K1, [(box(-180, -70, 180, 75), 0)], 0.15)  # Weltkarte gröber, sonst zu groß
TSINGTAU, PAGAN, MADRAS, PENANG, COCOS = (120.3, 36.1), (145.7, 18.1), (80.3, 13.1), (100.3, 5.4), (96.8, -12.1)
DAR, SANSIBAR, RUFIJI = (39.3, -6.8), (39.2, -6.2), (39.3, -7.9)
WHV, KIEL, WESER = (8.1, 53.5), (10.1, 54.3), (8.3, 53.7)
KAPSTADT, KAP_HOORN, MOPELIA = (18.4, -33.9), (-67.3, -55.98), (-153.9, -16.8)
pfeile1 = [  # (Schritt, Seite, Punkte, Text, Textort, gestrichelt)
    ("1", "de", [TSINGTAU, (130.0, 27.0), (PAGAN[0] - 0.5, PAGAN[1] - 0.5), (133.0, 4.0), (118.0, -9.5), (100.0, -4.0),
                 (90.0, 14.0), (81.5, 12.0), (79.0, 4.0), (73.0, -6.0), (72.0, 8.0), (88.0, 6.0), (99.5, 4.5), (98.0, -10.6)],
     "Emden", (110.0, 18.0), False),
    ("2", "de", [(-80.0, 23.0), (-72.0, 24.0), (-58.0, 15.0), (-40.0, 3.0), (-32.0, -4.0), (-42.0, 4.0), (-54.6, 11.0)],
     "Karlsruhe", (-52.0, 26.0), False),
    ("3", "de", [DAR, (46.0, 4.0), (49.0, 12.0), (52.0, 9.0), (44.0, -2.0), (40.0, -6.0)], "Königsberg", (58.0, 4.0), False),
    ("4", "de", [WHV, (2.0, 60.0), (-8.0, 61.5), (-24.0, 50.0), (-30.0, 22.0), (-28.0, -6.0), (-36.0, 14.0), (-35.0, 38.0),
                 (-22.0, 58.0), (-4.0, 62.0), (6.0, 57.0)], "Möwe", (-46.0, 46.0), False),
    ("5", "de", [KIEL, (-2.0, 61.0), (-22.0, 40.0), (-20.0, -15.0), (12.0, -36.0), (40.0, -32.0), (68.0, 12.0), (82.0, 2.0),
                 (110.0, -32.0), (150.0, -40.0), (172.0, -40.0), (160.0, -12.0), (135.0, -6.0), (105.0, -12.0), (60.0, -36.0),
                 (15.0, -40.0), (-18.0, -12.0), (-32.0, 40.0), (-14.0, 64.0), (6.0, 58.0)], "Wolf", (128.0, -44.0), False),
    ("6", "de", [WESER, (-8.0, 61.0), (-26.0, 40.0), (-29.0, 8.0), (-28.0, -18.0), (-50.0, -50.0), (-68.0, -59.0), (-82.0, -42.0),
                 (-100.0, -8.0), (-130.0, 1.0), (-150.0, -6.0), (MOPELIA[0] + 0.3, MOPELIA[1] + 0.8)], "Seeadler", (-118.0, 8.0), False),
]
# Beschriftungen Atlantik/Europa sowie Kokosinseln/Rufiji 14.12.2026 versetzt: lagen auf Kiel bzw. den Ereignismarken 4, 1, 3.
beschr1 = [("Atlantischer Ozean", -40.0, 24.0, "meer"), ("Indischer Ozean", 76.0, -24.0, "meer"), ("Pazifischer Ozean", -138.0, -32.0, "meer"),
           ("Europa", 24.0, 46.0, "gross"), ("Afrika", 22.0, 6.0, "gross"), ("Asien", 95.0, 48.0, "gross"),
           ("Australien", 133.0, -25.0, "gross"), ("Südamerika", -60.0, -14.0, "gross"), ("Nordamerika", -100.0, 44.0, "gross")]
orte1 = [("Tsingtau", *TSINGTAU, "start"), ("Kokosinseln", *COCOS, "start"), ("Rufiji", *RUFIJI, "start"), ("Kiel", *KIEL, "start"),
         ("Kapstadt", *KAPSTADT, "start"), ("Mopelia", *MOPELIA, "end")]
ereig1 = [(1, "s-emden", 92.0, -14.0, "1", "gefecht"), (2, "s-karlsruhe", -58.5, 8.0, "2", "gefecht"),
          (3, "s-koenigsberg", 34.0, -10.5, "3", "gefecht"), (4, "s-moewe", -38.0, 33.0, "4", "gefecht"),
          (5, "s-wolf", 160.0, -47.0, "5", "beginn"), (6, "s-seeadler", -160.0, -22.0, "6", "gefecht")]
svg1 = svg_karte(K1, "kf-k1", "Sechs deutsche Kaperfahrten 1914 bis 1918",
                 "Weltkarte mit den schematischen Kursen von sechs deutschen Kreuzern und Hilfskreuzern: Emden von Tsingtau über die "
                 "Marianen in den Indischen Ozean bis zu den Kokosinseln 1914, Karlsruhe im Atlantik vor Südamerika und Westindien 1914, "
                 "Königsberg vor Ostafrika bis zum Rufiji-Delta 1914 und 1915, Möwe im Atlantik 1915 bis 1917, Wolf von Kiel über "
                 "Kapstadt in den Indischen Ozean und vor Australien und Neuseeland 1916 bis 1918, Seeadler um Kap Hoorn bis Mopelia "
                 "1916 und 1917.",
                 land1, pfeile1, beschr1, orte1, ereig1, ((-165.0, -52.0), 2000, -45))

# ---------- Karte 2: Emden und Ayesha, August 1914 bis Mai 1915 ----------
K2 = Karte(plattkarte(12), [(24.0, 44.0), (150.0, -16.5)])
land2 = land_in(K2, [(box(15, -30, 160, 55), 0)], 0.05)
DIEGO, LAKKADIVEN, PADANG, HODEIDA, ELULA, KONST = (72.4, -7.3), (73.0, 10.5), (100.35, -0.95), (42.95, 14.8), (37.9, 26.6), (28.98, 41.0)
pfeile2 = [
    ("1", "de", [TSINGTAU, (126.0, 28.0), (140.0, 22.0), (PAGAN[0] - 0.6, PAGAN[1] - 0.2)], "", None, False),
    ("1", "de", [(PAGAN[0] - 0.4, PAGAN[1] - 0.8), (136.0, 6.0), (124.0, -3.0), (116.0, -9.6), (104.0, -7.0), (96.0, 1.0), (91.0, 12.0)],
     "Emden", (124.0, 8.0), False),
    ("2", "de", [(91.0, 12.0), (88.0, 18.0), (84.0, 15.0), (MADRAS[0] + 0.8, MADRAS[1]), (82.5, 8.0), (80.0, 4.5)], "", None, False),
    ("3", "de", [(80.0, 4.5), (75.0, -2.0), (DIEGO[0] + 0.8, DIEGO[1] + 0.4), (71.0, 0.0), (LAKKADIVEN[0] - 0.8, LAKKADIVEN[1]),
                 (78.0, 5.0), (90.0, 5.5), (PENANG[0] - 1.0, PENANG[1] + 0.2)], "", None, False),
    ("4", "de", [(PENANG[0] - 1.2, PENANG[1] - 0.6), (95.5, 3.5), (94.0, -3.0), (COCOS[0] - 0.2, COCOS[1] + 0.9)], "", None, False),
    ("4", "gb", [(103.5, -14.0), (100.0, -13.2), (COCOS[0] + 0.9, COCOS[1] - 0.2)], "Sydney", (104.0, -11.0), False),
    ("5", "de", [(COCOS[0] + 0.2, COCOS[1] + 0.8), (99.0, -6.0), (PADANG[0] - 0.4, PADANG[1] - 0.5)], "Ayesha", (104.5, -6.0), False),
    ("5", "de", [(PADANG[0] - 0.8, PADANG[1]), (96.0, 0.0), (94.0, 1.5)], "", None, False),
    ("6", "de", [(94.0, 1.5), (80.0, 7.0), (60.0, 12.0), (48.0, 12.2), (43.6, 12.8), (HODEIDA[0] + 0.3, HODEIDA[1] - 0.3)],
     "Choising", (64.0, 15.5), False),
    ("6", "de", [HODEIDA, (41.0, 18.5), (39.5, 22.0), (38.3, 25.5), ELULA, (36.6, 31.0), (36.4, 36.0), (32.0, 39.0), (KONST[0] + 0.6, KONST[1] - 0.4)],
     "Landweg", (44.0, 30.0), True),
]
beschr2 = [("Indischer Ozean", 66.0, -6.0, "meer"), ("Pazifik", 140.0, 30.0, "meer"), ("Golf von Bengalen", 88.0, 11.0, "klein"),
           ("Arabisches Meer", 62.0, 17.0, "klein"), ("Rotes Meer", 37.2, 19.5, "klein"), ("Südchinesisches Meer", 113.0, 14.0, "klein"),
           ("Arabien", 47.0, 24.0, "gross"), ("Afrika", 31.0, 5.0, "gross"), ("Indien", 78.0, 22.0, "gross"), ("China", 108.0, 32.0, "gross")]
orte2 = [("Tsingtau", *TSINGTAU, "end"), ("Pagan", *PAGAN, "end"), ("Madras", *MADRAS, "end"), ("Diego Garcia", *DIEGO, "start"),
         ("Penang", *PENANG, "start"), ("Kokosinseln", *COCOS, "end"), ("Padang", *PADANG, "start"), ("Hodeida", *HODEIDA, "end"),
         ("El Ula", *ELULA, "end"), ("Konstantinopel", *KONST, "start")]
ereig2 = [(1, "e1", 141.0, 22.5, "1", "beginn"), (2, "e2", 77.0, 15.5, "2", "gefecht"), (3, "e3", 68.5, -9.5, "3", "beginn"),
          (4, "e4", 103.0, 7.5, "3", "gefecht"), (5, "e5", 92.5, -9.0, "4", "gefecht"), (6, "e6", 91.0, 3.5, "5", "beginn"),
          (7, "e7", 46.5, 16.5, "6", "beginn"), (8, "e8", 25.5, 37.5, "6", "beginn")]
svg2 = svg_karte(K2, "kf-k2", "Die Fahrt der Emden und der Weg des Landungszugs 1914 und 1915",
                 "Karte von Ostasien, dem Indischen Ozean und Arabien mit dem schematischen Kurs der Emden: von Tsingtau zu den "
                 "Marianen, durch Niederländisch-Indien in den Golf von Bengalen, Beschießung von Madras, Diego Garcia, Penang und "
                 "das Gefecht mit der Sydney bei den Kokosinseln am 9. November 1914; danach der Weg des Landungszugs unter Mücke auf "
                 "der Ayesha nach Padang, mit dem Dampfer Choising nach Hodeida und über Land bis Konstantinopel im Mai 1915.",
                 land2, pfeile2, beschr2, orte2, ereig2, ((27.0, -13.0), 1000, 0))

html = SEITE.read_text(encoding="utf-8")
for k, svg in (("karte-uebersicht", svg1), ("karte-emden", svg2)):
    html, z = re.subn(rf"<!-- {k}:anfang -->.*?<!-- {k}:ende -->", lambda m: f"<!-- {k}:anfang -->\n" + svg + f"\n<!-- {k}:ende -->", html, flags=re.S)
    if z != 1: raise SystemExit(f"Marken <!-- {k}:anfang/ende --> fehlen")
SEITE.write_text(html, encoding="utf-8")
print("Karten eingesetzt:", K1.W, "x", K1.H, len(svg1) // 1024, "KB;", K2.W, "x", K2.H, len(svg2) // 1024, "KB")
