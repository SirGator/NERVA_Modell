# LR-0090-I · Eine fortlaufende Textzeile

Die [vorherige Prüfung](../saturation_live/README.md) stellte nach
jedem Anschlag das Ausgangsbild wieder her. Dieser [vorab festgelegte
Versuch](PLAN.md) lässt im jeweiligen 64er-Verlauf alle Motorwirkungen
stehen. Der Gast beginnt mit 48 A oder 48 B. Nach dem Start berührt
ausschließlich die eigene Entscheidung des jeweils aktiven Arms die
Tastatur. Warten löst keinen Anschlag aus. Jede Gelegenheit beginnt
mit den unveränderten RGB-Bytes der vorhergehenden Nachaufnahme.

## Hauptbefund

Das [vorab festgelegte Kriterium](results/gate.json) wurde erreicht.
Nach 36 Erfahrungen mit vorgeschriebenen Tasten erzeugte die lokale
Regel **380 von 384** sichtbaren Änderungen, gegenüber 363 beim
gepaarten eingefrorenen Modell. Ein starker Deckeneffekt begrenzt
die Aussage. Zufällige A/B-Anschläge erreichten schon 377 von 384.
Der Versuch zeigt eine zuverlässige erste Wahl in diesen sechs
Verläufen mit Vorlauf. Für einen allgemeinen Explorationsvorteil
reicht die Messung nicht aus.

| Arm | Sichtbar ab a×48 von 192 | Sichtbar ab b×48 von 192 | Sichtbar von 384 | Ohne Wirkung | Warten | Wirksame Erstwahl von 6 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Nach Vorlauf lokal | 191 | 189 | 380 | 0 | 4 | 6 |
| Nach Vorlauf eingefroren | 180 | 183 | 363 | 5 | 16 | 3 |
| Direkt lokal | 177 | 179 | 356 | 4 | 24 | 3 |
| Direkt eingefroren | 177 | 179 | 356 | 4 | 24 | 3 |
| Zufall A/B | 189 | 188 | 377 | 7 | 0 | 3 |
| Feste Alternation | 192 | 192 | 384 | 0 | 0 | 6 |

Die [gepaarten Unterschiede](results/paths.csv) nach Vorlauf betrugen
je Gast über beide Anfänge +5, 0 und +12. Fünf vermiedene
wirkungslose Anschläge und zwölf vermiedene Warteantworten erklären
den gesamten Vorteil von 17 Entscheidungen. Bei beiden Anfangslagen
war der lernende Arm in allen drei Gästen bereits vor dem ersten
physischen Feedback wirksam. Die sechs Anfangsentscheidungen stammen
von drei Netzstarts mit paarweise gleichen Vorgeschichten.
Alle 36 Verläufe mit 2 304 Entscheidungen und die 36 zusätzlichen
Kontrollen der Bildruhe waren technisch vollständig.

### Warum Sichtbarkeit hier schnell an die Grenze kommt

Ein Text von 48 Zeichen ist nach Abschneiden des ersten Zeichens
und Anhängen der Taste genau dann gleich, wenn jedes Zeichen seinem
Nachfolger gleicht und das letzte Zeichen der Taste entspricht.
Das ist nur bei 48 gleichen Zeichen möglich. Der externe Test
bestätigte bei allen erfassten Übergängen die Übereinstimmung von
Text- und Vollbildänderung. Im lokalen Arm mit Vorlauf waren nach
der ersten Wahl **alle weiteren 378 Vorbilder gemischt**. In dieser
Phase ist jede der beiden Tasten sichtbar wirksam. Änderungen allein
unterscheiden dann keine sinnvolle Auswahl zwischen den Tasten.

Die [Tastenfolgen](results/total.csv) bestätigen die Einschränkung.
Nach Vorlauf wiederholte das lokale Netz bei 312 von 374 Übergängen
dieselbe Taste. Beim eingefrorenen Vergleich waren es 194 von 357,
bei Zufall 198 von 378. Die längste lokale Wiederholung umfasste 40
Tastendrücke. Alle drei Varianten nutzten in jedem Verlauf beide
Tasten und alle vier möglichen Tastenpaare. Die feste Alternation
erzielte die maximale Wirkung mit nur zwei Paaren und 49 verschiedenen
Vollbildern je Lauf. Häufige Änderungen bedeuten keine hohe Vielfalt.

### Gegenbefund und nächste Prüfung

Ohne Vorlauf änderte das Netz in 384 Auslesefenstern 8 908 Mal
synaptische Gewichte. Die [nachträgliche Prüfung](results/motor.csv)
fand dabei **keine Bremsentladung**. Alle 384 Motor-Spikefolgen,
Quoren und Aktionen stimmten exakt mit dem eingefrorenen Gegenstück
überein. Mit Vorlauf wurden 391 Bremsentladungen gemessen. Keine
der 384 Motor-Spikefolgen war dann mit dem parallelen Kontrollarm
identisch, bei 207 Gelegenheiten blieb die gewählte Aktion gleich.
Nach der ersten abweichenden Entscheidung unterscheiden sich auch die
gesehenen Bilder. Diese Diagnose misst Verlaufseffekte.

Vom lokalen Arm mit Vorlauf erreichten 377 von 380 sichtbaren
Änderungen den kalibrierten Differenzkanal und den nachgeschalteten
Beobachter. Die alte Schwelle erfasste nur 17. Ohne Vorlauf erreichten
338 von 356 sichtbaren Änderungen den Beobachter. Eine visuelle
Änderung ist auch in dieser Szene kein sicherer neuronaler Effekt.

Eine überprüfbare Erklärung für den fehlenden direkten Lernerfolg
ist die kurze Dauer der anfänglichen Sättigung. Ein Folgetest sollte
ohne Rückstellungen mehrere natürlich wiederkehrende Phasen mit
unwirksamen und wirksamen Handlungen enthalten und die erste
Bremsentladung gegen die Zahl wiederholter lokaler Merkmalsankünfte
nach ausbleibender Wirkung prüfen. Dafür ist ein Gastzustand nötig,
in dem auch nach den ersten Schritten die Wahl zwischen A und B
wiederholt einen Unterschied macht. Die Daten belegen weder ein
Versagen aller lokalen Regeln noch langfristigen Wissenserhalt.

## Versuch

Drei voneinander isolierte Debian-Gäste ohne Netzwerkzugang nutzen
eine schreibgeschützte Live-ISO. Jeder Gast erhält beide Anfangslagen
in sechs getrennten Armen mit permutierter Reihenfolge. Die 48
vorbereitenden Tastendrücke werden ausschließlich vor vollständigen
Verläufen gesendet. Die Hintergrundkachel „Formen“ war für die
Kalibrierung und die Erwerbsphase des Motorversuchs zurückgehalten.
Dasselbe Debian-Labor kam bereits in anderen Versuchen zum Einsatz.

Der [veröffentlichte native Host](../adaptive_motor/README.md)
verwendet 26 997 Zellen und 87 952 Kontakte. Der Versuch überprüft
seine Binärdatei und die beiden Sensorprogramme gegen die
archivierten Prüfsummen. Eine selbst gewählte Taste verlangt
das Quorum von sechs verschiedenen Ausgangszellen einer Gruppe und
mindestens 390 µs Vorsprung. Der Host bekommt 8×8-Rezeptorimpulse aus
dem gesamten Bildschirm, den bestätigten Ausgang und die anschließend
bestimmte [Differenzspur](../saturation_detail/README.md).
Kontextbuchstaben und die eingeplante Anzahl sichtbarer Wirkungen
bleiben der externen Versuchsführung vorbehalten.

Je Start erhalten die beiden Arme mit Vorlauf die gleichen 36
archivierten Muster-Erfahrungen. Diese vorgegebenen Quittungen
sind Teil des Erwerbs. Danach laufen die neuronalen Zustände beider Arme
weiter und führen 64 eigene Entscheidungen im Gast aus. Die direkten
Arme beginnen im Gast ohne Vorlauf. Die Bedingungen mit und ohne
Vorlauf unterscheiden sich auch im neuronalen Alter und Zustand.
Die sauber gepaarten Lernvergleiche liegen **innerhalb** der
jeweiligen Vorlaufstufe.

Die zufällige A/B-Kontrolle kann nicht warten. Sie zieht unabhängig
von Bild und Wirkung eine identische Folge für beide Anfangslagen
desselben Gasts. Die zusätzliche externe Alternation beginnt mit
der Gegentaste und kennt dazu den Anfangstext. Ihr Zweck ist
ausschließlich die Demonstration der praktisch erreichbaren Obergrenze.
Die Verdrahtung des Organismus hat darauf keinen Zugriff.

## Daten

| Datei im [Messordner](results/) | Einheiten und Rolle |
| --- | --- |
| `observations.json.gz` | Native Prognosen und Rückmeldungen, vollständige Impulslisten, Tastaturquittungen, Bild- und Quellprüfsummen |
| `trials.csv.gz` | Eine Zeile je eingeplanter Entscheidung mit den Vor- und Nachbildprüfsummen |
| `paths.csv` | Einzelner Lauf mit Gast, Anfang und Arm, Zeitpunkt der ersten sichtbaren Wirkung als Index ab 1 |
| `contexts.csv` und `total.csv` | Summen über Läufe. Auch Anzahlen verschiedener Zustände, Übergänge und Maximalfolgen werden je Lauf bestimmt und anschließend addiert |
| `motor.csv` | Explorativ verglichene Motor-Spikes, Quoren, Aktionen, Merkmale und Bremsentladungen je gepaartem Verlauf |
| `sessions.csv` | Vollständigkeit, Bildruhe, Vorlauf, technische Abweichungen |
| `gate.json` | Gemeinsames vorab festgelegtes Kriterium |

`mixed` zählt Gelegenheiten vor bereits gemischtem Text.
Die externe Prüfung rekonstruiert den Text aus dem Start und den
bestätigten Tasten und vergleicht seine Änderung mit den tatsächlichen
Bildbytes. Kein Text gelangt zurück in die Lernregel.
`distinct_frames` umfasst das Startbild und alle Nachbilder.
`aa`, `ab`, `ba`, `bb` und `longest_run` beziehen sich auf die
Folge bestätigter Tasten unter Auslassung des Wartens.
`old_visible` und `pulse_visible` zählen veränderte Bilder mit
mindestens einem Differenzimpuls vor und nach der früheren Kalibrierung.
`observed_visible` und `observed_static` zählen Fälle mit einer
neuronalen Beobachterentladung. Externe Kontrollen haben keinen
Beobachter. Dort sind neuronale Zähler mit null belegt. Spikes und
Gewichtsänderungen zählen Ereignisse der neuronalen Auslesephase.

## Nachprüfung

Fünf Kontrolltests und die Neuberechnung sämtlicher Tabellen bestanden.
Der Replay reproduzierte alle 432 vorbereitenden Erfahrungen, 1 536
eigenständigen neuronalen Entscheidungen und die zugehörigen
Rückmeldungen exakt. Der private Bildabgleich prüfte je Gast 496,
524 und 513 verschiedene Vorbilder sowie 513, 541 und 550 verschiedene
Bildpaare.

Ab `NERVA_Modell/research` rekonstruiert der folgende Ablauf die
Tabellen und den nativen Verlauf aus den veröffentlichten Pulsen.
Der öffentliche Replay benötigt keine VM und keine Bilddateien.

```bash
base=action_effect/debian_goal_choice
cargo build --offline --locked --release --manifest-path "$base/adaptive_motor/Cargo.toml" --target-dir target -j 2
bash "$base/saturation_flow/verify.sh"
```

Der lokale Volltest überprüft zusätzlich die privaten Journale und
berechnet die Sensorimpulse aus den gemessenen RGB-Bildern neu.
Identische Bilder und Paare werden pro Gast jeweils einmal
transduziert. Jede Wiederholung wird gegen diese Werte geprüft.

```bash
cargo build --offline --locked --release --manifest-path "$base/saturation_detail/Cargo.toml" --target-dir target -j 2
cargo build --offline --locked --release --example baby1_sensor -j 2
bash "$base/saturation_flow/verify.sh" ../../Messungen/LR-0090-I-saturation-flow
```

Eine neue physische Wiederholung erfordert die überprüften
Originalbinärdateien, das vorbereitete Debian-Labor, einen neuen
privaten Ordner und eine separate Arbeitskopie ohne den vorhandenen
Ergebnisordner dieser Studie. Die physische Sitzung kann im Zeitbedarf
und in der Fehlerfreiheit von der ersten Messung abweichen.

```bash
module=action_effect.debian_goal_choice.saturation_flow
python3 -B -m "$module.capture" --private ../../Messungen/LR-0090-I-flow-repeat
python3 -B -m "$module.analysis" write
bash "$base/saturation_flow/verify.sh" ../../Messungen/LR-0090-I-flow-repeat
```
