#!/usr/bin/env python3
"""Gliederung des Bereichs Geschichte (27.11.2026): eine Quelle für alle Bereichskacheln.

Erzeugt die reinen Bereichsseiten
  geschichte/index.html                                  Geschichte: zwei Bereiche
  geschichte/einigungskriege-kaiserreich/index.html      Einigungskriege und Kaiserreich: zwei Bereiche
  geschichte/erster-weltkrieg/<bereich>/index.html       Landkrieg, Luftkrieg, Seekrieg, Übersee, Kaiserreich 1914–1918
und setzt die Kachelreihe zwischen <!-- bereiche:anfang --> und <!-- bereiche:ende --> in die vorhandenen Übersichten
  geschichte/einigungskriege/index.html                  drei Kriege und Luchmann
  geschichte/kaiserreich/index.html                      Kaiser, Gesellschaft (Politik steht auf der Seite selbst)
  geschichte/erster-weltkrieg/werkzeuge/vorlage.html     fünf Bereiche (danach werkzeuge/bau.py dort ausführen)

Eine Kachel ohne "href" erscheint als „In Vorbereitung“: nur Titel, kein Inhalt. Inhalte kommen erst auf die
Website, wenn sie mit zwei voneinander unabhängigen Quellen belegt sind. Ist eine Seite fertig, "href" und "text"
eintragen und das Skript neu ausführen. Bereichsseiten, auf denen noch keine Seite fertig ist, tragen noindex.

Aufruf im Repo-Wurzelverzeichnis:
  python3 geschichte/werkzeuge/gliederung.py && python3 geschichte/erster-weltkrieg/werkzeuge/bau.py
"""
import html
import os
import re
import pathlib
import sys

WURZEL = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SITE = "https://kaffeeundkommiss.github.io/"
G = SITE + "geschichte/"
WK = G + "erster-weltkrieg/"
EUK = G + "einigungskriege-kaiserreich/"

VORSCHAU = {  # vorhandene Vorschaubilder (werkzeuge/vorschau.js); neue Bereichsseiten nutzen das ihres Oberbereichs
    "geschichte": ("geschichte.jpg?v=0f378e6e", "Kriege 1864 bis 1918: Kaffee und Kommiss"),
    "einigungskriege": ("einigungskriege.jpg?v=1ee97db7", "Einigungskriege 1864–1871: KI-generierte Illustration (Soldat mit Pickelhaube an einer Mauer, Verwundetenversorgung, Geschütz), kein historisches Foto. Kaffee und Kommiss"),
    "erster-weltkrieg": ("erster-weltkrieg.jpg?v=4285885d", "Der Erste Weltkrieg 1914–1918: drei KI-generierte Illustrationen (Soldat im Schützengraben, Flieger vor einem roten Doppeldecker, Marineoffizier an Deck), keine historischen Fotos. Kaffee und Kommiss"),
    # WK-Bereiche mit eigenem Bild (Phase 6.1, 30.12.2026); Hash nach neuem vorschau.js-Lauf hier nachtragen
    "wk-bereich-landkrieg": ("wk-bereich-landkrieg.jpg?v=af67c1df", "Landkrieg 1914–1918: KI-generierte Illustration (Soldat mit Stahlhelm im Schützengraben), kein historisches Foto. Kaffee und Kommiss"),
    "wk-bereich-luftkrieg": ("wk-bereich-luftkrieg.jpg?v=f5674904", "Luftkrieg 1914–1918: KI-generierte Illustration (Flieger im Ledermantel vor einem roten Flugzeug), kein historisches Foto. Kaffee und Kommiss"),
    "wk-bereich-seekrieg": ("wk-bereich-seekrieg.jpg?v=7f7a1a57", "Seekrieg 1914–1918: KI-generierte Illustration (Marineoffizier an Deck eines Kriegsschiffs), kein historisches Foto. Kaffee und Kommiss"),
    "wk-bereich-uebersee": ("wk-bereich-uebersee.jpg?v=d632ae8b", "Krieg in Übersee 1914–1918: KI-generierte Illustration (Askari-Soldat vor einer Reichsflagge unter Palmen), kein historisches Foto. Kaffee und Kommiss"),
    "wk-bereich-kaiserreich": ("wk-bereich-kaiserreich.jpg?v=1da99836", "Kaiserreich 1914–1918: KI-generierte Illustration (Veteran mit Augenbinde und Krücke vor einer Suppenküche, Reichstagsgebäude), kein historisches Foto. Kaffee und Kommiss"),
}

# ---------------------------------------------------------------------------------------------------------------
# Kacheln. Texte zu fertigen Seiten stammen aus deren eigenen, belegten Inhalten.
JUENGER = dict(titel="Ernst Jünger an der Westfront 1914–1918", href=SITE + "Stahlgewitter/", icon="juenger",
               text="Jünger wurde mit seinem Kriegsbuch „In Stahlgewittern“ bekannt. Eine Karte zeigt seinen Weg als "
                    "Infanterist mit sieben Verwundungen; dazu ein Vergleich zwischen Tagebuch und Buch.",
               hinweis="Mit Karte und Textvergleich",
               bild=("geschichte/erster-weltkrieg/bilder/kacheln/juenger.jpg", "50% 40%"),
               # neues KI-Bild (Jan, 31.12.2026, Stoßtrupp hinter Sandsäcken); Clip vorerst Kamerafahrt (ffmpeg).
               # Ziel: Kopfbild Stahlgewitter/index.html (Repo stahlgewitter, gleicher Name)
               video=("geschichte/erster-weltkrieg/bilder/kacheln/juenger", "kachel-juenger"))
BULLECOURT = dict(titel="Bullecourt 1917: ein Panzerangriff in Nordfrankreich", href=SITE + "bullecourt/", icon="bullecourt",
                  text="Australische und britische Truppen griffen 1917 bei Bullecourt eine deutsche Verteidigungsstellung "
                       "an. Beim ersten Angriff sollten zwölf Panzer die fehlende Artillerie ersetzen; er scheiterte.",
                  hinweis="Mit Karte und Kartenablauf",
                  bild=("geschichte/erster-weltkrieg/bilder/kacheln/bullecourt.jpg", "50% 45%"),
                  # KI-Clip (Jan, 17.12.2026), Ziel: Kopfbild bullecourt/index.html (Repo bullecourt, gleicher Name)
                  video=("geschichte/erster-weltkrieg/bilder/kacheln/bullecourt", "kachel-bullecourt"))
OSTFRONT = dict(titel="Walter Flex an der Ostfront 1915–1917", href="ostfront/", icon="juenger",
                text="Die Ostfront von Tannenberg 1914 bis Brest-Litowsk 1918, erzählt am Leutnant und Schriftsteller "
                     "Walter Flex. Er führte einen Zug, zuletzt eine Kompanie, und fiel 1917 auf der Insel Ösel.",
                hinweis="Mit Karte und Kartenablauf",
                bild=("geschichte/erster-weltkrieg/bilder/kacheln/ostfront.jpg", "50% 40%"),
                # KI-Clip (Jan, 17.12.2026), Ziel: Kopfbild landkrieg/ostfront/index.html (gleicher Name)
                video=("geschichte/erster-weltkrieg/bilder/kacheln/ostfront", "kachel-ostfront"))
GASKRIEG = dict(titel="Gaskrieg 1914–1918", href="gaskrieg/", icon="gasmaske",
                text="Am 22. April 1915 setzte das deutsche Heer bei Ypern zum ersten Mal tödliches Gas ein. Die Seite "
                     "zeigt die deutschen Kampfstoffe von Chlor bis Gelbkreuz, ihre Wirkung und die Folgen.",
                hinweis="Mit Tabelle der Kampfstoffe und Lesarten",
                bild=("geschichte/erster-weltkrieg/bilder/kacheln/gaskrieg.jpg", "40% 35%"),
                # KI-Clip (Jan, 17.12.2026), Ziel: Kopfbild landkrieg/gaskrieg/index.html (gleicher Name)
                video=("geschichte/erster-weltkrieg/bilder/kacheln/gaskrieg", "kachel-gaskrieg"))
RICHTHOFEN = dict(titel="Der „Rote Baron“ und sein Jagdgeschwader 1916–1918", href=SITE + "erster-Weltkrieg/", icon="luftkrieg",
                  text="Manfred von Richthofen gilt als erfolgreichster Jagdflieger des Krieges. Eine Karte zeigt, wo seine "
                       "Einheit an der Westfront lag; dazu Seiten zu einzelnen Ereignissen bis zu seinem Tod 1918.",
                  hinweis="Mit Karte und Ereignisseiten",
                  bild=("geschichte/erster-weltkrieg/bilder/kacheln/richthofen.jpg", "40% 40%"),
                  # neues Bild (Jan, 31.12.2026, Luftkampf roter Doppeldecker); KI-Clip daraus (Jan, 01.01.2027).
                  # Zielseite im Repo erster-Weltkrieg ohne Kopfbild
                  video=("geschichte/erster-weltkrieg/bilder/kacheln/richthofen", "kachel-richthofen"))

UBOOT = dict(titel="Der U-Boot-Krieg 1914–1918", href="u-boot-krieg/", icon="seekrieg",
             text="Deutsche U-Boote versenkten Tausende Handelsschiffe. Der uneingeschränkte U-Boot-Krieg ab Februar 1917 "
                  "führte zum Kriegseintritt der USA; Geleitzüge nahmen ihm die Wirkung.",
             hinweis="Mit Karte der Sperrgebiete und Lesarten",
             bild=("geschichte/erster-weltkrieg/bilder/kacheln/u-boot.jpg", "50% 55%"),
             # KI-Clip (Jan, 17.12.2026), Ziel: Kopfbild seekrieg/u-boot-krieg/index.html (gleicher Name)
             video=("geschichte/erster-weltkrieg/bilder/kacheln/u-boot", "kachel-u-boot"))
SEESCHLACHTEN = dict(titel="Seeschlachten 1914–1916", href="seeschlachten/", icon="seekrieg",
                     text="Coronel und die Falklandinseln 1914, die Doggerbank 1915 und der Skagerrak 1916. Es führten die "
                          "Admirale Spee, Hipper und Scheer gegen Cradock, Sturdee, Beatty und Jellicoe.",
                     hinweis="Mit zwei Karten, sieben Admiralen und Lesarten",
                     bild=("geschichte/erster-weltkrieg/bilder/kacheln/seeschlachten.jpg", "50% 55%"),
                     # KI-Clip (Jan, 17.12.2026), Ziel: Kopfbild seekrieg/seeschlachten/index.html (gleicher Name)
                     video=("geschichte/erster-weltkrieg/bilder/kacheln/seeschlachten", "kachel-seeschlachten"))
KOLONIEN = dict(titel="Die Kolonien 1914–1918", href="kolonien/", icon="uebersee",
                text="Togo, Kamerun, Südwestafrika, die Südsee und Tsingtau gingen schnell verloren; in Ostafrika "
                     "kämpfte Lettow-Vorbeck bis November 1918.",
                hinweis="Mit zwei Karten und Lesarten",
                bild=("geschichte/erster-weltkrieg/bilder/kacheln/kolonien.jpg", "50% 40%"),
                # KI-Clip (Jan, 02.01.2027), Ziel: Kopfbild uebersee/kolonien/index.html (gleicher Name, von Hand)
                video=("geschichte/erster-weltkrieg/bilder/kacheln/kolonien", "kachel-kolonien"))
TSINGTAU = dict(titel="Tsingtau 1914", href="tsingtau/", icon="uebersee",
                text="Japan trat im August 1914 in den Krieg ein und eroberte das deutsche Pachtgebiet Kiautschou. "
                     "Die Gefangenen kamen bis 1920 in Lager wie Bandō, wo 1918 Beethovens Neunte erklang.",
                hinweis="Mit abspielbarer Karte und Lesarten",
                bild=("geschichte/erster-weltkrieg/bilder/kacheln/tsingtau.jpg", "50% 45%"),
                # KI-Clip (Jan, 02.01.2027), Ziel: Kopfbild uebersee/tsingtau/index.html (gleicher Name, von Hand)
                video=("geschichte/erster-weltkrieg/bilder/kacheln/tsingtau", "kachel-tsingtau"))
KAISER = dict(titel="Der Kaiser im Krieg", href="kaiser/", icon="kaiserreich-wk",
              bild=("geschichte/erster-weltkrieg/bilder/kacheln/kaiser.jpg", "60% 22%"),
              text="Wilhelm II. von der Thronrede 1914 bis zur Abdankung 1918: wo er war und wie viel er noch zu sagen hatte.",
              hinweis="Mit Karte und Lesarten")
LUDENDORFF = dict(titel="Hindenburg und Ludendorff", href="ludendorff-hindenburg/", icon="kaiserreich-wk",
                  bild=("geschichte/erster-weltkrieg/bilder/kacheln/hindenburg-ludendorff.jpg", "50% 30%"),
                  text="Von Tannenberg 1914 über die Oberste Heeresleitung bis zum Eingeständnis der Niederlage 1918 "
                       "und zur Dolchstoßlegende.",
                  hinweis="Mit Karte und Lesarten")
REVOLUTION = dict(titel="Revolution 1918/19", href="revolution/", icon="revolution",
                  bild=("geschichte/erster-weltkrieg/bilder/kacheln/revolution.jpg", "45% 30%"),
                  text="Vom Matrosenaufstand in Kiel über den 9. November bis zur Nationalversammlung in Weimar "
                       "und zu den Kämpfen im Frühjahr 1919.",
                  hinweis="Mit Karte und Lesarten")

LUFTSCHIFFE = dict(titel="Luftschiffe 1914–1918", href="luftschiffe/", icon="luftkrieg",
                   text="Die Zeppelinangriffe auf England von 1915 bis 1918, die Afrika-Fahrt von L 59 im November 1917 "
                        "und zwei Kommandanten: Peter Strasser und Heinrich Mathy.",
                   hinweis="Mit zwei Karten und Lesarten",
                   bild=("geschichte/erster-weltkrieg/bilder/kacheln/luftschiffe.jpg", "50% 40%"),
                   # neues KI-Bild (Jan, 30.12.2026, Zeppelin über nächtlicher Stadt, damit es sich von Richthofen
                   # absetzt); KI-Clip daraus (Jan, 31.12.2026).
                   # Zielseite ohne Kopfbild
                   video=("geschichte/erster-weltkrieg/bilder/kacheln/luftschiffe", "kachel-luftschiffe"))

# Kapitel Kaperfahrten (seit 01.12.2026, seit 02.12.2026 im Bereich Seekrieg als eigener Abschnitt „Kaperfahrten“
# mit der Vertiefung Luckner).
KAPERFAHRTEN = dict(titel="Kaperfahrten 1914–1918", href="kaperfahrten/", icon="seekrieg",
                    text="Emden, Karlsruhe, Königsberg, Möwe, Wolf und Seeadler: deutsche Kreuzer im Handelskrieg auf den "
                         "Weltmeeren, ihre Kommandanten und Gegenspieler und was das Seekriegsrecht erlaubte.",
                    hinweis="Mit zwei Karten, Porträts und Lesarten",
                    bild=("geschichte/erster-weltkrieg/bilder/kacheln/kaperfahrten.jpg", "60% 45%"),
                    # KI-Clip (Jan, 17.12.2026), Ziel: Kopfbild seekrieg/kaperfahrten/index.html (gleicher Name)
                    video=("geschichte/erster-weltkrieg/bilder/kacheln/kaperfahrten", "kachel-kaperfahrten"))
LUCKNER = dict(titel="Felix Graf von Luckner", href="luckner/", icon="seekrieg", rubrik="Vertiefung",
               text="Die Kaperfahrt der Seeadler 1916 und 1917 durch Atlantik und Pazifik und der Mythos vom "
                    "„Seeteufel“.",
               hinweis="Mit zwei Karten und Lesarten",
               bild=("geschichte/erster-weltkrieg/bilder/kacheln/luckner.jpg", "50% 45%"),
               # KI-Clip (Jan, 17.12.2026), Ziel: Kopfbild seekrieg/luckner/index.html (gleicher Name)
               video=("geschichte/erster-weltkrieg/bilder/kacheln/luckner", "kachel-luckner"))

# "bild": (Datei in geschichte/erster-weltkrieg/bilder/bereiche/, Bildausschnitt als object-position). Bereiche ohne
# "bild" zeigen im Bildband das Muster; ein neues Bild dort ablegen, hier eintragen, Skripte neu ausführen.
# Alle Bilder im Bildband sind KI-generiert und tragen deshalb das Schild „KI-Bild“ (siehe KI_HINWEIS).
KI_HINWEIS_EK = ("Titelbilder der beiden Bereiche: KI-generierte Illustrationen, keine historischen Fotos. Uniformen, "
                 "Ausrüstung, Geschütz, Gebäude und Fahnen sind nicht quellengeprüft und in Einzelheiten nicht historisch "
                 "genau. Plakattext und die Inschrift „REICHSTAG“ im Kaiserreich-Bild hat die KI erzeugt. Beide Bilder "
                 "sind Zusammenstellungen, kein realer Moment, und zeigen keine bestimmte Person und keinen bestimmten Ort. "
                 "Beide Kacheln spielen beim Antippen kurz einen KI-generierten Clip ohne Ton ab.")
KI_HINWEIS_KR = ("Bilder der Kacheln: KI-generierte Illustrationen, keine historischen Fotos. Gesichter, Uniformen, Kleidung, Orden, "
                 "Fahnen und Gebäude sind nicht quellengeprüft und in Einzelheiten nicht historisch genau. Das Kaiser-Bild "
                 "stellt Wilhelm I., Friedrich III. und Wilhelm II. sinnbildlich dar, nicht als Porträts. Das Gesellschaft-Bild ist eine Zusammenstellung aus "
                 "Fabrik, Eisenbahn und Kundgebung, kein realer Moment; Transparent und Zeitungstitel hat die KI erzeugt. "
                 "Die Kacheln Die drei Kaiser und Gesellschaft spielen beim Antippen kurz einen KI-generierten Clip ohne Ton ab.")
KI_HINWEIS_KRIEGE = ("Bilder der vier Kacheln: KI-generierte Illustrationen, keine historischen Fotos. Uniformen, Fahnen, "
                     "Geschütze und Gelände sind nicht quellengeprüft und in Einzelheiten nicht historisch genau. Die Bilder "
                     "zeigen keinen bestimmten Moment und keine bestimmte Person, auch nicht Wilhelm Luchmann. Das Wegschild "
                     "im Luchmann-Bild hat die KI erzeugt; Regiment Nr. 12 und III. Bataillon passen zu seiner Einheit. Die Kacheln "
                     "1864, 1866 und 1870/71 sowie Luchmann spielen beim Antippen kurz einen KI-generierten Clip ohne Ton ab.")
# Geschichte-Übersicht: ein Satz über beide Karten, Einzelheiten aufklappbar (Überarbeitungsplan 12/2026, AP 1.2)
KI_HINWEIS_G_KURZ = "Beide Titelbilder sind KI-generierte Symbolbilder und zeigen keine dokumentierte historische Szene."
KI_HINWEIS_G = ("KI-generierte Illustrationen, keine historischen Fotos. Uniformen, "
                "Fahnen, Gasmasken, Gebäude und Stellungen sind nicht quellengeprüft und in Einzelheiten nicht historisch "
                "genau. Das Bild der Einigungskriege und des Kaiserreichs ist eine Zusammenstellung aus Schlachtfeld und "
                "Festsaal, kein realer Moment; Saal und Stadtansicht im Fenster hat die KI erzeugt. Das Maschinengewehr "
                "und seine Lafette im Weltkriegs-Bild entsprechen keinem bestimmten Modell. Die Bilder zeigen keine "
                "bestimmte Person und keinen bestimmten Ort. Beide Karten spielen beim Antippen kurz einen "
                "KI-generierten Clip ohne Ton ab, der aus ihrem Bild entstanden ist.")
KI_HINWEIS_LUFT = ("Titelbilder der beiden Seiten: KI-generierte Illustrationen, keine historischen Fotos. Luftschiff, "
                   "Flugzeug, Kennzeichen, Fliegerkleidung, Scheinwerfer und Mast sind nicht quellengeprüft und entsprechen "
                   "keinem bestimmten Typ. Die Bilder zeigen keine bestimmte Person, auch nicht Manfred von Richthofen. "
                   "Die nächtliche Stadt im Luftschiff-Bild erinnert an London, ist aber kein genaues Abbild. Beide Kacheln spielen beim Antippen kurz einen KI-generierten Clip ohne Ton ab.")
KI_HINWEIS_WK_KR = ("Bilder der drei Kacheln: KI-generierte Illustrationen, keine historischen Fotos. Gesichter, Uniformen, "
                    "Orden, Karten, Fahne und Gebäude sind nicht quellengeprüft und in Einzelheiten nicht historisch genau. "
                    "Das Kaiser-Bild stellt Wilhelm II. sinnbildlich dar, das Bild am Kartentisch Hindenburg und Ludendorff; "
                    "beide sind keine Porträts. Das Revolutions-Bild ist eine Zusammenstellung aus Matrosen, Arbeitern und "
                    "Werft, kein realer Moment und kein bestimmter Ort.")
KI_HINWEIS_LAND = ("Bilder der Kacheln Ernst Jünger, Walter Flex an der Ostfront, Bullecourt und Gaskrieg: KI-generierte "
                   "Illustrationen, keine historischen Aufnahmen. Uniformen, Ausrüstung, Panzer und Gelände sind nicht "
                   "quellengeprüft und in Einzelheiten nicht historisch genau. Die Bilder zeigen keine bestimmten Personen "
                   "und keinen bestimmten Ort. Alle vier Kacheln spielen beim Antippen kurz einen "
                   "KI-generierten Clip ohne Ton ab, der aus ihrem Bild entstanden ist.")
KI_HINWEIS_UEBERSEE = ("Bilder der Kacheln Kolonien und Tsingtau 1914: KI-generierte Illustrationen, keine historischen Fotos. "
                       "Kleidung, Uniformen, Waffen, Gebäude und Gelände sind nicht quellengeprüft und in Einzelheiten nicht historisch "
                       "genau. Die Bilder zeigen Träger und Askari, japanische Infanterie und Musiker im Gefangenenlager sinnbildlich, "
                       "keine bestimmten Personen und keinen bestimmten Ort. Beide Kacheln spielen beim Antippen kurz einen "
                       "KI-generierten Clip ohne Ton ab, der aus ihrem Bild entstanden ist.")
KI_HINWEIS_SEE = ("Bilder der Kacheln U-Boot-Krieg, Seeschlachten, Kaperfahrten und Luckner: KI-generierte Illustrationen, keine historischen "
                  "Fotos. U-Boot, Turm, Kleidung und Schiffe sind nicht quellengeprüft und entsprechen keinem bestimmten "
                  "Boot, Schiff oder Typ. Die Bilder zeigen keine bestimmten Personen, keine bestimmte Schlacht und keinen "
                  "bestimmten Ort. Alle vier Kacheln spielen beim Antippen kurz einen KI-generierten Clip "
                  "ohne Ton ab, der aus ihrem Bild entstanden ist.")
KI_HINWEIS = ("KI-generierte Illustrationen (erstellt mit Gemini und ChatGPT), keine historischen Fotos. Uniformen, "
              "Flaggen, Schriften, Flugzeug und Schiff sind nicht quellengeprüft und zeigen keine bestimmte Person.")

# "icon": Bereichssymbol in icons/ (Logo, Favicon, Kacheln der Bereichsseiten); fehlt es, gilt erster-weltkrieg.
WK_BEREICHE = [
    dict(ordner="landkrieg", bild=("landkrieg.jpg", "50% 14%"), titel="Landkrieg", rubrik="Bereich 1 von 5",
         einleitung="Vier Seiten zum Krieg an Land: zwei Leutnants, Ernst Jünger an der Westfront und Walter Flex an der "
                    "Ostfront, ein Panzerangriff bei Bullecourt 1917 und der Gaskrieg.",
         kurz="Ernst Jünger an der Westfront · Walter Flex an der Ostfront · Bullecourt 1917 · Gaskrieg", ki_hinweis=KI_HINWEIS_LAND,
         kacheln=[JUENGER, OSTFRONT, BULLECOURT, GASKRIEG]),
    dict(ordner="luftkrieg", icon="luftkrieg", bild=("luftkrieg.jpg", "58% 24%"), titel="Luftkrieg", rubrik="Bereich 2 von 5",
         einleitung="Der Krieg in der Luft: das Jagdgeschwader Richthofen an der Westfront und die Luftschiffe, die ab 1915 "
                    "Städte in England bombardierten.",
         kurz="Jagdgeschwader Richthofen · Luftschiffe", ki_hinweis=KI_HINWEIS_LUFT,
         kacheln=[RICHTHOFEN, LUFTSCHIFFE]),
    dict(ordner="seekrieg", icon="seekrieg", bild=("seekrieg.jpg", "50% 12%"), titel="Seekrieg", rubrik="Bereich 3 von 5",
         einleitung="Der Krieg auf See: der deutsche U-Boot-Krieg gegen den Handel von 1914 bis 1918, die großen "
                    "Seeschlachten von Coronel bis zum Skagerrak und die Kaperfahrten deutscher Kreuzer wie der Emden "
                    "und Hilfskreuzer wie der Seeadler.",
         kurz="U-Boot-Krieg · Seeschlachten · Kaperfahrten", ki_hinweis=KI_HINWEIS_SEE,
         kacheln=[UBOOT, SEESCHLACHTEN],
         # weitere Abschnitte unter den Kacheln: (id, Überschrift, Kacheln)
         abschnitte=[("g-kaperfahrten", "Kaperfahrten", [KAPERFAHRTEN, LUCKNER])]),
    dict(ordner="uebersee", icon="uebersee", bild=("uebersee.jpg", "55% 18%"), titel="Krieg in Übersee", rubrik="Bereich 4 von 5",
         einleitung="Der Krieg außerhalb Europas: wie das Reich seine Kolonien in Afrika, in der Südsee und in China "
                    "verlor, und wie Japan Tsingtau eroberte. Die Kaperfahrten der Kreuzer stehen im Bereich Seekrieg.",
         kurz="Kolonien · Tsingtau 1914", ki_hinweis=KI_HINWEIS_UEBERSEE,
         kacheln=[KOLONIEN, TSINGTAU]),
    dict(ordner="kaiserreich", icon="kaiserreich-wk", bild=("kaiserreich.jpg", "36% 20%"), titel="Kaiserreich 1914–1918", rubrik="Bereich 5 von 5",
         einleitung="Das Deutsche Reich im Krieg: der Kaiser als Oberster Kriegsherr, die Generäle Hindenburg und "
                    "Ludendorff und die Revolution, die 1918/19 das Kaiserreich beendete.",
         kurz="Kaiser · Hindenburg und Ludendorff · Revolution", ki_hinweis=KI_HINWEIS_WK_KR,
         kacheln=[KAISER, LUDENDORFF, REVOLUTION]),
]

EK_KACHELN = [
    dict(rubrik="Krieg 1 von 3", titel="Deutsch-Dänischer Krieg 1864", href="1864/", icon="krieg-1864", muster=True,
         bild=("geschichte/einigungskriege/bilder/krieg-1864.jpg", "50% 45%"),
         # KI-Clip (Jan, 17.12.2026): spielt nach dem Antippen kurz, dann Überblendung in das Kopfbild der Seite.
         # Pfad ohne Endung, es gibt .mp4 (H.264) und .webm; Name = view-transition-name, auch in kriege_daten.py.
         video=("geschichte/einigungskriege/bilder/krieg-1864", "kachel-1864"),
         text="Preußen und Österreich gegen Dänemark, im Streit um das Herzogtum Schleswig.", hinweis="Mit Reliefkarte und Personen"),
    dict(rubrik="Krieg 2 von 3", titel="Deutscher Krieg 1866", href="1866/", icon="krieg-1866", muster=True,
         bild=("geschichte/einigungskriege/bilder/krieg-1866.jpg", "50% 50%"),  # neues KI-Bild + Clip daraus (Jan, 30.12.2026)
         video=("geschichte/einigungskriege/bilder/krieg-1866", "kachel-1866"),
         text="Preußen und Italien gegen Österreich und dessen Verbündete.", hinweis="Mit Reliefkarte und Personen"),
    dict(rubrik="Krieg 3 von 3", titel="Deutsch-Französischer Krieg 1870/71", href="1870-71/", icon="krieg-1870-71", muster=True,
         bild=("geschichte/einigungskriege/bilder/krieg-1870-71.jpg", "50% 50%"),
         video=("geschichte/einigungskriege/bilder/krieg-1870-71", "kachel-1870-71"),
         text="Frankreich gegen die deutschen Staaten unter preußischer Führung.", hinweis="Mit Reliefkarte und Personen"),
    dict(rubrik="Ein Soldat in zwei Kriegen", titel="Feldwebel Luchmann 1866 und 1870/71", href=SITE + "luchmann187071/",
         icon="luchmann", muster=True, bild=("geschichte/einigungskriege/bilder/luchmann.jpg", "50% 22%"),
         video=("geschichte/einigungskriege/bilder/luchmann", "kachel-luchmann"),
         text="Ein Soldat aus Brandenburg schrieb seine Erlebnisse später in einem Heft nieder; Karten folgen seinem Text.",
         hinweis="Mit Karten und Quellenabgleich"),
]

KR_KACHELN = [
    dict(titel="Die drei Kaiser", href="kaiser/", icon="kaiserreich", muster=True,
         bild=("geschichte/kaiserreich/bilder/kaiser.jpg", "50% 40%"),  # erstes Bild des KI-Clips (Jan, 18.12.2026)
         video=("geschichte/kaiserreich/bilder/kaiser", "kachel-kaiser"),
         text="Wilhelm I., Friedrich III. und Wilhelm II. von der Proklamation in Versailles 1871 bis zum Juli 1914: "
              "was der Kaiser durfte und wie viel er zu sagen hatte.",
         hinweis="Mit Karte und Lesarten"),
    dict(titel="Gesellschaft", href="gesellschaft/", icon="kaiserreich", muster=True,
         bild=("geschichte/kaiserreich/bilder/gesellschaft.jpg", "55% 30%"),
         video=("geschichte/kaiserreich/bilder/gesellschaft", "kachel-gesellschaft"),
         text="Vom Agrarland zum Industriestaat: Lohnarbeit, Sozialversicherung, Kulturkampf, "
              "Juden und Frauenbewegung von 1871 bis 1914.",
         hinweis="Mit Lesarten"),
]


# ---------------------------------------------------------------------------------------------------------------
# ---------------------------------------------------------------------------------------------------------------
# Seitenleisten „Eckdaten“ der fünf Weltkriegs-Bereiche (30.11.2026, Muster der Einigungskriege-Übersicht).
# Nur Angaben, die auf den verlinkten Seiten schon stehen und dort belegt sind; Texte von dort übernommen.
# Ändert sich eine Angabe auf der Quellseite, hier nachziehen. Eintrag: (Marke, Titel, Text, Seite, Link).
# „abw“ am Ende: Die Quellen weichen in Einzelheiten ab (Hinweis wie auf der Quellseite).
UEB = ("Übersicht Erster Weltkrieg", WK + "#verlauf")
UEB_ENDE = ("Übersicht Erster Weltkrieg", WK + "#kriegsende")
BULL = ("Bullecourt 1917", SITE + "bullecourt/")
OF = ("Ostfront", WK + "landkrieg/ostfront/#verlauf")
GK = ("Gaskrieg", WK + "landkrieg/gaskrieg/#verlauf")
RH = ("Jagdgeschwader Richthofen", SITE + "erster-Weltkrieg/")
LS = ("Luftschiffe", WK + "luftkrieg/luftschiffe/#verlauf")
UB = ("U-Boot-Krieg", WK + "seekrieg/u-boot-krieg/#phasen")
SS = ("Seeschlachten", WK + "seekrieg/seeschlachten/#schlachten")
KOL = ("Kolonien", WK + "uebersee/kolonien/#verlauf")
LU = ("Luckner", WK + "seekrieg/luckner/#leben")
KF = ("Kaperfahrten", WK + "seekrieg/kaperfahrten/#emden")
TS = ("Tsingtau 1914", WK + "uebersee/tsingtau/#verlauf")
LH = ("Ludendorff und Hindenburg", WK + "kaiserreich/ludendorff-hindenburg/")
REV = ("Revolution", WK + "kaiserreich/revolution/#verlauf")

WK_LEISTEN = {
    "landkrieg": ("Krieg an Land", "Wendepunkte an West- und Ostfront.", [
        ("1914", "Marne", "Der deutsche Vormarsch durch Belgien nach Frankreich kommt an der Marne zum Stehen. Danach erstarrt die Front im Westen zum Stellungskrieg. LeMO datiert die Schlacht auf den 5. bzw. 6. bis 12. September 1914.", *UEB),
        ("1914", "Tannenberg", "Deutsche Truppen unter Hindenburg und Ludendorff schlagen vom 26. bis 30. August 1914 eine russische Armee in Ostpreußen.", *OF),
        ("1915", "Gas bei Ypern", "Am 22. April 1915 setzt das deutsche Heer bei Ypern zum ersten Mal tödliches Gas ein: Chlor, aus Stahlflaschen abgeblasen.", *GK),
        ("1915", "Gorlice-Tarnów", "Ab dem 1. Mai 1915 durchbrechen deutsche und österreichisch-ungarische Truppen die russische Front in Galizien. Bis September räumt Russland Polen.", *OF),
        ("1916", "Verdun", "Materialschlacht um die Festung Verdun. Sie begann am 21. Februar 1916 mit deutschem Artilleriefeuer. Das Mémorial de Verdun datiert die Schlacht auf den 21. Februar bis 18. Dezember 1916. LeMO nennt für das Ende der französischen Angriffe den Dezember 1916.", *UEB),
        ("1916", "Somme", "Der britisch-französische Infanterieangriff begann am 1. Juli 1916 nach siebentägigem Artilleriefeuer. IWM und National Army Museum nennen als Ende den 18. November, LeMO den 26. November 1916.", *UEB),
        ("1917", "Bullecourt", "Im April und Mai 1917 griffen australische und britische Truppen bei Bullecourt die Hindenburglinie an. Im ersten Angriff am 11. April sollten Panzer die fehlende Artillerie ersetzen. Der Angriff scheiterte.", *BULL),
        ("1918", "Frühjahrsoffensive", "Deutsche Großoffensive in der Picardie, möglich geworden durch den Waffenstillstand mit Russland im Dezember 1917. Erster Angriff war die Operation „Michael“ am 21. März 1918.", *UEB),
        ("1918", "Amiens", "Schlacht bei Amiens vom 8. bis 11. August 1918, Auftakt der alliierten Offensiven bis zum Kriegsende.", *UEB),
    ]),
    "luftkrieg": ("Krieg in der Luft", "Luftschiffe über England, Jagdflieger an der Westfront.", [
        ("1915", "Erster Angriff auf England", "Am 19. Januar 1915 werfen Marineluftschiffe Bomben auf Great Yarmouth und King’s Lynn in Norfolk.", *LS),
        ("1916", "Wende im Luftschiffkrieg", "Im September 1916 schießt ein britischer Pilot mit Brandmunition bei Cuffley nördlich von London das erste Luftschiff über England ab.", *LS),
        ("1916", "Boelckes Tod", "Oswald Boelcke, Führer der Jasta 2 und Lehrer Manfred von Richthofens, starb am 28. Oktober 1916 nach einer Berührung mit der Maschine seines Freundes Erwin Böhme.", "Boelckes Tod", SITE + "erster-Weltkrieg/boelcke1916.html"),
        ("1917", "„Blutiger April“", "Im April 1917 unterstützte das britische Royal Flying Corps die Offensive bei Arras und erlitt dabei die schwersten Verluste des Krieges. Die Jasta 11 unter Richthofen war die erfolgreichste deutsche Staffel dieses Monats.", "Der Blutige April", SITE + "erster-Weltkrieg/april1917.html"),
        ("1917", "Jagdgeschwader I", "Im Juni 1917 wird das Jagdgeschwader I aus vier Jagdstaffeln gebildet, ab Mai 1918 „Jagdgeschwader Freiherr von Richthofen Nr. 1“.", *RH),
        ("1918", "Richthofens Tod", "Manfred von Richthofen fiel am Vormittag des 21. April 1918 über den australischen Linien bei Vaux-sur-Somme. Wer schoss, ist bis heute offen.", "Der letzte Flug", SITE + "erster-Weltkrieg/tod.html"),
        ("1918", "Letzter Luftschiffangriff", "Am 5. August 1918 stirbt der Führer der Marineluftschiffe, Peter Strasser, beim Abschuss von L 70 vor Norfolk.", *LS),
    ]),
    "seekrieg": ("Krieg auf See", "Seeschlachten, Kaperfahrten und drei Feldzüge der U-Boote gegen den Handel.", [
        ("1914", "Coronel", "Am 1. November 1914 versenkt das deutsche Kreuzergeschwader unter Vizeadmiral Graf von Spee vor Chile die britischen Panzerkreuzer Good Hope und Monmouth.", *SS),
        ("1914", "Emden", "Am 9. November 1914 zerstört der australische Kreuzer Sydney bei den Kokosinseln die Emden. Sie hatte im Indischen Ozean mehr als 20 Handelsschiffe aufgebracht.", *KF, "abw"),
        ("1914", "Falklandinseln", "Am 8. Dezember 1914 vernichtet ein überlegenes britisches Geschwader Spees Geschwader; nur der Kleine Kreuzer Dresden entkommt.", *SS),
        ("1915", "Doggerbank", "Am 24. Januar 1915 stellen britische Schlachtkreuzer in der Nordsee die deutschen Schlachtkreuzer; der Panzerkreuzer Blücher sinkt.", *SS),
        ("1915", "Kriegsgebiet um Großbritannien", "Am 4. Februar 1915 erklärte das Reich die Gewässer um Großbritannien und Irland zum Kriegsgebiet. Nach der Versenkung der Lusitania und der Arabic wurde der Feldzug eingeschränkt und im Herbst 1915 beendet.", *UB),
        ("1916", "Skagerrak", "Vom 31. Mai bis 1. Juni 1916 trifft die Hochseeflotte vor Jütland auf die Grand Fleet. Die Briten verlieren mehr Schiffe und Männer, an der Blockade ändert sich nichts.", *SS),
        ("1916–17", "Kaperfahrt der Seeadler", "Felix Graf von Luckner führt die Seeadler auf Kaperfahrt durch Atlantik und Pazifik bis zum Schiffbruch vor Mopelia.", *LU),
        ("1917", "Uneingeschränkter U-Boot-Krieg", "Vom 1. Februar 1917 an sollte in Sperrgebieten jedes Schiff versenkt werden. Geleitzüge nahmen dem Feldzug ab Frühjahr 1917 die Wirkung; im Oktober 1918 wurde er eingestellt.", *UB),
    ]),
    "uebersee": ("Krieg in Übersee", "Wann und wie die deutschen Kolonien verloren gingen.", [
        ("1914", "Togo", "Britische und französische Truppen erobern die kleine Kolonie im ersten Kriegsmonat, August 1914.", *KOL),
        ("1914", "Tsingtau", "Am 7. November 1914 erobern japanische Truppen mit britischer Hilfe den Hafen Tsingtau im Pachtgebiet Kiautschou.", *TS),
        ("1915", "Deutsch-Südwestafrika", "Am 9. Juli 1915 kapituliert die Schutztruppe bei Khorab vor südafrikanischen Truppen.", *KOL),
        ("1916", "Kamerun", "Im Februar 1916 weichen Verwaltung und Schutztruppe in die neutrale spanische Kolonie Rio Muni aus; die letzte Festung Mora ergibt sich.", *KOL, "abw"),
        ("1918", "Deutsch-Ostafrika", "Am 25. November 1918 ergibt sich die Schutztruppe unter Paul von Lettow-Vorbeck in Nordrhodesien, zwei Wochen nach dem Waffenstillstand in Europa.", *KOL, "abw"),
        ("1918", "Beethoven in Bandō", "Am 1. Juni 1918 spielen deutsche Gefangene aus Tsingtau im japanischen Lager Bandō Beethovens Neunte, die erste Aufführung in Japan.", "Tsingtau 1914", WK + "uebersee/tsingtau/#neunte"),
        ("1919", "Versailler Vertrag", "Deutschland verzichtet auf alle Kolonien; sie werden Mandatsgebiete des Völkerbundes.", *KOL),
    ]),
    "kaiserreich": ("Vom Krieg zur Republik", "Wer im Reich entschied, und wie die Monarchie endete.", [
        ("1916", "Dritte Oberste Heeresleitung", "Am 29. August 1916 entlässt der Kaiser den Generalstabschef Falkenhayn. Hindenburg wird sein Nachfolger, Ludendorff „Erster Generalquartiermeister“.", *LH),
        ("29.9.1918", "Ruf nach Waffenstillstand", "Die Oberste Heeresleitung, die militärische Führung des Reichs, fordert Verhandlungen über einen Waffenstillstand.", *UEB_ENDE),
        ("3./4.11.", "Kiel", "Matrosen und Arbeiter demonstrieren für die Freilassung verhafteter Meuterer; eine Militärstreife schießt in die Menge. Am 4. November bilden die Aufständischen den ersten Arbeiter- und Soldatenrat.", *REV),
        ("9.11.1918", "Republik", "Max von Baden gibt eigenmächtig die Abdankung des Kaisers bekannt und übergibt sein Amt an Friedrich Ebert (SPD). Philipp Scheidemann ruft die Republik aus, etwa zwei Stunden später Karl Liebknecht die „freie sozialistische Republik“.", *REV),
        ("11.11.1918", "Waffenstillstand", "Erzberger und Foch unterzeichnen bei Compiègne den Waffenstillstand. Um 11 Uhr enden die Kämpfe.", *UEB_ENDE),
        ("28.11.1918", "Abdankung", "Wilhelm II., seit dem 11. November im Exil in den Niederlanden, unterzeichnet die Abdankungsurkunde.", *UEB_ENDE),
    ]),
}


def wk_leiste(ordner):
    """Seitenleiste „Eckdaten“ eines Weltkriegs-Bereichs (Muster .sl-leiste in style.css)."""
    titel, defn, punkte = WK_LEISTEN[ordner]
    z = ['  <section class="sl-leiste" aria-labelledby="h-eckdaten">',
         f'    <h2 id="h-eckdaten">{e(titel)}</h2>',
         f'    <p class="sl-def">{e(defn)} Kurzfassung; die Belege stehen auf der jeweils verlinkten Seite.</p>']
    for marke, t, text, seite_, href, *abw in punkte:
        hinweis = ' <span class="marke">Angaben weichen ab</span>' if abw else ''
        z.append(f'    <details class="sl-punkt sl-kurz"><summary><span class="sl-marke">{e(marke)}</span><span>{e(t)}</span></summary>'
                 f'<p>{e(text)}{hinweis} <span class="sl-quelle">Belege: <a href="{e(href)}">{e(seite_)}</a></span></p></details>')
    z.append('  </section>')
    return '\n'.join(z)


def e(s):
    return html.escape(s, quote=True)


def kachel_srcset(pre, datei, gross):
    """srcset/sizes für Kachelbilder mit kleiner Fassung (Phase 7.5, werkzeuge/bildgroessen.py)."""
    wurzel = pathlib.Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(wurzel / "werkzeuge"))
    from bildgroessen import srcset_attr
    return srcset_attr(f"{pre}{e(datei)}", wurzel / datei, gross)


def kachel(k, pre, gross=False):
    """Eine Kachel im Stil der Bereichsübersichten. pre: relativer Weg zum Repo-Wurzelordner."""
    klassen = "projekt kk-b-gesch" + (" kk-einigung" if k.get("muster") else "") + (" gross" if gross else "")
    icon = k.get("icon", "erster-weltkrieg")
    band = f'<span class="band"><img src="{pre}icons/{icon}.svg" alt="" width="40" height="40"></span>'
    if k.get("bild"):  # Titelbild statt Musterband; Bilder sind KI-generiert (Schild „KI-Bild“, Hinweis unter dem Raster)
        datei, pos = k["bild"]
        band = (f'<span class="band mit-bild"><img class="titelbild" src="{pre}{e(datei)}"{kachel_srcset(pre, datei, gross)} alt="" '
                f'style="object-position:{e(pos)}" loading="lazy"><span class="ki">KI-Bild</span>'
                f'<img src="{pre}icons/{icon}.svg" alt="" width="40" height="40"></span>')
    band, video_attr = mit_video(k, band, pre)
    if not k.get("href"):
        return (f'      <div class="{klassen} vorbereitung">\n        {band}\n'
                f'        <span class="rubrik">In Vorbereitung</span>\n'
                f'        <span class="titel">{e(k["titel"])}</span>\n'
                f'        <span class="hinweis">Seite folgt</span>\n      </div>')
    return (f'      <a class="{klassen}" href="{e(k["href"])}"{video_attr}>\n        {band}\n'
            f'        <span class="rubrik">{e(k.get("rubrik", "Seite"))}</span>\n'
            f'        <span class="titel">{e(k["titel"])}</span>\n'
            f'        <span class="text">{e(k["text"])}</span>\n'
            f'        <span class="hinweis">{e(k["hinweis"])}</span>\n      </a>')


def mit_video(k, band, pre):
    """Kurzclip beim Antippen (geschichte/kachel-video.js), Standbild = Titelbild. Gibt (band, data-video-Attribut).
    MP4 (H.264) zuerst: auf iPhone/iPad hardwaredekodiert und sicher abspielbar, WebM nur als Ersatz."""
    if not k.get("video"):
        return band, ""
    vpfad, vname = k["video"]
    pos = k["bild"][1]
    band = band.replace('<span class="ki">', (
        f'<video class="kachel-video" muted playsinline preload="none" aria-hidden="true" tabindex="-1" '
        f'style="object-position:{e(pos)}"><source src="{pre}{e(vpfad)}.mp4" type="video/mp4">'
        f'<source src="{pre}{e(vpfad)}.webm" type="video/webm"></video><span class="ki">'), 1)
    return band, f' data-video="{e(vname)}"'


def karte(k, pre, themen):
    """Große Karte mit eigenen Themenlinks (Überarbeitungsplan 12/2026, AP 1.1). Der Titel ist der Link zur
    Bereichsseite; über CSS (.karte-link::after) ist die ganze Fläche klickbar. Die Themenlinks liegen darüber und sind
    einzeln erreichbar. themen: [(Linktext, href)]. Keine Links in Links."""
    klassen = "projekt kk-b-gesch mit-links" + (" kk-einigung" if k.get("muster") else "") + " gross"
    icon = k.get("icon", "erster-weltkrieg")
    datei, pos = k["bild"]
    band = (f'<span class="band mit-bild"><img class="titelbild" src="{pre}{e(datei)}"{kachel_srcset(pre, datei, True)} alt="" '
            f'style="object-position:{e(pos)}" loading="lazy"><span class="ki">KI-Bild</span>'
            f'<img src="{pre}icons/{icon}.svg" alt="" width="40" height="40"></span>')
    band, video_attr = mit_video(k, band, pre)
    links = "".join(f'<li><a href="{e(h)}">{e(t)}</a></li>' for t, h in themen)
    return (f'      <div class="{klassen}">\n        {band}\n'
            f'        <span class="rubrik">{e(k["rubrik"])}</span>\n'
            f'        <a class="titel karte-link" href="{e(k["href"])}"{video_attr}>{e(k["titel"])}</a>\n'
            f'        <span class="text">{e(k["text"])}</span>\n'
            f'        <ul class="themen-links" aria-label="Themen: {e(k["titel"])}">{links}</ul>\n      </div>')


def kurz_links(b):
    """Themenzeile eines Weltkriegs-Bereichs als Links (AP 1.5): Einträge von „kurz“ der Reihe nach den Kacheln zugeordnet."""
    namen = [x.strip() for x in b["kurz"].split("·")]
    ziele = list(b["kacheln"]) + [k for _, _, ks in b.get("abschnitte", []) for k in ks]
    if len(ziele) < len(namen):
        raise SystemExit(f'{b["ordner"]}: „kurz“ hat mehr Einträge als Kacheln')
    aus = []
    for n, k in zip(namen, ziele):
        h = k["href"] if k["href"].startswith("http") else b["ordner"] + "/" + k["href"]
        aus.append((n, h))
    return aus


def bildwahl(bereiche, pre):
    """Bildband der fünf Weltkriegs-Bereiche (Vorschlag B, 28.11.2026). pre: relativer Weg zum Repo-Wurzelordner."""
    teile = []
    for b in bereiche:
        if b.get("bild"):
            datei, pos = b["bild"]
            bild = (f'<img src="bilder/bereiche/{e(datei)}" alt="" style="object-position:{e(pos)}" loading="lazy">'
                    '<span class="ki">KI-Bild</span>')
            klasse = "bw mit-foto"
        else:
            bild = (f'<span class="bw-muster"><img src="{pre}icons/{b.get("icon", "erster-weltkrieg")}.svg" alt="" width="48" '
                    'height="48"></span>')
            klasse = "bw ohne-foto"
        # Titel = Link zum Bereich (ganze Fläche per CSS), Themenzeile = einzelne Links (AP 1.5)
        kurz = '<span aria-hidden="true"> · </span>'.join(f'<a href="{e(h)}">{e(t)}</a>' for t, h in kurz_links(b))
        teile.append(f'      <div class="{klasse}">{bild}<span class="bw-text">'
                     f'<span class="bw-rubrik">{e(b["rubrik"])}</span><a class="bw-titel bw-link" href="{e(b["ordner"])}/">{e(b["titel"])}</a>'
                     f'<span class="bw-kurz">{kurz}</span></span></div>')
    hinweis = f'    <p class="ki-hinweis"><span class="ki">KI-Bild</span> {e(KI_HINWEIS)}'
    if any(not b.get("bild") for b in bereiche):
        hinweis += " Bereiche ohne Bild erhalten ihres später."
    return '    <div class="bildwahl">\n' + "\n".join(teile) + "\n    </div>\n" + hinweis + "</p>"


def raster(kacheln, pre, klasse="bereiche-raster", gross=False):
    return f'    <div class="{klasse}">\n' + "\n".join(kachel(k, pre, gross) for k in kacheln) + "\n    </div>"


def seite(*, pfad, titel, beschreibung, kicker, h1, einleitung, name, unter, icon, vorschau, pfadleiste, inhalt,
          noindex=False, muster=False, banner=True, ziel_uebergang=None):
    tiefe = pfad.count("/")
    pre = "../" * tiefe
    url = SITE + pfad
    bild, alt = VORSCHAU[vorschau]
    # Kachel-Video (17.12.2026): Übergangs-CSS und Skript nur auf Seiten mit einer Kachel mit Clip
    mit_video = 'data-video="' in inhalt
    video_css = f'<link rel="stylesheet" href="{pre}geschichte/kachel-video.css">\n' if mit_video else ""
    video_js = f'<script src="{pre}geschichte/kachel-video.js" defer></script>\n' if mit_video else ""
    robots = '<meta name="robots" content="noindex">\n' if noindex else ""
    # Ziel einer Kachel-Überblendung (18.12.2026): Regeln inline, eine externe Datei griff im Test nicht zuverlässig
    ziel_css = (f'<style>/* Ziel der Überblendung von einer Kachel mit Clip (geschichte/kachel-video.js), ohne Kopfbild: '
                f'nur Überblendung der Seite, Startwert .35 s */@view-transition{{navigation:auto}}'
                f'::view-transition-old(root),::view-transition-new(root){{animation-duration:.35s}}'
                f'@media (prefers-reduced-motion: reduce){{@view-transition{{navigation:none}}}}</style>\n'
                if ziel_uebergang else "")
    kopf = ""
    if pfadleiste:
        teile = [f'<a href="{e(h)}">{e(t)}</a>' for t, h in pfadleiste]
        kopf = ('<nav class="kk-pfad" aria-label="Pfad"><div class="kk-in">' + " › ".join(teile)
                + f' › <span aria-current="page">{e(name)}</span></div></nav>\n')
    schild_href = pfadleiste[-1][1] if pfadleiste else SITE
    # banner=False: kein Bereichsbanner, Titel direkt unter der Hauptnavigation. Seit 30.12.2026 (Jan) nutzt keine Seite
    # den Schalter mehr; die Geschichte-Übersicht hat wieder ein Kopfband wie die anderen Bereiche.
    if banner:
        kopf += f'''<header class="kk-kopf">
  <div class="wrap">
    <a class="kk-schild" href="{e(schild_href)}">
      <img class="logo" src="{pre}icons/{icon}.svg" alt="" width="44" height="44">
      <div>
        <div class="kk-name">{e(name)}</div>
        <div class="kk-unter">{e(unter)}</div>
      </div>
    </a>
  </div>
</header>
'''
    kicker_html = f'    <div class="kicker">{e(kicker)}</div>\n' if kicker else ""
    return f'''<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src \'self\' https://kaffeeundkommiss.github.io; script-src \'self\' https://kaffeeundkommiss.github.io \'unsafe-inline\'; style-src \'self\' https://kaffeeundkommiss.github.io \'unsafe-inline\'; img-src \'self\' https://kaffeeundkommiss.github.io https://kaffeeundkommiss.goatcounter.com data: blob:; font-src \'self\' https://kaffeeundkommiss.github.io data:; connect-src \'self\' https://kaffeeundkommiss.github.io https://api.dawum.de https://kaffeeundkommiss.goatcounter.com; media-src \'self\' https://kaffeeundkommiss.github.io blob:; object-src \'none\'; base-uri \'self\'; form-action \'self\'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<!-- Erzeugt mit geschichte/werkzeuge/gliederung.py, dort ändern -->
<title>{e(titel)} · Kaffee und Kommiss</title>
<meta name="description" content="{e(beschreibung)}">
{robots}<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:locale" content="de_DE">
<meta property="og:site_name" content="Kaffee und Kommiss">
<meta property="og:title" content="{e(titel)} · Kaffee und Kommiss">
<meta property="og:description" content="{e(beschreibung)}">
<meta property="og:url" content="{url}">
<!-- Vorschau für Linkvorschauen, erzeugt mit werkzeuge/vorschau.js -->
<meta property="og:image" content="{SITE}vorschau/{bild}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{e(alt)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{SITE}vorschau/{bild}">
<link rel="icon" href="{pre}icons/{icon}.svg" type="image/svg+xml">
<link rel="icon" href="{pre}favicon-32.png" type="image/png" sizes="32x32">
<link rel="apple-touch-icon" sizes="180x180" href="{pre}apple-touch-icon.png?v=2">
<meta name="theme-color" content="#23211C">
<link rel="stylesheet" href="{SITE}schriften/schriften.css">
<link rel="stylesheet" href="{pre}basis.css">
<link rel="stylesheet" href="{pre}style.css">
{video_css}{ziel_css}</head>
<body class="kk-b-gesch kk-breit{' kk-einigung' if muster else ''}">
<div class="kk-leiste"><div class="kk-in">
  <a class="kk-haus" href="{SITE}"><img src="{pre}kk-tasse.svg" alt="" width="22" height="22"><span>Kaffee und Kommiss</span></a>
  <nav class="kk-bereiche" aria-label="Bereiche"><a href="{SITE}politik/">Politik</a><a href="{SITE}sicherheitspolitik/"><span class="kk-lang">Sicherheitspolitik</span><span class="kk-kurz">Sicherheit</span></a><a href="{G}" aria-current="true">Geschichte</a></nav>
</div></div>
{kopf}
<main>
  <section class="einleitung mittig">
{kicker_html}    <h1>{e(h1)}</h1>
    <p>{e(einleitung)}</p>
  </section>

{inhalt}
</main>

<footer class="kk-fuss"><div class="kk-in">
  <p><a href="{SITE}">Kaffee und Kommiss</a>: Politik, Sicherheitspolitik und Geschichte mit Quellen. Private, nichtkommerzielle Zusammenstellung, mit KI erstellt (<a href="https://kaffeeundkommiss.github.io/ueber/">Über diese Seite</a>). Fehler gefunden? <a href="{SITE}kontakt/">Bitte mit Quelle melden</a>. <a href="{SITE}kontakt/#impressum">Impressum</a> · <a href="{SITE}kontakt/#datenschutz">Datenschutz</a></p>
</div></footer>
{video_js}<script src="https://kaffeeundkommiss.github.io/suche.js" defer></script>
</body>
</html>
'''


def abschnitt(gid, titel, koerper, sichtbar=True):
    if not sichtbar:  # ohne sichtbare Zwischenüberschrift, Name nur für Screenreader
        return f'  <section class="themen" aria-label="{e(titel)}">\n{koerper}\n  </section>\n'
    return (f'  <section class="themen" aria-labelledby="{gid}">\n    <h2 class="gruppe" id="{gid}">{e(titel)}</h2>\n'
            f'{koerper}\n  </section>\n')


def bezuege(gid, titel, eintraege, zusatz=None):
    """zusatz=(bereichsklasse, hinweis): Block deutlich als Zusatz außerhalb des Hauptbereichs absetzen
    (Geschichte-Übersicht, 21.12.2026): Marke „Zusatz“, Farbe des Zielbereichs, Trennlinie, Hinweissatz."""
    a = "\n".join(f'      <a href="{e(h)}"><b>{e(t)}</b><span>{e(s)}</span></a>' for t, h, s in eintraege)
    if zusatz:
        klasse, hinweis = zusatz
        return (f'  <section class="bezuege zusatz {klasse}" aria-labelledby="{gid}">\n'
                f'    <h2 class="gruppe" id="{gid}"><span class="zusatz-marke">Zusatz</span> {e(titel)}</h2>\n'
                f'    <p class="zusatz-hinweis">{e(hinweis)}</p>\n'
                f'    <div class="bezug-liste">\n{a}\n    </div>\n  </section>\n')
    return (f'  <section class="bezuege" aria-labelledby="{gid}">\n    <h2 class="gruppe" id="{gid}">{e(titel)}</h2>\n'
            f'    <div class="bezug-liste">\n{a}\n    </div>\n  </section>\n')


def schreiben(rel, text):
    ziel = os.path.join(WURZEL, rel)
    os.makedirs(os.path.dirname(ziel), exist_ok=True)
    with open(ziel, "w", encoding="utf-8") as f:
        f.write(text)
    print("geschrieben:", rel)


def einsetzen(rel, block):
    ziel = os.path.join(WURZEL, rel)
    s = open(ziel, encoding="utf-8").read()
    neu, n = re.subn(r"<!-- bereiche:anfang -->.*?<!-- bereiche:ende -->",
                     lambda m: "<!-- bereiche:anfang -->\n" + block + "\n  <!-- bereiche:ende -->", s, flags=re.S)
    if n != 1:
        raise SystemExit(f"{rel}: Marken <!-- bereiche:anfang/ende --> fehlen")
    if neu != s:
        open(ziel, "w", encoding="utf-8").write(neu)
        print("aktualisiert:", rel)


# Band „Technik im Modell“ unter dem Bildband der Weltkriegs-Übersicht (30.11.2026, Variante A).
# Miniaturen sind die Vorschaubilder der Technikseite; neues Modell hier ergänzen.
TECHNIK_MODELLE = [("graben.jpg", "Schützengraben"), ("dr1-dunkel.jpg", "Fokker Dr.I"),
                   ("mk2-dunkel.jpg", "Mark II"), ("g98-dunkel.jpg", "Gewehr 98"),
                   ("luetzow-dunkel.jpg", "SMS Lützow"),
                   ("l31-dunkel.jpg", "Zeppelin L 31"),
                   ("mg08-dunkel.jpg", "MG 08")]
TECHNIK_SYMBOL = ('<svg class="tm-icon" viewBox="0 0 48 48" aria-hidden="true" focusable="false">'
                  '<g fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round">'
                  '<path d="M24 9 37 16.5v15L24 39 11 31.5v-15Z"/><path d="M11 16.5 24 24l13-7.5M24 24v15"/></g>'
                  '<path d="M6 26a18 7 0 0 0 36 4" fill="none" stroke="currentColor" stroke-width="2" '
                  'stroke-linecap="round" opacity=".75"/><path d="m38.5 27.2 3.8 2.9-4.4 1.6" fill="none" '
                  'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" opacity=".75"/></svg>')


def technik_band():
    n = len(TECHNIK_MODELLE)
    daumen = "".join(f'<img src="technik/bilder/{b}" alt="" width="72" height="45" loading="lazy">'
                     for b, _ in TECHNIK_MODELLE)
    return ('    <a class="tm-band" href="technik/">' + TECHNIK_SYMBOL
            + f'<span class="tm-text"><span class="tm-rubrik">Zusatz · {n} Modelle</span>'
            '<span class="tm-titel">Technik im Modell</span>'
            '<span class="tm-kurz">Drehbare 3D-Modelle: Schützengraben, Flugzeug, Panzer, Gewehr, Schiff, Luftschiff und Maschinengewehr</span></span>'
            f'<span class="tm-daumen">{daumen}</span><span class="tm-pfeil" aria-hidden="true">→</span></a>')


def main():
    # 1. Geschichte
    oben = [
        dict(rubrik="Bereich 1 von 2 · 1864–1914", titel="Einigungskriege und Kaiserreich", href="einigungskriege-kaiserreich/",
             icon="einigungskriege-kaiserreich", muster=True,
             bild=("geschichte/einigungskriege-kaiserreich/bilder/titelbild.jpg", "50% 30%"),
             # KI-Clip (Jan, 18.12.2026); die Bereichsseite hat kein Kopfbild, dort nur Überblendung der Seite
             video=("geschichte/einigungskriege-kaiserreich/bilder/titelbild", "kachel-einigungskriege-kaiserreich"),
             text="Wie führten die drei Einigungskriege zur Reichsgründung 1871? Feldwebel Luchmann erlebte zwei dieser "
                  "Kriege als Soldat. Der zweite Abschnitt zeigt, wie Gesellschaft, Verfassung und Bündnispolitik das "
                  "Kaiserreich bis 1914 prägten.",
             themen=[("Einigungskriege", "einigungskriege/"), ("Kaiserreich 1871–1914", "kaiserreich/")]),
        dict(rubrik="Bereich 2 von 2 · 1914–1918", titel="Erster Weltkrieg", href="erster-weltkrieg/", icon="erster-weltkrieg",
             bild=("geschichte/erster-weltkrieg/bilder/titelbild.jpg", "40% 35%"),
             # KI-Clip (Jan, 17.12.2026); die Weltkriegs-Übersicht hat kein Kopfbild, dort nur Überblendung der Seite
             video=("geschichte/erster-weltkrieg/bilder/titelbild", "kachel-weltkrieg"),
             text="Warum es 1914 zum Krieg kam, wie er an fünf Fronten vier Jahre lang verlief und wie er 1918 mit dem "
                  "Waffenstillstand und dem Ende der Monarchie ausging.",
             themen=[(b["titel"] if b["ordner"] != "uebersee" else "Übersee", "erster-weltkrieg/" + b["ordner"] + "/")
                     for b in WK_BEREICHE]),
    ]
    karten = "\n".join(karte(k, "../", k["themen"]) for k in oben)
    ki_block = (f'\n    <div class="ki-block"><p class="ki-hinweis"><span class="ki">KI-Bild</span> {e(KI_HINWEIS_G_KURZ)}</p>'
                f'<details class="ki-details"><summary>Details zu den Titelbildern</summary><p class="ki-hinweis">{e(KI_HINWEIS_G)}</p>'
                '</details></div>')
    inhalt = abschnitt("g-bereiche", "Zwei Bereiche", '    <div class="bereiche-raster zwei">\n' + karten + "\n    </div>"
                       + ki_block, sichtbar=False)
    inhalt += bezuege("g-bezug", "Militär und Politik nach 1945", [
        ("Die Bundeswehr seit 1955", SITE + "sicherheitspolitik/bundeswehr/",
         "Die Streitkräfte der Bundesrepublik: Gründung 1955, Auftrag im Bündnis und Auslandseinsätze bis heute."),
        ("Wie der Bundestag über Auslandseinsätze entscheidet", SITE + "sicherheitspolitik/bundeswehr/#parlament",
         "Heute entscheidet der Bundestag über bewaffnete Auslandseinsätze. Wie es dazu kam und wie ein Mandat entsteht, "
         "zeigt der Abschnitt „Parlamentsarmee“."),
    ], zusatz=("kk-b-sipo", "Außerhalb des Zeitraums 1864–1918: Beide Seiten gehören zum Bereich Sicherheitspolitik."))
    besch = ("Geschichte von 1864 bis 1918 in zwei Bereichen: Einigungskriege und Kaiserreich 1864–1914 sowie der Erste "
             "Weltkrieg 1914–1918 mit Landkrieg, Luftkrieg, Seekrieg, Übersee und dem Kaiserreich im Krieg, jede Angabe mit Quelle.")
    schreiben("geschichte/index.html", seite(
        pfad="geschichte/", titel="Geschichte", beschreibung=besch, kicker=None, h1="Geschichte 1864–1918",
        einleitung="Von den Einigungskriegen über die Gründung des Kaiserreichs bis zum Ersten Weltkrieg.",
        name="Geschichte", unter="Einigungskriege, Kaiserreich und Erster Weltkrieg", icon="geschichte", vorschau="geschichte",
        pfadleiste=None, inhalt=inhalt))

    # 2. Einigungskriege und Kaiserreich
    kacheln = [
        dict(rubrik="Bereich 1 von 2", titel="Einigungskriege 1864–1871", href="../einigungskriege/", icon="einigungskriege",
             muster=True, bild=("geschichte/einigungskriege/bilder/titelbild.jpg", "22% 30%"),
             video=("geschichte/einigungskriege/bilder/titelbild", "kachel-einigungskriege"),
             text="Drei Kriege in sieben Jahren: 1864 gegen Dänemark, 1866 zwischen Preußen und Österreich, 1870/71 gegen "
                  "Frankreich. Dazu ein Soldat, der in zwei dieser Kriege kämpfte: Feldwebel Luchmann.",
             hinweis="1864 · 1866 · 1870/71 · Feldwebel Luchmann"),
        dict(rubrik="Bereich 2 von 2", titel="Kaiserreich 1871–1914", href="../kaiserreich/", icon="kaiserreich", muster=True,
             bild=("geschichte/kaiserreich/bilder/titelbild.jpg", "62% 30%"),
             video=("geschichte/kaiserreich/bilder/titelbild", "kachel-kaiserreich"),
             text="Das Deutsche Kaiserreich von der Gründung 1871 bis 1914: die drei Kaiser, die Gesellschaft zwischen "
                  "Industrie und Kulturkampf und die Politik mit Reichsverfassung, Militär und Bismarcks Bündnissystem.",
             hinweis="Kaiser · Gesellschaft · Politik"),
    ]
    inhalt = abschnitt("g-bereiche", "Zwei Bereiche", raster(kacheln, "../../", "bereiche-raster zwei", gross=True)
                       + f'\n    <p class="ki-hinweis"><span class="ki">KI-Bild</span> {e(KI_HINWEIS_EK)}</p>')
    inhalt += bezuege("g-weiter", "Danach", [
        ("Erster Weltkrieg 1914–1918", WK, "Das Kaiserreich zog 1914 in den Krieg: Ursachen, Julikrise, Verlauf und Kriegsende."),
    ])
    schreiben("geschichte/einigungskriege-kaiserreich/index.html", seite(
        pfad="geschichte/einigungskriege-kaiserreich/", titel="Einigungskriege und Kaiserreich 1864–1914",
        beschreibung="Die Einigungskriege 1864 bis 1871 mit Feldwebel Luchmann und das Deutsche Kaiserreich 1871 bis 1914 "
                     "mit Kaiser, Gesellschaft und Politik, jede Angabe mit Quelle.",
        kicker="Geschichte · 1864–1914", h1="Einigungskriege und Kaiserreich",
        einleitung="Zwei Bereiche: die Einigungskriege von 1864 bis 1871 und das Deutsche Kaiserreich von seiner Gründung "
                   "1871 bis zum Beginn des Ersten Weltkriegs 1914.",
        name="Einigungskriege und Kaiserreich", unter="1864 bis 1914, mit Karten und Belegen", icon="einigungskriege-kaiserreich",
        vorschau="einigungskriege", pfadleiste=[("Geschichte", G)], inhalt=inhalt, muster=True,
        ziel_uebergang="kachel-einigungskriege-kaiserreich"))

    # 3. Fünf Bereiche des Ersten Weltkriegs
    for b in WK_BEREICHE:
        fertig = any(k.get("href") for k in b["kacheln"] + [k for a in b.get("abschnitte", []) for k in a[2]])
        hinweis = ('    <p class="vorbereitung-hinweis">Seiten „in Vorbereitung“ erscheinen erst mit Inhalt, wenn jede '
                   'Aussage mit zwei voneinander unabhängigen Quellen belegt ist.</p>') \
            if any(not k.get("href") for k in b["kacheln"]) else ""
        koerper = raster(b["kacheln"], "../../../", "bereiche-raster drei" if len(b["kacheln"]) == 3 else "bereiche-raster") + ("\n" + hinweis if hinweis else "")
        if b.get("ki_hinweis"):
            koerper += f'\n    <p class="ki-hinweis"><span class="ki">KI-Bild</span> {e(b["ki_hinweis"])}</p>'

        inhalt = abschnitt("g-seiten", "Seiten in diesem Bereich", koerper)
        for gid, titel, ks in b.get("abschnitte", []):
            inhalt += abschnitt(gid, titel, raster(ks, "../../../"))
        if b.get("abschnitte"):  # ein Block links neben der Leiste, auf dem Handy vor der Leiste
            inhalt = '  <div class="sl-links">\n' + inhalt + '  </div>\n'
        if b["ordner"] in WK_LEISTEN:  # Kacheln links, Seitenleiste „Eckdaten“ rechts (ab 1024 px)
            inhalt = '  <div class="sl-oben">\n' + inhalt + wk_leiste(b["ordner"]) + '\n  </div>\n'
        andere = [(x["titel"], WK + x["ordner"] + "/", x["kurz"]) for x in WK_BEREICHE if x is not b]
        andere.append(("Übersicht Erster Weltkrieg", WK, "Ursachen, Julikrise, Kriegsende, Kriegsschuldfrage, Karte der beteiligten Staaten"))
        inhalt += bezuege("g-andere", "Die anderen Bereiche", andere)
        schreiben(f"geschichte/erster-weltkrieg/{b['ordner']}/index.html", seite(
            pfad=f"geschichte/erster-weltkrieg/{b['ordner']}/", titel=f"{b['titel']} · Erster Weltkrieg",
            beschreibung=f"Erster Weltkrieg, Bereich {b['titel']}: {b['kurz']}.",
            kicker=f"Erster Weltkrieg · {b['rubrik']}", h1=b["titel"], einleitung=b["einleitung"],
            name=b["titel"], unter="Erster Weltkrieg 1914–1918", icon=b.get("icon", "erster-weltkrieg"), vorschau=f"wk-bereich-{b['ordner']}",
            pfadleiste=[("Geschichte", G), ("Erster Weltkrieg 1914–1918", WK)], inhalt=inhalt, noindex=not fertig))

    # 4. Kachelreihen in den vorhandenen Übersichten
    einsetzen("geschichte/erster-weltkrieg/werkzeuge/vorlage.html",
              '  <section class="themen bereiche" data-reiter="ueberblick" aria-labelledby="h-bereiche">\n'
              '    <h2 class="gruppe" id="h-bereiche">Fünf Bereiche</h2>\n' + bildwahl(WK_BEREICHE, "../../")
              + '\n' + technik_band() + '\n  </section>')
    einsetzen("geschichte/einigungskriege/index.html",
              '  <section class="themen bereiche" data-reiter="ueberblick" aria-labelledby="h-bereiche">\n'
              '    <h2 class="gruppe" id="h-bereiche">Drei Kriege und ein Soldat</h2>\n' + raster(EK_KACHELN, "../../", "bereiche-raster vier")
              + f'\n    <p class="ki-hinweis"><span class="ki">KI-Bild</span> {e(KI_HINWEIS_KRIEGE)}</p>\n  </section>')
    einsetzen("geschichte/kaiserreich/index.html",
              '  <section class="themen bereiche" data-reiter="ueberblick" aria-labelledby="h-bereiche">\n'
              '    <h2 class="gruppe" id="h-bereiche">Zwei Bereiche</h2>\n' + raster(KR_KACHELN, "../../", "bereiche-raster zwei")
              + f'\n    <p class="ki-hinweis"><span class="ki">KI-Bild</span> {e(KI_HINWEIS_KR)}</p>'
              + '\n    <p class="vorbereitung-hinweis">Seiten „in Vorbereitung“ erscheinen erst mit Inhalt, wenn jede '
                'Aussage mit zwei voneinander unabhängigen Quellen belegt ist.</p>\n  </section>')


if __name__ == "__main__":
    main()
