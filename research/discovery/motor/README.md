# Welche Frage stellt NERVA als Nächstes?

Drei Versuchspläne wurden vor der jeweiligen Ziehung festgeschrieben.
Die [lokale Wahl](PLAN.md) vergleicht mögliche Eingaben am aktuellen
Stand. Die [Rückkopplung](PLAN_RECURRENT.md) berücksichtigt auch vorhergesagte
künftige Zustände. Die [Reihe zur Auflösung](PLAN_CAPACITY.md) prüft
auf einer dritten Stichprobe, wie stark die Wahl der Frage von der
Unterscheidung verschiedener Vorhersagen abhängt.

## Was die Schaltung tut

Vor dem Versuch lädt [rehearse](rehearse.py) die im [Labor](../lab/README.md)
erlernten Operationen. Die Projektion speichert 768 Vorhersagen für 16
Zustände, sechs Eingaben und acht Operationen über Paar-STDP in 12.288
Synapsen. Erst danach wird die neue Maschine befragt. Der [Onlineprozess](recur.py)
kennt weder ihre Instruktionen noch die Implementierung der Operationen.
Er lädt die Gewichte und erregt einzelne Operationszellen, um den
Vorhersagespeicher auszulesen. Python führt die Ein- und Ausgabe,
die Uhr, das Weiterreichen der Impulse und die Abbruchprüfung aus.

Die [Positionsmatrix](../../examples/cycle_memory.rs) speichert die
Beobachtungen. Die [Phasenschaltung](../../examples/motor.rs) lässt
nur Operationen aktiver Perioden passieren. Die [Rückkopplung](../../examples/motor/recurrence.rs)
verbindet mögliche Ergebnisse mit den Zustandszellen für den nächsten
Takt. Diese Teilschaltung hat 1.776 Zellen. Pro erreichbarem Zustand und
Eingabe erregt jeder unterschiedliche vorhergesagte Wert die zugehörige
Motorzelle einmal. Sie kann ab zwei verschiedenen Vorhersagen feuern.
Der erste Impuls löst eine Frage aus. Aus den vorherigen Synapsenankünften
wird die Eingabefolge rekonstruiert. Die Welt meldet nur deren Endstand.
Einigkeit über die ersten zwölf Operationen reicht bei Perioden bis sechs
für die Ausgabe aus. Ohne Einigkeit und ohne informative Frage bleibt
die Maschine offen. Der [alte Planer](../cycles/challenge.py) läuft
ausschließlich als getrennte Vergleichsbedingung.

## Was an der lokalen Wahl scheiterte

[Erste Messung](summary.csv) und [Vergleich beider Gruppen](recurrent/summary.csv).
Je Gruppe gab es sechs Aufgaben je Grundperiode zwei bis sechs. Keine
Aufgabe wurde aus früheren Versuchen oder durch zyklisches Verschieben
einer bereits gezogenen Folge übernommen.

| Verfahren | In 12 Messungen gelöst, von 60 | Am Ende gelöst | Endstände insgesamt |
|---|---:|---:|---:|
| Lokal, volle Auflösung | 2 | 55 | 1.051 |
| Rückkopplung unterbrochen | 0 | 0 | 83 |
| Rückkopplung, Sättigung bei zwei | 4 | 60 | 930 |
| Rückkopplung, Sättigung bei acht | 59 | 60 | 536 |
| Bisherige symbolische Suche | 59 | 60 | 536 |

Die einmalige Abfrage des Startwerts je Aufgabe kommt hinzu. Alle
übrigen Fälle endeten mit Enthaltung. Bei Maschine 14 der ersten Gruppe
blieben lokal zwei Möglichkeiten. Auf einem hohen Stand funktionieren
Laden und Minimum bei jeder erlaubten Eingabe gleich. Die [neue Schaltung](recurrent/original/loop8.jsonl)
fand als fünfte Frage die Eingabe 0, 0, 0, 4. Vor der vierten Operation
war der Stand 1. Laden hätte 4 geliefert. Der Sensor meldete 1. Nach
neun Messungen stand die gesamte Fünferfolge fest.

## Lernlänge und Unterscheidungskraft

30 weitere Aufgaben wurden je dreimal mit vorab festgelegter Auflösung
von Gleichständen wiederholt. Die Zahlen nennen die Erfolge innerhalb
von zwölf Endstandsmessungen.

| Sättigung der Motorzellen | [Lauf 1](capacity/631100/summary.csv) | [Lauf 2](capacity/731100/summary.csv) | [Lauf 3](capacity/831100/summary.csv) |
|---|---:|---:|---:|
| 2 | 3 | 0 | 1 |
| 3 | 12 | 12 | 13 |
| 4 | 26 | 28 | 27 |
| 5 | 30 | 30 | 30 |
| 6, 7 oder 8 | je 30 | je 30 | je 30 |

Mit zwanzig Messungen gelang jeder Durchlauf. Ab sechs waren bei gleichem
Startwert auch alle Fragen, Antworten und Gewichte identisch. Nur die
Feuerzeiten verschoben sich gleichmäßig. Maximum und Minimum liefern
Werte, die Behalten und Laden schon abdecken. Daher sind höchstens
sechs verschiedene Vorhersagen möglich. Stufe fünf ergab trotz derselben
Erfolgsquote teilweise andere Messfolgen. Die Neuronenzahl blieb
konstant. Ein allgemeiner Schwellenwert für Intelligenz ist damit offen.
Die Schaltung nutzt einen vorgegebenen Konkurrenzmechanismus, eine
bekannte Klasse zyklischer Programme und fehlerfreie Sensoren.

## Prüfung und Wiederholung

[Lean](https://github.com/SirGator/NERVA_Math/blob/main/research/validation/CheckMotor.lean)
beweist die Zeitordnung, die Reichweite der Rückkopplung unter den
genannten Voraussetzungen und die Obergrenze. Die [Prüfung der 750
ausgegebenen Programme](https://github.com/SirGator/NERVA_Math/blob/main/research/validation/CheckLab.lean)
umfasst beliebig lange Eingabefolgen. Die Prüfer [für lokale](evaluate.py)
und [für rückgekoppelte Messungen](verify.py) vergleichen nach dem
Einfrieren die tatsächlichen Impulse und Gewichte mit unabhängigen
Berechnungen. Lean liefert keinerlei Lernsignale.

Aus NERVA_Modell/research mit Python ab 3.11 und den getrennten Nachbarrepos

```bash
cargo build --offline --locked --release --example coincidence --example cycle_memory --example motor
cargo test --offline --locked --release --example motor
python3 -m unittest discovery.motor.test_motor
python3 -m discovery.motor.reproduce
python3 -m discovery.motor.export discovery/motor | cmp - ../../NERVA_Math/research/lean/Research/Model/FrozenMotor.lean
(cd ../../NERVA_Math && bash check.sh)
```

Der vollständige Vergleich wiederholt alle Versuche in einem temporären
Verzeichnis und prüft die Projektionsdatei, 33 Protokolle, sechs
Prüfsummenlisten und zehn Ergebnistabellen byteweise.
