"""Diagramme der Iran-Seite aus daten/*.csv (Stand 02.01.2027).

Aufruf im Ordner sicherheitspolitik/iran-lage:  python3 -I werkzeuge/diagramme.py
Schreibt zwischen <!-- hormus-monate:anfang/ende --> und <!-- hormus-transit:anfang/ende --> in index.html.
"""
import csv, re, pathlib

ORDNER = pathlib.Path(__file__).resolve().parent.parent
MONATE = ['Januar', 'Februar', 'März', 'April', 'Mai', 'Juni', 'Juli', 'August', 'September', 'Oktober', 'November', 'Dezember']
KURZ = ['Jan', 'Feb', 'Mär', 'Apr', 'Mai', 'Jun', 'Jul', 'Aug', 'Sep', 'Okt', 'Nov', 'Dez']
L, R, O, U = 58, 710, 18, 226  # Zeichenfläche im viewBox 720 × 260

def lies(name):
    with open(ORDNER / 'daten' / name, encoding='utf-8') as f:
        return list(csv.DictReader(f))

def gitter(maxw, schritt):
    out = []
    for v in range(0, maxw + 1, schritt):
        y = U - (U - O) * v / maxw
        out.append(f'<line class="lg-gitter{" lg-null" if v == 0 else ""}" x1="{L}" x2="{R}" y1="{y:.1f}" y2="{y:.1f}"/>'
                   f'<text class="lg-ach" x="{L-6}" y="{y+4:.1f}" text-anchor="end">{v}</text>')
    return out

def monate():
    z = lies('hormus_vorfaelle_monat.csv')
    maxw, n = 50, len(z)
    breite = (R - L) / n
    teile = gitter(maxw, 10)
    for i, r in enumerate(z):
        j, m = r['monat'].split('-'); m = int(m); v = int(r['ereignisse'])
        h = (U - O) * v / maxw; x = L + i * breite + breite * .15; w = breite * .7
        teil = r['typ'] == 'berechnet'
        zus = ' (berechnet, Monat unvollständig: 1.–25.12.)' if teil else ''
        teile.append(f'<rect class="lg-saeule{" ik-teil" if teil else ""}" x="{x:.1f}" y="{U-h:.1f}" width="{w:.1f}" height="{h:.1f}"><title>{MONATE[m-1]} {j}: {v} Ereignisse{zus}</title></rect>')
        teile.append(f'<text class="lg-ach" x="{x+w/2:.1f}" y="{U-h-6:.1f}" text-anchor="middle">{v}</text>')
        teile.append(f'<text class="lg-ach" x="{x+w/2:.1f}" y="244" text-anchor="middle">{KURZ[m-1]}</text>')
    svg = ('<svg class="lg-svg" viewBox="0 0 720 260" role="img" aria-labelledby="hm-t hm-d"><title id="hm-t">Gemeldete Ereignisse auf See pro Monat, März bis Dezember 2026</title>'
           f'<desc id="hm-d">Säulen je Monat. Höchstwert Dezember mit 40 (berechnet, bis 25.12.), Tiefstwert Juni mit 6. Alle Werte in der Tabelle darunter.</desc>'
           + ''.join(teile) + '</svg>')
    zeilen = ''.join(f'<tr><td>{MONATE[int(r["monat"][5:])-1]} {r["monat"][:4]}</td><td>{r["ereignisse"]}</td><td>{r["typ"]}{(" – " + r["hinweis"]) if r["hinweis"] else ""}</td></tr>' for r in z)
    return ('<figure class="lg-fig"><p class="lg-legende"><span class="lg-sw" style="background:var(--ik-haupt)"></span>gemeldete Ereignisse '
            '<span class="lg-sw ik-sw-teil"></span>Monat unvollständig, berechnet</p>' + svg +
            '<figcaption>Quelle: UKMTO, Weekly VRA Overview vom 25.12.2026, Reihe „Events Reported per Month“ (Straße von Hormus, Persischer Golf, Golf von Oman). '
            'Einheit: gemeldete Ereignisse (Angriffe, verdächtige Annäherungen, Enterungen). Dezember: 222 Ereignisse seit Jahresbeginn minus Summe März bis November (182), eigene Rechnung. '
            'Lizenz: Open Government Licence v3.0.</figcaption></figure>'
            '<details class="belege"><summary>Werte als Tabelle</summary><div class="tab"><table><thead><tr><th>Monat</th><th>Ereignisse</th><th>Art des Werts</th></tr></thead><tbody>'
            + zeilen + '</tbody></table></div></details>')

def transit():
    z = lies('hormus_durchfahrten_7tage.csv')
    maxw, n = 50, len(z)
    breite = (R - L) / n
    teile = gitter(maxw, 10)
    zeilen = []
    for i, r in enumerate(z):
        d = r['datum']; tag = f'{int(d[8:])}.{int(d[5:7])}.'
        a = int(r['ukmto_aus']) + int(r['ukmto_ein']); b = int(r['us_begleitet_aus']) + int(r['us_begleitet_ein'])
        for k, (v, kl, txt) in enumerate(((a, '', 'UKMTO-Zählung'), (b, ' ik-us', 'von den USA begleitet'))):
            h = (U - O) * v / maxw; w = breite * .34; x = L + i * breite + breite * .14 + k * w
            teile.append(f'<rect class="lg-saeule{kl}" x="{x:.1f}" y="{U-h:.1f}" width="{w:.1f}" height="{h:.1f}"><title>{tag}2026, {txt}: {v} Durchfahrten</title></rect>')
        teile.append(f'<text class="lg-ach" x="{L + i*breite + breite/2:.1f}" y="244" text-anchor="middle">{tag}</text>')
        zeilen.append(f'<tr><td>{tag}2026</td><td>{r["ukmto_aus"]} / {r["ukmto_ein"]}</td><td>{a}</td><td>{r["us_begleitet_aus"]} / {r["us_begleitet_ein"]}</td><td>{b}</td></tr>')
    svg = ('<svg class="lg-svg" viewBox="0 0 720 260" role="img" aria-labelledby="ht-t ht-d"><title id="ht-t">Durchfahrten durch die Straße von Hormus pro Tag, 17. bis 23.12.2026</title>'
           '<desc id="ht-d">Je Tag zwei Säulen: Zählung der UKMTO und von den USA begleitete Durchfahrten, jeweils aus- und einlaufend zusammen. Werte in der Tabelle darunter.</desc>'
           + ''.join(teile) + '</svg>')
    return ('<figure class="lg-fig"><p class="lg-legende"><span class="lg-sw ik-sw-ukmto"></span>UKMTO-Zählung <span class="lg-sw ik-sw-us"></span>von den USA begleitet '
            '<small>(zwei getrennte Zählungen, nicht addieren)</small></p>' + svg +
            '<figcaption>Quelle: UKMTO, Weekly VRA Overview vom 25.12.2026, Tabelle „Strait of Hormuz Transit Overview“ (Quellenangabe dort: RN MDA, US NCAGS). '
            'Einheit: Durchfahrten pro Tag, aus- und einlaufend zusammen. Zum Vergleich nennt das JMIC für 2025 rund 138 Schiffe pro Tag. '
            'Die UKMTO-Tabelle wurde seit dem 25.12.2026 nicht fortgeschrieben. Lizenz: Open Government Licence v3.0.</figcaption></figure>'
            '<details class="belege"><summary>Werte als Tabelle</summary><div class="tab"><table><thead><tr><th>Tag</th><th>UKMTO aus / ein</th><th>UKMTO gesamt</th><th>US-begleitet aus / ein</th><th>US-begleitet gesamt</th></tr></thead><tbody>'
            + ''.join(zeilen) + '</tbody></table></div></details>')

if __name__ == '__main__':
    seite = ORDNER / 'index.html'
    html = seite.read_text(encoding='utf-8')
    for name, f in (('hormus-monate', monate), ('hormus-transit', transit)):
        html, k = re.subn(rf'(<!-- {name}:anfang -->).*?(<!-- {name}:ende -->)', lambda m: m.group(1) + '\n' + f() + '\n' + m.group(2), html, flags=re.S)
        assert k == 1, name
    seite.write_text(html, encoding='utf-8')
    print('Diagramme geschrieben')
