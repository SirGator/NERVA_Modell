# Bestehende Zuflüsse und neu gebildete Ausgabepfade

Die gleiche lokale Synapsenbildung führt auf 20 neuen Graphen zu
**576 statt 398 von 960 vollständig richtigen Bildern**, wenn wir nach
dem Lernen die älteren Eingänge von Verarbeitungszellen außerhalb der
acht Tokenports zu den vier Ausgängen blockieren. Alle alten
Verbindungen zwischen den Ports bleiben dabei offen. Es handelt sich
um [gezielte Eingriffe](competition-protocol.md) nach der Kopplung
von Bild und Symbol. Das Netzwerk hat diese Auswahl nicht selbst gelernt.

## Alle Kombinationen auf zehn Entwicklungsgraphen

Die Spalten E und I betreffen nur vorab vorhandene erregende und
hemmende Quellen außerhalb der Ports. P sind alte Verbindungen aus
den Tokenports. Jeder Messpunkt hat 480 Bilder mit je vier Zuordnungen.

| Blockiert | Alle vier richtig | Keine richtig | Einzelne Treffer / 1.920 |
|---|---:|---:|---:|
| Keine | 213 | 17 | 1.446 |
| E | 289 | 9 | 1.616 |
| I | 208 | 18 | 1.438 |
| E und I | 315 | 8 | 1.658 |
| P | 196 | 8 | 1.436 |
| E und P | 252 | 8 | 1.569 |
| I und P | 212 | 9 | 1.461 |
| E, I und P | 309 | 11 | 1.635 |

Ohne Unterbrechung der E-Kontakte kosten die Eingriffe an I allein
fünf vollständige Treffer. Nach Unterbrechung der E-Kontakte bringen
sie 26 weitere. Die Wirkung der hemmenden Kontakte hängt hier davon
ab, welche erregenden Signale noch eintreffen. Das Ergebnis gilt für
diese ausgewählten Eingänge. Über Hemmung im restlichen Netzwerk
sagt es wenig aus.

## Bestätigung bei umgekehrter Klassenfolge

| Messung | Referenz | E und I blockiert |
|---|---:|---:|
| Alle vier Zuordnungen korrekt | 398 | 576 |
| Keine korrekt | 7 | 7 |
| Punkte | 391 | 569 |
| Einzelne Treffer / 3.840 | 2.910 | 3.258 |

Das Punktmaß steigt auf 19 von 20 Graphen. Der Abstand von 178 Punkten
übertrifft die vorgegebene Grenze von 96, die Zahl der Einzeltreffer
steigt um 348. Das getrennte Qualitätsziel von 672 korrekt benannten
Bildern wird um 96 verfehlt. Mit der gewählten Unterbrechung erreichen
die Varianten ohne Wachstum und mit zufälligen Quellen je null,
die unabhängigen Beschriftungen zehn vollständige Treffer.
575 der 582 verbleibenden einzelnen Fehler betreffen überlappende
Bildhälften. Die Kontaktlisten waren über die Eingriffe unverändert.
Zum Zeitpunkt der Unterbrechungen gab es keine abzubrechenden Ankünfte.

Die Netze sehen ausschließlich synthetische Bildfelder. Die zehn
Simulationsprozesse benötigten summiert 601,65 Sekunden, der höchste
RSS betrug 47.148 KiB. [Rohdaten](competition) und [Prüfung](competition.py)
enthalten auch die negativen Kontrollen. Die [Mustertrennung](separation.md)
betraf andere Graphen. Ihre Zahlen dürfen nicht direkt als Gewinne
gegenüber der neuen Referenz verwendet werden.

```bash
python3 -B research/token_ports/competition.py
python3 -B research/token_ports/competition.py --run /tmp/new-competition --jobs 4
```
