# Monatslauf „Versprochen und gemessen“ (wirtschaft/)

Takt: am zweiten Montag im Monat (Startwert, erster Lauf 11.01.2027). Die BA veröffentlicht ihren Monatsbericht meist zum Monatsende oder Monatsanfang.

## Schritte

1. `python3 werkzeuge/wirtschaft.py --abruf`
   Lädt die BA-Zeitreihe neu (Deutschland, Sachsen-Anhalt) und baut die Seite. Bei 429 wartet das Skript bis zu dreimal.
   Fertig wenn: Ausgabe „BA: … zuletzt JJJJ-MM“ zeigt den Vormonat.
2. Neue Veröffentlichungen prüfen und in `wirtschaft/daten/ziele.json` eintragen, jeweils mit Quelle in `quellen.json`:
   - BAMF „Asylzahlen“ des Vormonats (Feld `asyl`)
   - Mindestlohnkommission, Bundesgesetzblatt (B2, B10), Landtag Sachsen-Anhalt (L8, L11)
   - Gerichtsentscheidungen zu Zurückweisungen (B11, Feld `rechtsstand`)
   - Jahres- und Halbjahreswerte, sobald erschienen: BIP (Destatis, AK VGR der Länder), Wanderung (StaLa), Breitbandatlas
   Regel: zwei unabhängige Quellen je Aussage, sonst `"eine": true`.
   Bei jeder neuen oder geänderten Zahl das Feld `einordnung` des Ziels mitprüfen: nur aus den Angaben unter `gemessen` schließen, keine neuen Zahlen; ohne Daten „Noch keine Einordnung möglich: …“. Ändert sich ein Status (z. B. Basiswert eingetragen), Einordnung neu schreiben. `{alq:Deutschland}` und `{alq:Sachsen-Anhalt}` setzt das Skript selbst.
3. In `ziele.json` `stand` und `naechster_lauf` setzen, Skript ohne `--abruf` erneut laufen lassen.
4. Seite im Browser prüfen (Konsole ohne Fehler, Reiter wechseln), dann Commit.

## Bewertungsregeln (von Jan am 28.12.2026 bestätigt)

- Typ B (beziffert): Ampel. Typ R (Richtung): nur Entwicklung. Typ M (Maßnahme): nur Status.
- Migration und Rundfunk: nie eine Ampel, nur Status, Rechtsstand und Zahlen. Das Skript bricht ab, wenn dort eine Ampel gesetzt wird.
- Maßstab Land: Regierungserklärung Siegmund vom 15.12.2026 (kein Koalitionsvertrag).

## Go-live

Beim ersten regulären Lauf: `noindex` in `werkzeuge/wirtschaft-vorlage.html` entfernen, Kicker „Vorabfassung“ anpassen, `werkzeuge/sitemap.py`, `werkzeuge/suche.py` und danach `werkzeuge/inhalt.py` laufen lassen (Inhaltsübersicht /inhalt/; übernimmt die Kopfleiste aus ueber/index.html, also erst nach dem Merge der Navigations-PRs), in `404.html` Wirtschaft in Kopfleiste und Bereichsliste ergänzen, Kachel auf der Startseite von „in Vorbereitung“ auf Stand umstellen.
