# Mehr Wiederholung und kleinere Anfangsbeträge

[Vorab festgelegt](refinement-consolidation-protocol.md) auf 20 neuen
Graphen. Bei erneuter lokaler Auswahl und anfangs stillen späteren
Verbindungen gelingen nach 64 Übungszyklen **223 von 960 Bildern** in
allen vier Zuordnungen. Alle Kontakte sofort mit dem vollen Betrag
zu bilden erreicht 474. Die Hauptbedingung gewinnt auf keinem Graphen.
Beide ergänzenden Kriterien werden ebenfalls verfehlt.

## Gleiche Bilder wiederholt

Nach den ersten 64 Bild-Symbol-Paaren erhält jeder Graph weitere
16 Paare je Zyklus. Messungen nach 320, 576 und 1.088 Paaren.
Die Bildmasken im Test sind neu. Die Beträge gelten für alle später
gebildeten Kontakte. Bei gestaffelter Bildung beginnen immer acht
Kontakte pro Empfänger mit 1,5/32. Volle Höhe entspricht ebenfalls 1,5/32.

| Quellwahl und Einbau | Späterer Betrag | Vollständig bei 16 / 960 | Bei 32 | Bei 64 | Einzeln bei 64 / 3.840 |
|---|---|---:|---:|---:|---:|
| Sofort | entfällt | 581 | 616 | 474 | 3.010 |
| Gleiche Liste in vier Stufen | voll | 514 | 628 | 486 | 3.052 |
| Gleiche Liste in vier Stufen | halb | 517 | 554 | 423 | 2.881 |
| Gleiche Liste in vier Stufen | null | 147 | 197 | 212 | 2.304 |
| Erneute lokale Wahl | voll | 367 | 404 | 384 | 2.826 |
| Erneute lokale Wahl | halb | 388 | 371 | 342 | 2.745 |
| Erneute lokale Wahl | null | 152 | 198 | 223 | 2.272 |

Die frühere Rangliste erreicht in vier Stufen mit vollem Betrag nach
32 Zyklen den höchsten beschreibenden Wert. Er unterschreitet die
Schwelle von 672. Die Differenz von zwölf Bildern zur sofortigen Bildung
nach ebenso langer Übung ist kein Beleg für einen verlässlichen Vorteil.

Mit frischer Wahl und vollem Betrag sind es 352 Punkte nach 16 und
nach 64 Zyklen. Neun Graphen gewinnen. Der Wechsel zu null nach der
ersten Gruppe kostet bei 16 Zyklen 341 Punkte. Kein Graph gewinnt.
Nach 64 Zyklen liegt der Hauptarm 303 Punkte hinter der Referenz.
Die Kontrollen ohne neue Kontakte, mit zufälligen Quellen und
unabhängiger Benennung lösen 0, 107 und 0 Bilder vollständig.
Die Sperren der neu entstandenen E- und I-Kontakte ergeben 0 und 240.

## Was schwächer wird

Mit sofortiger Bildung steigt die Zahl der Einzelproben ohne
Zielspike von 274 über 393 auf 743. Bei kleiner Testhelligkeit
gelingen 273, 270 und 183 von 480 Bildern vollständig. Der mittlere
Betrag aller neuen E-Kontakte je Ausgang sinkt von 0,839 über 0,822
auf 0,761. Die Wiederholung derselben helleren Übungsbilder genügt
hier nicht zum Erhalt der Antwort. Ob größere Vielfalt bei gleicher
Bildzahl hilft, bleibt zu prüfen.

## Reproduktion

[Protokolle und Entscheidungen](refinement_consolidation) aus 20
Prozessen. Summe ihrer Laufzeiten 2.500,20 Sekunden, maximal 16.360 KiB
RSS je Prozess. Der Prüfer vergleicht auch die Verbindungslisten über
die drei Zeitpunkte. Die Spalte weight ist der volle Anfangsbetrag.
Ab der zweiten Stufe wird er mit later_factor multipliziert.

~~~sh
python3 -B research/token_ports/refinement_consolidation.py
python3 -B research/token_ports/refinement_consolidation.py --run /tmp/new-consolidation
~~~
