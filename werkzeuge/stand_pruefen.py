"""Prüft die Zeile „Stand der Recherche“ gegen die Abrufdaten der Quellen.

Regel (Phase 5, freigegeben 30.12.2026): Stand der Recherche einer Seite ist das
neueste Abrufdatum in ihren Quellen (Seite selbst plus zugehörige quellen*.html).
Das Skript ändert nichts, es meldet nur:
  ALT    angezeigter Stand ist älter als das neueste Abrufdatum
  FEHLT  Seite hat Quellen mit Abrufdatum, aber keine Stand-Zeile
  OK     Stand = neuestes Abrufdatum

Aufruf (im Startseiten-Repo):
  python3 werkzeuge/stand_pruefen.py              # alle Repos im Elternordner
  python3 werkzeuge/stand_pruefen.py pfad/a.html  # nur diese Dateien
Rückgabewert 1, wenn eine Seite ALT ist.
"""
import glob, html, os, re, sys

MON = {m: i for i, m in enumerate(["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli",
                                    "August", "September", "Oktober", "November", "Dezember"], 1)}
RX_ZIFFERN = re.compile(r"(?:[Aa]bruf|[Aa]bgerufen|[Zz]ugriff|[Gg]eprüft)(?:\s+am)?:?\s*(\d{1,2})\.\s?(\d{1,2})\.\s?(\d{4})")
RX_MONAT = re.compile(r"(?:[Aa]bruf|[Aa]bgerufen|[Zz]ugriff)(?:\s+am)?:?\s*(\d{1,2})\.\s(%s)\s(\d{4})" % "|".join(MON))
RX_STAND = re.compile(r'Stand der Recherche\s*<time datetime="(\d{4}-\d{2}-\d{2})"')
AUSGENOMMEN = ("node_modules", "vendor", "archiv", "tests", "/og/", "ukraine-lage", "vorlage", "/werkzeuge/", "/wirtschaft/")


def text(pfad):
    with open(pfad, encoding="utf-8", errors="ignore") as f:
        return f.read()


def abrufe(roh):
    t = html.unescape(re.sub(r"<[^>]+>", " ", roh))
    d = [f"{m[3]}-{int(m[2]):02d}-{int(m[1]):02d}" for m in RX_ZIFFERN.finditer(t)]
    d += [f"{m[3]}-{MON[m[2]]:02d}-{int(m[1]):02d}" for m in RX_MONAT.finditer(t)]
    return d


def quellseiten(pfad):
    ordner, name = os.path.split(pfad)
    if name == "index.html":
        return glob.glob(os.path.join(ordner, "quellen*.html"))
    stamm = name[:-5]
    q = glob.glob(os.path.join(ordner, f"quellen-{stamm}.html"))
    if os.path.exists(os.path.join(ordner, "quellen.html")):
        q.append(os.path.join(ordner, "quellen.html"))
    return q


def pruefe(pfad):
    roh = text(pfad)
    d = abrufe(roh)
    for q in quellseiten(pfad):
        d += abrufe(text(q))
    if not d:
        return None
    soll = max(d)
    m = RX_STAND.search(roh)
    ist = m[1] if m else None
    if not ist:
        return ("FEHLT", soll, ist)
    return ("ALT" if ist < soll else "OK", soll, ist)


def dateien(args):
    if args:
        return args
    basis = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    eltern = os.path.dirname(basis)
    out = []
    for repo in sorted(os.listdir(eltern)):
        r = os.path.join(eltern, repo)
        if not os.path.isdir(os.path.join(r, ".git")):
            continue
        for f in glob.glob(os.path.join(r, "**", "*.html"), recursive=True):
            name = os.path.basename(f)
            if name.startswith("quellen") or any(a in f for a in AUSGENOMMEN):
                continue
            out.append(f)
    return out


def main():
    alt = 0
    for f in sorted(dateien(sys.argv[1:])):
        r = pruefe(f)
        if not r:
            continue
        art, soll, ist = r
        if art == "ALT":
            alt += 1
        print(f"{art:5} soll {soll}  ist {ist or '-':10}  {f}")
    sys.exit(1 if alt else 0)


if __name__ == "__main__":
    main()
