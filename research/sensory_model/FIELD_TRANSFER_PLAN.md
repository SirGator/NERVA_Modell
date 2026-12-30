# Vorabtest der Nachbarverbindungen an 96 anderen Bildern

Die Einstellungen aus der [Suche mit den Debian-Aufnahmen](retinal_span.md)
bleiben eingefroren. Diese Messung prüft die in der Suche gewählte
Schaltung an den [96 neuen Vorlagen](GLYPH_PLAN.md). Die normalen
Elektrodenbilder dieser Vorlagen sind bereits bekannt. Für die
Prüfung der Nachbarschichten wurden die Vorlagen bisher nicht genutzt.

## Anordnung

Wir ergänzen die Bildänderungen rechnerisch um eine Cursorbewegung.
Der erste Cursor belegt ein Rechteck von 16 mal 20 Pixeln, das
zweite befindet sich direkt rechts daneben. Der Wechsel überträgt
−255 und +255 pro Farbkanal. Das Zeichen erscheint mit seiner
gespeicherten Intensität im alten Rechteck. Die Vorlage ist damit
an der gemessenen Cursorbewegung der Aufnahmen orientiert.
Sämtliche hier verwendeten Bildänderungen sind synthetisch.

Die Vorstufe lernt einmal am Cursorwechsel ohne Zeichen. In einer
getrennten Kontrolle enthält diese erste Bewegung das Fragebild f.
Ein einziges Netz pro Ansicht und Einstellung sieht danach alle
16 Zeichen ohne weiteres Lernen. Der saubere Vergleich bezieht
sich auf die ursprüngliche räumliche Messung jedes einzelnen
Zeichens bei ruhendem Cursor. Für alle anderen Prüfungen
verschieben wir das gesamte Bild um einen Pixel nach rechts und
einen nach oben.

Wir vergleichen die gemischte Messung mit und ohne Nachbarschichten.
Die Hauptbedingung nutzt in der ersten Schicht den Radius vier und
mindestens acht benachbarte Impulse. Ein einzelner Nachbar der
ersten Schicht reicht in der zweiten Schicht für die Ergänzung
des lokalen Reizes. Die Hemmung der Ausrichtung bleibt bei 0,03.
Kontrollen ohne zusätzliche Schichten erhalten wahlweise 0,10
oder 0,03. Die vierte Bedingung verwendet beide Schichten und
0,10. Die zusätzliche Übung mit f untersuchen wir nur für die
Hauptschaltung in einem eigenen Netz.

## Prüfgröße und Grenzen

Die Hauptmessung vergleicht **alle 24 Elektroden** mit der
sauberen Vorlage. Für mindestens 92 von 96 Bildern sollen sie
sowohl am ruhigen Original als auch nach Bewegung mit acht
zusätzlichen hellen Pixeln an einem weit entfernten Ort exakt
erhalten bleiben. Wir berichten die Schnittmenge je Bild
und zusätzlich die Übereinstimmung des vollständigen Pixelfeldes.

Getrennt davon prüfen wir Bewegung ohne Störung, acht entfernte
negative Pixel, acht helle sowie acht dunkle Pixel am linken
Rand des Zeichengebiets und neun entfernte helle Pixel. Die
Versuche am Rand und mit neun Pixeln sollen räumliche und
zahlenmäßige Grenzen sichtbar machen. Sie verändern weder die
Prüfgröße noch die gewählte Schaltung. Die Ergebnisse beziehen
sich auf diese festen Vorlagen und diesen Cursor.
