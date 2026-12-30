# Zwei Fragepaare in einem gespeicherten Sensory-Modell

NERVA soll für dieselben Zeichen je nach Frage das erste
oder zweite Zeichen auswählen. Wir üben zunächst mit w und g.
Danach üben wir mit u und f in umgekehrter Bedeutung. In jeder
Übung sieht das Netz die Frage und **nur ein einzelnes Zeichen**.
Im Test stehen dem Netz beide Zeichen zur Auswahl.

Für einen [Abrufversuch mit unveränderten Gewichten](thresholds.md)
können die Eingänge je Zielzelle mit `--question-memory target`
oder `--question-memory threshold` begrenzt werden.

## Den vollständigen Vergleich starten

Im Verzeichnis `research` nach dem [Build](README.md#direkt-ausprobieren)
genügt ein Befehl für beide Bedeutungen und alle drei neuen Ansichten.

~~~sh
python3 -B -S -m sensory_model memory
~~~

Der Befehl erstellt zwei temporäre Modelle. Beide lernen die
gleichen Bilder in gegensätzlicher Bedeutung. Nach je 96
Übungen wird der neue Stand geladen und für jedes Fragepaar
in allen drei Ansichten geprüft. Das sind 624 Entscheidungen
je Stand. Eine zusätzliche Leerprobe pro Modell muss still
bleiben. Die Übung geht am gespeicherten Stand weiter.

Innerhalb dieses Aufrufs kann die eingefrorene Vorstufe ihre
Elektrodenmessungen für dieselbe Bildserie wiederverwenden.
Dazu müssen das Rust-Programm, der Inhalt von `field.nerva`,
die Einstellungen und die gesamte Serie von Bildänderungen
übereinstimmen. Zeiten, Bewegungen und Entscheidungen bleiben
außerhalb dieses Zwischenspeichers. Jeder Stand durchläuft
seine eigene Auswahl und Vorhersage. Am Ende des Aufrufs
verfallen die gespeicherten Messungen.

Die Ausgabe zählt vollständige Fälle für das alte und das neue
Fragepaar. Unter `joint` muss derselbe Fall für die alte Regel
bereits nach den ersten 96 Übungen und jetzt für beide Regeln
gelingen. `correct` verlangt alle richtigen Bewegungen und Stille
bei leeren Zielen. `internal` verlangt die exakten Elektroden.
`transfer` bewertet die Elektroden bei h, r und y, für die das
Netz keine Bewegung geübt hat. `by_view` trennt die Ansichten.

| Übungen insgesamt | Alte Regel / 18 | Neue Regel / 18 | Gemeinsam / 18 | Gemeinsam innere Auswahl / 18 | Gemeinsam Übertragung / 9 |
|---|---:|---:|---:|---:|---:|
| 96 | 18 | 0 | 0 | 0 | 0 |
| 192 | 18 | 12 | 12 | 12 | 6 |
| 288 | 6 | 18 | 6 | 6 | 3 |

Die Standardwerte sind Start 31310, `source`, `uf` und ruhende
Bilder. Die [automatische Prüfung](test_memory_demo.py) gleicht
die Ergebnisse je Zeitpunkt und Ansicht mit den archivierten
Messungen ab. Nach 192 Übungen gelingen beide Regeln in `zoom2`
und `joint`. Nach 288 Übungen bleibt nur `joint`.

### Was beim gemeinsamen Lernen der Cursororte scheitert

~~~sh
python3 -B -S -m sensory_model memory --motion 111
python3 -B -S -m sensory_model memory --motion 111 --view joint
python3 -B -S -m sensory_model memory --motion 111 --view bold
~~~

Bei gemeinsamer Vorübung an allen drei Cursororten gelingt
schon vor dem Weiterlernen nur ein alter Fall von 18 mit
bewegtem Cursor. Bei keinem stimmt die innere Auswahl
vollständig. Mit nur einer Ansicht übt die Vorstufe an einem
einzigen h. Dann gelingen anfangs in `joint` und `bold` je sechs
von sechs alten Fällen einschließlich der inneren Auswahl.
Die Bewegungsvorhersage muss also auch über die gleichzeitig
gespeicherten Orte geprüft werden.

### Die Vorhersage auf aktive Bereiche begrenzen

~~~sh
python3 -B -S -m sensory_model memory --regional --motion 111
python3 -B -S -m sensory_model memory --regional --motion 101 --seed 31340 --question-memory reverse --questions fu --fragmented --timing-test edge
~~~

Die erste Zeile liefert bei demselben Start und denselben
drei Cursororten **alle Werte der Tabelle für ruhende Bilder**,
einschließlich der Aufteilung je Ansicht. Die 18 alten Fälle
vor dem Weiterlernen und die sechs gemeinsamen Fälle am Ende
zeigen zugleich die Grenze dieser Korrektur.

Im zweiten Beispiel treffen zwölf verfrühte Eingänge vor den
zeitlich verteilten Fragebildern ein. Hier wechseln auch die
Lernraten, der Start und die Zuordnung der neuen Fragen.
Nach 192 Übungen gelingen alle 18 gemeinsamen Fälle, nach
288 Übungen noch zwölf. Die sechs verlorenen Fälle betreffen
`joint`. Der Unterschied zur ersten Zeile lässt sich wegen
der gemeinsam geänderten Bedingungen keinem einzelnen Faktor
zurechnen.

Die [örtliche Kopplung](../examples/sensory_organization/foreground/regions.rs)
gibt die Bewegungsvorhersage für eine Gruppe von vier mal
vier Pixeln frei, wenn der gemeinsame Beginn und mindestens
acht aktive Rezeptoren in der Gruppe und ihrem Nachbarring
zusammentreffen. Die Bilder liefern die Impulse. Ein
Ortskennzeichen ist beim Abruf überflüssig. Der
[Vergleich an sechs Cursororten](field_regions.md) ergibt
252 von 252 vollständigen Bildern in beiden Lernreihenfolgen.
Bei doppelter Kantenlänge bleiben 90 von 252 erhalten.

## Den Übungsabstand ändern

`--practice` steuert die Abfolge der Beispiele. Die ersten
96 Übungen mit w und g heißen hier A. Dann folgen 96 Übungen
mit dem zweiten Fragepaar B. Verfügbar sind `uf`, `ab`,
`de`, `kn`, `lp`, `oq`, `ts`, `vz` und jeweils die Umkehrung.
Die gerasterten Buchstaben können in der fetten Schrift einen
Pixel über den Cursor hinausragen. Dieser Teil bleibt auch
beim Zusammensetzen mit einer Bewegung erhalten.

| Option | Nach den ersten 192 Übungen | Gesamtzahl |
|---|---|---:|
| `short` als Standard bei `memory` | B | 288 |
| `long` | B B | 384 |
| `old96` | A B | 384 |
| `new96` | B A | 384 |
| `old1` | Abwechselnd einzelne Beispiele aus A und B, A zuerst | 384 |

In der [offenen Suche mit u und f](question_spacing.md)
erreichen vier große Blöcke 102 von 108 gemeinsamen Fällen.
Die Größe der abwechselnden Blöcke darf 1, 4, 12, 24, 48
oder 96 sein. `new` beginnt dabei mit einem neuen Beispiel.
Die beiden Folgen behalten jeweils ihre interne Reihenfolge.
Nach jedem Abschnitt von 96 Übungen speichert und lädt das
Programm beide Modelle.

~~~sh
python3 -B -S -m sensory_model memory --seed 31400 --questions ab --practice old96
python3 -B -S -m sensory_model memory --seed 31400 --questions ab --practice old96 --regional --motion 111
python3 -B -S -m sensory_model memory --seed 31400 --questions ab --practice old1
~~~

Die ersten beiden Aufrufe liefern je 18 gemeinsame Erfolge
nach 192 und 288 Übungen. Nach 384 gelingen sechs. Die
Ergebnisse stimmen in allen drei Ansichten überein, auch bei
Übertragung und innerer Auswahl. Im dritten Aufruf werden
dieselben Beispiele einzeln abgewechselt. Dann gelingen nach
384 Übungen zwölf Fälle. Dieser Start gehört zu einer
[Reihe mit wechselnden Fragepaaren](question_practice.md).

Für einen dauerhaft gespeicherten Stand kann `lessons`
jeden Abschnitt des Plans ausgeben. Mit `--practice` bezeichnet
`--world` die Bedeutung des ersten Fragepaars. Die Bedeutung
von B kehrt das Programm selbst um. `--offset` und `--blocks`
zählen ab dem Beginn der ganzen Folge in Einheiten von 48
Übungen. Ohne `--practice` gilt die bisherige Bedeutung für
ein einzelnes Fragepaar.

~~~sh
d=$(mktemp -d)
python3 -B -S -m sensory_model train "$d/96" --seed 31400 --world 0 --question-memory source
python3 -B -S -m sensory_model lessons --seed 31400 --world 0 --questions ab --practice old96 --offset 2 --blocks 6 > "$d/folge.json"
python3 -B -S -m sensory_model learn "$d/96" "$d/384" --input "$d/folge.json"
python3 -B -S -m sensory_model sample aim --motion 000 | python3 -B -S -m sensory_model predict "$d/384"
~~~

## In drei Ständen üben

Diese Befehle beginnen im Ordner `research` nach dem
[Build](README.md#direkt-ausprobieren). Bei jedem Schritt
entsteht ein neuer Stand im selben Arbeitsverzeichnis. Für die
drei Blöcke von jeweils 96 Übungen läuft die Reihenfolge der
Beispiele über die Blocknummern 0, 2 und 4 fort.

~~~sh
d=$(mktemp -d)
python3 -B -S -m sensory_model train "$d/initial" --question-memory source --view joint --world 0 --seed 31310
python3 -B -S -m sensory_model lessons --world 1 --questions uf --seed 31310 --offset 2 --blocks 2 |
    python3 -B -S -m sensory_model learn "$d/initial" "$d/middle"
python3 -B -S -m sensory_model lessons --world 1 --questions uf --seed 31310 --offset 4 --blocks 2 |
    python3 -B -S -m sensory_model learn "$d/middle" "$d/final"
~~~

Der Startwert legt die Motorzuordnung und die Reihenfolge der
Beispiele fest. `--world 1` vertauscht die erwünschte Position
gegenüber `--world 0`. Mit `--questions fu` statt `uf` lässt sich
die Reihenfolge der Fragebilder im Übungsmaterial tauschen.
Das Netz erhält nur die Bildänderungen, die Zeitpunkte und in
der Übung die gewünschte Bewegung oder die erwartete Stille.

## Prüfen mit ruhendem und bewegtem Cursor

~~~sh
for q in w g u f; do
    for motion in 000 111; do
        python3 -B -S -m sensory_model sample "${q}im" --view joint --motion "$motion" |
            python3 -B -S -m sensory_model predict "$d/final"
    done
done
~~~

Bei diesem Start und dieser Ansicht antwortet das geladene Netz
bei beiden Bewegungsmustern gleich. Die Stimmen zählen die
aktiven Zellen in den vier Motorgruppen. Die vollständige Ausgabe
enthält auch die Elektroden des ausgewählten Bildes.

| Frage | Ziel im Paar `im` | Stimmen | Bewegung |
|---|---|---|---:|
| w | i | 5, 4, 1, 1 | 0 |
| g | m | 1, 1, 4, 0 | 2 |
| u | m | 1, 1, 4, 0 | 2 |
| f | i | 5, 4, 1, 1 | 0 |

Die Bilder für u und f stammen aus den [gerasterten Vorlagen](glyph_inputs.py).
Das Programm zentriert sie im gemessenen Cursorfeld. Es ermittelt
die Bewegung aus der Differenz zweier h-Aufnahmen der jeweiligen
Ansicht. Diese Kombination ist synthetisch. Für `move` fehlen die
passenden Vorlagen der beiden neuen Fragen.

## Was der Stand enthält

Mit `--question-memory source` verwendet NERVA die
[gemeinsame Grenze an der Quelle](question_confirmation.md).
Das begrenzt die Verbindungen von einer Frageelektrode zu
Auswahl und Vorhersage. Die Motorverbindungen lernen wie im
Versuch mit der Grenze 0,5 pro Ziel. `uniform`, `low`, `high`
und `reverse` erproben [veränderte Lernraten](question_rates.md).
Das Profil `high` dient als Gegenprobe.

Das Format 10 hält die gewählte Schaltung, das Lernprofil und
gegebenenfalls die Bildmessung fest. Beim Weiterlernen bleiben
diese Einstellungen und die trainierte Vorstufe erhalten.
Für den direkten Vergleich mit der Ausgangsmessung bleibt
`--retina` ungesetzt. Die ausdrückliche Wahl einer Bildmessung
verwendet deren kalibrierte Motorschwellen. Die
[Tests](test_question_model.py) vergleichen die aus RGB gewonnenen
Übungsreize mit der Forschungsreihe und die gespeicherten
Dateien mit einem durchgängigen Training.

Für drei gespeicherte Cursororte lautet der erste Aufruf
in einem neuen Arbeitsverzeichnis wie folgt.

~~~sh
d=$(mktemp -d)
python3 -B -S -m sensory_model train "$d/initial" --question-memory source --regional --view zoom2 --extra-view joint --extra-view bold --world 0 --seed 31310
~~~

Die zusätzlichen Ansichten liefern je ein bewegtes h vor
der ersten Übung. Auf diesen Stand lassen sich die gleichen
Befehle für `learn` anwenden. Format 11 speichert die örtliche
Freigabe auch in Verbindung mit einer eigenen Bildmessung
oder einer anderen Lernrate. Bei eigenen Übungsdateien stehen
die zusätzlichen Vorbilder in `exposure`.

Das Beispiel oben prüft eine Zeichenreihenfolge und eine
Bedeutung. In der [vollständigen Messung](question_confirmation.md)
müssen die beiden Reihenfolgen, beide Bedeutungen und auch
leere Zielpositionen gelingen. Dort bleiben nach 192 neuen
Übungen 216 von 432 Fällen erhalten.
