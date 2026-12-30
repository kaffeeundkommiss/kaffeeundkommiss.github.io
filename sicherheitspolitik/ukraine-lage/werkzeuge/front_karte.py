#!/usr/bin/env python3
"""Interaktive Karte „Frontverlauf seit 2014“ für sicherheitspolitik/ukraine-lage/index.html.

Setzt Ablauf-Knöpfe, Karte, Legende, Hinweise und Verlauf zwischen <!-- frontkarte:anfang --> und <!-- frontkarte:ende -->.
Die Steuerung übernimmt geschichte/erster-weltkrieg/seekrieg/seeschlachten/ablauf-mehrfach.js, das Aussehen front.css.

Datengrundlage (Entscheidung Jan, 15.12.2026: „Schematisch über belegte Orte“):
- Die Fronten sind eigene, grobe Linien durch Orte, deren Lage zum jeweiligen Zeitpunkt in den Quellen belegt ist.
  Keine Geodaten von DeepState, ISW oder anderen Lagekarten (feste Quellenregeln 6 und 7).
- Grenzen und Küsten: Natural Earth 1:10 Mio., Fassung mit ukrainischer Sicht (Krim gehört zur Ukraine), gemeinfrei.
  Datei ne_10m_admin_0_countries_ukr.geojson aus github.com/nvkelso/natural-earth-vector (geojson/).
- Netto-Gebietsveränderung je Zeitraum: daten/visua_gebiet_monat.csv (DeepState, aufbereitet von visua.no, CC BY 4.0).

Aufruf:  pip install shapely && python3 front_karte.py <ordner mit ne_10m_admin_0_countries_ukr.geojson>/

Quartalsweise Pflege (nächster Termin 31.03.2027): neuen Schritt in SCHRITTE anhängen (Linie, Datum, Einträge mit Quellen),
NAECHSTE_PRUEFUNG fortschreiben, Quellen im Reiter „Quellen und Lizenzen“ ergänzen, Skript ausführen.
"""
import csv, json, math, pathlib, re, sys, warnings
warnings.filterwarnings("ignore")
from shapely.geometry import shape, box, Polygon, LineString
from shapely.ops import unary_union, transform
from shapely.validation import make_valid

G = sys.argv[1] if len(sys.argv) > 1 else "./"
HIER = pathlib.Path(__file__).resolve().parent.parent
SEITE = HIER / "index.html"
STAND, NAECHSTE_PRUEFUNG = "15.12.2026", "31.03.2027"

LAENDER = {}
for f in json.load(open(G + "ne_10m_admin_0_countries_ukr.geojson"))["features"]:
    a = f["properties"]["ADM0_A3"]
    if a in ("UKR", "RUS", "BLR", "MDA", "ROU"):
        LAENDER[a] = make_valid(shape(f["geometry"]))


class Karte:
    """Projektion, Bildmaße und SVG-Hilfen (wie geschichte/erster-weltkrieg/uebersee/werkzeuge/tsingtau_karte.py)."""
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
        if g.is_empty: return ""
        ls = [g] if g.geom_type == "LineString" else [q for q in getattr(g, "geoms", []) if q.geom_type == "LineString"]
        out = []
        for q in ls:
            pts = [self._pt(x, y) for x, y in q.coords]
            if len(pts) > 1: out.append("M" + "L".join(f"{a},{b}" for a, b in pts))
        return "".join(out)


def plattkarte(breite):
    c = math.cos(math.radians(breite))
    return lambda lon, lat: (lon * c, lat)


K = Karte(plattkarte(48.4), [(29.9, 52.25), (40.4, 44.35)])
A = box(28, 43, 42, 54)
UKR_GEO = LAENDER["UKR"].intersection(A)
UKR = transform(K.proj, UKR_GEO).intersection(K.RECT).simplify(0.003)
NACHBARN = transform(K.proj, unary_union([g.intersection(A) for k, g in LAENDER.items() if k != "UKR"])).intersection(K.RECT).simplify(0.003)
KRIM_GEO = UKR_GEO.intersection(box(32.0, 44.0, 36.7, 46.12))


def glatt(pts, n=6):
    """Catmull-Rom-Kurve durch die Punkte (Länge, Breite); dieselbe Linie bildet Fläche und Frontstrich."""
    out = []
    for i in range(len(pts) - 1):
        p0 = pts[i - 1] if i else pts[i]; p1, p2 = pts[i], pts[i + 1]; p3 = pts[i + 2] if i + 2 < len(pts) else p2
        for k in range(n):
            t = k / n; t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
    out.append(pts[-1])
    return out


def besetzt(linie):
    """Ukraine östlich der Linie (Linie läuft von Nord nach Süd, beginnt und endet außerhalb der Ukraine) plus Krim."""
    k = glatt(linie)
    ring = k + [(k[-1][0], 43.0), (43.0, 43.0), (43.0, 54.0), (k[0][0], 54.0)]
    flaeche = make_valid(Polygon(ring)).intersection(UKR_GEO)
    return unary_union([flaeche, KRIM_GEO]), LineString(k).intersection(UKR_GEO.buffer(-0.01))


# Orte (Länge, Breite), deutsche Schreibung nach Duden/Auswärtigem Amt
O = {
    "Kyjiw": (30.52, 50.45), "Butscha": (30.22, 50.55), "Tschernihiw": (31.29, 51.50), "Sumy": (34.80, 50.91),
    "Charkiw": (36.23, 49.99), "Kupjansk": (37.61, 49.71), "Isjum": (37.27, 49.21), "Lyman": (37.80, 48.99),
    "Siwersk": (38.10, 48.87), "Lyssytschansk": (38.43, 48.90), "Bachmut": (38.00, 48.59), "Kostjantyniwka": (37.71, 48.53),
    "Kramatorsk": (37.55, 48.73), "Awdijiwka": (37.75, 48.14), "Donezk": (37.80, 48.00), "Pokrowsk": (37.18, 48.28),
    "Myrnohrad": (37.27, 48.30), "Wuhledar": (37.25, 47.78), "Huljajpole": (36.26, 47.66), "Saporischschja": (35.14, 47.84),
    "Dnipro": (35.05, 48.46), "Mariupol": (37.55, 47.10), "Melitopol": (35.37, 46.85), "Cherson": (32.62, 46.64),
    "Nowa Kachowka": (33.35, 46.75), "Mykolajiw": (31.99, 46.97), "Odesa": (30.73, 46.48), "Luhansk": (39.31, 48.57),
    "Sewastopol": (33.52, 44.60), "Simferopol": (34.10, 44.95), "Sudscha": (35.27, 51.19),
}

# Feste Beschriftung: (Name, Ausrichtung, Klasse)
ORTE = [("Kyjiw", "start", "haupt"), ("Charkiw", "start", ""), ("Dnipro", "end", ""), ("Saporischschja", "end", ""),
        ("Odesa", "end", "klein"), ("Mykolajiw", "start", "klein"), ("Cherson", "end", ""), ("Donezk", "start", ""),
        ("Luhansk", "end", ""), ("Mariupol", "start", ""), ("Melitopol", "start", "klein"), ("Sewastopol", "end", "klein"),
        ("Simferopol", "start", "klein"), ("Kramatorsk", "end", "klein"), ("Sumy", "start", "klein"), ("Tschernihiw", "start", "klein")]
BESCHRIFTUNG = [("Schwarzes Meer", 31.7, 45.1, "meer"), ("Asowsches Meer", 36.6, 46.25, "meer klein"),
                ("Russland", 39.2, 51.2, "land"), ("Belarus", 30.9, 52.05, "land"), ("Krim", 34.3, 45.45, "gebiet"),
                ("Ukraine", 32.2, 49.3, "land ukr")]

MARKE_RECHTS = {"Kupjansk", "Isjum", "Lyssytschansk", "Siwersk"}
Q = lambda *n: '<span class="q">' + ",".join(f'<a href="#q{i}">{i}</a>' for i in n) + "</span>"
EINE = ' <span class="eine">eine Quelle</span>'

# Zeitschritte. linie: Nord nach Süd, Anfang und Ende außerhalb der Ukraine. eintraege: (Ort, Art, Datum, Titel, Text)
# Art: fall = von Russland eingenommen, befreit = von der Ukraine zurückgewonnen, umk = umkämpft, ereignis = sonstiges
SCHRITTE = [
    dict(d="bis 23.2.2022", t="Vor der Invasion", monate=None,
         linie=[(40.6, 48.85), (39.48, 48.66), (38.98, 48.71), (38.55, 48.66), (38.33, 48.47), (38.18, 48.36), (37.95, 48.27),
                (37.78, 48.08), (37.63, 47.97), (37.49, 47.92), (37.56, 47.68), (37.68, 47.36), (37.86, 47.07), (37.95, 46.8)],
         eintraege=[("Simferopol", "ereignis", "Februar/März 2014", "Annexion der Krim",
                     "Russland besetzt die Halbinsel und gliedert sie am 18. März 2014 völkerrechtswidrig ein." + Q(25, 28)),
                    ("Donezk", "ereignis", "seit April 2014", "Krieg im Donbas",
                     "Von Russland unterstützte bewaffnete Gruppen kontrollieren Teile der Gebiete Donezk und Luhansk. "
                     "Bis 2022 verläuft dort eine weitgehend feste Kontaktlinie." + Q(25, 31))]),
    dict(d="Ende März 2022", t="Größte Ausdehnung", monate=("2022-02", "2022-03"),
         linie=[(29.3, 51.7), (29.62, 50.92), (29.82, 50.47), (30.18, 50.5), (30.42, 50.64), (30.68, 50.7), (30.95, 50.55),
                (31.6, 50.68), (32.6, 50.9), (33.6, 50.8), (34.5, 50.5), (35.3, 50.22), (36.08, 50.08), (36.5, 49.93),
                (36.62, 49.62), (36.85, 49.38), (37.2, 49.16), (37.62, 49.02), (38.05, 49.03), (38.62, 48.98), (38.42, 48.62),
                (38.06, 48.29), (37.78, 48.07), (37.5, 47.93), (37.3, 47.76), (36.95, 47.72), (36.5, 47.62), (36.0, 47.55),
                (35.4, 47.45), (34.6, 47.42), (34.0, 47.28), (33.4, 47.12), (32.7, 47.0), (32.15, 46.93), (31.8, 46.72),
                (31.5, 46.56), (31.35, 46.25)],
         vorstoss=box(29.0, 49.95, 35.9, 52.6),
         eintraege=[("Butscha", "ereignis", "24.2. bis Ende März 2022", "Vorstoß auf Kyjiw",
                     "Russische Truppen greifen von Belarus und Russland aus an und kämpfen in den Vororten von Kyjiw. "
                     "Der Angriff auf die Hauptstadt scheitert. Nach dem Abzug werden in Butscha und Irpin Massaker an "
                     "Zivilisten bekannt." + Q(25, 41)),
                    ("Charkiw", "ereignis", "Februar/März 2022", "Charkiw hält",
                     "Der Versuch, Charkiw einzuschließen, scheitert; gekämpft wird bis in die Vororte." + Q(25, 41)),
                    ("Cherson", "fall", "2.3.2022", "Cherson besetzt",
                     "Aus Richtung Krim nehmen russische Truppen Cherson ein, die einzige Gebietshauptstadt, die sie im ersten "
                     "Angriff erobern." + Q(25, 41)),
                    ("Mariupol", "umk", "ab Anfang März 2022", "Mariupol eingeschlossen",
                     "Die Hafenstadt am Asowschen Meer wird eingeschlossen und fast drei Monate belagert." + Q(25, 41))]),
    dict(d="Anfang Juli 2022", t="Kampf um den Donbas", monate=("2022-04", "2022-06"),
         linie=[(36.0, 50.7), (36.45, 50.3), (36.6, 50.0), (36.68, 49.7), (36.75, 49.45), (37.05, 49.12), (37.35, 49.05),
                (37.62, 49.0), (38.0, 48.93), (38.3, 48.86), (38.2, 48.7), (38.12, 48.58), (38.03, 48.32), (37.78, 48.08),
                (37.48, 47.92), (37.28, 47.76), (36.95, 47.72), (36.5, 47.62), (36.0, 47.55), (35.4, 47.45), (34.6, 47.42),
                (34.0, 47.28), (33.5, 47.1), (33.0, 46.95), (32.45, 46.84), (32.0, 46.62), (31.55, 46.52), (31.35, 46.25)],
         eintraege=[("Kyjiw", "befreit", "Ende März/Anfang April 2022", "Rückzug aus dem Norden",
                     "Russland zieht seine Truppen aus den Gebieten um Kyjiw, Tschernihiw und Sumy ab." + Q(25, 41)),
                    ("Mariupol", "fall", "Mai 2022", "Mariupol fällt",
                     "Nach fast drei Monaten Belagerung ergeben sich die letzten Verteidiger im Stahlwerk Asowstal." + Q(25, 41)),
                    ("Lyssytschansk", "fall", "Anfang Juli 2022", "Lyssytschansk fällt",
                     "Mit Lyssytschansk und Sjewjerodonezk kontrolliert Russland die letzten größeren Städte im Gebiet "
                     "Luhansk." + Q(25, 42))]),
    dict(d="Ende Nov. 2022", t="Gegenoffensiven", monate=("2022-07", "2022-11"),
         linie=[(37.95, 50.35), (37.85, 50.05), (37.76, 49.75), (37.92, 49.5), (38.02, 49.33), (38.05, 49.0), (38.22, 48.84),
                (38.12, 48.62), (38.03, 48.32), (37.78, 48.08), (37.48, 47.92), (37.28, 47.76), (36.95, 47.72), (36.5, 47.62),
                (36.0, 47.55), (35.4, 47.45), (34.6, 47.42), (34.1, 47.12), (33.6, 46.85), (33.35, 46.72), (32.9, 46.66),
                (32.6, 46.58), (32.25, 46.52), (31.9, 46.6), (31.5, 46.6), (31.35, 46.3)],
         eintraege=[("Isjum", "befreit", "September 2022", "Gegenoffensive bei Charkiw",
                     "Ukrainische Truppen befreien in wenigen Tagen große Teile des Gebiets Charkiw, darunter Isjum und "
                     "Kupjansk." + Q(25, 41, 43)),
                    ("Cherson", "befreit", "9. bis 11.11.2022", "Cherson befreit",
                     "Russland zieht seine Truppen auf das Ostufer des Dnipro zurück; ukrainische Truppen ziehen in Cherson "
                     "ein." + Q(25, 44))]),
    dict(d="Ende Feb. 2024", t="Bachmut, Awdijiwka", monate=("2022-12", "2024-02"),
         linie=[(37.95, 50.35), (37.85, 50.05), (37.78, 49.75), (37.92, 49.5), (38.0, 49.33), (38.02, 49.0), (38.2, 48.84),
                (38.0, 48.66), (37.88, 48.56), (37.92, 48.4), (37.82, 48.25), (37.66, 48.14), (37.5, 48.0), (37.38, 47.9),
                (37.26, 47.76), (36.9, 47.7), (36.5, 47.6), (36.0, 47.5), (35.82, 47.4), (35.4, 47.43), (34.6, 47.42),
                (34.1, 47.12), (33.6, 46.85), (33.35, 46.72), (32.9, 46.66), (32.6, 46.58), (32.25, 46.52), (31.9, 46.6),
                (31.5, 46.6), (31.35, 46.3)],
         eintraege=[("Bachmut", "fall", "Mai 2023", "Bachmut fällt",
                     "Nach monatelangen Kämpfen meldet die Wagner-Gruppe die Einnahme; die ukrainischen Truppen ziehen sich aus den Ruinen "
                     "der Stadt zurück." + Q(25, 45)),
                    ("Nowa Kachowka", "ereignis", "6.6.2023", "Kachowka-Staudamm zerstört",
                     "Der Damm am Dnipro bricht, weite Teile am Unterlauf werden überflutet." + Q(46, 47)),
                    ("Awdijiwka", "fall", "Februar 2024", "Rückzug aus Awdijiwka",
                     "Die ukrainische Armee gibt die Stadt nördlich von Donezk auf." + Q(48, 49))]),
    dict(d="Ende 2024", t="Kursk, Wuhledar", monate=("2024-03", "2024-12"),
         linie=[(36.5, 50.6), (36.62, 50.38), (36.95, 50.27), (37.4, 50.22), (37.7, 50.02), (37.74, 49.75), (37.9, 49.5),
                (37.96, 49.3), (37.97, 49.02), (38.15, 48.85), (37.98, 48.68), (37.86, 48.58), (37.8, 48.44), (37.6, 48.32),
                (37.3, 48.25), (37.22, 48.12), (37.26, 47.98), (37.12, 47.84), (36.95, 47.76), (36.5, 47.6), (36.0, 47.5),
                (35.82, 47.4), (35.4, 47.43), (34.6, 47.42), (34.1, 47.12), (33.6, 46.85), (33.35, 46.72), (32.9, 46.66),
                (32.6, 46.58), (32.25, 46.52), (31.9, 46.6), (31.5, 46.6), (31.35, 46.3)],
         kursk=Polygon([(34.95, 51.22), (35.15, 51.36), (35.45, 51.33), (35.62, 51.2), (35.55, 51.06), (35.35, 51.02),
                        (35.1, 51.08)]),
         eintraege=[("Sudscha", "ereignis", "ab 6.8.2024", "Vorstoß nach Kursk",
                     "Ukrainische Truppen dringen in das russische Gebiet Kursk ein und halten ein Gebiet um Sudscha. Die "
                     "Fläche auf der Karte ist nur angedeutet." + Q(25, 50)),
                    ("Wuhledar", "fall", "Anfang Oktober 2024", "Rückzug aus Wuhledar",
                     "Nach zwei Jahren Verteidigung räumen ukrainische Truppen die Stadt auf einer Anhöhe im Süden des "
                     "Donbas." + Q(53, 54))]),
    dict(d="Ende 2025", t="Pokrowsk, Siwersk", monate=("2025-01", "2025-12"),
         linie=[(36.5, 50.6), (36.62, 50.38), (36.95, 50.27), (37.4, 50.22), (37.62, 49.75), (37.85, 49.45), (37.9, 49.2),
                (37.92, 48.98), (37.98, 48.86), (37.84, 48.64), (37.7, 48.53), (37.48, 48.42), (37.27, 48.31), (37.16, 48.27),
                (36.98, 48.08), (36.72, 47.9), (36.45, 47.8), (36.26, 47.66), (35.95, 47.5), (35.6, 47.5), (35.3, 47.45),
                (34.6, 47.42), (34.1, 47.12), (33.6, 46.85), (33.35, 46.72), (32.9, 46.66), (32.6, 46.58), (32.25, 46.52),
                (31.9, 46.6), (31.5, 46.6), (31.35, 46.3)],
         eintraege=[("Sudscha", "fall", "März 2025", "Rückzug aus Kursk",
                     "Russische Truppen erobern Sudscha zurück; die Ukraine zieht sich fast vollständig aus dem Gebiet "
                     "Kursk zurück." + Q(51, 52)),
                    ("Pokrowsk", "umk", "Ende 2025", "Pokrowsk und Myrnohrad",
                     "Russland meldet Anfang Dezember 2025 die Einnahme von Pokrowsk und später von Myrnohrad. Die Ukraine "
                     "bestreitet das und hält Teile von Pokrowsk; die Städte sind schwer umkämpft." + Q(55, 56, 60)),
                    ("Siwersk", "fall", "Dezember 2025", "Rückzug aus Siwersk",
                     "Am 23.12.2025 meldet der ukrainische Generalstab den Rückzug aus der Stadt im Norden des Gebiets Donezk." + Q(57, 58)),
                    ("Huljajpole", "umk", "Ende 2025", "Huljajpole",
                     "Russland meldet die Einnahme, die Ukraine bestreitet sie; die Stadt im Gebiet Saporischschja ist "
                     "umkämpft." + Q(59, 60))]),
    dict(d="Nov. 2026", t="Aktueller Stand", monate=("2026-01", "2026-11"),
         linie=[(36.5, 50.6), (36.62, 50.38), (36.95, 50.27), (37.4, 50.22), (37.7, 49.75), (37.85, 49.45), (37.9, 49.2),
                (37.92, 48.98), (37.97, 48.86), (37.83, 48.63), (37.71, 48.53), (37.47, 48.41), (37.27, 48.31), (37.15, 48.27),
                (36.96, 48.07), (36.7, 47.89), (36.43, 47.79), (36.24, 47.65), (35.93, 47.5), (35.6, 47.5), (35.3, 47.45),
                (34.6, 47.42), (34.1, 47.12), (33.6, 46.85), (33.35, 46.72), (32.9, 46.66), (32.6, 46.58), (32.25, 46.52),
                (31.9, 46.6), (31.5, 46.6), (31.35, 46.3)],
         eintraege=[("Kupjansk", "befreit", "Februar 2026", "Kupjansk gehalten",
                     "Russland meldet im November 2025 die Einnahme der Stadt am Oskil. Die Ukraine widerspricht und gewinnt bis "
                     "Februar 2026 Stellungen in der Stadt zurück." + Q(61, 62)),
                    ("Kostjantyniwka", "umk", "November 2026", "Kostjantyniwka umkämpft",
                     "Russland beansprucht die Stadt, die Ukraine bestreitet das." + Q(63, 64)),
                    ("Pokrowsk", "umk", f"Stand {STAND}", "Pokrowsk, Myrnohrad, Huljajpole",
                     "Für 2026 liegt kein doppelt belegter Stand zu diesen Städten vor. Die Karte zeigt sie deshalb weiter "
                     "als umkämpft." + EINE.replace("eine Quelle", "nicht ausreichend belegt"))]),
]


def netto(von, bis):
    r = list(csv.DictReader(open(HIER / "daten" / "visua_gebiet_monat.csv", encoding="utf-8")))
    return sum(float(x["monthly_change_km2"]) for x in r if von <= x["month"] <= bis)


def zahl(v):
    return f"{abs(round(v)):,}".replace(",", ".")


MONAT = dict(zip("01 02 03 04 05 06 07 08 09 10 11 12".split(),
                 "Jan. Feb. März Apr. Mai Juni Juli Aug. Sep. Okt. Nov. Dez.".split()))
mon = lambda m: f"{MONAT[m[5:]]} {m[:4]}"
N = len(SCHRITTE)
AB = lambda s: " ".join(str(i) for i in range(s, N + 1))


def svg():
    t = [f'<svg class="kk-karte uf-karte" viewBox="0 0 {K.W} {K.H}" role="group" aria-labelledby="uf-titel uf-beschr">'
         '<title id="uf-titel">Frontverlauf in der Ukraine seit 2014, schematisch</title>'
         '<desc id="uf-beschr">Karte der Ost- und Südukraine mit den von Russland kontrollierten Gebieten in acht Zeitschritten: '
         'vor der Invasion 2022 (Krim und Teile des Donbas), größte Ausdehnung Ende März 2022, Juli 2022, nach den '
         'Gegenoffensiven Ende November 2022, Februar 2024, Ende 2024 mit dem ukrainischen Vorstoß nach Kursk, Ende 2025 und '
         f'November 2026. Alle Linien schematisch. Stand {STAND}.</desc>',
         '<defs><pattern id="uf-schraffur" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
         '<rect width="9" height="9" class="uf-schr-grund"/><path d="M0 0V9" class="uf-schr-strich"/></pattern></defs>',
         f'<rect class="uf-meer" x="0" y="0" width="{K.W}" height="{K.H}"/>',
         f'<path class="uf-nachbar" d="{K.pfad(NACHBARN)}"/>',
         f'<path class="uf-ukr" d="{K.pfad(UKR)}"/>']
    fl, li, ku = [], [], []
    for i, s in enumerate(SCHRITTE, 1):
        f, l = besetzt(s["linie"])
        fs = transform(K.proj, f).intersection(K.RECT).simplify(0.002)
        if "vorstoss" in s:
            vb = transform(K.proj, s["vorstoss"])
            fl.append(f'<g data-s="{i}"><path class="uf-bes" d="{K.pfad(fs.difference(vb))}"/>'
                      f'<path class="uf-vorstoss" d="{K.pfad(fs.intersection(vb))}"/></g>')
        else:
            fl.append(f'<g data-s="{i}"><path class="uf-bes" d="{K.pfad(fs)}"/></g>')
        li.append(f'<path data-s="{i}" class="uf-linie" d="{K.linie(transform(K.proj, l))}"/>')
        if "kursk" in s:
            kg = transform(K.proj, s["kursk"].difference(UKR_GEO))
            ku.append(f'<path data-s="{i}" class="uf-kursk" d="{K.pfad(kg)}"/>')
    krim = transform(K.proj, KRIM_GEO).simplify(0.002)
    dbas = transform(K.proj, besetzt(SCHRITTE[0]["linie"])[0]).simplify(0.002)
    t.append('<g class="uf-flaechen">' + "".join(fl) + "".join(ku) + '</g>')
    t.append(f'<path class="uf-2014" d="{K.pfad(unary_union([krim, dbas]))}"/>')
    t.append('<g class="uf-linien">' + "".join(li) + '</g>')
    t.append('<g class="kk-landschaft">' + "".join('<text class="%s" x="%s" y="%s">%s</text>' % (k, *K.xy(a, b), n)
                                                    for n, a, b, k in BESCHRIFTUNG) + '</g>')
    o = []
    for nm, al, kl in ORTE:
        x, y = K.xy(*O[nm]); dx = 10 if al == "start" else -8
        o.append(f'<circle cx="{x}" cy="{y}" r="{4.5 if kl == "haupt" else 3.2}"/>'
                 f'<text class="{kl}" x="{x+dx}" y="{y+7}" text-anchor="{al}">{nm}</text>')
    t.append('<g class="ek-orte">' + "".join(o) + '</g>')
    e, nr = [], 0
    for i, s in enumerate(SCHRITTE, 1):
        for ort, art, *_ in s["eintraege"]:
            nr += 1
            x, y = K.xy(*O[ort])
            # Marke schräg über dem Ort, damit der Ortsname lesbar bleibt; bei Orten östlich von Charkiw nach rechts
            mx, my = round(x + (26 if ort in MARKE_RECHTS else -24), 1), round(y - 26, 1)
            e.append(f'<a href="#fv{nr}" data-s="{i}"><line x1="{x}" y1="{y}" x2="{mx}" y2="{my}"/>'
                     f'<g class="kk-marke {art}" transform="translate({mx},{my})"><g class="kk-inhalt">'
                     f'<circle r="17"/><text y="6">{nr}</text></g></g></a>')
    t.append('<g class="kk-ereignisse">' + "".join(e) + '</g>')
    st = []
    for i, s in enumerate(SCHRITTE, 1):
        st.append(f'<g data-s="{i}"><text class="uf-stand-d" x="{K.W-24}" y="62">{s["d"]}</text>'
                  f'<text class="uf-stand-t" x="{K.W-24}" y="98">{s["t"]}</text></g>')
    t.append('<g class="uf-stand">' + "".join(st) + '</g>')
    km, (la, lb) = 100, (30.2, 44.6)
    xa, ya = K.xy(la, lb)
    grad = km / (111.32 * math.cos(math.radians(48.4)))
    xb = K.xy(la + grad, lb)[0]
    t.append(f'<g class="kk-massstab"><path d="M{xa},{ya}h{round(xb-xa,1)}M{xa},{ya-5}v5M{round(xb,1)},{ya-5}v5"/>'
             f'<text x="{xa}" y="{ya-9}">{km} km</text></g>')
    t.append('</svg>')
    return "".join(t)


def block():
    b = ['<div class="kk-ablauf" hidden><p class="kk-ablauf-titel">Frontverlauf auf der Karte</p>',
         '<div class="kk-schritte" role="group" aria-label="Zeitpunkt wählen">']
    for i, s in enumerate(SCHRITTE, 1):
        b.append(f'<button type="button" data-step="{i}" aria-pressed="false"><span class="d">{s["d"]}</span>'
                 f'<span class="t">{s["t"]}</span></button>')
    b.append('</div><p class="kk-abspiel"><button type="button" class="kk-play" aria-pressed="false">Abspielen</button>'
             '<span>Die Karte zeigt je Schritt das von Russland kontrollierte Gebiet und die Ereignisse dieses Zeitraums.</span></p></div>')
    b.append('<div class="kk-kartenblock"><div class="kk-kartenbild">')
    b.append(svg())
    b.append('<ul class="kk-legende" aria-label="Legende">'
             '<li><span class="feld uf-f-2014"></span>von Russland kontrolliert seit 2014</li>'
             '<li><span class="feld uf-f-bes"></span>von Russland kontrolliert, schematisch</li>'
             '<li><span class="feld uf-f-vorstoss"></span>März 2022: Vorstoßgebiet ohne geschlossene Kontrolle</li>'
             '<li><span class="feld uf-f-kursk"></span>Ende 2024: ukrainischer Vorstoß nach Kursk, angedeutet</li>'
             '<li><span class="sym fall">1</span>von Russland eingenommen</li>'
             '<li><span class="sym befreit">1</span>von der Ukraine befreit oder gehalten</li>'
             '<li><span class="sym umk">1</span>umkämpft</li>'
             '<li><span class="sym">1</span>sonstiges Ereignis</li></ul>')
    b.append('<section class="hinweise" aria-label="Hinweise zur Karte"><p class="ek-hinweis">'
             'Die Linien sind eine eigene, grobe Zeichnung durch Orte, deren Lage die Quellen zum jeweiligen Zeitpunkt belegen. '
             'Sie zeigen nicht den genauen Frontverlauf und keine Grauzonen; Abweichungen von mehreren Kilometern sind möglich. '
             'Geodaten von Lagekarten werden nicht übernommen. Den genauen, täglich fortgeschriebenen Verlauf zeigt '
             '<a href="https://deepstatemap.live">DeepStateMap.live</a> (siehe <a href="#karten">Lagekarten</a>). '
             'Grenzen und Küsten nach Natural Earth.' + Q(65) + '</p>'
             f'<p class="ek-hinweis"><b>Stand der Karte: {STAND}.</b> Die Karte wird einmal im Quartal fortgeschrieben, '
             f'nächste Aktualisierung am {NAECHSTE_PRUEFUNG}.</p></section>')
    b.append('</div><div class="kk-verlauf"><h3>Verlauf</h3><ol class="kk-chronik">')
    nr = 0
    for i, s in enumerate(SCHRITTE, 1):
        if s["monate"]:
            v, bis = s["monate"]
            n = netto(v, bis)
            wort = "Netto-Gewinn Russlands" if n >= 0 else "Netto-Verlust Russlands"
            b.append(f'<li class="ohne uf-bilanz" data-s="{i}"><span class="nr">·</span><div><span class="datum">{mon(v)} bis {mon(bis)}</span>'
                     f'<strong>{wort}: {zahl(n)} km²</strong><p>Summe der Monatswerte von DeepState, aufbereitet von visua.no '
                     f'(CC BY 4.0). Für Februar 2022 zählt die Reihe ab Kriegsbeginn.' + Q(32) + EINE + '</p></div></li>')
        for ort, art, dat, titel, text in s["eintraege"]:
            nr += 1
            b.append(f'<li id="fv{nr}" class="{art}" data-s="{i}"><span class="nr">{nr}</span><div><span class="datum">{dat}</span>'
                     f'<strong>{titel}</strong><p>{text}</p></div></li>')
    b.append('</ol></div></div>')
    return "\n".join(b)


s = block()
html = SEITE.read_text(encoding="utf-8")
html, z = re.subn(r"<!-- frontkarte:anfang -->.*?<!-- frontkarte:ende -->",
                  lambda m: "<!-- frontkarte:anfang -->\n" + s + "\n<!-- frontkarte:ende -->", html, flags=re.S)
if z != 1: raise SystemExit("Marken <!-- frontkarte:anfang/ende --> fehlen")
SEITE.write_text(html, encoding="utf-8")
print("Karte eingesetzt:", K.W, "x", K.H, len(s) // 1024, "KB")
