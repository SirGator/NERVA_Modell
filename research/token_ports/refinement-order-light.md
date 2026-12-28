# Die gelernte Hemmung trägt mehr bei als die geprüfte Lichtreihenfolge

Die Auswahl mit Licht 185 und 255 erzielt **5.370 von 7.680 vollständig
richtigen Positionen** auf 40 neuen Graphen. Der Vergleich mit 210 und
255 ergibt 60 zusätzliche vollständige Positionen bei 19 positiven
Graphen. Auch die Vergleiche innerhalb desselben Bildbestands bleiben
unter beiden [vorab gesetzten Grenzen](refinement-order-light-protocol.md)
von 384 Positionen und 26 Graphen. Die bisherige Referenz bleibt
deshalb erhalten.

## Auswahl auf 22221 bis 22230

Vier Positionen pro Maske und Besuch bezeichnen die vier Lichtstufen
160, 190, 235 und 255 mit derselben Vorgeschichte. Eine Position zählt
nur bei vier richtigen Benennungen. Die 1.920 Positionen pro Plan
ergeben sich aus zehn Graphen, 48 Besuchen und vier Lichtstufen.
Die Eingabebilder werden in allen drei Reihenfolgen mit exakt derselben
Häufigkeit gezeigt. Beim Wechsel nach Fenstern unterscheidet sich die
anfängliche Helligkeit. Die Lichtstufe kommt nur über die Pixel ins Netz.

| Unteres Licht | Gemischt | Dunkles Fenster zuerst | Helles Fenster zuerst |
|---:|---:|---:|---:|
| 160 | 1.297 | 1.247 | 1.231 |
| 185 | **1.316** | 1.302 | 1.303 |
| 210 | 1.315 | 1.282 | 1.300 |

Bei 160 steigt mit der Gruppierung die Zahl vollständiger dunkler
Positionen von 228 auf 287 bzw. 288 von 480. Bei 235 sinkt sie
dagegen von 381 auf 324 bzw. 315. Mehr Einzeltreffer müssen keine
höhere Zahl vollständig richtiger Positionen ergeben. Die gemischten
Fenster mit 160 erreichen 6.587 Einzeltreffer, die gewählte Variante
mit 185 erreicht 6.163.

## Unabhängige Prüfung auf 22231 bis 22270

| Bedingung | 160 | 190 | 235 | 255 | Gesamt | Einzeln / 30.720 |
|---|---:|---:|---:|---:|---:|---:|
| 185 gemischt | 462 | 1.691 | 1.793 | 1.424 | 5.370 | 24.641 |
| 185 dunkel zuerst | 465 | 1.691 | 1.785 | 1.386 | 5.327 | 24.566 |
| 185 hell zuerst | 461 | 1.689 | 1.778 | 1.386 | 5.314 | 24.616 |
| 210 gemischt | 465 | 1.653 | 1.777 | 1.415 | 5.310 | 24.600 |
| Zufällige Quellen | 1 | 13 | 40 | 113 | 167 | 8.378 |
| Neue E gesperrt | 0 | 0 | 0 | 0 | 0 | 0 |
| Neue I gesperrt | 470 | 1.654 | 1.649 | 1.032 | 4.805 | 23.508 |

Die drei Kontrollen beziehen sich auf 185 gemischt. Zufällige Quellen
übernehmen Empfänger und Vorzeichen und lernen eigene Gewichte. Beide
Sperren wirken nur beim aktuellen Bild ab dem Moment nach der Pause.
Die Sensory-Simulation hat keine ausstehenden Übertragungen verworfen.
Die regulären Verläufe stimmen mit den separat ausgeführten Referenzen
überein. Alle drei Kontrollen erfüllen das Kriterium für die jeweilige
Abhängigkeit. Die Gewinne gegenüber den Zufallsquellen und der
E-Sperre zeigen sich auf allen 40 Graphen, gegenüber der I-Sperre
auf 39.

Der Verlust mit gesperrten I konzentriert sich auf 255 mit 392 der
insgesamt 565 fehlenden Positionen. Bei 160 gewinnt die Sperre acht.
Das bestätigt auf weiteren Initialisierungen die Richtung des
[vorherigen Eingriffs](refinement-light.md). Bei 160 bleiben im
gewählten Modell 4.891 von 7.680 Zielreaktionen aus, bei 255 noch 31.
Ob sich die Reaktion auf unterschiedliche Pulsabstände bereits beim
Eingang stabilisieren lässt, prüfen wir separat.

## Reproduktion

[Auswahl und Bestätigung](refinement_order_light) mit 86.400 und
253.440 Antworten einschließlich Kontrollverläufen. Summierte
Prozesslaufzeiten 463,172 und 1.175,718 s, gemessenes Maximum
17.504 bzw. 30.004 KiB RSS je Prozess.

~~~bash
python3 -B research/token_ports/refinement_order_light.py
python3 -B research/token_ports/refinement_order_light.py --run /tmp/new-order-light --jobs 5
~~~
