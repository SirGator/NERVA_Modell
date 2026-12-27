# Stärke und Anzahl neuer Synapsen im Vier-Zeichen-Versuch

Die [Reichweitenmessung](radius-protocol.md) zeigt starke Verwechslungen mit teilweise überlappenden Bildern. Im Entwicklungsversuch mit Radius 1,0 und acht Runden erzeugte der passende Port im Mittel 2,23 Spikes. Der stärkste überlappende Konkurrent kam bereits auf 1,72. Wir prüfen, wie sich die Übertragung ändert, wenn neue Synapsen zusammen mehr oder weniger stark erregen oder wenn derselbe Maximalbetrag über mehr Quellen verteilt wird.

## Eingriff

Radius 1,0, offenes Budget und 50 ms Bildpause bleiben fest. Die bereits vorhandenen Synapsen, die Auswahl der Portpaare, der Lernreiz und die Bewertung sind unverändert. Die lokale Kovarianz bestimmt die Reihenfolge der Quellen weiterhin vor dem Einbau. Wir überprüfen für jede Rundenzahl die Identität aller ausgewählten Kontakte über die verschiedenen Gewichte hinweg.

Die Obergrenze für die Summe der neuen Gewichte pro Empfänger beträgt 0,5 / 0,75 / 1 / 1,5 / 2. Wir teilen sie gleichmäßig durch 8, 16 oder 32 mögliche Kontakte. Hat eine Zelle weniger geeignete Quellen, bleibt das tatsächliche Gesamtgewicht entsprechend kleiner. Die bisherige Referenz verwendet acht Runden und Gewicht 0,25.

## Vorab festgelegte Auswahl

Auf den Entwicklungsgraphen 15071 bis 15080 wiederholen wir alle Bedingungen außer der vorhandenen Referenz. Wir zählen Bilder nach der Zahl ihrer aktiven Treffer unter vier Zuordnungen. Als Zielgröße verwenden wir die Zahl der vollständig richtigen Bilder abzüglich der Zahl der vollständig falschen Bilder. Beide gehen mit demselben absoluten Betrag ein. Bei Gleichstand entscheiden mehr richtige Einzelantworten, weniger Runden und zuletzt die kleinere Gewichtssumme.

Die Referenz und die ausgewählte Konfiguration laufen auf 20 neuen Graphen 15121 bis 15140 mit umgekehrter Reihenfolge. Eine Verbesserung verlangt mindestens 96 zusätzliche Punkte bei 960 Bildern, einen Vorsprung auf mindestens 15 der 20 Graphen und mehr Einzelentscheidungen richtig. Die allgemeine Erfolgsschwelle für aktive Viererentscheidungen bleibt bei 70 % und 25 Prozentpunkten Abstand zu allen Kontrollen. Wir melden zusätzlich die Zahl vollständig stiller Bilder, die Verwechslungen, die installierten Kontakte sowie die Laufzeit und den höchsten Prozessspeicher.
