# Die Verteilung der erlernten Gewichte erhalten

Die [Normierung](refinement-scale-protocol.md) kostet im Bestätigungslauf
**64 von 960 Bildern** mit vier richtigen Antworten. Ein gemeinsamer
Faktor bei gleicher Gesamtstärke kostet 34. Wir behalten die von der
[zentrierten Lernregel](refinement.md) erzeugten Gewichte als Referenz.

## Entwicklung

Nach dem Lernen ändern wir einmalig die Gesamtstärke der neu gebildeten
Verbindungen pro Ausgabezelle. Wir erhalten alle relativen Beträge
innerhalb der Zelle, auch das Verhältnis von Erregung zu Hemmung.
Die [Framework-Funktion](https://github.com/SirGator/NERVA/blob/36bd191/src/development/afferent_mass.rs)
begrenzt jeden Kontakt auf 0,25 und die Summe auf 1,5. E − I steht für
die Differenz der Gewichtssummen, keine Messung des Eingangsstroms.

Bei 15341 bis 15350 erreicht das bisherige Verfahren 329 von 480
vollständigen Bildern. Keine der 15 Varianten übertrifft es. Die
folgenden Trefferzahlen verwenden jeweils die Zielreihenfolge des
Protokolls.

| Bezugsgröße | 1 | 2 | 3 | 4 | 5 |
|---|---:|---:|---:|---:|---:|
| E + I | 223 | 260 | 221 | 226 | 229 |
| E | 165 | **286** | 269 | 224 | 226 |
| E − I | 158 | 273 | 276 | 227 | 222 |

Mit Ziel 1,5 für E + I bleiben nur 16 von 1.920 Zielzellen stumm.
Dafür treten 1.345 zusätzliche aktive Ausgänge auf. Die Ausgangslage
hatte 100 stumme Zielzellen und 141 weitere aktive Ausgänge. Die
Auswahl nach Punkten ergibt Ziel 0,85 für E.

## Bestätigung

20 neue Graphen 15351 bis 15370. Die obere Grenze bleibt identisch.
Beim Vergleich mit einem gemeinsamen Faktor prüfen wir zusätzlich
die erreichte Summe über die vier Ausgänge auf jedem Graphen für
jede Zuordnung. Der Zufallsvergleich erhält dieselben Vorzeichen
bei der Bildung und lernt anschließend seine eigenen Beträge.

| Bedingung | Punkte | Vollständig / 960 | Einzeln / 3.840 | Ziel stumm | Andere aktiv |
|---|---:|---:|---:|---:|---:|
| Unverändert | 682 | 683 | 3.470 | 192 | 273 |
| Gemeinsamer Faktor | 646 | 649 | 3.413 | 241 | 310 |
| Lokale Normierung | 610 | 619 | 3.307 | 281 | 457 |
| Ohne neue Kontakte | −960 | 0 | 0 | 3.840 | 4 |
| Zufällige Quellen | −599 | 0 | 447 | 3.387 | 32 |
| Unabhängige Benennung | −741 | 0 | 243 | 3.566 | 710 |
| Neue E gesperrt | −960 | 0 | 0 | 3.840 | 0 |
| Neue I gesperrt | 573 | 581 | 3.266 | 274 | 553 |

Die lokale Normierung gewinnt gegen beide Referenzen auf jeweils
sechs Graphen. Gesamtgewinn −72 und −36 Punkte. Alle drei festgelegten
Kriterien verfehlt. Beide Sperren betreffen hier das normierte Modell.

## Wie stabil ist die Referenz?

Auf drei disjunkten Bestätigungsgruppen liegen Ergebnisse der
gleichen Regel mit gleicher umgekehrter Reihenfolge vor. Dieser
nachträgliche Vergleich schließt die Wiederholungen im
[Reihenfolgetest](refinement_order.md) aus.

| Gruppe | Einzeln / 3.840 | Vollständig / 960 | Min / Median / Max je Graph von 48 |
|---|---:|---:|---:|
| 15291–15310 | 3.235 | 561 | 0 / 29,5 / 45 |
| 15321–15340 | 3.401 | 619 | 6 / 33,5 / 44 |
| 15351–15370 | 3.470 | 683 | 4 / 35 / 46 |

Damit ergeben sich 1.863 von 2.880 vollständigen Antworten (64,69 %).
33 der 60 Graphen lösen mindestens 34 der 48 Bilder. Die 683 der
letzten Gruppe allein wären eine zu optimistische Schätzung der
Zuverlässigkeit.

## Reproduktion

[Gewichte vor und nach dem Eingriff, Spitzenaktivität und Prozesse](refinement_scale).
Summierte Laufzeit und höchstes RSS je Prozess betragen in der
Entwicklung 106,17 s und 17.300 KiB, in der Bestätigung 307,09 s und
63.700 KiB. RSS kann den Start aus dem Python-Prozess einschließen.
Das Prüfskript berechnet jeden Faktor aus den archivierten Gewichten
und prüft zusätzlich die Gesamtstärke der vier Ausgänge.

~~~sh
(cd Modell && cargo test --release --locked --example token_binding)
python3 -B research/token_ports/refinement_scale.py
python3 -B research/token_ports/refinement_scale.py --run /tmp/new-scale --jobs 4
~~~
