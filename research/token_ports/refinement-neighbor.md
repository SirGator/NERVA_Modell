# Die zeitliche Paarung ist entscheidend, die günstigere Quelle bleibt offen

Mit der späteren Antwort der verbundenen Eingangszelle gelingt die
Benennung für **1.652 von 1.920 Bildern** unter jeweils vier
Zuordnungen. Verschiebt man nur diese Antwort innerhalb der
Lernfenster zyklisch um einen Versuch, bleiben **drei** vollständige
Bilder. Die [absoluten Kriterien](refinement-neighbor-protocol.md)
sind erfüllt. Der Vorteil gegenüber der eigenen späteren Antwort
wiederholt sich auf zu wenigen Graphen für das relative Kriterium.

## Zwei lokale Beobachtungen in zwei Phasen

40 neue Graphen 22091 bis 22130. Aufbau, Übung und neue Bildreihenfolge
wie bei der [Wiederholung](refinement-repeat.md). Beim Lernen erhält
der Empfänger nach seiner Bildantwort f den späteren Zuwachs z der
eigenen Spike-Spur (A) oder ein Siebtel des Zuwachses am direkt
verbundenen Zeicheneingang (B). Der Faktor stammt aus der
[vorherigen Beobachtung](refinement-probe.md). Die erste Phase wählt
aus 64 Paaren bis zu 32 neue Kontakte pro Zelle. Die zweite übt deren
Stärken in 16 Gruppen mit je 16 Bild-Zeichen-Paaren. Die Beobachtung
betrifft nur die vier Empfänger der Token-Ausgabe. Weder bei den
vier Eingängen noch bei der späteren Prüfung ändert sich die Regel.
Alle vier Paarungen zwischen Eingängen und Ausgängen bestehen bereits.

| Quellwahl | Übung | Punkte | Vollständig / 1.920 | Einzeln / 7.680 | Ziel stumm | Weitere aktiv | Häufig stumme Zellen |
|---|---|---:|---:|---:|---:|---:|---:|
| A | A | 1.600 | 1.600 | 7.308 | 211 | 252 | 5 |
| B | A | 1.621 | 1.621 | 7.329 | 223 | 218 | 4 |
| A | B | 1.609 | 1.610 | 7.313 | 309 | 89 | 6 |
| B | B | 1.649 | 1.652 | 7.348 | 292 | 64 | 6 |

Die B-Quellwahl erhöht die Zahl hemmender Kontakte an den Ausgängen
von 2.551 auf 3.009 unter 20.480 neuen Kontakten. Im Mittel über
beide Arten der Übung bringt sie 30,5 zusätzliche Punkte. Die
B-Übung gewinnt im Mittel 18,5 Punkte. Die Differenz der Differenzen
beträgt 19 Punkte. Die Hauptbedingung gewinnt gegenüber A/A
49 Punkte, jedoch nur auf 17 der verlangten 26 Grundgraphen. Bei
Licht 190 fällt die Zahl vollständiger Bilder von 811 auf 796.
Bei 235 steigt sie von 789 auf 856.

## Kontrollen für B/B

| Eingriff | Punkte | Vollständig | Einzeln | Ziel stumm | Weitere aktiv |
|---|---:|---:|---:|---:|---:|
| Verschobenes Signal | −1.607 | 3 | 425 | 7.244 | 195 |
| Keine neuen Kontakte | −1.908 | 0 | 12 | 7.668 | 9 |
| Zufallsquellen bei gleicher Polarität | −593 | 13 | 2.043 | 5.627 | 53 |
| Wechselnde Benennung | −1.895 | 0 | 28 | 7.649 | 101 |
| Neue E gesperrt | −1.918 | 0 | 2 | 7.678 | 0 |
| Neue I gesperrt | 1.578 | 1.580 | 7.253 | 190 | 380 |

Ausgewertet wird die höchste eindeutige Spur mit neuem Spike. Vier
Treffer pro Bild geben einen Punkt, vier Fehler minus eins. Die
korrekte zeitliche Ausrichtung gewinnt auf allen 40 Graphen.
Gegen die I-Sperre reichen die 71 Punkte auf 28 Graphen nicht
für die geforderten 96. Trotz des Verlusts an Gesamtqualität
verschwindet durch die Sperre die Gruppe der Zellen mit mindestens
zwölf Ausfällen unter 48 angeforderten Reaktionen. Bei den sechs
zuvor betroffenen Zellen sinken die Ausfälle von 81 auf 36.
Das ist eine nachträgliche Auswertung derselben Prüfungen.

## Reproduktion

[76.800 Entscheidungen und zugehörige Kontaktlisten](refinement_neighbor).
40 Prozesse mit zusammen 1.121,48 s Laufzeit und maximal 18.796 KiB
RSS pro Prozess. Der Prüfer vergleicht die Quelllisten vor und nach
Änderung der Übung, die Gleichheit der Eingangsquellen und die
Bedingungen der Sperren.

~~~sh
(cd Modell && cargo test --release --example token_binding --locked)
python3 -B research/token_ports/refinement_neighbor.py
python3 -B research/token_ports/refinement_neighbor.py --run /tmp/new-neighbor --jobs 6
~~~
