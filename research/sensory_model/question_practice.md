# Große Übungsblöcke helfen je nach Fragepaar unterschiedlich

Auf sieben neuen Fragepaaren erhält die Wiederholung der
alten Regel in einem großen Block **552 von 1.008 gemeinsamen
Erfolgen**. Gleich langes Weiterlernen allein mit neuen Fragen
erreicht 444. Beim Wechsel nach jedem Beispiel gelingen jedoch
615 Fälle. Der bei u und f beobachtete Vorteil großer Blöcke
überträgt sich auf zwei der sieben weiteren Paare.

[Vorab festgelegter Plan][plan] · [Versuch](question_practice.py) ·
[Archiv](results/question-practice.jsonl.xz) · [Fallmasken](results/question-practice-estimates.json.gz) ·
[Nachrechnung](audit_question_practice.py) · [Geänderte Fälle](practice_difference.py)

![Gemeinsamer Erfolg nach Übungsfolge und Vorteil großer Blöcke je Fragepaar](../sensory_organization/figures/question-practice.svg)

## Was der direkte Vergleich zeigt

Zuerst üben alle Netze 96 Mal die alte Regel mit w und g
und 96 Mal mit dem zweiten Paar die umgekehrte Zuordnung.
**A** bezeichnet einen Block von 96 alten, **B** einen Block
von 96 neuen Übungen. Die folgenden Bezeichnungen beschreiben
nur die Fortsetzung ab Übung 193. Der Einzelwechsel beginnt
mit einer alten Übung und endet mit derselben neuen Übung
wie A B. Bei A B, B A und Einzelwechsel sind sämtliche
Beispiele und Rückmeldungen gleich.

* Gegenüber B B erreicht A B **10,71 Prozentpunkte mehr**
  und gewinnt auf 19 von 28 Starts. Vier enden gleich, fünf
  schlechter. Die Vorgabe von mindestens zehn Punkten und
  18 Starts ist erfüllt. In allen 147 hinzugewonnenen Fällen
  ist die alte Antwort wieder richtig. Gleichzeitig gehen
  39 gemeinsame Fälle verloren, davon 36 durch die neue
  Regel und drei durch beide.
* Gegenüber dem Einzelwechsel erreicht A B **6,25 Prozentpunkte
  weniger**. A B gewinnt auf sechs Starts, fünf enden gleich,
  17 schlechter. Der erwartete Vorsprung von mindestens fünf
  Punkten auf Gruppenebene und 16 günstigeren Starts bleibt
  aus. Die großen Blöcke gewinnen 105 Fälle über die neue
  Regel. Der Einzelwechsel gewinnt 168 über die alte.

## Sieben neue Fragepaare

Die Startnummern 31400 bis 31427 bestimmen jeweils eines
von sieben Paaren. Jeder Start umfasst beide Zuordnungen der
neuen Fragen zu den beiden Positionen. Zu jeder Zuordnung
gehören zwei Netze mit gegensätzlicher Bedeutung. Ein Fall
umfasst alle Anordnungen eines Zeichenpaars und die zugehörigen
leeren Positionen. Beide Regeln müssen am Ende gelingen und die
erste bereits nach den ersten 96 Übungen. Alle 1.008 Fälle
erfüllen die Anfangsbedingung. Nach 192 Übungen gelingen 594
Fälle gemeinsam.

| Fortsetzung | Übungen insgesamt | Alt / 1.008 | Neu / 1.008 | Beide / 1.008 | Innere Auswahl / 1.008 | Übertragung / 504 |
|---|---:|---:|---:|---:|---:|---:|
| B | 288 | 510 | 894 | 462 | 462 | 231 |
| B B | 384 | 468 | 936 | 444 | 444 | 222 |
| A B | 384 | 648 | 894 | 552 | 558 | 285 |
| B A | 384 | 942 | 657 | 609 | 612 | 306 |
| Einzelwechsel | 384 | 840 | 771 | 615 | 618 | 309 |

Die innere Auswahl verlangt die vollständige Weiterleitung
der richtigen Elektroden. Die Übertragung prüft das gleiche
Kriterium mit h, r und y ohne Bewegungsübung. Das Modell sieht
im Training jeweils nur ein Zeichen nach der Frage.

| Fragepaar, je 144 Fälle | B | B B | A B | B A | Einzelwechsel |
|---|---:|---:|---:|---:|---:|
| ab | 60 | 48 | 72 | 96 | 90 |
| de | 54 | 72 | 54 | 93 | 81 |
| kn | 78 | 72 | 108 | 132 | 144 |
| lp | 54 | 48 | 72 | 102 | 102 |
| oq | 36 | 42 | 60 | 0 | 6 |
| ts | 108 | 90 | 120 | 108 | 144 |
| vz | 72 | 72 | 66 | 78 | 48 |

Besonders deutlich wird der Unterschied an kn und oq.
Bei kn erreicht der Einzelwechsel alle 144 Fälle, bei oq nur
sechs. Jedes dieser Paare kommt auf vier Starts vor. Die
Startgruppen überlappen sich zwischen diesen Paaren nicht.
Der [direkte Vergleich an zwölf identischen Starts](question_forms.md)
bestätigt den Unterschied zwischen kn und oq. Der über alle
Paare erwartete Vorsprung bleibt dort unter fünf Prozentpunkten.

## Wiederholung mit u und f

Die [Vorserie](question_spacing.md) hatte bei u und f
102 von 108 Fällen mit A B erreicht. Auf den neuen Starts
gelingen 930 von 1.008 Fällen. Nach 96 Übungen gelingen
anfangs alle alten Fälle, nach 192 Übungen 918 gemeinsam.

| Fortsetzung | Alt / 1.008 | Neu / 1.008 | Beide / 1.008 | Innere Auswahl / 1.008 | Übertragung / 504 |
|---|---:|---:|---:|---:|---:|
| B | 534 | 1.008 | 534 | 534 | 268 |
| B B | 318 | 1.008 | 318 | 318 | 159 |
| A B | 936 | 990 | 930 | 933 | 468 |
| B A | 1.002 | 924 | 924 | 924 | 465 |
| Einzelwechsel | 996 | 918 | 912 | 915 | 459 |

A B gewinnt gegenüber B B bei allen 28 Starts. Gegenüber
dem Einzelwechsel gewinnt A B achtmal, verliert neunmal
und bleibt elfmal gleich. Die 18 zusätzlichen Fälle entsprechen
1,79 Prozentpunkten.

| Zuordnung, je 504 Fälle | B | B B | A B | B A | Einzelwechsel |
|---|---:|---:|---:|---:|---:|
| Sieben Paare in der angegebenen Reihenfolge | 186 | 180 | 231 | 312 | 294 |
| Sieben Paare vertauscht | 276 | 264 | 321 | 297 | 321 |
| uf | 276 | 192 | 429 | 423 | 417 |
| fu | 258 | 126 | 501 | 501 | 495 |

## Nachrechnen

Die zweite Auswertung prüft 1.120 Netze, 1.460.256 Folgen,
318.952.326 Impulse und 41.287.680 gespeicherte Gewichte.
Die 28 Starts sind die Einheit der Vergleiche. Mehrere
Fälle teilen sich Netz, Bilder und einzelne Entscheidungen.
Die [Anleitung zum Weiterlernen](question_model.md#den-übungsabstand-ändern)
zeigt die Wiederholung am gespeicherten Stand.

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/question-practice
python3 -B -m sensory_model.question_practice "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_question_practice "$p.jsonl.xz" "$p-estimates.json.gz"
python3 -B -S -m sensory_model.practice_difference
python3 -B -m sensory_organization.question_practice_figure
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/0e1af0d04bffaee0d292f854867907988e553c47/research/sensory_model/PRACTICE_PLAN.md
