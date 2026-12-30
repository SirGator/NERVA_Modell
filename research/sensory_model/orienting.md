# Wie erkennt die Zeitregion den Beginn der Frage?

Im offenen Vergleich auf vier Starts hilft die lernende Region
beim Erkennen einer verteilten Frage. Sie reagiert aber besonders
häufig auf Bruchstücke anderer Zeichen. Über alle untersuchten
Hemisphärenzahlen hinweg bleibt dieses Problem bestehen.
Eine Änderung an vier Parametern der kleineren Schaltung erhält
in derselben Vorserie alle 69 vorher gelösten Fälle.

In einer [zweiten Untersuchung](time_suppression.md) stehen
die 384 Zellen als hemmende Region parallel zum direkten
Eingang. Dort vergleichen wir auch die verschiedenen
Impulsfolgen im Inneren des Gewebes.

[Gewebeversuch](orienting.py) · [Daten](results/onset-trial.json.gz) ·
[Auswertung](results/onset-trial-estimates.json.gz) · [Zeitvarianten](window.py) ·
[Daten](results/onset-window.json.gz) · [Auswertung](results/onset-window-estimates.json.gz)

## Fremder Vorimpuls und echte Frage

Die Starts 30961 bis 30964 erhalten in zwei getrennten Netzen
gegensätzliche Fragebedeutungen. Sie üben je 96 Folgen auf
Einzelzeichen. Auf Kopien testen wir mit 156 Folgen je Bedeutung
die Auswahl in einer neuen Ansicht, leere Positionen und die
Weiterleitung der ungeübten Zeichen h, r und y.

Im Referenzfall feuern die 24 Elektroden der Frage gleichzeitig.
Im zweiten Fall feuern zehn zu Beginn, acht nach 200 µs und die
restlichen sechs nach 400 µs. Die beiden Zeichen treffen 400 µs
früher ein als in der Übung. Im dritten und vierten Fall kommt
1.600 µs vor dem Beginn dieser verteilten Frage ein einzelner
Störimpuls hinzu. Er enthält zwölf zufällige Elektroden oder
zwölf Elektroden aus einer Aufnahme von h, r oder y.
Die darauffolgenden Eingaben sind in allen drei Fällen identisch.

## Gleiche Anzahl Zellen und Verbindungen pro Gewebevariante

Die [neue Region][tissue] schaltet 384 erregende Zellen vor
die sechs Zellen, die den Takt auslösen. Jede erhält acht
Verbindungen von verschiedenen Elektroden und acht von anderen
Zellen dieser Region. Jede Elektrode erreicht 24 Zellen. Jede
Zelle sendet an acht andere und an alle sechs Auslöser.
Die direkte Verbindung der Elektroden zu den sechs Auslösern
entfällt. Die Schaltung hat 1.321 Zellen und 29.664 Kontakte.

Die 3.072 Eingangsverbindungen beginnen bei 0,85, die 3.072
inneren Verbindungen bei 0,02. Beide Gruppen lernen durch die
vorhandene zeitliche Paarung. Die Schwelle einer Gewebezelle
beträgt 0,95, ihre Zeitkonstante 400 µs und die Auslöseschwelle
des gemeinsamen Takts 83. Das Feld empfängt weder Motorvorlagen
noch Angaben zur richtigen Position. Beide Fragebedeutungen
ergeben in jedem Versuch dieselben Endgewichte im neuen Feld.

Die Hemisphären teilen nur dieses Feld. Sie erhalten dieselben
Kontaktzahlen und werden gleich groß angelegt. Bei mehreren
Hemisphären verbinden zwei der acht inneren Kontakte pro Zelle
benachbarte Teile im Ring. Die drei letzten Spalten zählen
Folgen mit exakt gleichen Impulsen der nachgeschalteten 675
Zellen nach Abzug der gemessenen Auslöseverschiebung.

| Hemisphären und innere Struktur | Fälle ohne Vorimpuls / 72 | Ohne Vorimpuls / 1.248 | Zufälliger Vorimpuls / 1.248 | Zeichenausschnitt / 1.248 |
|---|---:|---:|---:|---:|
| 1 | 40 | 1.162 | 322 | 8 |
| 2 | 39 | 1.140 | 326 | 10 |
| 3 | 39 | 1.148 | 318 | 10 |
| 4 | 30 | 1.142 | 318 | 8 |
| 6 | 37 | 1.154 | 304 | 6 |
| 8 | 42 | 1.160 | 318 | 10 |
| 16 | 35 | 1.164 | 322 | 8 |
| 4, ohne Querwege | 35 | 1.156 | 326 | 10 |
| 4, vier Querwege | 40 | 1.142 | 318 | 8 |
| 4, je vier Schichten | 34 | 1.146 | 298 | 10 |
| 4, je zwei Zellgruppen | 35 | 1.138 | 326 | 8 |

Jeder vollständige Fall verlangt 24 Bewegungen und
Ruheentscheidungen. Mit Vorimpuls schafft keine Variante
einen vollständigen Fall. Der Unterschied zwischen den
beiden Störquellen ist größer als der zwischen den
Gewebevarianten. Mit einer Hemisphäre löst die Region bei
782 der 1.248 zufälligen Vorimpulse zu früh aus. Bei einem
Zeichenausschnitt geschieht das 1.240-mal. Die beiden
Bedeutungen teilen sich die Eingaben, die 1.248 Antworten
beruhen auf 624 verschiedenen Prüfpositionen.

## Was das Lernen im neuen Feld ändert

Mit einer Hemisphäre gelingt bei vollständig eingefrorenem
Gewebe keine exakte Weitergabe der verteilten Frage. Das gilt
auch, wenn nur die inneren Verbindungen lernen. Wenn nur die
Eingänge lernen, gelangen ohne Störung 1.022 von 1.248 Folgen
exakt durch die Schaltung. Mit beiden Lerngruppen sind es
1.162. Der Vorteil kehrt sich bei zufälligem Vorimpuls um.
Die Eingangsgruppe allein erreicht 404, beide zusammen 322.

Mit stärkeren Anfangsgewichten von 0,90 und 0,04 sowie einer
Auslöseschwelle von 95 gelingt die Weitergabe ohne Vorimpuls
1.248-mal. Nach einem Vorimpuls gelingt sie nie. Diesen
Verlauf erzeugt auch die kleinere Schaltung, wenn zehn
gleichzeitige Impulse für den Takt genügen. Die Lernbedingungen
wurden auf Start 30960 erkundet. Diese vier weiteren Starts
reichen für keine Rangfolge der sieben Hemisphärenzahlen.

## Auslösen, Speichern und Erholen

In der [zweiten Vorserie][clock] summieren die sechs Auslöser
mit einer Zeitkonstante von 400 µs bis zur Schwelle 13.
Die Speicherzellen integrieren mit 1.000 µs und haben eine
Sperrzeit von 100 µs. Die Auslöser reagieren so auf das
zweite Fragment der Frage. Der zeitliche Abstand zur Übung
verlängert sich um weitere 200 µs. In der Tabelle kommt der
Vorimpuls jeweils aus einem anderen Zeichen.

| Änderung an der kleineren Schaltung | Gleiche Impulsfolge / 1.248 | Vollständige Fälle / 72 |
|---|---:|---:|
| Alle vier Einstellungen zusammen | **1.248** | **69** |
| Schwelle 12 | 0 | 0 |
| Auslöser mit 200 µs | 0 | 0 |
| Speicher mit 800 µs | 0 | 0 |
| Sperrzeit 300 µs | 384 | 47 |
| Zusätzlich vier lernende Hemisphären mit Auslöseschwelle 160 | 0 | 0 |
| Dasselbe Feld eingefroren | 0 | 0 |

Die 384 exakten Folgen mit langer Sperrzeit entsprechen genau
den Vorlagen mit einem einzigen Zeichen. Bei den beiden
aufeinanderfolgenden Zeichen kann eine in beiden Bildern
aktive Elektrode auf eine noch gesperrte Zelle treffen.

Das Auslösen an der zweiten Gruppe nutzt die zeitliche
Verteilung der Eingänge. Eine einzelne Gruppe ab 13 Impulsen
kann den Takt weiterhin zu früh starten. Die [neue
Prüfung](window.md) verschiebt den Fragebeginn, die Fragmente
und jede einzelne Elektrode der beiden Zeichen. Bei bis zu zwölf
frühen Eingängen bleiben alle 423 Erfolge auf 24 neuen Starts
erhalten. Der dreizehnte löst den Takt zu früh aus.

## Nachrechnung

Die [Rekonstruktion des Gewebes](onset_replay.py) erzeugt
Verbindungen und Impulse aus der Startnummer und den
Elektrodensignalen. Sie prüft beide lernenden Kontaktgruppen
getrennt. Die zwei Archive umfassen 144 und 64 Simulationen,
60.660.314 und 15.846.976 protokollierte Impulse sowie
8.149.036 und 589.844 Gewichtsänderungen im neuen Gewebe.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/onset-trial
python3 -B -m sensory_model.orienting "$p.json.gz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_orienting "$p.json.gz" "$p-estimates.json.gz"
p=sensory_model/results/onset-window
python3 -B -m sensory_model.window "$p.json.gz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_window "$p.json.gz" "$p-estimates.json.gz"
~~~

[tissue]: https://github.com/SirGator/NERVA_Modell/blob/aedd53f915d1272b6621b5bc3a9c1e4b4d76ee52/research/examples/sensory_organization/timed_visual/onset.rs
[clock]: https://github.com/SirGator/NERVA_Modell/blob/6584ea7c9329e6869659cc381b6346abd6d570a6/research/examples/sensory_organization/timed_visual/clock.rs
