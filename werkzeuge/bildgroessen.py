#!/usr/bin/env python3
"""Kleinere Fassungen der Kachelbilder (Phase 7.5, 30.12.2026).

Kachelbilder (img.titelbild in span.band.mit-bild) sind 1.000 bis 1.400 px breit, erscheinen aber nur 254 bis 574 px
breit. Das Skript legt je Bild eine 800 px breite Fassung „<name>-800.jpg“ an und ergänzt srcset/sizes, damit Browser
mit normaler und doppelter Pixeldichte die kleine Fassung laden; Handys mit dreifacher Dichte bekommen weiter das
Original. Bildinhalt und Ausschnitt bleiben gleich (gleiches Seitenverhältnis), das Schild „KI-Bild“ bleibt.

Aufruf im Repo-Wurzelverzeichnis (nach neuen Kachelbildern):  python3 werkzeuge/bildgroessen.py
geschichte/werkzeuge/gliederung.py erzeugt dieselben Attribute über srcset_attr() und benutzt dieselben Regeln.
"""
import pathlib
import re
import sys

from PIL import Image

WURZEL = pathlib.Path(__file__).resolve().parent.parent
BREITE = 800          # Startwert: Breite der kleinen Fassung
SCHWELLE = 1000       # Startwert: erst ab dieser Breite lohnt eine kleine Fassung
QUALITAET = 82        # Startwert: JPEG-Qualität der kleinen Fassung
ANZEIGE = {False: 400, True: 600}  # Startwerte: Anzeigebreite in px am Desktop (normale / große Kachel)

IMG = re.compile(r'<img class="titelbild" src="([^"?]+)(\?[^"]*)?"(?! srcset)')


def fassung(bild: pathlib.Path):
    """Legt <name>-800.jpg an, falls nötig. Gibt (Pfad der Fassung, Originalbreite) oder None."""
    if not bild.exists() or bild.suffix.lower() != ".jpg" or bild.stem.endswith("-800"):
        return None
    with Image.open(bild) as im:
        b, h = im.size
        if b < SCHWELLE:
            return None
        klein = bild.with_name(bild.stem + "-800.jpg")
        if not klein.exists():
            im.convert("RGB").resize((BREITE, round(h * BREITE / b)), Image.LANCZOS).save(
                klein, "JPEG", quality=QUALITAET, optimize=True, progressive=True)
    return klein, b


def srcset_attr(src: str, bild: pathlib.Path, gross: bool, abfrage: str = "") -> str:
    """Attribute srcset und sizes für ein Kachelbild; leer, wenn es keine kleine Fassung braucht."""
    f = fassung(bild)
    if not f:
        return ""
    klein, b = f
    ksrc = src[: -len(bild.name)] + klein.name
    return (f' srcset="{ksrc}{abfrage} {BREITE}w, {src}{abfrage} {b}w"'
            f' sizes="(max-width:640px) calc(100vw - 32px), {ANZEIGE[gross]}px"')


def bearbeite(datei: pathlib.Path) -> int:
    t = datei.read_text(encoding="utf-8")
    n = 0

    def ersetze(m):
        nonlocal n
        src, abfrage = m.group(1), m.group(2) or ""
        bild = (datei.parent / src).resolve()
        if src.startswith("https://kaffeeundkommiss.github.io/"):
            bild = WURZEL / src.split(".io/", 1)[1]
        davor = t[: m.start()]
        kachel = davor[davor.rfind('class="projekt'):]
        gross = bool(re.match(r'class="projekt[^"]*\bgross\b', kachel))
        attr = srcset_attr(src, bild, gross, abfrage)
        if attr:
            n += 1
        return m.group(0) + attr

    neu = IMG.sub(ersetze, t)
    if n:
        datei.write_text(neu, encoding="utf-8")
    return n


def main():
    gesamt = 0
    for datei in sorted(WURZEL.rglob("*.html")):
        if any(p in datei.parts for p in ("node_modules", ".git", "werkzeuge")):
            continue
        n = bearbeite(datei)
        if n:
            print(f"{datei.relative_to(WURZEL)}: {n}")
            gesamt += n
    print("Kachelbilder mit srcset:", gesamt)


if __name__ == "__main__":
    sys.exit(main())
