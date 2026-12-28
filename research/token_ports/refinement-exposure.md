# Belichtung und kurzfristige synaptische Abschwächung ergänzen sich

Zusammen erkennen die beiden vorhandenen Mechanismen **6.587 von
7.680 Positionen** unter allen vier gelernten Bild-Zeichen-Zuordnungen.
Bei der statischen Referenz sind es 5.169. Die Belichtungsregel für
sich allein erreicht das [vorab festgelegte Kriterium](refinement-exposure-protocol.md)
gegenüber dieser Referenz nicht. Die Wirkung hängt davon ab, welche
Signalübertragung dahinter steht.

## Ergebnisse auf 22371 bis 22410

40 Graphen, je 48 Positionen und vier Lichtstufen. Für einen Erfolg
muss bei jeder Zuordnung die richtige Zelle während des Bildes feuern
und am Ende allein die stärkste Spur haben. Die letzte Spalte zählt
jede der vier Zuordnungen einzeln.

| Zustand | 160 | 190 | 235 | 255 | Gesamt | Einzeln / 30.720 |
|---|---:|---:|---:|---:|---:|---:|
| Statisch | 429 | 1.618 | 1.742 | 1.380 | 5.169 | 24.413 |
| Synapsen mit 6 ms Erholung | 508 | 1.622 | 1.718 | 1.623 | 5.471 | 25.188 |
| Belichtungsregel | 1.423 | 1.423 | 1.423 | 1.187 | 5.456 | 27.619 |
| Beides | 1.649 | 1.649 | 1.651 | 1.638 | **6.587** | 29.356 |
| Belichtung erst in der Prüfung | 1.610 | 1.708 | 1.699 | 1.378 | 6.395 | 28.906 |
| Belichtung mit zufälligen Quellen | 43 | 45 | 45 | 85 | 218 | 11.428 |
| Belichtung, neue E gesperrt | 0 | 0 | 0 | 0 | 0 | 1 |
| Belichtung, neue I gesperrt | 1.192 | 1.192 | 1.193 | 874 | 4.451 | 25.294 |

| Vergleich | Differenz | Licht 190 und 235 | Positive Graphen | Kriterium |
|---|---:|---:|---:|---|
| Belichtung gegen statisch | +287 | −514 | 25 | verfehlt |
| Beides gegen 6 ms | +1.116 | −40 | 39 | erreicht |
| Beides gegen Belichtung | +1.131 | +454 | 38 | erreicht |
| Belichtung von Anfang an gegen späten Einsatz | −939 | −561 | 3 | verfehlt |

Das Hinzufügen der Belichtungsregel bringt bei synaptischer Abschwächung
829 Positionen mehr als bei statischer Übertragung. Diese Differenz
ist eine Beschreibung der Wechselwirkung. Die vier Helligkeitsproben
starten pro Bild bei identischer Vorgeschichte. Die Zustände verschiedener
Modelle können dagegen durch den bisherigen Verlauf voneinander abweichen.

## Warum der Ort des Eingriffs zählt

Die vorhandene [Belichtungsregel](../../Modell/src/model/sensory/exposure.rs)
passt Kanalraten vor der Impulserzeugung an eine bisherige helle
Referenz in 16 Teilflächen an. Bei Licht 160 sinkt die Zahl stiller
Zielzellen von 4.932 auf 127 von 7.680. Gleichzeitig steigen die
mitfeuernden falschen Ausgänge von 3 auf 643. Mit zusätzlicher
kurzfristiger synaptischer Abschwächung stehen 180 stille Zielzellen
182 mitfeuernden Konkurrenten gegenüber. Bei Licht 255 gibt es mit
der Kombination 296 mitfeuernde Konkurrenten gegenüber 1.165 bei
alleiniger Belichtungsregel.

Auch der späte Einsatz hilft bei den unveränderten Kontakten der
statischen Referenz. Damit erklärt die Darstellung der Reize einen
beträchtlichen Teil der Fehler. Die Anpassung auf der Sensorfläche
ist von Hand festgelegt. Diese Ergebnisse belegen keine selbstständige
Entwicklung der Helligkeitsanpassung im neuronalen Netz.

## Was lokal gelernt wurde

Für die alleinige Belichtungsregel liegen 5.238 vollständig richtige
Positionen zwischen lokaler und zufälliger Quellwahl gleicher Polarität.
Alle 40 Graphen profitieren. Die Sperrung der erregenden Kontakte
kostet alle vollständigen Lösungen. Bei der Sperrung der hemmenden
Kontakte gehen 1.005 Positionen verloren, auf 38 Graphen wirkt die
Hemmung positiv. Keine ankommenden Impulse mussten dabei gelöscht
werden. Diese Kontrollen betreffen nur die Variante mit alleiniger
Belichtungsregel. Die Kombination wird im
[Folgeversuch](refinement-assembly.md) separat geprüft.

## Reproduktion

~~~sh
python3 -B research/token_ports/refinement_exposure.py
python3 -B research/token_ports/refinement_exposure.py --run /tmp/new-exposure-light --jobs 6
~~~

Die erste Zeile prüft die [archivierten Messungen](refinement_exposure).
Die zweite wiederholt die sechs Trainings- und Kontrollbedingungen mit
ihren zwei Sperren auf synthetischen Bildern. CPU-Prozesszeiten zusammen
1.544,734 s, höchste gemeldete Prozess-RSS 22.944 KiB. Keine Interaktion
mit einem laufenden Desktop.
