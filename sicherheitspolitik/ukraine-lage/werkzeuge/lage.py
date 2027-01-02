#!/usr/bin/env python3
"""Baut den Teil „Lage der Woche“ der Seite sicherheitspolitik/ukraine-lage/ aus den CSV-Dateien in daten/.

Ergebnis: Kopfzeile, Kennzahlen, Tabellen und Inline-SVG-Säulendiagramme in index.html, verteilt auf die
Reiter der Seite (Gliederung nach Vorschlag D, 16.12.2026). Jeder Reiter hat einen eigenen Block zwischen
<!-- LAGE-START name --> und <!-- LAGE-ENDE name -->, name = ueberblick, front, luftkrieg, opfer, meldungen,
datenstand, dazu neu und kopf im Überblick (siehe BLOECKE). Alles außerhalb der Blöcke (Reiterleiste, Wegweiser, Lagekarten, Methodik,
Geschichte, Quellen) ist von Hand gepflegt und bleibt beim Neubau unverändert. Alles ist ohne JavaScript
lesbar; lage.js ergänzt nur die Anzeige „überfällig“ beim Datenstand.

Aufruf im Repo-Wurzelverzeichnis:  python3 sicherheitspolitik/ukraine-lage/werkzeuge/lage.py

Wochenlauf: neue CSVs nach daten/ kopieren, lage.json (Berichtswoche, Stand, nächste Ausgabe, Hinweise)
anpassen, Skript ausführen, Pull Request öffnen. Jede Zahl auf der Seite muss so in einer CSV stehen.
"""
import csv
import datetime as dt
import html
import json
import pathlib
import re

HIER = pathlib.Path(__file__).resolve().parent
SEITE = HIER.parent
DATEN = SEITE / "daten"
# Von Hand gepflegte Bausteine (Fotos, Drohnenkapitel), die lage.py an festen Stellen in die Blöcke einfügt,
# damit der Wochenlauf sie nicht löscht (17.12.2026). Fehlt eine Datei, bleibt die Stelle leer.
BAUSTEINE = SEITE / "bausteine"
MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August",
          "September", "Oktober", "November", "Dezember"]
MK = ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"]
ANKER = {"zivil": "zivil", "kyjiw": "kyjiw", "luftkrieg": "drohnen", "raketen": "raketen",
         "front": "gebiet", "militaer": "soldaten", "diplomatie": "meldungen", "taktik": "meldungen"}


OSINT_MAX = 3  # Startwert: so viele OSINT-Recherchen zeigt der Reiter Meldungen
NEU_KERN = 4  # Startwert: so viele Punkte stehen in „Neu seit letzter Woche“ hervorgehoben


def kyjiw_vorwoche(woche, tote, tage):
    """Wochensummen Kyjiw in daten/kyjiw_wochen.csv fortschreiben (aktuelle Woche ersetzen oder anhängen)
    und die Zeile der Vorwoche zurückgeben. kyjiw_woche.csv enthält nur die laufende Woche."""
    pfad = DATEN / "kyjiw_wochen.csv"
    zeilen = lies("kyjiw_wochen.csv") if pfad.exists() else []
    neu = {"woche": woche, "tote": str(tote), "tage": str(tage)}
    if zeilen and zeilen[-1]["woche"] == woche:
        zeilen[-1] = neu
    else:
        zeilen.append(neu)
    with open(pfad, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["woche", "tote", "tage"])
        w.writeheader()
        w.writerows(zeilen)
    return zeilen[-2] if len(zeilen) > 1 else None


def lies(name):
    with open(DATEN / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def e(t):
    return html.escape(str(t), quote=True)


def zahl(v, nk=0):
    s = f"{float(v):,.{nk}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def datum(iso):
    d = dt.date.fromisoformat(iso)
    return f"{d.day:02d}.{d.month:02d}.{d.year}"


def monat(ym, kurz=False):
    j, m = ym.split("-")[:2]
    return f"{MK[int(m)-1]} {j[2:]}" if kurz else f"{MONATE[int(m)-1]} {j}"


def stand_datum(t):
    """Datum für Spalte datum: JJJJ-MM-TT oder JJJJ-MM."""
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", t):
        return datum(t)
    if re.fullmatch(r"\d{4}-\d{2}", t):
        return monat(t)
    return e(t)


def link(text, url):
    return f'<a href="{e(url)}">{e(text)}</a>' if url else e(text)


def saeulen(id_, titel, werte, *, zweite=None, einheit="", plusminus=False, h=260, zweifarbig=False, klasse=""):
    """Säulendiagramm als Inline-SVG. werte: Liste (Monat, Wert). zweite: Liste gleicher Länge, als Punkt."""
    W, L, R, T, B = 720, 58, 10, 18, 34
    n = len(werte)
    vals = [v for _, v in werte] + ([v for _, v in zweite] if zweite else [])
    vmax = max(max(vals), 0)
    vmin = min(min(vals), 0) if plusminus else 0
    # runde Achsenschritte
    spanne = vmax - vmin or 1
    roh = spanne / 4
    mag = 10 ** (len(str(int(roh))) - 1)
    schritt = next(s * mag for s in (1, 2, 2.5, 5, 10) if s * mag >= roh)
    oben = schritt * -(-vmax // schritt)
    unten = -schritt * -(-(-vmin) // schritt) if vmin < 0 else 0
    def y(v):
        return T + (oben - v) / (oben - unten) * (h - T - B)
    bw = (W - L - R) / n
    s = [f'<svg class="lg-svg" viewBox="0 0 {W} {h}" role="img" aria-labelledby="{id_}-t {id_}-d">',
         f'<title id="{id_}-t">{e(titel)}</title>',
         f'<desc id="{id_}-d">{e(monat(werte[0][0]))} bis {e(monat(werte[-1][0]))}. Höchstwert {zahl(max(v for _, v in werte))}{e(einheit)}, letzter Wert {zahl(werte[-1][1])}{e(einheit)}. Alle Werte in der Tabelle darunter.</desc>']
    v = unten
    while v <= oben + 1e-9:
        s.append(f'<line class="lg-gitter{" lg-null" if v == 0 else ""}" x1="{L}" x2="{W-R}" y1="{y(v):.1f}" y2="{y(v):.1f}"/>')
        s.append(f'<text class="lg-ach" x="{L-6}" y="{y(v)+4:.1f}" text-anchor="end">{zahl(v)}</text>')
        v += schritt
    for i, (m, val) in enumerate(werte):
        x = L + i * bw
        y0, y1 = sorted((y(0), y(val)))
        kl = "lg-saeule" + (" lg-neg" if val < 0 else "")
        if zweifarbig:
            kl += " lg-ua" if val < 0 else " lg-ru"
        if klasse:
            kl += " " + klasse
        tip = f"{monat(m)}: {zahl(val)}{einheit}"
        if zweite:
            tip += f", davon neutralisiert {zahl(zweite[i][1])}"
        s.append(f'<rect class="{kl}" x="{x+bw*0.14:.1f}" y="{y0:.1f}" width="{bw*0.72:.1f}" height="{max(y1-y0, 0.5):.1f}"><title>{e(tip)}</title></rect>')
        if zweite:
            s.append(f'<line class="lg-zweit" x1="{x+bw*0.14:.1f}" x2="{x+bw*0.86:.1f}" y1="{y(zweite[i][1]):.1f}" y2="{y(zweite[i][1]):.1f}"/>')
        if (n <= 12 and int(m[5:]) % 3 == 1) or (n > 12 and m[5:] in ("01", "07")) or (i == 0 and not any(w[0][5:] in ("01", "07") for w in werte[1:3])):
            s.append(f'<text class="lg-ach" x="{x+bw/2:.1f}" y="{h-B+16}" text-anchor="middle">{e(monat(m, True))}</text>')
    s.append("</svg>")
    return "\n".join(s)


def linie(id_, titel, werte, *, einheit="", unten=None, oben=None, schritte=4, nk=0, W=360, h=220):
    """Kleine Liniengrafik (eine Reihe, eine Achse) als Inline-SVG. werte: Liste (Monat, Wert)."""
    L, R, T, B = 60, 56, 14, 30
    vs = [v for _, v in werte]
    if oben is None:
        roh = max(vs) / schritte
        mag = 10 ** (len(str(int(roh))) - 1)
        st = next(x * mag for x in (1, 2, 2.5, 5, 10) if x * mag >= roh)
        oben = st * -(-max(vs) // st)
    unten = 0 if unten is None else unten
    st = (oben - unten) / schritte
    n = len(vs)
    def x(i): return L + i * (W - L - R) / (n - 1)
    def y(v): return T + (oben - v) / (oben - unten) * (h - T - B)
    s = [f'<svg class="lg-svg lg-klein" viewBox="0 0 {W} {h}" role="img" aria-labelledby="{id_}-t {id_}-d">',
         f'<title id="{id_}-t">{e(titel)}</title>',
         f'<desc id="{id_}-d">{e(monat(werte[0][0]))} bis {e(monat(werte[-1][0]))}. Niedrigster Wert {zahl(min(vs), nk)}{e(einheit)}, '
         f'höchster {zahl(max(vs), nk)}{e(einheit)}, letzter {zahl(vs[-1], nk)}{e(einheit)}. Alle Werte in der Tabelle.</desc>']
    for k in range(schritte + 1):
        v = unten + k * st
        s.append(f'<line class="lg-gitter{" lg-null" if v == 0 else ""}" x1="{L}" x2="{W-R}" y1="{y(v):.1f}" y2="{y(v):.1f}"/>')
        s.append(f'<text class="lg-ach" x="{L-6}" y="{y(v)+4:.1f}" text-anchor="end">{zahl(v)}</text>')
    pts = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(vs))
    s.append(f'<polyline class="lg-linie" points="{pts}"/>')
    for i, (m, v) in enumerate(werte):
        s.append(f'<circle class="lg-ziel" cx="{x(i):.1f}" cy="{y(v):.1f}" r="8"><title>{e(monat(m))}: {zahl(v, nk)}{e(einheit)}</title></circle>')
        if m[5:] in ("01", "07"):
            s.append(f'<text class="lg-ach" x="{x(i):.1f}" y="{h-B+16}" text-anchor="middle">{e(monat(m, True))}</text>')
    s.append(f'<circle class="lg-endpunkt" cx="{x(n-1):.1f}" cy="{y(vs[-1]):.1f}" r="4"/>')
    s.append(f'<text class="lg-endwert" x="{x(n-1)+7:.1f}" y="{y(vs[-1])+4:.1f}">{zahl(vs[-1], nk)}{e(einheit)}</text>')
    s.append("</svg>")
    return "\n".join(s)


def verlauf(titel, werte, einheit=""):
    """Kleine Verlaufslinie (Sparkline) für eine Kennzahl. werte: Liste (Monat, Wert)."""
    W, H = 160, 40
    vs = [v for _, v in werte]
    mx, mn = max(vs), min(min(vs), 0)
    sp = (mx - mn) or 1
    pts = [(3 + i * (W - 6) / (len(vs) - 1), H - 4 - (v - mn) / sp * (H - 8)) for i, v in enumerate(vs)]
    pl = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    lx, ly = pts[-1]
    besch = (f"{titel}, {monat(werte[0][0])} bis {monat(werte[-1][0])}: niedrigster Wert {zahl(min(vs))}{einheit}, "
             f"höchster {zahl(mx)}{einheit}, zuletzt {zahl(vs[-1])}{einheit}.")
    return (f'<svg class="lg-spark" viewBox="0 0 {W} {H}" role="img" aria-label="{e(besch)}"><title>{e(besch)}</title>'
            f'<polyline points="{pl}"/><circle cx="{lx:.1f}" cy="{ly:.1f}" r="3.5"/></svg>'
            f'<span class="lg-spark-z">{e(monat(werte[0][0], True))} – {e(monat(werte[-1][0], True))}</span>')


def vormonat(akt, vor):
    """Veränderung zum Vormonat als Text; Richtung steht im Wort, Farbe nur zusätzlich."""
    if not vor:
        return ""
    d = round((akt - vor) / abs(vor) * 100)
    if d == 0:
        return '<p class="lg-delta">unverändert zum Vormonat</p>'
    kl, w = ("lg-hoch", "mehr") if d > 0 else ("lg-runter", "weniger")
    return f'<p class="lg-delta {kl}">{"▲" if d > 0 else "▼"} {abs(d)} % {w} als im Vormonat</p>'


def so_lesen(zeigt, wichtig, nicht):
    return (f'<details class="so-lesen"><summary>So lesen: was die Zahl zeigt und was nicht</summary><dl>'
            f'<dt>Zeigt</dt><dd>{zeigt}</dd><dt>Wichtig, weil</dt><dd>{wichtig}</dd>'
            f'<dt>Belegt nicht</dt><dd>{nicht}</dd></dl></details>')


def stand_zeile(reihe, ds, bis):
    r = ds[reihe]
    return (f'<p class="datenstand" data-naechste="{e(r["naechste_pruefung"])}">Daten bis {bis} · Abruf {datum(r["abruf"])} · '
            f'nächste Prüfung {datum(r["naechste_pruefung"])} ({e(r["rhythmus"])})</p>')


def tabelle(kopf, zeilen, kl=""):
    th = "".join(f"<th>{k}</th>" for k in kopf)
    tr = "\n".join("<tr>" + "".join(f"<td>{z}</td>" for z in zeile) + "</tr>" for zeile in zeilen)
    return f'<div class="tab"><table class="{kl}"><thead><tr>{th}</tr></thead><tbody>\n{tr}\n</tbody></table></div>'


FRONTKARTE = "@@FRONTKARTE@@"

# Reiter-Blöcke in der Reihenfolge der Seite. Die Frontkarte steht laut Jan (15.12. und 16.12.2026) im Überblick.
# „neu“ ist der Kasten „Neu seit letzter Woche“ rechts neben der Einleitung (Vorschlag A, Jan 16.12.2026),
# „kopf“ die Kopfzeile unter der Einleitung.
BLOECKE = ["neu", "kopf", "ueberblick", "front", "luftkrieg", "opfer", "meldungen", "datenstand"]
# Kapitelliste am Anfang eines Reiters (nav.inhalt): (Anker, Text). Von Hand gepflegte Abschnitte nach dem Block
# stehen hier mit, damit die Liste vollständig ist. Der Überblick hat keine Kapitelliste.
KAPITEL = {
    "front": [("gebiet", "Gebietsveränderung pro Monat"), ("karten", "Lagekarten")],
    "luftkrieg": [("kyjiw", "Kyjiw in der Berichtswoche"), ("drohnen", "Angriffsdrohnen pro Monat"), ("raketen", "Raketen pro Monat")],
    "opfer": [("zivil", "Zivile Opfer"), ("soldaten", "Getötete ukrainische Soldaten"), ("karte-zivil", "Karte ziviler Schäden")],
    "datenstand": [("datenstand", "Datenstand"), ("methodik", "Methodik und Grenzen")],
}


def baustein(name):
    p = BAUSTEINE / f"{name}.html"
    return p.read_text(encoding="utf-8").strip() if p.exists() else ""


def kapitelliste(eintraege):
    a = "".join(f'<a href="#{e(i)}">{e(t)}</a>' for i, t in eintraege)
    return f'<nav class="inhalt" aria-label="Kapitel in diesem Reiter">{a}</nav>'


def anker(text):
    s = text.lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        s = s.replace(a, b)
    return "m-" + (re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "bereich")


def baue():
    cfg = json.loads((DATEN / "lage.json").read_text(encoding="utf-8"))
    ds = {r["reihe"]: r for r in lies("datenstand_abruf.csv")}
    zivil = lies("zivile_opfer_monat.csv")
    kyjiw = lies("kyjiw_woche.csv")
    militaer = lies("militaer_offiziell.csv")
    neu = lies("neu_seit_letzter_woche.csv")
    punkte = lies("wochenpunkte.csv")
    dro = lies("visua_drohnen_monat.csv")[-24:]
    rak = lies("visua_raketen_monat.csv")[-24:]
    geb = lies("visua_gebiet_monat.csv")[-24:]
    bl = {b: [] for b in BLOECKE}
    for b, k in KAPITEL.items():
        bl[b].append(kapitelliste(k))
    # Foto oben im Reiter (bausteine/<reiter>-bild.html)
    for b in ("front", "luftkrieg", "opfer"):
        if baustein(f"{b}-bild"):
            bl[b].append(baustein(f"{b}-bild"))
    o = bl["kopf"]

    # Kopfzeile
    o.append(f'<p class="lg-kopfzeile">Berichtswoche {e(cfg["berichtswoche"])} · Stand {datum(cfg["stand"])} · '
             f'neu jeden Dienstag, nächste Ausgabe {datum(cfg["naechste_ausgabe"])}</p>')

    # Kennzahlen
    o = bl["ueberblick"]
    z1, z0 = zivil[-1], zivil[-2]
    diff = round((int(z1["getoetet"]) - int(z0["getoetet"])) / int(z0["getoetet"]) * 100)
    tote_k = sum(int(r["getoetet"]) for r in kyjiw)
    tage_k = len({r["datum"] for r in kyjiw if int(r["getoetet"] or 0) > 0})
    m_last = militaer[-1]
    zr = [(r["monat"], int(r["getoetet"])) for r in zivil][-12:]
    dr = [(r["month"], int(r["Launched"])) for r in dro][-12:]
    gr = [(r["month"], float(r["monthly_change_km2"])) for r in geb][-12:]
    o.append('<div class="zahlen lg-kz">')
    o.append(f'<div class="zahl"><b>{zahl(z1["getoetet"])}</b><span>getötete Zivilisten im {monat(z1["monat"])}, von der UN verifiziert. <a href="#zivil">Mehr</a></span>'
             f'{verlauf("Getötete Zivilisten pro Monat", zr)}{vormonat(zr[-1][1], zr[-2][1])}</div>')
    o.append(f'<div class="zahl"><b>{zahl(dro[-1]["Launched"])}</b><span>gestartete Angriffsdrohnen im {monat(dro[-1]["month"])}, laut ukrainischer Luftwaffe. <a href="#drohnen">Mehr</a></span>'
             f'{verlauf("Gestartete Angriffsdrohnen pro Monat", dr)}{vormonat(dr[-1][1], dr[-2][1])}</div>')
    o.append(f'<div class="zahl"><b>{zahl(float(geb[-1]["monthly_change_km2"]))} km²</b><span>Netto-Geländegewinn Russlands im {monat(geb[-1]["month"])}, laut DeepState. <a href="#gebiet">Mehr</a></span>'
             f'{verlauf("Netto-Gebietsveränderung pro Monat", gr, " km²")}{vormonat(gr[-1][1], gr[-2][1])}</div>')
    vw = kyjiw_vorwoche(cfg["berichtswoche"], tote_k, tage_k)
    vw_text = (f'Vorwoche ({e(vw["woche"])}): {vw["tote"]} Tote an {vw["tage"]} Tag{"en" if int(vw["tage"]) != 1 else ""}'
               if vw else "Wochenwert, kein Monatsverlauf")
    o.append(f'<div class="zahl"><b>{tote_k}</b><span>Tote in Kyjiw an {tage_k} Tag{"en" if tage_k != 1 else ""} der Berichtswoche, gemeldet von Behörden. <a href="#kyjiw">Mehr</a></span>'
             f'<p class="lg-delta">{vw_text}</p></div>')
    o.append('</div>')
    o.append('<p class="lg-kz-hinweis">Linien: letzte 12 Monate, Punkt = jüngster Monat. Prozent: Veränderung zum Vormonat. Quellen und Stand in den Reitern.</p>')

    # Frontkarte (Inhalt setzt werkzeuge/front_karte.py zwischen die Marken; hier nur Platz und Überschrift)
    o.append('<h2 id="frontverlauf">Frontverlauf seit 2014</h2>')
    o.append('<p>Wie hat sich die Front seit der Annexion der Krim und dem Angriff vom 24. Februar 2022 verschoben? '
             'Die Karte zeigt acht Zeitpunkte. Sie ersetzt die <a href="#karten">Lagekarten</a> im Reiter Front nicht, sondern gibt '
             'einen groben Überblick.</p>')
    o.append(FRONTKARTE)

    # Neu seit letzter Woche: Kasten rechts neben der Einleitung, auf dem Handy direkt unter den Reitern.
    # Ohne „Link kopieren“ (data-lt="aus"), Anker #neu bleibt.
    o = bl["neu"]
    o.append(f'<h2 id="neu" class="neu-kopf" data-lt="aus">Neu seit letzter Woche'
             f'<small>Berichtswoche {e(cfg["berichtswoche"])} · Stand {datum(cfg["stand"])}</small></h2>')
    # Die ersten NEU_KERN Punkte hervorgehoben, weitere darunter als „Außerdem“ (Nachbesserung 30.12.2026, Startwert 4).
    # Reihenfolge = Reihenfolge in neu_seit_letzter_woche.csv: die wichtigsten Punkte nach oben.
    def neu_li(r):
        ziel = ANKER.get(r["anker"], "")
        weiter = f' <a class="lg-abschnitt" href="#{ziel}">zum Abschnitt</a>' if ziel else ""
        return f'<li><b>{e(r["bereich"])}:</b> {e(r["text"])} <span class="lg-quelle">Quelle: {link(r["quelle"], r["quelle_url"])}</span>{weiter}</li>'
    o.append('<ul class="lg-neu">')
    o.extend(neu_li(r) for r in neu[:NEU_KERN])
    o.append('</ul>')
    if len(neu) > NEU_KERN:
        o.append('<p class="lg-neu-mehr-kopf">Außerdem</p><ul class="lg-neu lg-neu-mehr">')
        o.extend(neu_li(r) for r in neu[NEU_KERN:])
        o.append('</ul>')

    # Zivile Opfer
    o = bl["opfer"]
    o.append('<h2 id="zivil">Zivile Opfer</h2>')
    o.append(f'<p>Von der UN-Menschenrechtsmission in der Ukraine (HRMMU) verifizierte getötete und verletzte Zivilisten pro Monat, {z1["monat"][:4]}, in zwei Grafiken mit je eigener Achse. '
             f'Alle Monate stehen so, wie sie der neueste Bericht angibt ({e(cfg["zivil_bericht"])}); frühere Monate werden dort meist nach oben korrigiert. '
             'Ein neuer Monatswert erscheint meist um den 15. des Folgemonats.</p>')
    o.append('<figure class="lg-fig">')
    o.append('<p class="lg-klein-titel">Getötet</p>')
    o.append(saeulen("zv", "Von der UN verifizierte getötete Zivilisten pro Monat", [(r["monat"], int(r["getoetet"])) for r in zivil], h=200))
    o.append('<p class="lg-klein-titel">Verletzt</p>')
    o.append(saeulen("zvv", "Von der UN verifizierte verletzte Zivilisten pro Monat", [(r["monat"], int(r["verletzt"])) for r in zivil], h=200, klasse="lg-verletzt"))
    o.append(f'<figcaption>Quelle: UN Human Rights Monitoring Mission in Ukraine (HRMMU), <a href="{e(z1["quelle_url"])}">Monatsbericht</a>, Tabelle nach Monaten. '
             'Gegencheck: <a href="https://visua.no/en/charts/ohchr-civilian-casualties/">visua.no</a>. Mindestwerte: Nur einzeln verifizierte Fälle zählen.</figcaption>')
    o.append('<details class="belege"><summary>Werte als Tabelle</summary>')
    o.append(tabelle(["Monat", "Getötet", "Verletzt", "Stand laut"],
                     [[monat(r["monat"]), zahl(r["getoetet"]), zahl(r["verletzt"]), link(r["stand_laut"], r["quelle_url"])] for r in zivil]))
    o.append('</details></figure>')
    o.append(stand_zeile("zivil", ds, monat(z1["monat"])))
    o.append(so_lesen("Getötete Zivilisten je Monat, die die UN-Menschenrechtsmission einzeln verifiziert hat.",
                      "Es ist die einzige unabhängig geprüfte Monatsreihe zu zivilen Opfern.",
                      "Die tatsächliche Gesamtzahl. Nicht verifizierte Fälle fehlen, besonders aus den von Russland besetzten Gebieten. Ein niedriger letzter Monat kann auch an noch fehlenden Verifizierungen liegen."))

    # Kyjiw
    o = bl["luftkrieg"]
    o.append('<h2 id="kyjiw">Kyjiw: Angriffe mit Toten in der Berichtswoche</h2>')
    o.append(f'<p>Behörden und Medien meldeten an {tage_k} Tag{"en" if tage_k != 1 else ""} der Berichtswoche Tote in Kyjiw, insgesamt mindestens {tote_k}. '
             'Näherung: Eine amtliche Tageszahl nur für Kyjiw gibt es nicht. Tote sind Mindestwerte aus Medienberichten, die sich auf Behörden berufen.</p>')
    o.append(tabelle(["Datum", "Ereignis", "Tote", "Verletzte", "Quelle"],
                     [[datum(r["datum"]), e(r["ereignis"]), e(r["getoetet"]), e(r["verletzt"]),
                       f'{link(r["quelle"], r["quelle_url"])}' + ("" if int(r["belege"] or 0) >= 2 else ' <span class="eine">eine Quelle</span>')]
                      for r in kyjiw], "lg-kyjiw"))
    if cfg.get("kyjiw_hinweis"):
        o.append(f'<p class="hinweis">{e(cfg["kyjiw_hinweis"])}</p>')
    o.append(stand_zeile("kyjiw", ds, datum(max(r["datum"] for r in kyjiw))))
    o.append(so_lesen("An wie vielen Tagen der Berichtswoche Medien unter Berufung auf Behörden Tote in Kyjiw meldeten, und die Summe dieser Toten.",
                      "Eine amtliche Tageszahl nur für Kyjiw gibt es nicht. Diese Zählung ist die nachvollziehbarste Näherung.",
                      "Die Zahl aller Angriffe auf Kyjiw, denn Angriffe ohne Tote fehlen. Auch keine endgültigen Opferzahlen, denn spätere Korrekturen der Behörden werden nicht nachgetragen."))

    # Drohnen und Raketen
    luft = ('Grundlage sind die Meldungen der ukrainischen Luftwaffe, zusammengestellt von Petro Ivaniuk '
            '(<a href="https://www.kaggle.com/datasets/piterfm/massive-missile-attacks-on-ukraine">Datensatz</a>, Lizenz CC BY-NC-SA 4.0), '
            'aufbereitet von visua.no (Pavlo Krasnomovets, Norwegisches Institut für Verteidigungsstudien, Lizenz CC BY 4.0). '
            'Quellenzeile: Luftwaffe via Petro Ivaniuk, aufbereitet von visua.no. Dieses Diagramm steht unter '
            '<a href="https://creativecommons.org/licenses/by-nc-sa/4.0/deed.de">CC BY-NC-SA 4.0</a>.')
    o.append('<h2 id="drohnen">Angriffsdrohnen pro Monat</h2>')
    o.append('<p>Von Russland gestartete Langstrecken-Angriffsdrohnen gegen die ganze Ukraine, letzte 24 Monate. Gemeint sind Drohnen vom Typ Shahed einschließlich Düsenvarianten und Attrappen; Aufklärungsdrohnen und Lancet sind nicht enthalten. Links die Zahl gestarteter Drohnen, rechts der Anteil, den die Luftwaffe als neutralisiert meldet (abgeschossen oder elektronisch abgelenkt). Zwei Grafiken mit je eigener Achse.</p>')
    o.append('<figure class="lg-fig">')
    quote = [(r["month"], int(r["Neutralised"]) / int(r["Launched"]) * 100) for r in dro if int(r["Launched"])]
    q_unten = max(0, min(v for _, v in quote) // 10 * 10)
    o.append('<div class="lg-klein-raster">')
    o.append('<div><p class="lg-klein-titel">Gestartete Angriffsdrohnen pro Monat</p>'
             + linie("dr", "Von Russland gestartete Angriffsdrohnen pro Monat", [(r["month"], int(r["Launched"])) for r in dro]) + '</div>')
    o.append('<div><p class="lg-klein-titel">Anteil neutralisierter Drohnen in %</p>'
             + linie("dq", "Anteil der nach Angabe der Luftwaffe neutralisierten Drohnen in Prozent", quote, einheit=" %", unten=q_unten, oben=100, schritte=len(range(int(q_unten), 100, 10)) if q_unten < 100 else 1) + '</div>')
    o.append('</div>')
    o.append(f'<figcaption>{luft} <a href="https://visua.no/en/charts/attacks-ua-drones/">Quelle und Methodik bei visua.no</a>.</figcaption>')
    o.append('<details class="belege"><summary>Werte als Tabelle</summary>')
    o.append(tabelle(["Monat", "Gestartet", "Neutralisiert", "Anteil neutralisiert"], [[monat(r["month"]), zahl(r["Launched"]), zahl(r["Neutralised"]), (zahl(int(r["Neutralised"]) / int(r["Launched"]) * 100) + " %") if int(r["Launched"]) else "–"] for r in dro]))
    o.append('</details></figure>')
    o.append(stand_zeile("drohnen", ds, monat(dro[-1]["month"])))
    o.append(so_lesen("Von der Luftwaffe gemeldete gestartete Langstrecken-Angriffsdrohnen gegen die ganze Ukraine pro Monat, Attrappen eingeschlossen.",
                      "Die Reihe zeigt Umfang und Trend der Fernangriffe über zwei Jahre.",
                      "Treffer, Schäden oder Angriffe auf einzelne Städte. Die Zahl der neutralisierten Drohnen ist eine Angabe der Luftwaffe und nicht unabhängig geprüft. Die Werte sind Untergrenzen: Einzelstarts außerhalb großer Angriffe fehlen."))
    # Die geopolitische Rolle der Drohnen steht im eigenen Reiter „Drohnen“ (von Hand gepflegt, außerhalb der LAGE-Blöcke)
    o.append('<p class="hinweis">Was Drohnen seit 2022 militärisch und geopolitisch verändert haben, steht im Reiter <a href="#drohnenkrieg">Drohnen</a>.</p>')

    o.append('<h2 id="raketen">Raketen pro Monat</h2>')
    o.append('<p>Von Russland gestartete Raketen aller Typen gegen die ganze Ukraine laut Luftwaffenmeldungen, letzte 24 Monate. Die Linie zeigt gestartete Raketen; neutralisierte stehen in der Tabelle. Eine Abfangquote zeigen wir wegen des Bruchs in der Reihe nicht.</p>')
    o.append('<p class="kasten"><span class="marke">Bruch in der Reihe</span>Seit dem 9. August 2026 nennt die Luftwaffe in ihren Tagesberichten meist keine Raketenzahlen mehr, nur noch die Typen; Monatssummen gestarteter ballistischer Raketen will sie weiter veröffentlichen. Werte ab August sind deshalb Untergrenzen, der Rückgang ist vor allem eine Folge der Meldepraxis. <a href="https://visua.no/en/charts/attacks-ua-missiles/">visua.no, Änderungsprotokoll 13.08.2026</a> · <a href="https://kyivindependent.com/ukraines-air-force-faces-backlash-as-it-stops-publishing-russian-ballistic-missile-figures">Kyiv Independent</a></p>')
    o.append('<figure class="lg-fig">')
    o.append('<div class="lg-klein-raster"><div><p class="lg-klein-titel">Gestartete Raketen pro Monat</p>'
             + linie("rk", "Von Russland gestartete Raketen pro Monat", [(r["month"], int(r["Launched"])) for r in rak]) + '</div></div>')
    o.append(f'<figcaption>{luft} <a href="https://visua.no/en/charts/attacks-ua-missiles/">Quelle und Methodik bei visua.no</a>.</figcaption>')
    o.append('<details class="belege"><summary>Werte als Tabelle</summary>')
    o.append(tabelle(["Monat", "Gestartet", "Neutralisiert"], [[monat(r["month"]), zahl(r["Launched"]), zahl(r["Neutralised"])] for r in rak]))
    o.append('</details></figure>')
    o.append(stand_zeile("raketen", ds, monat(rak[-1]["month"])))
    o.append(so_lesen("Von der Luftwaffe gemeldete gestartete Raketen aller Typen gegen die ganze Ukraine pro Monat.",
                      "Zusammen mit der Drohnenreihe ergibt sich das Bild der Fernangriffe.",
                      "Einen echten Rückgang ab August 2026 (siehe Bruch in der Reihe). Auch keine Treffer oder Schäden."))

    # Gebiet
    o = bl["front"]
    o.append('<h2 id="gebiet">Gebietsveränderung an der Front</h2>')
    o.append('<p>Netto-Veränderung der von Russland kontrollierten Fläche pro Monat in km², letzte 24 Monate. Über null: Russland hat Gelände gewonnen; unter null: die Ukraine. Krim und die vor 2022 besetzten Gebiete sind ausgenommen.</p>')
    letzt_ua = next((r["month"] for r in reversed(lies("visua_gebiet_monat.csv")) if float(r["monthly_change_km2"]) < 0), None)
    o.append('<figure class="lg-fig">')
    o.append('<p class="lg-legende"><span class="lg-sw lg-ru"></span>Gewinn Russlands <span class="lg-sw lg-ua"></span>Gewinn der Ukraine'
             + (f' <small>(letzter Monat mit ukrainischem Netto-Gewinn: {monat(letzt_ua)})</small>' if letzt_ua else '') + '</p>')
    o.append(saeulen("gb", "Netto-Gebietsveränderung pro Monat in Quadratkilometern", [(r["month"], float(r["monthly_change_km2"])) for r in geb], einheit=" km²", plusminus=True, zweifarbig=True))
    o.append('<figcaption>Grundlage ist die Karte von <a href="https://deepstatemap.live">DeepStateMap.live</a> (ukrainisches OSINT-Projekt, also Auswertung offener Quellen; eigene Einschätzung, teils mit Angaben ukrainischer Einheiten), '
             'aufbereitet von visua.no (Pavlo Krasnomovets), Lizenz <a href="https://creativecommons.org/licenses/by/4.0/deed.de">CC BY 4.0</a>. '
             'Quellenzeile: DeepState, aufbereitet von visua.no. DeepState verzögert nach eigener Aussage Aktualisierungen bei ukrainischen Vorstößen. '
             '<a href="https://visua.no/en/charts/deepstate-monthly-change/">Quelle und Methodik bei visua.no</a>.</figcaption>')
    o.append('<details class="belege"><summary>Werte als Tabelle</summary>')
    o.append(tabelle(["Monat", "Veränderung (km²)"], [[monat(r["month"]), zahl(float(r["monthly_change_km2"]), 2)] for r in geb]))
    o.append('</details></figure>')
    o.append(stand_zeile("gebiet", ds, monat(geb[-1]["month"])))
    o.append(so_lesen("Die monatliche Netto-Veränderung der von Russland kontrollierten Fläche laut DeepState-Karte.",
                      "Sie zeigt Tempo und Richtung der Frontbewegung in einer Zahl.",
                      "Verluste, Kampfintensität oder die militärische Bedeutung eines Geländes. Wenig Fläche kann um wichtige Orte gehen. Andere Lagekarten ziehen die Front teils anders."))

    # Meldungen
    o = bl["meldungen"]
    o.append('<h2 id="meldungen">Meldungen und Fachanalysen</h2>')
    o.append('<p>Kennzeichnung: „Zitat“ ist wörtlich, „eigene Zusammenfassung“ ist eine Kurzfassung der Redaktion (mit KI-Unterstützung erstellt), „Hinweis“ heißt: nur Auszug gelesen, Inhalt nicht geprüft. Zitate des ISW stehen mit der vom ISW verlangten Quellenzeile.</p>')
    bereiche = []
    for r in punkte:
        if r["bereich"] not in bereiche:
            bereiche.append(r["bereich"])
    osint = lies("osint_recherchen.csv") if (DATEN / "osint_recherchen.csv").exists() else []
    o.insert(0, kapitelliste([(anker(b), b) for b in bereiche] + ([("m-osint", "OSINT-Recherchen")] if osint else [])))
    for b in bereiche:
        o.append(f'<h3 id="{anker(b)}">{e(b)}</h3><ul class="lg-punkte">')
        for r in (p for p in punkte if p["bereich"] == b):
            q = link(r["quelle"], r["quelle_url"])
            text = e(r["text"])
            if r["typ"].strip().lower() == "zitat":
                text = f'<q class="lg-zitat">{text.strip("„“\"")}</q>'
            o.append(f'<li><time>{stand_datum(r["datum"])}</time> <span class="marke">{e(r["typ"])}</span> {text} <span class="lg-quelle">{q}</span></li>')
        o.append('</ul>')
    o.append(stand_zeile("wochenpunkte", ds, datum(max(r["datum"] for r in punkte))))

    # OSINT-Recherchen (Bellingcat, seit 02.01.2027): nur Link, Datum und eigene Kurzfassung, keine Bilder oder Karten.
    # Höchstens OSINT_MAX Einträge, neueste zuerst; Pflege im Wochenlauf (Ablaufdatei W2).
    if osint:
        o.append('<h3 id="m-osint">OSINT-Recherchen</h3>')
        o.append('<p>Ausgewählte Recherchen aus offenen Quellen (Fotos, Videos, Satellitenbilder, Schiffsdaten) mit klarem Bezug zum Krieg. '
                 'Die Texte sind eigene Kurzfassungen der Redaktion (mit KI-Unterstützung erstellt); Bilder und Karten übernehmen wir nicht, bitte im Original ansehen. '
                 'Jede Recherche zählt hier als eine Quelle. Zahlen daraus gelten erst mit einer zweiten, unabhängigen Quelle als ausreichend belegt.</p>')
        o.append('<ul class="lg-punkte">')
        for r in sorted(osint, key=lambda r: r["datum"], reverse=True)[:OSINT_MAX]:
            o.append(f'<li><time>{datum(r["datum"])}</time> <span class="marke">eigene Zusammenfassung</span> {e(r["text"])} '
                     f'<span class="lg-quelle"><a href="{e(r["url"])}" lang="en">{e(r["titel"])}</a>, {e(r["quelle"])}, <span class="eine">eine Quelle</span></span></li>')
        o.append('</ul>')
        o.append(stand_zeile("osint", ds, datum(max(r["datum"] for r in osint))))

    # Soldaten
    o = bl["opfer"]
    o.append('<h2 id="soldaten">Getötete ukrainische Soldaten: einzelne offizielle Angaben</h2>')
    o.append('<p>Es gibt keine laufende amtliche Statistik, nur einzelne Angaben des Präsidenten. Sie gelten als zu niedrig. Aktualisierung jeweils zum 15. des Monats. '
             f'{e(cfg.get("militaer_hinweis", ""))}</p>')
    o.append(tabelle(["Stand", "Getötete Soldaten", "Angabe von", "Berichtet von"],
                     [[stand_datum(r["datum"]), zahl(r["getoetete_soldaten"]), e(r["wer"]), link(r["berichtet_von"], r["quelle_url"])] for r in militaer]))
    o.append(stand_zeile("militaer", ds, stand_datum(m_last["datum"])))
    o.append(so_lesen("Einzelne öffentliche Angaben des ukrainischen Präsidenten zu getöteten Soldaten, mit Datum.",
                      "Eine laufende amtliche Statistik gibt es nicht. Diese Angaben sind die einzigen offiziellen Werte.",
                      "Einen Verlauf zwischen den Angaben oder die tatsächliche Zahl."))

    # Archivkarte Bellingcat (seit 02.01.2027), nur verlinkt
    o.append('<h2 id="karte-zivil">Zum Nachschlagen: Karte ziviler Schäden</h2>')
    o.append('<p><a href="https://ukraine.bellingcat.com/" lang="en">Civilian Harm in Ukraine TimeMap</a> von Bellingcat: einzeln geortete Angriffe auf Wohnhäuser, Schulen, '
             'Krankenhäuser und andere zivile Orte seit Februar 2022, mit Links zu den Originalaufnahmen. Die Karte ist ein Archiv: Laut Hinweis auf der Karte kommen seit '
             'August 2025 keine neuen Fälle hinzu (ein Bellingcat-Artikel vom 24.02.2026 nennt Dezember 2025 als Ende). Sie zeigt nur Fälle, die sich sicher orten ließen, '
             'keine Gesamtzahl und keine geprüfte Verantwortung. Für Opferzahlen gilt oben die UN-Reihe. Nur verlinkt, Inhalte werden hier nicht übernommen. '
             '<span class="stand">Geprüft 02.01.2027.</span></p>')

    # Datenstand
    o = bl["datenstand"]
    o.append('<h2 id="datenstand">Datenstand</h2>')
    o.append(tabelle(["Reihe", "Abruf", "Nächste Prüfung", "Rhythmus"],
                     [[e(r["titel"]), datum(r["abruf"]), f'<span class="ds-naechste" data-naechste="{e(r["naechste_pruefung"])}">{datum(r["naechste_pruefung"])}</span>', e(r["rhythmus"])] for r in ds.values()], "lg-ds"))
    o.append('<p class="hinweis">„Überfällig“ erscheint, wenn die geplante Prüfung verstrichen ist, ohne dass das Datum fortgeschrieben wurde (Anzeige nur mit JavaScript).</p>')
    return {b: "\n".join(v) for b, v in bl.items()}


def main():
    p = SEITE / "index.html"
    t = p.read_text(encoding="utf-8")
    # bestehende Frontkarte übernehmen, damit lage.py sie beim Neubau nicht löscht
    fk = re.search(r"<!-- frontkarte:anfang -->.*?<!-- frontkarte:ende -->", t, flags=re.S)
    fk = fk.group(0) if fk else "<!-- frontkarte:anfang -->\n<!-- frontkarte:ende -->"
    for name, inhalt in baue().items():
        inhalt = inhalt.replace(FRONTKARTE, fk)
        t, n = re.subn(rf"(<!-- LAGE-START {name} -->\n).*?(<!-- LAGE-ENDE {name} -->)",
                       lambda m: m.group(1) + inhalt + "\n" + m.group(2), t, flags=re.S)
        if n != 1:
            raise SystemExit(f"Marken LAGE-START/LAGE-ENDE {name} nicht genau einmal gefunden")
    if t.count("<!-- frontkarte:anfang -->") != 1:
        raise SystemExit("Frontkarte nicht genau einmal auf der Seite")
    p.write_text(t, encoding="utf-8")
    print("index.html aktualisiert")


if __name__ == "__main__":
    main()
