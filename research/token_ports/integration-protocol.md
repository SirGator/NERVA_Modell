# Reizstärke und Membranzeit bei überlappenden Bildern

In der [Studie zur Auswahl der Quellen](correlation-protocol.md)
verwechselte der Referenzgraph überlappende Bildhälften viel häufiger
als vollständig getrennte Hälften. Die Bildkanäle treiben anfangs nur
einen Teil der Verarbeitungszellen an. Wie viele von ihnen feuern und
wie lange die Erregung wirksam bleibt, könnte die Überlappung ihrer
Antworten bestimmen.

## Konstantes Lernverfahren

Wir verwenden die bisherigen 512 Verarbeitungszellen mit 8 × 8
Eingabepixeln, gleichmäßiger Sensorverdrahtung und vier festen Paaren
von Eingabe- und Ausgabeneuronen. Alle Bedingungen eines Starts müssen
dieselben acht Neuronen verwenden. Die 64 Trainingsbilder haben
verteilte Lücken, keine zusätzliche Pause zum nächsten Lernbild und
einen festen zeitlichen Bezug zum Symbol. Zur Synapsenbildung verwenden
wir Kovarianz, Radius 1 und 32 Runden mit höchstens einer Synapse je
Ziel und Runde bei Stärke 0,046875. Die Lerngrenze bleibt bei 0,01.
Deshalb kann die Zahl tatsächlich gebildeter Verbindungen variieren.
Jeder Vergleich mit zufälliger Verbindungsauswahl erhält dieselben
Empfänger je Runde wie die zugehörige gelernte Variante.

## Auswahl

Wir kreuzen die vorhandene Stärke der sensorischen Synapsen
(1, 1,5 und 2) mit der Membranzeit der Verarbeitungszellen
(20, 35, 55 und 80 ms). Die Portneuronen gehören zu diesen Zellen.
Eine Änderung betrifft deshalb sowohl die Aufnahme als auch die
Ausgabe. Die Referenz verwendet Stärke 2 und 35 ms. Sie muss die
bereits archivierten Antworten und Kontakte auf den Starts 15071
bis 15080 vollständig reproduzieren. Alle Versuche sind isolierte
Simulationen ohne Kopplung an eine laufende Umgebung.

Auf 48 Testbildern mit 50 ms Pause verlangen wir weiterhin für jedes
Bild bei vier wechselnden Zuordnungen jeweils eine eindeutige höchste
Ausgangsaktivität und einen neuen Spike des richtigen Ausgangs.
Primärwert ist die Zahl vierfach richtiger Bilder abzüglich der Bilder
mit keiner einzigen richtigen Antwort. Bei Gleichstand folgen mehr
richtige Einzelantworten, kürzere Membranzeit und geringere Stärke.

Die beste Alternative und die Referenz laufen auf den 20 neuen
Graphen 15201 bis 15220 mit umgekehrter Bildfolge. Ein Vorteil
erfordert mindestens 96 zusätzliche Punkte, bessere Werte auf
mindestens 15 Graphen und mehr Einzelantworten. Das Qualitätsziel
bleibt für sich mindestens 672 vollständig gelöste Bilder von 960
mit jeweils mindestens 240 mehr als in allen drei Kontrollen.
Wir protokollieren die Fehler nach Klassen, die tatsächlich
gebildeten Kontakte sowie Zeit und Spitzenspeicher pro Bedingung.
