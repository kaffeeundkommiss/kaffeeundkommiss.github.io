"""Schematische Übersichtskarte Iran-Krieg (Stand 02.01.2027).

Grundlage: Natural Earth 1:50 Mio., Staatsgrenzen (gemeinfrei),
https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_admin_0_countries.geojson

Aufruf: python3 -I werkzeuge/karte.py PFAD/ne_50m_admin_0_countries.geojson
Schreibt den Karteninhalt zwischen <!-- karte:anfang --> und <!-- karte:ende --> in index.html.
Rollen der Staaten und Orte mit Quellennummern stehen in ROLLEN und ORTE; Belege im Reiter Quellen.
"""
import json, math, re, sys, pathlib

LON0, LON1, LAT0, LAT1 = 30.0, 64.0, 11.5, 41.5
KOS = math.cos(math.radians(27))
S = 1000 / ((LON1 - LON0) * KOS)
B, H = 1000, round((LAT1 - LAT0) * S)

def xy(lon, lat):
    return ((lon - LON0) * KOS * S, (LAT1 - lat) * S)

# Rolle je Staat (ISO A3). Quellen: siehe Reiter Quellen, Nummern in ORTE/Liste.
ROLLEN = {
    'IRN': 'partei', 'ISR': 'partei',
    'SAU': 'getroffen', 'KWT': 'getroffen', 'ARE': 'getroffen', 'BHR': 'getroffen',
    'IRQ': 'getroffen', 'JOR': 'getroffen', 'OMN': 'getroffen',
    'LBN': 'neben',
}
NAMEN = {
    'IRN': ('Iran', 55.6, 30.6), 'SAU': ('Saudi-Arabien', 44.0, 21.6),
    'IRQ': ('Irak', 43.2, 33.6), 'JOR': ('Jordanien', 38.3, 29.4), 
    'ARE': ('VAE', 54.4, 23.2), 'OMN': ('Oman', 57.2, 20.4), 'SYR': ('Syrien', 38.6, 35.4),
    'TUR': ('Türkei', 36.0, 39.6), 'EGY': ('Ägypten', 32.0, 26.5), 'YEM': ('Jemen', 47.5, 15.4),
    'AFG': ('Afghanistan', 61.6, 34.6), 'PAK': ('Pakistan', 62.2, 27.0), 'LBN': ('Libanon', 35.4, 34.4),
    'QAT': ('Katar', 51.2, 24.4), 'BHR': ('Bahrain', 50.6, 26.6), 'TKM': ('Turkmenistan', 59.0, 39.2),
}
# Orte: (Name, lon, lat, Art, Quellen, Text, Ausrichtung)
ORTE = [
    ('Teheran', 51.39, 35.69, 'angriff', 'q1,q2', 'Angriffe seit 28.02.2026, erneut in der Nacht zum 02.01.2027', 'r'),
    ('Isfahan', 51.67, 32.65, 'angriff', 'q1,q2', 'Atom- und Militäranlagen, erneut Explosionen am 02.01.2027', 'r'),
    ('Maschhad', 59.61, 36.30, 'angriff', 'q1,q2', 'Explosionen am 02.01.2027; laut US-Medien galt ein Angriff Revolutionsführer Mojtaba Chamenei', 'l'),
    ('Straße von Hormus', 56.4, 26.55, 'see', 'q10,q11', 'Angriffe auf Handelsschiffe, US-Seeblockade iranischer Häfen', 'r'),
    ('Al-Chardsch', 47.35, 24.15, 'gegen', 'q1', 'Saudi-Arabien meldet am 02.01.2027 fünf abgefangene ballistische Raketen (eine Quelle)', 'l'),
    ('Kuwait', 47.98, 29.37, 'gegen', 'q2,q22', 'Iranische Angriffe auf US-Stützpunkte, zuletzt im Dezember 2026', 'r'),
    ('Erbil', 44.01, 36.19, 'gegen', 'q26,q27', 'Stützpunkt mit Bundeswehr-Soldaten beschossen (28.02./01.03.2026)', 'l'),
    ('Al-Asrak', 36.82, 31.83, 'gegen', 'q26,q27', 'Jordanischer Stützpunkt mit Bundeswehr-Kontingent beschossen (28.02./01.03.2026)', 'r'),
    ('Israel', 34.9, 32.1, 'gegen', 'q4,q5', 'Raketen aus Iran: rund 570 erreichten 2026 laut israelischer Armee israelisches Gebiet', 'l'),
]

def ring_pfad(ring):
    pts = [xy(lo, la) for lo, la in ring]
    return 'M' + 'L'.join(f'{x:.1f},{y:.1f}' for x, y in pts) + 'Z'

def geo_pfad(geom):
    polys = geom['coordinates'] if geom['type'] == 'MultiPolygon' else [geom['coordinates']]
    teile = []
    for poly in polys:
        for ring in poly:
            lons = [p[0] for p in ring]; lats = [p[1] for p in ring]
            if max(lons) < LON0 - 5 or min(lons) > LON1 + 5 or max(lats) < LAT0 - 5 or min(lats) > LAT1 + 5:
                continue
            teile.append(ring_pfad(ring))
    return ''.join(teile)

def baue(geo):
    d = json.load(open(geo, encoding='utf-8'))
    laender = []
    for f in d['features']:
        a3 = f['properties'].get('ADM0_A3')
        p = geo_pfad(f['geometry'])
        if not p:
            continue
        rolle = ROLLEN.get(a3, 'sonst')
        laender.append(f'<path class="ik-land ik-{rolle}" d="{p}"><title>{NAMEN.get(a3, (f["properties"]["NAME"],))[0]}</title></path>')
    namen = []
    for a3, (n, lo, la) in NAMEN.items():
        x, y = xy(lo, la)
        kl = 'ik-name ik-gross' if a3 in ('IRN', 'SAU', 'IRQ') else 'ik-name'
        namen.append(f'<text class="{kl}" x="{x:.0f}" y="{y:.0f}" text-anchor="middle">{n}</text>')
    meere = [('Persischer Golf', 50.9, 27.9), ('Golf von Oman', 58.6, 24.4), ('Rotes Meer', 38.2, 21.0), ('Mittelmeer', 32.0, 33.6), ('Kaspisches Meer', 50.9, 40.0), ('Arabisches Meer', 60.0, 17.5)]
    for n, lo, la in meere:
        x, y = xy(lo, la)
        namen.append(f'<text class="ik-meer" x="{x:.0f}" y="{y:.0f}">{n}</text>')
    orte, liste = [], []
    for i, (n, lo, la, art, q, txt, ausr) in enumerate(ORTE, 1):
        x, y = xy(lo, la)
        dx = 22 if ausr == 'r' else -22
        anker = 'start' if ausr == 'r' else 'end'
        form = (f'<circle class="ik-punkt ik-{art}" cx="{x:.1f}" cy="{y:.1f}" r="14"/>' if art != 'see'
                else f'<rect class="ik-punkt ik-see" x="{x-12:.1f}" y="{y-12:.1f}" width="24" height="24" transform="rotate(45 {x:.1f} {y:.1f})"/>')
        orte.append(f'<g class="ik-ort"><title>{n}: {txt}</title>{form}<text class="ik-nr" x="{x:.1f}" y="{y:.1f}" text-anchor="middle">{i}</text>'
                    f'<text class="ik-ortname" x="{x+dx:.1f}" y="{y+7:.1f}" text-anchor="{anker}">{n}</text></g>')
        qs = ','.join(f'<a href="#{k}">{k[1:]}</a>' for k in q.split(','))
        liste.append(f'<li><span class="nr ik-{art}">{i}</span><div><strong>{n}</strong><p>{txt}.<span class="q">{qs}</span></p></div></li>')
    svg = (f'<svg class="ik-karte" viewBox="0 0 {B} {H}" role="group" aria-labelledby="ik-t ik-d">'
           '<title id="ik-t">Schauplätze des Iran-Kriegs, schematisch</title>'
           '<desc id="ik-d">Karte von Ägypten bis Pakistan. Iran und Israel sind als Kriegsparteien markiert, Staaten mit gemeldeten iranischen Angriffen auf ihr Gebiet '
           'schraffiert, der Libanon als eigener Schauplatz hell getönt. Neun nummerierte Orte, erklärt in der Liste unter der Karte. Stand 02.01.2027.</desc>'
           '<defs><pattern id="ik-schr" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="8" height="8" class="ik-schr-grund"/><path d="M0 0V8" class="ik-schr-strich"/></pattern></defs>'
           f'<rect class="ik-wasser" x="0" y="0" width="{B}" height="{H}"/>'
           + ''.join(laender) + ''.join(namen) + ''.join(orte) + '</svg>')
    leg = ('<ul class="ik-legende" aria-label="Legende">'
           '<li><span class="ik-feld ik-partei"></span>Kriegspartei (Iran, Israel; die USA greifen von Stützpunkten und Schiffen aus an)</li>'
           '<li><span class="ik-feld ik-getroffen"></span>Staaten mit gemeldeten iranischen Angriffen auf ihr Gebiet</li>'
           '<li><span class="ik-feld ik-neben"></span>eigener Schauplatz: Krieg Israel–Hisbollah</li>'
           '<li><span class="ik-pkt ik-angriff"></span>Angriffsort in Iran</li><li><span class="ik-pkt ik-gegen"></span>Ziel iranischer Angriffe</li>'
           '<li><span class="ik-pkt ik-see"></span>Seeweg</li></ul>')
    return ('<div class="ik-kartenblock"><figure class="ik-fig">' + leg + svg +
            '<figcaption>Schematisch, Auswahl. Grundlage: Natural Earth (gemeinfrei, <a href="#q39">39</a>), eigene Darstellung. Punkte zeigen belegte Orte, keine vollständige Zielliste. Stand 02.01.2027.</figcaption></figure>'
            '<ol class="ik-orte">' + ''.join(liste) + '</ol></div>')

if __name__ == '__main__':
    seite = pathlib.Path(__file__).resolve().parent.parent / 'index.html'
    html = seite.read_text(encoding='utf-8')
    neu = re.sub(r'(<!-- karte:anfang -->).*?(<!-- karte:ende -->)', lambda m: m.group(1) + '\n' + baue(sys.argv[1]) + '\n' + m.group(2), html, flags=re.S)
    seite.write_text(neu, encoding='utf-8')
    print('Karte geschrieben', B, 'x', H)
