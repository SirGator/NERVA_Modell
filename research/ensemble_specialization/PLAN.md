# LR-0090-C · Versuchsplan zur Spezialisierung

Wir prüfen, ob lokale Plastizität und synaptische Konkurrenz eine
zusätzliche, reproduzierbare Trennung ähnlicher Reize erzeugen. Das
sensorische LR-0090-B-Gewebe mit Hemmung im eigenen Pool liefert
unverändert seine Spikes. In der Empfängerbank gilt die für alle
Arme einheitliche Grundschwelle 0,73. Sie liegt nahe der mittleren
erreichten Schwelle in LR-0090-B. Die schnelle Spike-Anpassung bleibt
aktiv. 24 erregende Zellen und vier hemmende Zellen empfangen und
verarbeiten diese Aktivität im selben nativen Graphen. Keine neue
Zelle hat vorab eine Reizklasse oder einen reservierten Eingang.

Alle Arme haben 1.276 Zellen, 12.792 aktive Kontakte und dieselben
Kanten, Verzögerungen, Polaritäten und Ausgangsgewichte. Jede der 24
zusätzlichen erregenden Zellen erhält alle 384 Eingänge der
Empfängerbank. Das Gewicht pro Kontakt startet bei der gleichen
Zielgröße mit kleinen zufälligen Abweichungen. Die vier
Hemmungszellen unterscheiden sich in ihren geometrischen Einzugsgebieten.

Das Gewebe erlebt 64 kurze Bilder mit jeweils 20 ms Abstand. Vier
Szenen teilen zwölf leuchtende Orte und haben je zwei unterschiedliche
Orte. Positionen und RGB-Kanäle wechseln zwischen Reizbelegungen.
Jede Darbietung enthält zwei neu ausgeloste schwächere Hintergrundorte.
Die Reihenfolge der Bilder ist je Viererblock zufällig. Kein
Klassenindex erreicht das Gewebe. Normale STDP verwendet nur die
Zeitdifferenz lokaler Spikes. Im Konkurrenzarm redistribuiert der
vorhandene Mechanismus die eingehende Gewichtsmasse einer Zelle.

Nach Exposition werden ausschließlich die Gewichte der plastischen
Kontakte in einen unabhängig rekonstruierten Anfangszustand
übernommen. Damit kann eine Antwortänderung aus länger bestehenden
Kontaktänderungen folgen. Die Zeitverläufe der Testreize, kurzfristige
Zustände und der Anfangszustand des Sensors sind in jedem Arm gleich.
In der Auslese ist die Plastizität eingefroren. Vier Arme werden
verglichen.

- Unveränderte Gewichte.
- STDP ohne synaptische Konkurrenz.
- STDP mit lokaler synaptischer Konkurrenz.
- Dieselben Gewichte wie mit Konkurrenz, je Zielzelle und
  RGB-Vorzeichenkanal räumlich umgeordnet.

## Auswahl und unabhängige Bestätigung

Der Pilot verwendet drei Netzstarts und drei Rasterbelegungen. Im
eingefrorenen Modell werden anfängliche mittlere Kontaktbeträge
0,018, 0,030 und 0,045 verglichen. Für jede Stärke zählt der kleinere
der beiden Anteile schwacher Prüfantworten mit und ohne Konkurrenz,
die sich vom zugehörigen Leerreiz unterscheiden. Auswahl ist die
kleinste Stärke mit mindestens 80 Prozent in beiden Bedingungen und
höchstens durchschnittlich 80 Prozent rekrutierten Zellen. Sonst
maximiert die Auswahl den kleineren Antwortanteil, bei Gleichstand
gilt die kleinere Stärke. Ein verfehltes Auswahlkriterium wird
ausgewiesen. Zuordnungslabels und Versuchserfolg der Armvarianten
gehen in diese Wahl nicht ein.

Die Bestätigung verwendet sechs andere Netzstarts und fünf neue
Rasterbelegungen. Referenz- und Prüfvarianten verwenden physisch
andere Störorte als die Trainingsbilder. In der zweiten Serie
wird die Plastizität ausschließlich mit synthetischen Bildern
desselben Generators angeregt. Geprüft wird anschließend auf
unveränderten Debian-Bildpaaren aus LR-0090-B. Dieses Replay misst
Transfer auf die vorhandenen Desktopbilder. Die Aufnahmefamilien
sind bereits aus dem früheren Versuch bekannt.

## Vorab festgelegte Endpunkte

Primär zählt die strikte Zuordnung unter Konkurrenz auf den neuen
Rasterbelegungen. Die Kosinusdistanz der Spike-Histogramme dient
der externen Bewertung. Stille, Identität mit dem Leerreiz und
fehlende oder gleichrangige Referenzen gelten als Fehlschläge.
Eine erfolgreiche Konkurrenzvariante benötigt mindestens zehn
Prozentpunkte Zugewinn gegenüber eingefrorenen Gewichten, eine
positive Untergrenze des paarweise über Netz- und Reizachse
resampelten 95-%-Intervalls und mindestens 80 Prozent vom Leerreiz
verschiedene Antworten. Die Untergrenze der Differenz für diese
Antwortquote gegenüber der eingefrorenen Referenz darf weder mit
noch ohne Konkurrenz unter −5 Prozentpunkten liegen. Bei
bestandenem Primärtest messen der Vergleich mit umgeordneten
Gewichten und der Vergleich mit STDP ohne Konkurrenz, welcher
Anteil der Verbesserung der Zuordnung örtlicher Gewichte oder
der Konkurrenz zugeschrieben werden kann. Die umgeordneten
Gewichte behalten ihre Verteilung je Zelle und Kanal.

Zusätzlich werden Spikezahl, Rekrutierung, exklusive
Antwortzellen, Unterschiede zum Leerreiz, die feste
0,85-Trennschwelle aus LR-0090-A, die Kosinusmarge und
Jaccard-Überlappung zwischen Prüfantwort und Referenz dokumentiert.
Das Debian-Replay ist ein getrennter Transferendpunkt. Der
Versuch prüft native Musterbildung bei fester Anatomie.
