# Die ersten Bilder verändern die Wahl der hemmenden Quellen

**830 von 960 Bildern** gelingen bei allen vier Zuordnungen,
wenn zunächst vier Bilder je Klasse wiederholt und danach die Masken
variiert werden. Werden schon zu Beginn 16 verschiedene Bilder je
Klasse gezeigt, sind es **625**. Auf allen 20 neuen Grundgraphen
15581 bis 15600 gewinnt die Referenz. Nur sie erreicht die Zahl von
816 Bildern. Der [vorab gewählte Plan](refinement-imprint-protocol.md)
scheitert. Für die Referenz fehlen hier eigene, angepasste Kontrollen.

## Welchen Anteil hat die Kontaktbildung?

In den ersten 64 Paaren sieht das Netzwerk je Klasse vier wiederholte
Bilder (F) oder 16 verschiedene (V). Die erleuchtete Fläche, Helligkeiten,
Zuordnungen und Reihenfolge sind gleich. Das erste Kürzel bezeichnet
den Graphzustand mit den bisherigen, lokal angepassten Verbindungen,
das zweite die Herkunft der neuen Kontaktliste. Alle neuen Kontakte
beginnen mit dem gleichen Gewicht. Für alle folgen dieselben
256 Paare mit wechselnden Masken bei Licht 210 und 255. Ab dem ersten
gezeigten Bild wird der Zustand durchgehend weiterentwickelt.

| Zustand und Quellen | Punkte | Vollständig / 960 | Einzeln / 3.840 | Ziel stumm | Weitere aktiv | Vollständig dunkel / hell |
|---|---:|---:|---:|---:|---:|---:|
| FF | 830 | 830 | 3.691 | 75 | 119 | 429 / 401 |
| FV | 649 | 656 | 3.346 | 428 | 111 | 303 / 353 |
| VF | 734 | 735 | 3.550 | 57 | 300 | 432 / 303 |
| VV | 621 | 625 | 3.324 | 366 | 200 | 308 / 317 |

Punkte zählen Bilder mit vier richtigen Antworten abzüglich der
Bilder mit vier Fehlern. Das Ersetzen der Quellliste kostet im Mittel
147 Punkte, der Wechsel des übrigen Graphzustands 62. Das sind die
beiden gemittelten Effekte über die jeweils andere Bedingung.
Die Differenz der Quelleffekte zwischen V und F beträgt +68 Punkte
mit positivem Vorzeichen auf 17 Grundgraphen. Der übrige Zustand
schließt die Gewichte alter Kontakte und die laufende Dynamik ein.

Von 20.480 neuen Verbindungen gehen bei F insgesamt 2.553 und
bei V insgesamt 4.404 von hemmenden Neuronen aus. Gleich bleiben
1.629 hemmende und 7.230 erregende Kontakte. Bei Zustand F und
neuen V-Quellen steigt die Zahl stummer Zielzellen von 75 auf 428.
Quellidentität und Häufigkeit der Hemmung verändern sich gleichzeitig.
Wir können ihren Anteil hier noch nicht trennen.

## Kontrollen für VV

| Eingriff | Vollständig | Einzeln | Ziel stumm | Weitere aktiv |
|---|---:|---:|---:|---:|
| Keine neuen Kontakte | 0 | 7 | 3.833 | 0 |
| Gleiche Polaritäten, zufällige Quellen | 37 | 1.300 | 2.527 | 49 |
| Wechselnde Benennung | 0 | 78 | 3.748 | 298 |
| Neue E gesperrt | 0 | 6 | 3.834 | 0 |
| Neue I gesperrt | 526 | 3.165 | 321 | 527 |

Auch bei V kostet das vollständige Entfernen der neu entstandenen
Hemmung 99 Bilder. Die wechselnde Benennung ist für jede Klasse und
Helligkeit ausgeglichen. In der ersten Phase tritt jedes V-Bild nur
einmal auf. Die Zuordnung ist daher nicht pro Pixelmuster ausgeglichen.

## Wiederholung

[Messungen](refinement_imprint) mit allen 34.560 Entscheidungen,
Verbindungen, Gewichten und Ressourcen. Geprüft werden dieselben
Kontakte in beiden Empfängergraphen, die Zeitpunkte und die Sperren.
Die 20 Prozesse dauerten zusammen 520,54 s, maximal 17.276 KiB RSS.

~~~sh
(cd Modell && cargo test --release --locked --example token_binding)
python3 -B research/token_ports/refinement_imprint.py
python3 -B research/token_ports/refinement_imprint.py --run /tmp/new-imprint --jobs 4
~~~
