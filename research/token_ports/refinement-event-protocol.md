# Genügt ein späteres lokales Ereignis als Korrektur?

Die [Normierung](refinement-scale.md) nach dem Lernen verschlechterte
das Ergebnis. Nun verändern wir ausschließlich die Korrektur der neuen
Synapsen zu vier Ausgängen während der 16 Übungszyklen. Alte Kontakte,
erste Bildung, Korrektur an den Eingängen, Strom, Dauer und Reihenfolge
wie bei der unskalierten Referenz. Die Eingänge erhalten die bisherige
zentrierte Regel mit Rate 0,01. Pro Empfänger höchstens 32 neue Kontakte,
jeweils maximal 0,25 und zusammen höchstens 1,5.

## Lokale Beobachtungen

Die Eingabe- und Ausgabeneuronen eines Symbols sind bei der
Portauswahl über eine bestehende erregende Verbindung gepaart.
Dieses Vorwissen bleibt eine Einschränkung. Die Lernregel sieht
keine Klassen, Tabelle der richtigen Antworten oder Rangfolge der Zellen.
Das folgende Symbol wird beim Lernen gezeigt. Im Test fehlt es.

Die normale Regel nutzt die Spur der Quelle x während des Bildes und
die Differenz z − f der Spuren der Zielzelle während Symbol und Bild.
Jede Spur ist der um zerfallene Vorgeschichte bereinigte Zuwachs.
Bei einer Zeitkonstante von 50 ms beträgt er für einen einzelnen
Spike im längeren der zwei Fenster mindestens exp(−1). Die zu
prüfende Regel verwendet weiterhin x. Sie vergleicht jetzt das
Vorhandensein eines Spikes der Empfängerzelle im Bildfenster
(f > 0,25) mit drei späteren Ereignissen.

1. Mindestens ein Spike des Empfängers (z > 0,25).
2. Mindestens ein Spike des verbundenen Eingangs (zᵢ > 0,25).
3. Starke Aktivität des verbundenen Eingangs (zᵢ > 2). Zwei
   Spikes können diese Grenze nicht überschreiten.

Die zweite und dritte Variante lesen die Aktivität des bereits
benachbarten Neurons während des Lernens. Sie verwenden dazu die
beim Anlegen der Ports gewählte Paarung. Wir zählen unabhängig
vom Lerner, wie oft das lokale Ereignis bei passenden und anderen
Symbolen eintritt. Das letzte Ereignis kann den gezeigten Reiz
besonders deutlich markieren. Gute Resultate wären Lernen mit
Hilfestellung.

Wir prüfen das rohe Produkt und die zentrierte Kovarianz von x mit
der Differenz der Ereignisindikatoren. Raten 0,003, 0,01 und 0,03.
Alle Daten eines Zyklus werden vor der Gewichtsänderung erhoben.
Bei Übereinstimmung in allen 16 Paaren bleibt der lokale Fehler
null. Erregende und hemmende Quellen liefern entgegengesetzte
Korrekturen. Die ausgewählte Topologie bleibt erhalten.

## Auswahl und Kriterien

Auf 15371 bis 15380 wählen wir nach Punkten, vollständigen Bildern
und Einzelantworten, bei Gleichstand nach kleinerer Rate, obiger
Ereignisreihenfolge und zuletzt roher vor zentrierter Regel.
Die Ausgangslage mit kontinuierlichen Spurwerten läuft separat mit.
Auf 15381 bis 15400 vergleichen wir zusätzlich alle drei Ereignisse
bei ausgewählter Rate und Statistik, die unveränderte Referenz, die
Kontrollen ohne Bildung, mit zufälligen Quellen gleicher Polarität
oder unabhängiger Beschriftung sowie beide nachträglichen Sperren.

Wir verwenden die rückwärts durchlaufene Folge in jeder Phase.
Mindestens 672 von 960 Bildern müssen in allen vier Benennungen
gelingen und mindestens 240 mehr als bei jeder der drei Kontrollen.
Gegen die Referenz fordern wir 96 Punkte Gewinn, Siege auf mindestens
14 Graphen und mindestens gleich viele einzelne Treffer. Für einen
spezifischen Vorteil eines eingangsbezogenen Ereignisses gegenüber der
eigenen Antwort fordern wir 48 zusätzliche Punkte und Siege auf 14
Graphen. Der letzte Vergleich entfällt, wenn die eigene Antwort gewinnt.
