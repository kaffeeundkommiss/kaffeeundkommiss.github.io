#!/usr/bin/env python3
"""Baut die Seite wirtschaft/index.html („Versprochen und gemessen“) aus wirtschaft/daten/*.json.

Aufruf aus dem Wurzelverzeichnis des Repos:
  python3 werkzeuge/wirtschaft.py --abruf   BA-Zeitreihe neu laden (arbeitsmarkt.json), dann bauen
  python3 werkzeuge/wirtschaft.py           nur bauen

Daten:
  wirtschaft/daten/ziele.json        Zielkatalog, Status, Messwerte mit Quellenverweisen [q:id]
  wirtschaft/daten/quellen.json      Quellenliste
  wirtschaft/daten/arbeitsmarkt.json Arbeitslose und Quoten (Deutschland, Sachsen-Anhalt), von --abruf geschrieben

Regeln (siehe Reiter „Methodik“ auf der Seite):
  Typ B (beziffert) bekommt eine Ampel, Typ R (Richtungsziel) nur die Entwicklung,
  Typ M (Maßnahme) nur den Status. Migration und Rundfunk nie mit Ampel.
"""
import datetime
import html
import json
import re
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
DATEN = WURZEL / "wirtschaft" / "daten"
SEITE = WURZEL / "wirtschaft" / "index.html"

BA_URL = ("https://statistik.arbeitsagentur.de/Statistikdaten/Detail/Aktuell/iiia4/zr-alo-bl/"
          "zr-alo-bl-dwolr-0-xlsx.xlsx?__blob=publicationFile&v=1")
REGIONEN = ["Deutschland", "Sachsen-Anhalt"]
MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August",
          "September", "Oktober", "November", "Dezember"]
MON_KURZ = ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"]

REITER = [
    ("ueberblick", "Überblick", "kapitel"),
    ("arbeitsmarkt", "Arbeitsmarkt", "kapitel"),
    ("wanderung", "Wanderung", "kapitel"),
    ("land", "Ländlicher Raum", "kapitel"),
    ("infrastruktur", "Infrastruktur", "kapitel"),
    ("migration", "Migration", "kapitel"),
    ("rundfunk", "Rundfunk", "kapitel"),
    ("methodik", "Methodik", "nachschlagen"),
    ("quellen", "Quellen", "nachschlagen"),
]
TYP_TEXT = {"B": "beziffertes Ziel, mit Ampel", "R": "Richtungsziel, nur Entwicklung",
            "M": "Maßnahme, nur Status"}
AMPEL = {"erreicht", "offen", "nicht-erreicht", "nicht-messbar"}


# ---------------------------------------------------------------- Abruf

def abruf_ba():
    """Lädt die BA-Zeitreihe (Tabelle 1.1) und schreibt arbeitsmarkt.json."""
    import openpyxl  # nur für den Abruf nötig

    daten = None
    for versuch, pause in enumerate([0, 20, 60, 120]):
        if pause:
            print(f"BA: warte {pause} s (Versuch {versuch + 1})")
            time.sleep(pause)
        try:
            req = urllib.request.Request(BA_URL, headers={"User-Agent": "kk-wirtschaft-monitor"})
            with urllib.request.urlopen(req, timeout=60) as r:
                daten = r.read()
            break
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            print("BA: 429 (zu viele Anfragen)")
    if daten is None:
        sys.exit("BA-Zeitreihe nicht abrufbar (429). Später erneut versuchen.")

    with tempfile.NamedTemporaryFile(suffix=".xlsx") as f:
        f.write(daten)
        f.flush()
        wb = openpyxl.load_workbook(f.name, read_only=True, data_only=True)
        zeilen = list(wb["1.1"].iter_rows(values_only=True))

    kopf = None
    for z in zeilen[:12]:
        if z and z[0] == "Berichtsmonat":
            kopf = list(z)
            break
    if not kopf:
        sys.exit("BA-Tabelle: Kopfzeile „Berichtsmonat“ nicht gefunden, Aufbau geändert?")

    datenstand = ""
    reihen = {}
    for reg in REGIONEN:
        if reg not in kopf:
            sys.exit(f"BA-Tabelle: Spalte {reg} fehlt")
        c = kopf.index(reg)
        reihe = []
        for z in zeilen:
            lab = z[0] if z else None
            if not isinstance(lab, str):
                continue
            lab = lab.strip()
            if lab.startswith("Datenstand:"):
                datenstand = lab.split(":", 1)[1].strip()
                continue
            m = re.fullmatch(r"(\S+) (\d{4})", lab)
            if not m or m.group(1) not in MONATE or int(m.group(2)) < 2024:
                continue
            bestand, quote = z[c], z[c + 1]
            if not isinstance(bestand, (int, float)) or not isinstance(quote, (int, float)):
                continue  # noch nicht veröffentlicht ("...")
            reihe.append({"monat": f"{m.group(2)}-{MONATE.index(m.group(1)) + 1:02d}",
                          "arbeitslose": int(bestand), "quote": round(float(quote), 1)})
        reihen[reg] = reihe

    aus = {
        "_hinweis": "Von werkzeuge/wirtschaft.py --abruf geschrieben. Quote = bezogen auf alle zivilen Erwerbspersonen.",
        "quelle": "ba-zr",
        "abruf": datetime.date.today().strftime("%d.%m.%Y"),
        "datenstand_ba": datenstand,
        "reihen": reihen,
    }
    (DATEN / "arbeitsmarkt.json").write_text(json.dumps(aus, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    letzte = reihen["Deutschland"][-1]
    print(f"BA: {len(reihen['Deutschland'])} Monate, zuletzt {letzte['monat']} "
          f"(Deutschland {letzte['quote']} %), Datenstand {datenstand}")


# ---------------------------------------------------------------- Hilfen

def e(t):
    return html.escape(str(t), quote=True)


def zahl(x, nachkomma=0):
    s = f"{x:,.{nachkomma}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def monat_lang(ym):
    j, m = ym.split("-")
    return f"{MONATE[int(m) - 1]} {j}"


def monat_kurz(ym):
    j, m = ym.split("-")
    return f"{MON_KURZ[int(m) - 1]} {j[2:]}"


class Belege:
    """Setzt [q:id] in nummerierte Verweise um."""

    def __init__(self, quellen):
        self.quellen = quellen
        self.nr = {q["id"]: i + 1 for i, q in enumerate(quellen)}

    def verweis(self, qid):
        if qid not in self.nr:
            sys.exit(f"Unbekannte Quelle {qid}")
        return f'<span class="q"><a href="#q-{qid}">[{self.nr[qid]}]</a></span>'

    def text(self, t):
        teile = re.split(r"\[q:([\w-]+)\]", t)
        aus = []
        for i, teil in enumerate(teile):
            if i % 2:
                aus.append(self.verweis(teil))
            else:
                aus.append(e(teil))
        s = "".join(aus)
        return re.sub(r"\s+(<span class=\"q\">)", r"\1", s)


# ---------------------------------------------------------------- Arbeitsmarkt

def alq_vergleich(am, reg):
    r = am["reihen"][reg]
    letzt = r[-1]
    j, m = letzt["monat"].split("-")
    vj = next((x for x in r if x["monat"] == f"{int(j) - 1}-{m}"), None)
    return letzt, vj


def alq_status(am, reg):
    letzt, vj = alq_vergleich(am, reg)
    if vj is None:
        return "basis-folgt", "Basiswert folgt"
    d = round(letzt["quote"] - vj["quote"], 1)
    if d > 0:
        return "steigt", "Arbeitslosenquote höher als vor einem Jahr"
    if d < 0:
        return "sinkt", "Arbeitslosenquote niedriger als vor einem Jahr"
    return "gleich", "Arbeitslosenquote wie vor einem Jahr"


def alq_text(am, reg, b):
    letzt, vj = alq_vergleich(am, reg)
    name = "Deutschland" if reg == "Deutschland" else "Sachsen-Anhalt"
    t = (f"Arbeitslosenquote {name} im {monat_lang(letzt['monat'])}: {zahl(letzt['quote'], 1)} % "
         f"({zahl(letzt['arbeitslose'])} Arbeitslose).")
    if vj:
        t += (f" Ein Jahr zuvor: {zahl(vj['quote'], 1)} % ({zahl(vj['arbeitslose'])}).")
    t += " [q:ba-zr] [q:ba-amr15]" if reg == "Sachsen-Anhalt" else " [q:ba-zr] [q:ba-start]"
    return b.text(t)


def alq_einordnung(am, reg):
    letzt, vj = alq_vergleich(am, reg)
    if not vj:
        return "Für einen Vorjahresvergleich fehlt der Wert von vor einem Jahr."
    d = round(letzt["quote"] - vj["quote"], 1)
    if d == 0:
        return f"Die Arbeitslosenquote liegt mit {zahl(letzt['quote'], 1)} % auf dem Stand des Vorjahresmonats."
    richtung = "über" if d > 0 else "unter"
    return (f"Die Arbeitslosenquote liegt mit {zahl(letzt['quote'], 1)} % um {zahl(abs(d), 1)} Prozentpunkte {richtung} "
            "dem Vorjahresmonat (eigene Rechnung).")


def einordnung(z, am, b):
    """Dritter Schritt jeder Zielkarte: was sich aus den gezeigten Zahlen schließen lässt (Nachbesserung 30.12.2026)."""
    t = z.get("einordnung")
    if not t:
        sys.exit(f"{z['id']}: Feld einordnung fehlt (ohne Daten: „Noch keine Einordnung möglich: …“)")
    for reg in REGIONEN:
        t = t.replace("{alq:" + reg + "}", alq_einordnung(am, reg))
    if "{alq:" in t:
        sys.exit(f"{z['id']}: unbekannter Platzhalter in einordnung")
    offen = " z-einordnung-offen" if t.startswith("Noch keine Einordnung möglich") else ""
    return f'<p class="z-zwischen">Einordnung</p><p class="z-einordnung{offen}">{b.text(t)}</p>'


def alq_grafik(am):
    de = am["reihen"]["Deutschland"]
    st = am["reihen"]["Sachsen-Anhalt"]
    ab = next(i for i, x in enumerate(de) if x["monat"] >= "2025-01")
    de, st = de[ab:], st[ab:]
    werte = [x["quote"] for x in de + st]
    lo, hi = int(min(werte)) - 1, int(max(werte)) + 1
    B, H, L, R, O, U = 760, 280, 44, 16, 14, 34
    n = len(de)

    def px(i):
        return L + (B - L - R) * i / max(n - 1, 1)

    def py(v):
        return O + (H - O - U) * (hi - v) / (hi - lo)

    g = [f'<svg class="wi-svg" viewBox="0 0 {B} {H}" role="img" aria-labelledby="alq-t alq-d">',
         '<title id="alq-t">Arbeitslosenquote Deutschland und Sachsen-Anhalt</title>',
         f'<desc id="alq-d">Liniendiagramm, Monatswerte {monat_lang(de[0]["monat"])} bis {monat_lang(de[-1]["monat"])}. '
         f'Deutschland zuletzt {zahl(de[-1]["quote"], 1)} %, Sachsen-Anhalt zuletzt {zahl(st[-1]["quote"], 1)} %.</desc>']
    for v in range(lo, hi + 1):
        y = py(v)
        g.append(f'<line class="wi-gitter" x1="{L}" x2="{B - R}" y1="{y:.1f}" y2="{y:.1f}"/>')
        g.append(f'<text class="wi-ach" x="{L - 6}" y="{y + 5:.1f}" text-anchor="end">{v}</text>')
    for i, x in enumerate(de):
        if x["monat"].endswith(("-01", "-07")):
            g.append(f'<text class="wi-ach" x="{px(i):.1f}" y="{H - 10}" text-anchor="middle">{monat_kurz(x["monat"])}</text>')
    for cls, reihe in (("wi-de", de), ("wi-st", st)):
        pts = " ".join(f"{px(i):.1f},{py(x['quote']):.1f}" for i, x in enumerate(reihe))
        g.append(f'<polyline class="{cls}" points="{pts}"/>')
        g.append(f'<circle class="{cls}-p" cx="{px(n - 1):.1f}" cy="{py(reihe[-1]["quote"]):.1f}" r="4"/>')
    g.append(f'<text class="wi-ach" x="{L}" y="{O - 2}">%</text>')
    g.append("</svg>")
    return "".join(g)


def alq_tabelle(am):
    de = {x["monat"]: x for x in am["reihen"]["Deutschland"]}
    st = {x["monat"]: x for x in am["reihen"]["Sachsen-Anhalt"]}
    monate = sorted(k for k in de if k >= "2025-01")[::-1]
    z = ['<div class="tab"><table><thead><tr><th scope="col">Monat</th><th scope="col">Deutschland, Quote</th><th scope="col">Deutschland, Arbeitslose</th>'
         '<th scope="col">Sachsen-Anhalt, Quote</th><th scope="col">Sachsen-Anhalt, Arbeitslose</th></tr></thead><tbody>']
    for k in monate:
        a, s = de[k], st.get(k)
        z.append(f"<tr><td>{monat_lang(k)}</td><td>{zahl(a['quote'], 1)} %</td><td>{zahl(a['arbeitslose'])}</td>"
                 f"<td>{zahl(s['quote'], 1) + ' %' if s else '–'}</td><td>{zahl(s['arbeitslose']) if s else '–'}</td></tr>")
    z.append("</tbody></table></div>")
    return "".join(z)


# ---------------------------------------------------------------- Ziele

def status_von(z, am):
    art, text = z["status"]["art"], z["status"]["text"]
    if art == "auto-alq-de":
        art, text = alq_status(am, "Deutschland")
    elif art == "auto-alq-st":
        art, text = alq_status(am, "Sachsen-Anhalt")
    if z["typ"] == "B" and art not in AMPEL:
        sys.exit(f"{z['id']}: Typ B braucht einen Ampel-Status")
    if z["typ"] != "B" and art in AMPEL - {"offen"}:
        sys.exit(f"{z['id']}: nur Typ B bekommt eine Ampel")
    if z["reiter"] in ("migration", "rundfunk") and art in AMPEL - {"offen"}:
        sys.exit(f"{z['id']}: Migration und Rundfunk ohne Ampel")
    return art, text


def plakette(z, am):
    art, text = status_von(z, am)
    klasse = "ampel" if z["typ"] == "B" else "lage"
    return f'<span class="st {klasse} st-{art}">{e(text)}</span>'


def asyl_text(asyl, b):
    j = asyl["jahr_bis"]
    return b.text(f"{j['zeitraum']}: {zahl(j['neuzugaenge'])} Neuzugänge in das Asylsystem, davon "
                  f"{zahl(j['erstantraege'])} Erstanträge [q:{j['q']}]. Monatswerte in der Tabelle unten.")


def asyl_tabelle(asyl, b):
    z = ['<div class="tab"><table><thead><tr><th scope="col">Monat</th><th scope="col">Asylerstanträge</th>'
         '<th scope="col">Neuzugänge in das Asylsystem</th><th scope="col">Quelle</th></tr></thead><tbody>']
    for m in asyl["monate"]:
        nz = zahl(m["neuzugaenge"]) if m["neuzugaenge"] is not None else "–"
        z.append(f"<tr><td>{e(m['monat'])}</td><td>{zahl(m['erstantraege'])}</td><td>{nz}</td>"
                 f"<td>{b.verweis(m['q'])}</td></tr>")
    z.append("</tbody></table></div>")
    return "".join(z)


def karte(z, am, asyl, b):
    teile = [f'<article class="ziel" id="z-{z["id"]}">',
             '<div class="z-kopf">',
             f'<span class="z-nr">{e(z["id"])}</span><span class="z-ebene z-{z["ebene"].lower()}">{e(z["ebene"])}</span>',
             f'<h3>{e(z["thema"])}</h3>{plakette(z, am)}</div>',
             '<p class="z-zwischen">Versprochen</p>',
             f'<p class="z-wortlaut">{e(z["wortlaut"])}</p>',
             f'<p class="z-fund">{e(z["fundstelle"])}{"".join(b.verweis(q) for q in z["q"])} · {TYP_TEXT[z["typ"]]}</p>',
             '<p class="z-zwischen">Gemessen</p><ul class="z-mess">']
    for g in z["gemessen"]:
        t = g["text"]
        if t.startswith("auto:alq:"):
            inhalt = alq_text(am, t.split(":", 2)[2], b)
        elif t == "auto:asyl":
            inhalt = asyl_text(asyl, b)
            g = dict(g, eine=True)
        else:
            inhalt = b.text(t)
        marke = ' <span class="eine">eine Quelle</span>' if g.get("eine") else ""
        teile.append(f"<li>{inhalt}{marke}</li>")
    teile.append("</ul>")
    if z.get("rechtsstand"):
        teile.append('<p class="z-zwischen">Rechtsstand</p><div class="tab"><table class="z-recht"><thead><tr>'
                     '<th scope="col">Datum</th><th scope="col">Gericht</th><th scope="col">Aktenzeichen</th><th scope="col">Entscheidung</th></tr></thead><tbody>')
        for r in z["rechtsstand"]:
            marke = ' <span class="eine">eine Quelle</span>' if r.get("eine") else ""
            teile.append(f"<tr><td>{e(r['datum'])}</td><td>{e(r['gericht'])}</td><td>{e(r['az'])}</td>"
                         f"<td>{e(r['text'])}{''.join(b.verweis(q) for q in r['q'])}{marke}</td></tr>")
        teile.append("</tbody></table></div>")
    if z.get("schritte"):
        teile.append('<p class="z-zwischen">Schritte</p><ol class="z-schritte">')
        for s in z["schritte"]:
            kl = "erledigt" if s["erledigt"] else "offen"
            datum = f' <span class="datum">{e(s["datum"])}</span>' if s["datum"] else ""
            zeichen = "erledigt" if s["erledigt"] else "ausstehend"
            teile.append(f'<li class="{kl}">{e(s["text"])}{datum} <span class="z-schritt-st">{zeichen}</span></li>')
        teile.append("</ol>")
        if z.get("schritte_hinweis"):
            teile.append(f'<p class="hinweis">{b.text(z["schritte_hinweis"])}</p>')
    teile.append(einordnung(z, am, b))
    teile.append(f'<p class="z-naechste"><b>Nächste Prüfung:</b> {e(z["naechste"])}</p></article>')
    return "".join(teile)


# ---------------------------------------------------------------- Seite

def baue():
    zd = json.loads((DATEN / "ziele.json").read_text(encoding="utf-8"))
    quellen = json.loads((DATEN / "quellen.json").read_text(encoding="utf-8"))["quellen"]
    am = json.loads((DATEN / "arbeitsmarkt.json").read_text(encoding="utf-8"))
    b = Belege(quellen)
    ziele, asyl = zd["ziele"], zd["asyl"]
    stand, naechster = zd["stand"], zd["naechster_lauf"]
    je = {r[0]: [z for z in ziele if z["reiter"] == r[0]] for r in REITER}
    karten = {k: "".join(karte(z, am, asyl, b) for z in v) for k, v in je.items()}

    de_l, de_vj = alq_vergleich(am, "Deutschland")
    st_l, st_vj = alq_vergleich(am, "Sachsen-Anhalt")

    def delta(l, vj):
        if not vj:
            return ""
        d = round(l["quote"] - vj["quote"], 1)
        zeichen = "+" if d > 0 else ("−" if d < 0 else "±")
        return f'<p class="wi-delta">{zeichen}{zahl(abs(d), 1)} Punkte zum Vorjahresmonat</p>'

    kacheln = (
        '<div class="zahlen">'
        f'<div class="zahl"><b>{zahl(de_l["quote"], 1)} %</b><span>Arbeitslosenquote Deutschland, {monat_lang(de_l["monat"])}. '
        f'<a href="#arbeitsmarkt">Mehr</a></span>{delta(de_l, de_vj)}</div>'
        f'<div class="zahl"><b>{zahl(st_l["quote"], 1)} %</b><span>Arbeitslosenquote Sachsen-Anhalt, {monat_lang(st_l["monat"])}. '
        f'<a href="#arbeitsmarkt">Mehr</a></span>{delta(st_l, st_vj)}</div>'
        '<div class="zahl"><b>13,90 €</b><span>Mindestlohn je Stunde 2026, ab 1. Januar 2027 14,60 €. '
        '<a href="#z-B2">Mehr</a></span></div>'
        '<div class="zahl"><b>+0,2 %</b><span>Wachstum des BIP 2025 in Deutschland, preisbereinigt; Sachsen-Anhalt −0,2 %. '
        '<a href="#z-B1">Mehr</a></span></div>'
        '</div>')

    # Übersicht nach Zielart getrennt (Nachbesserung 30.12.2026): erst bezifferte Ziele, dann Richtungsziele, dann Maßnahmen.
    zeilen = []
    for typ, gruppe in (("B", "Bezifferte Ziele: mit Ampel"), ("R", "Richtungsziele: nur die Entwicklung, ohne Urteil"),
                        ("M", "Maßnahmen: nur der Umsetzungsstand")):
        auswahl = [z for z in ziele if z["typ"] == typ]
        zeilen.append(f'<tr class="wi-gruppe"><th colspan="6" scope="colgroup">{e(gruppe)} ({len(auswahl)})</th></tr>')
        for z in sorted(auswahl, key=lambda z: (z["ebene"] != "Bund", int(z["id"][1:]))):
            reiter_name = next(r[1] for r in REITER if r[0] == z["reiter"])
            zeilen.append(f'<tr><td><a href="#z-{z["id"]}">{e(z["id"])}</a></td><td>{e(z["ebene"])}</td>'
                          f'<td>{e(z["thema"])}</td><td>{e(reiter_name)}</td><td>{e(z["typ"])}</td><td>{plakette(z, am)}</td></tr>')
    uebersicht = ('<div class="tab"><table class="wi-uebersicht"><thead><tr><th scope="col">Nr.</th><th scope="col">Ebene</th><th scope="col">Ziel</th>'
                  '<th scope="col">Reiter</th><th scope="col">Typ</th><th scope="col">Stand</th></tr></thead><tbody>' + "".join(zeilen) + "</tbody></table></div>")

    def bericht(id_, titel, intro, inhalt, extra=""):
        return (f'<section class="reiter-teil" id="{id_}" data-reiter="{id_}">\n<h2 id="{id_}-kopf">{e(titel)}</h2>\n'
                f'<p>{intro}</p>\n{inhalt}\n{extra}\n'
                f'<p class="datenstand">Stand {e(stand)} · nächste Auswertung {e(naechster)}</p>\n</section>\n')

    am_extra = (
        '<h3 id="alq-verlauf">Arbeitslosenquote seit Januar 2025</h3>'
        f'<figure class="wi-fig">{alq_grafik(am)}<figcaption><span class="wi-leg wi-leg-de"></span>Deutschland '
        '<span class="wi-leg wi-leg-st"></span>Sachsen-Anhalt. Arbeitslosenquote bezogen auf alle zivilen Erwerbspersonen, '
        f'in Prozent, Monatswerte, nicht saisonbereinigt. Quelle: Statistik der Bundesagentur für Arbeit{b.verweis("ba-zr")}, '
        f'Datenstand {e(am.get("datenstand_ba") or "–")}, Abruf {e(am["abruf"])}. Die Achse beginnt nicht bei null.</figcaption></figure>'
        '<details class="wi-tabelle"><summary>Alle Monatswerte als Tabelle</summary>' + alq_tabelle(am) + '</details>')

    mig_extra = (
        '<h3 id="asyl-monate">Asylanträge pro Monat</h3>' + asyl_tabelle(asyl, b) +
        '<p class="hinweis"><b>Bruch in der Zeitreihe:</b> Seit der Reform des Gemeinsamen Europäischen Asylsystems '
        '(GEAS) am 12. Juni 2026 zählt das BAMF Erst- und Folgeanträge anders. Als vergleichbare Kennzahl weist es seitdem die '
        f'„Neuzugänge in das Asylsystem“ aus: Erstanträge plus transnationale Folgeanträge und weitere Angaben{b.verweis("bamf-10")}. '
        'Monatswerte lassen sich wegen nachträglicher Änderungen nicht zu einem Jahreswert addieren.</p>')

    teile = [
        bericht("ueberblick", "Überblick",
                "Was haben sich die Bundesregierung und die Landesregierung von Sachsen-Anhalt vorgenommen, und was zeigen "
                "die Zahlen? Diese Seite stellt jedes Ziel neben die passende Kennzahl, mit Wortlaut, Fundstelle und Quelle.",
                kacheln +
                '<div class="kasten"><h3>Die beiden Maßstäbe</h3>'
                f'<p><b>Bund:</b> Koalitionsvertrag von CDU, CSU und SPD für die 21. Wahlperiode, „Verantwortung für Deutschland“ (2025){b.verweis("kv2025")}.</p>'
                '<p><b>Sachsen-Anhalt:</b> Für die Landesregierung unter Ministerpräsident Ulrich Siegmund gibt es keinen '
                'Koalitionsvertrag. Maßstab ist deshalb seine Regierungserklärung vom 15. Dezember 2026, „Vom Aufbruch zur '
                f'Veränderung: Die Vision für unser Sachsen-Anhalt“{b.verweis("re2026")}{b.verweis("lt-re")}. Eine Regierungserklärung ist eine '
                'Absichtserklärung vor dem Landtag, kein Vertrag.</p></div>'
                + warum(ziele) + so_lesen() +
                '<h3 id="alle-ziele">Alle Ziele auf einen Blick</h3>'
                '<p class="hinweis">Getrennt nach Art des Ziels. Mehr dazu im Reiter <a href="#methodik">Methodik</a>.</p>' + uebersicht +
                karten["ueberblick"]),
        bericht("arbeitsmarkt", "Arbeitsmarkt",
                "Mindestlohn, Tarifbindung, Beschäftigung und neue Arbeitsplätze. Die Arbeitslosenzahlen kommen jeden Monat "
                "von der Bundesagentur für Arbeit.", karten["arbeitsmarkt"], am_extra),
        bericht("wanderung", "Wanderung",
                "Wer zieht nach Sachsen-Anhalt, wer zieht weg? Die Wanderungsstatistik erscheint einmal im Jahr.",
                karten["wanderung"]),
        bericht("land", "Ländlicher Raum",
                "Gleichwertige Lebensverhältnisse und die ärztliche Versorgung auf dem Land.", karten["land"]),
        bericht("infrastruktur", "Infrastruktur",
                "Glasfaser, Mobilfunk, Brücken und Schiene. Die Versorgungsdaten erscheinen halbjährlich oder jährlich.",
                karten["infrastruktur"]),
        bericht("migration", "Migration",
                "Maßnahmen der Migrationspolitik, ihr Rechtsstand und die Entwicklung der Zahlen. In diesem Reiter gibt es "
                "keine Ampel, nur den Status der Maßnahme.", karten["migration"], mig_extra),
        bericht("rundfunk", "Rundfunk",
                "Der öffentlich-rechtliche Rundfunk ist Ländersache. Bund und Land stehen deshalb in getrennten Zeilen, "
                "nicht im Vergleich. Auch hier gibt es keine Ampel.", karten["rundfunk"]),
    ]
    teile.append(methodik(b, stand, naechster))
    teile.append(quellenliste(quellen))

    kopf_nav = ['<nav class="pages gruppiert" aria-label="Bereiche dieser Seite">']
    for gruppe, titel in (("kapitel", "Kapitel"), ("nachschlagen", "Nachschlagen")):
        kopf_nav.append(f'<div class="reiter-gruppe" role="group" aria-labelledby="rg-{gruppe}">'
                        f'<span class="reiter-kopf" id="rg-{gruppe}">{titel}</span>')
        for rid, name, g in REITER:
            if g == gruppe:
                kopf_nav.append(f'<a href="#{rid}" data-reiter="{rid}">{e(name)}</a>')
        kopf_nav.append("</div>")
    kopf_nav.append("</nav>")

    vorlage = (WURZEL / "werkzeuge" / "wirtschaft-vorlage.html").read_text(encoding="utf-8")
    seite = (vorlage.replace("{{REITER}}", "\n".join(kopf_nav))
             .replace("{{TEILE}}", "\n".join(teile))
             .replace("{{STAND}}", e(stand))
             .replace("{{NAECHSTER}}", e(naechster)))
    SEITE.write_text(seite, encoding="utf-8")
    print(f"geschrieben: {SEITE.relative_to(WURZEL)} ({len(ziele)} Ziele, {len(quellen)} Quellen)")


def warum(ziele):
    """Abschnitt „Warum diese Ziele?“: Herkunft der Themen und Auswahlregel (Nachbesserung 30.12.2026)."""
    n_bund = sum(z["ebene"] == "Bund" for z in ziele)
    n_land = len(ziele) - n_bund
    n_b = sum(z["typ"] == "B" for z in ziele)
    return ('<h3 id="warum">Warum diese Ziele?</h3>'
            '<p>Die Seite deckt sechs Themen ab. Arbeitsmarkt, Zu- und Abwanderung, ländlicher Raum und Infrastruktur '
            'sind die vier Themen, mit denen der Bereich Wirtschaft angekündigt wurde. Migration und öffentlich-rechtlicher '
            'Rundfunk kamen am 28. Dezember 2026 hinzu. Zwei übergreifende Ziele, Wirtschaftswachstum im Bund und der '
            'Landeshaushalt in Sachsen-Anhalt, stehen im Überblick.</p>'
            f'<p>Zu jedem Thema sind die Aussagen aus Koalitionsvertrag und Regierungserklärung aufgenommen, die sich an einer '
            f'Kennzahl oder an einem Umsetzungsschritt prüfen lassen: {n_bund} Ziele des Bundes und {n_land} des Landes. '
            'Die Auswahl ist nicht vollständig. Beide Dokumente enthalten viele weitere Vorhaben, auch zu anderen Themen. '
            f'Bezifferte Ziele sind selten, im Katalog sind es {n_b} von {len(ziele)}. Die übrigen sind Richtungsziele oder '
            'Maßnahmen.</p>')


def so_lesen():
    """Lesehilfe über der Übersicht (Nachbesserung 30.12.2026)."""
    return ('<div class="kasten wi-lesen"><h3 id="so-lesen">So lesen Sie die Seite</h3><ol class="wi-liste">'
            '<li>Jedes Ziel steht auf einer Karte mit drei Schritten: <b>Versprochen</b> (Wortlaut und Fundstelle), '
            '<b>Gemessen</b> (Kennzahl mit Quelle und Datum) und <b>Einordnung</b> (was sich aus diesen Zahlen sagen lässt '
            'und was nicht).</li>'
            '<li>Eine Ampel gibt es nur für bezifferte Ziele, die eine Zahl oder einen Termin nennen: '
            '<span class="st ampel st-erreicht">erreicht</span> <span class="st ampel st-offen">offen</span> '
            '<span class="st ampel st-nicht-erreicht">nicht erreicht</span> <span class="st ampel st-nicht-messbar">noch keine Bewertung</span>.</li>'
            '<li>Richtungsziele und Maßnahmen tragen eine gestrichelte Plakette ohne Farbe, zum Beispiel '
            '<span class="st lage st-steigt">Ausbau steigt</span> oder <span class="st lage st-angekuendigt">Angekündigt</span>. '
            'Sie beschreibt nur Entwicklung oder Umsetzungsstand, kein Urteil.</li>'
            '<li>Fehlt eine Zahl, steht das ausdrücklich da: „Basiswert folgt“ oder „Noch keine Einordnung möglich“. '
            'Die Seite schätzt keine fehlenden Werte.</li>'
            '<li>Bei Migration und Rundfunk gibt es nie eine Ampel.</li></ol></div>')


def methodik(b, stand, naechster):
    return f'''<section class="reiter-teil" id="methodik" data-reiter="methodik">
<h2 id="methodik-kopf">Methodik und Grenzen</h2>
<h3 id="m-typen">Drei Arten von Zielen</h3>
<ul class="wi-liste">
<li><b>Typ B, beziffertes Ziel:</b> Das Ziel nennt eine Zahl oder einen Termin. Es bekommt eine Ampel: <span class="st ampel st-erreicht">erreicht</span> <span class="st ampel st-offen">offen</span> <span class="st ampel st-nicht-erreicht">nicht erreicht</span>. Fehlt eine belastbare Messung, steht <span class="st ampel st-nicht-messbar">noch keine Bewertung</span>.</li>
<li><b>Typ R, Richtungsziel:</b> Das Ziel nennt nur eine Richtung („höhere Tarifbindung“). Die Seite zeigt, wie sich die passende Kennzahl entwickelt, ohne Urteil. So wird keine Regierung an einer Zahl gemessen, die sie nicht genannt hat.</li>
<li><b>Typ M, Maßnahme:</b> Ein Gesetz, eine Stelle, ein Programm. Die Seite zeigt den Status: angekündigt, beschlossen, in Kraft, gerichtlich beanstandet.</li>
</ul>
<p>Bei <b>Migration</b> und <b>Rundfunk</b> gibt es nie eine Ampel, auch nicht bei bezifferten Zielen. Dort stehen nur der Status der Maßnahme, der Rechtsstand mit Gericht, Aktenzeichen und Datum sowie die Entwicklung der Zahlen. Bewertungen von Parteien oder Verbänden kommen nicht in die Datenzeilen.</p>
<h3 id="m-basis">Basis und Takt</h3>
<p>„Monatlich“ gilt nur für den Arbeitsmarkt. Wanderung, Wirtschaftswachstum der Länder, Infrastruktur und Landesdaten erscheinen vierteljährlich, halbjährlich oder jährlich; sie werden bei der monatlichen Auswertung geprüft und eingetragen, sobald sie erscheinen. Jahreswerte für 2026 erscheinen erst im Lauf des Jahres 2027. Bis dahin ist die Basis der letzte verfügbare Wert, meist 2025; das steht jeweils dabei.</p>
<h3 id="m-quellen">Belege</h3>
<p>Ziel sind zwei voneinander unabhängige Quellen je Aussage. Bei amtlichen Statistiken ist die Statistikbehörde die Primärquelle; eine zweite Quelle (Bericht des Landesamts, Agenturmeldung, Fachportal) prüft, ob die Zahl richtig wiedergegeben ist. Angaben mit nur einer Quelle sind mit <span class="eine">eine Quelle</span> markiert. Wörtliche Zitate aus Koalitionsvertrag und Regierungserklärung stehen in Anführungszeichen; Seitenangaben beim Koalitionsvertrag sind Seiten der PDF-Datei. Eigene Rechnungen sind als solche gekennzeichnet.</p>
<h3 id="m-brueche">Brüche in Zeitreihen</h3>
<ul class="wi-liste">
<li><b>Asylanträge:</b> Seit der GEAS-Reform am 12. Juni 2026 zählt das BAMF Erst- und Folgeanträge anders. Vergleichbar mit früheren Erstanträgen sind die „Neuzugänge in das Asylsystem“{b.verweis("bamf-10")}.</li>
<li><b>Glasfaser:</b> Ab der Erhebung Mitte 2026 ist die Vergleichbarkeit einiger Technologien im Breitbandatlas eingeschränkt{b.verweis("bbatlas")}.</li>
<li><b>Arbeitslosenquote:</b> Die Bundesagentur kann Werte nachträglich korrigieren. Die Seite übernimmt bei jeder Auswertung die ganze Reihe neu.</li>
</ul>
<h3 id="m-luecken">Noch offen</h3>
<p>Noch ohne Basiswert: Tarifbindung, GRW-Mittel, Mobilfunk, Brücken, Zurückweisungen, Abschiebungen, Familiennachzug, Zahnmedizin-Studienplätze, Schätzung des Potenzialwachstums. Diese Werte werden nach und nach eingetragen. Die Seite ist eine Vorabfassung; die erste reguläre Auswertung erscheint am {e(naechster)}, danach monatlich.</p>
<p class="hinweis">Nutzungshinweis Bundesagentur für Arbeit: Daten frei nutzbar mit Quellenangabe. Quelle: Statistik der Bundesagentur für Arbeit, <a href="https://statistik.arbeitsagentur.de/">statistik.arbeitsagentur.de</a>. Die Vergleiche zum Vorjahresmonat sind eigene Berechnungen.</p>
<p class="datenstand">Stand {e(stand)}</p>
</section>
'''


def quellenliste(quellen):
    z = ['<section class="reiter-teil" id="quellen" data-reiter="quellen">',
         '<h2 id="quellen-kopf">Quellen</h2>',
         '<p class="hinweis">„Auszug“ heißt: Für diese Quelle wurde bisher nur der Abschnitt mit der zitierten Angabe gelesen.</p>',
         '<ol class="quellen">']
    for q in quellen:
        aus = " Auszug." if q.get("auszug") else ""
        z.append(f'<li id="q-{e(q["id"])}">{e(q["titel"])}. <span class="stand">{e(q["datum"])}, Abruf {e(q["abruf"])}.{aus}</span> '
                 f'<a href="{e(q["url"])}">{e(q["linktext"])}</a></li>')
    z.append("</ol></section>")
    return "\n".join(z)


if __name__ == "__main__":
    if "--abruf" in sys.argv:
        abruf_ba()
    baue()
