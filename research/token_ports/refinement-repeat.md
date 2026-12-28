# Die Qualität der Bildbenennung hängt stark vom Startgraphen ab

In der [vorab festgelegten Wiederholung](refinement-repeat-protocol.md)
bleiben **1.461 von 1.920 Bildern** in neuer Reihenfolge bei allen vier
Benennungen richtig. Die geforderten 1.632 werden auch mit vertrauter
Reihenfolge verfehlt. Bei der [ersten Nebenmessung](refinement-level.md)
waren es dort 852 von 960. Die mittlere Zahl gelöster Bilder je Graph
fällt bei gleichem Ablauf von 42,60 auf 37,08 bei 48 möglichen.
Die Standardabweichung steigt von 4,15 auf 12,09.

## Was ändert sich durch die Reihenfolge?

40 neue 512er-Grundgraphen mit je vier zu lernenden Benennungen. Nach
64 anfänglichen Paaren und 256 Übungspaaren beginnen die Messungen
aus Kopien desselben Zustands. Wir ändern nur die Abfolge der
Bildklassen je 16er-Zyklus. Bei beiden Reihenfolgen gibt es je zwölf
Testbilder pro Klasse, halb bei Helligkeit 190 und halb bei 235.
Das Modell erhält im Test nur Bilder, für einen Treffer braucht die
richtige Ausgangszelle mindestens einen neuen Spike und die eindeutig
höchste Spur. Die vier Zuordnungen werden getrennt gelernt. Ein Bild
mit vier Treffern ergibt einen Punkt, eines mit vier Fehlern minus eins.

| Verfahren | Punkte | Vollständig / 1.920 | Einzeln / 7.680 | Ziel stumm | Weitere aktiv |
|---|---:|---:|---:|---:|---:|
| a = 0, bekannt | 1.464 | 1.467 | 7.104 | 397 | 308 |
| a = 1/16, bekannt | 1.480 | 1.483 | 7.138 | 343 | 314 |
| a = 0, neu | 1.428 | 1.434 | 7.060 | 439 | 292 |
| a = 1/16, neu | 1.458 | 1.461 | 7.123 | 361 | 309 |
| Kein Wachstum | −1.912 | 0 | 8 | 7.672 | 0 |
| Zufallsquellen bei gleicher Polarität | −295 | 81 | 2.908 | 4.727 | 166 |
| Wechselnde Benennung | −1.828 | 0 | 97 | 7.582 | 364 |
| Neue E gesperrt | −1.920 | 0 | 0 | 7.680 | 0 |
| Neue I gesperrt | 1.340 | 1.350 | 6.929 | 307 | 750 |

Die 22 vollständigen Bilder Unterschied zwischen den Reihenfolgen
erklären den Rückgang gegenüber der ersten Stichprobe nur zu einem
kleinen Teil. Die Wahl mit a = 1/16 gewinnt 30 Punkte gegenüber der
zentrierten Wahl auf 22 von 40 Graphen. Das verfehlt die Ziele 48
und 26. Der Vorteil gegenüber der Sperre der neuen hemmenden Kontakte
erreicht die Vorgaben mit 118 Punkten und 26 Graphen. Mit wirksamer
Hemmung entstehen 54 zusätzliche Fälle mit stummem Ziel und 441
weniger zusätzliche aktive Ausgänge. Bei Helligkeit 190/235 ergeben
sich 739/722 vollständige Bilder, nach I-Sperre 711/639.

## Ausfälle einzelner Ausgänge

Nachträgliche Diagnose. In beiden Reihenfolgen, mit a = 0 und nach
Sperre der neuen Hemmung liegen dieselben fünf Graphen unter 16 von
48. Die letzte Spalte zählt für jeden Ausgang die fehlenden Spikes,
wenn gerade dieser Ausgang gefragt ist. Pro Ausgang sind es 48 Fälle.

| Graph | Bekannt | Neu | Neu ohne neue I | Stumm je Ziel in neuer Reihenfolge |
|---|---:|---:|---:|---|
| 22053 | 13 | 12 | 12 | 3, 34, 3, 1 |
| 22056 | 3 | 2 | 2 | 46, 0, 4, 1 |
| 22057 | 12 | 14 | 14 | 0, 0, 26, 0 |
| 22065 | 15 | 14 | 15 | 2, 1, 30, 1 |
| 22079 | 6 | 6 | 7 | 0, 0, 0, 36 |

Die schwachen Graphen bleiben vollständig in allen Kennzahlen.
Das Muster legt eine Untersuchung der Lernsignale und Erregbarkeit
dieser einzelnen Zellen nahe. Ein Defizit der neuen Hemmung allein
erklärt die Ausfälle unzureichend.

## Reproduktion

[69.120 Entscheidungen, Kontakte je Benennung und Ressourcen](refinement_repeat).
Summierte Laufzeit 775,69 Sekunden, maximal 17.292 KiB RSS je Prozess.
Der Prüfer kontrolliert Reizfolgen, Gewichte und Kontaktlisten beider
Zweige. Ein erneuter Lauf der früheren Messung für 22031 liefert
bytegleich dieselben Ergebnisse und Kontakte.

~~~sh
(cd Modell && cargo test --release --locked --example token_binding)
python3 -B research/token_ports/refinement_repeat.py
python3 -B research/token_ports/refinement_repeat.py --run /tmp/new-repeat --jobs 4
~~~
