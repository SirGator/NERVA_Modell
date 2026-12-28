# Ergänzende Kontakte und abwechslungsreiche Übungsbilder

Mit wechselnden Masken und Licht 185 und 230 werden nach 32 Zyklen
**771 von 960 Bildern** unter allen vier Benennungen richtig erkannt.
Die bisherige Übung erreicht 692. Der Vorteil beträgt 84 Punkte und
133 Einzeltreffer. Er zeigt sich auf 17 der 20 neuen Grundgraphen
15561 bis 15580. Die [Vorgabe](refinement-combination-protocol.md)
für die Übung ist erfüllt. Für die Qualitätsgrenze fehlen 45 Bilder.

Der Vorteil der Übung ist mit gewöhnlicher Quellwahl fast ebenso groß
(+83 Punkte). Die Differenz der Änderungen beträgt nur einen Punkt,
mit positivem Vorzeichen auf 9 von 20 Grundgraphen. Eine besondere
gegenseitige Verstärkung der beiden Verfahren ist damit nicht belegt.

## Wann die Änderung hilft

Jeweils die ersten 64 Bild-Zeichen-Paare sind gleich. Anschließend
übt das Netz mit 16 Paaren pro Zyklus und lokaler Anpassungsrate 0,01.
Die [ergänzende Wahl](refinement-residual.md) mit Faktor 1/16 greift
nur bei der Kontaktbildung. Die [gewöhnliche Wahl](local.md) bestimmt
alle neuen Quellen am selben, unveränderten Signal. Jedes Bild zählt
nur bei vier richtigen Zuordnungen. Je Antwort muss die Zielzelle
neu feuern und allein die stärkste Spike-Spur haben.

| Quellwahl | Licht | Masken | Nach 16 / 960 | Nach 32 / 960 | Davon 190 / 480 | Davon 235 / 480 |
|---|---|---|---:|---:|---:|---:|
| Gewöhnlich | 210 und 255 | fest | 647 | 645 | 290 | 355 |
| Gewöhnlich | 210 und 255 | wechselnd | 708 | 621 | 382 | 239 |
| Gewöhnlich | 185 und 230 | fest | 641 | 552 | 259 | 293 |
| Gewöhnlich | 185 und 230 | wechselnd | 646 | 726 | 375 | 351 |
| Ergänzend | 210 und 255 | fest | 757 | 692 | 313 | 379 |
| Ergänzend | 210 und 255 | wechselnd | 799 | 678 | 385 | 293 |
| Ergänzend | 185 und 230 | fest | 694 | 529 | 206 | 323 |
| Ergänzend | 185 und 230 | wechselnd | 707 | 771 | 379 | 392 |

Der vorab gewählte Plan kostet nach 16 Zyklen sogar 51 Punkte
gegenüber den bisherigen Reizen. Die höchste beobachtete Zahl
von 799 bei hellerem Training und wechselnden Masken fällt bis
zum zweiten Messpunkt um 121 Bilder. Die 48 Bilder pro Grundgraph
sind voneinander abhängig. Zeitpunkte werden an getrennten Kopien
geprüft, ohne den weiteren Lernverlauf zu beeinflussen.

## Welche Kontakte tragen das Ergebnis?

Punkte sind vollständig gelöste Bilder abzüglich der Bilder mit
vier Fehlern. Die letzte Spalte zählt pro Bild und Benennung jeden
anderen aktiven Ausgang einmal. Alle Eingriffe nach 32 Zyklen
verwenden dieselben wechselnden Bilder mit Licht 185 und 230.
Beide Sperren betreffen neue Kontakte zu allen acht Portzellen.

| Bedingung | Punkte | Vollständig | Einzeln / 3.840 | Stumme Ziele | Weitere aktiv |
|---|---:|---:|---:|---:|---:|
| Ergänzend, bisherige Reize als Referenz | 685 | 692 | 3.463 | 336 | 55 |
| Ergänzend, veränderte Reize | 769 | 771 | 3.596 | 165 | 130 |
| Gewöhnliche Wahl, veränderte Reize | 723 | 726 | 3.512 | 103 | 361 |
| Ohne Wachstum | −960 | 0 | 0 | 3.840 | 0 |
| Zufällige Quellen gleicher Polarität | 201 | 227 | 2.526 | 1.208 | 197 |
| Unabhängige Benennung | −904 | 0 | 61 | 3.777 | 202 |
| Neue E gesperrt | −960 | 0 | 0 | 3.840 | 0 |
| Neue I gesperrt | 699 | 702 | 3.490 | 149 | 321 |

Die Sperre hemmender Kontakte vermindert die Zahl stiller Zielzellen
um 16. Zugleich werden 191 weitere Ausgänge aktiv und 69 vollständige
Bilder gehen verloren. Die Erregung trägt in dieser Anordnung alle
korrekten Antworten. Die Rolle der Hemmung zeigt sich besonders
bei der Unterdrückung gleichzeitig aktiver Konkurrenten.

## Reproduktion

[Archiv](refinement_combination) mit Spike-Spuren, Kontaktlisten,
Gewichten und Ressourcen. Der Prüfer rekonstruiert alle 80.640
Einzelantworten, prüft die gleichen ersten Quellen beider Lernregeln,
die konstanten Kontakte innerhalb jeder Regel und die unveränderten
Gewichte vor den Sperren. Die 20 Prozesse dauerten zusammen 1.308,83 s,
maximal 17.548 KiB RSS je Prozess. Ausschließlich erzeugte Bilder im
Speicher, keine Interaktion mit dem Desktop.

~~~sh
(cd Modell && cargo test --release --locked --example token_binding)
python3 -B research/token_ports/refinement_combination.py
python3 -B research/token_ports/refinement_combination.py --run /tmp/new-combination --jobs 5
~~~
