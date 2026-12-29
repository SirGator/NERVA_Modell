# Seltene Anregung im Inneren trennt die Zeichen, erreicht aber zu wenige Ausgänge

Bei Anregung jeder inneren Zelle mit Wahrscheinlichkeit 1/32
entstehen **62 richtige Kontakte und keine falschen**. Alle
übrigen 18 Empfänger bleiben still. Keiner der 62 Kontakte erreicht
Gewicht 0,25. Die gezielte Anregung der Ausgänge aus dem
[ersten Versuch](refinement-echo.md) kann bei der Partnerwahl
teilweise durch eine ungerichtete Anregung ersetzt werden.

## Vergleich vor dem ersten Bild-Zeichen-Paar

Je 32 Erkundungen auf denselben 20 neuen Graphen 22661 bis 22680.
Eine Ausgabe zählt bei einem Vorsprung von mehr als 0,00001 im
Zuwachs der Aktivitätsspur. Jeder gewählte Ausgang bekommt sein
Zeichen auf dem passenden Eingang zurück. Die Lernregel vergleicht
für alle 32 Zeitpaare die lokale Empfangsaktivität aus dem ersten
Zeitfenster mit jeder räumlich verfügbaren Quelle im zweiten.

| Anregung | Ausgaben / 640 | Unterschiedliche Gewinner / 80 | Richtige Kontakte / 80 | Davon ab 0,25 | Alle vier richtig / 20 |
|---|---:|---:|---:|---:|---:|
| Schwarzbild | 0 | 0 | 0 | 0 | 0 |
| Weiße Pixel mit 1/8 | 0 | 0 | 0 | 0 | 0 |
| Weiße Pixel mit 1/2 | 31 | 11 | 11 | 0 | 0 |
| Innere Zellen mit 1/32 | 168 | 62 | 62 | 0 | 9 |
| Innere Zellen mit 1/8 | 391 | 70 | 63 | 1 | 7 |
| Innere Zellen mit 1/4 | 531 | 71 | 63 | 4 | 9 |
| Innere Zellen mit 1/2 | 605 | 60 | 47 | 12 | 3 |
| Innen 1/8, alle Ausgänge zusätzlich 0,1 | 472 | 72 | 68 | 6 | 11 |
| Innen 1/8, alle Ausgänge zusätzlich 0,2 | 537 | 78 | 58 | 1 | 6 |
| Innen 1/8, alle Ausgänge zusätzlich 0,4 | 317 | 69 | 60 | 1 | 7 |
| Jeder Ausgang unabhängig mit 1/4 | 270 | 78 | 78 | 78 | 18 |
| Gezielte ausgeglichene Folge | 640 | 80 | 80 | 80 | 20 |

Keine Bedingung ohne direkte Anregung der Ports erfüllt die
[vorab gesetzte Hürde](refinement-explore-protocol.md) von 76
richtigen Kontakten und 16 vollständigen Graphen. Unter den
ungerichteten Diagnosearmen erreicht nur die unabhängige Anregung
der vier Ausgänge beide Ziele. Diese Anregung setzt keine
Zeichenfolge fest, liefert aber starke direkte Impulse an den
Motorzellen. Der Versuch misst die Ausbildung vor der visuellen
Aufgabe. Eine Bildantwort wurde hier nicht geprüft.

## Häufigkeit, Zuordnung und Stärke

Eine stärkere Anregung erzeugt häufiger eine Ausgabe. Bei 1/2
fallen aber von den 33 Fehlern acht auf stille Empfänger, zwölf
auf Empfänger ohne Sieg und 13 auf falsche Auswahl trotz
mindestens eines Sieges. Bei 1/4 gewinnen auf 14 von 20 Graphen
alle Ausgänge mindestens einmal. Nur neun bilden alle vier
Kontakte richtig. Damit wird die Wahl der richtigen Quelle zum
zusätzlichen Engpass.

In einer nachträglichen Diagnose der 62 richtigen Kontakte bei
1/32 liegt die mediane Korrelation bei 0,9962. Der mediane
Spitzenwert am Ausgang beträgt 0,7639 und am zurückgemeldeten
Eingang 5,1535. Das mediane Gewicht ist nur 0,1335. Der Quotient
aus Kovarianz und regularisierter Quellvarianz misst die Steigung
der linearen Anpassung. Schon bei perfekter Übereinstimmung der
Ereignisse kann er sehr klein sein, wenn der Anstieg am Ausgang
viel geringer war als am Eingang. Daraus ergeben sich zwei
getrennte Untersuchungen zur zeitlichen Abdeckung der Ausgänge
und zur Skalierung des Gewichts nach der Partnerwahl.

## Reproduktion

~~~sh
python3 -B research/token_ports/refinement_explore.py
python3 -B research/token_ports/refinement_explore.py --run /tmp/new-exploration --jobs 5
~~~

Die [Prüfung](refinement_explore.py) rekonstruiert alle Zufallszüge,
Gewinner, Vergleichsevidenzen und Gewichte aus den
[Messdateien](refinement_explore). Die [Anregung](../../Modell/examples/token_binding/exploration.rs)
nutzt denselben Ereignisplaner wie Zeichenreize. Die 20 Prozesse
liefen summiert 31,151 s mit maximal 22.176 KiB RSS je Prozess.
Der frühere Versuch mit Graph 22621 ergibt nach der Umstellung
in allen fünf Messdateien denselben Byteinhalt.
