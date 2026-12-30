# Wann die Wiederholung der alten Frage hilft

In der offenen Suche mit w und g sowie u und f bleiben nach
384 Übungen **102 von 108 Fällen** für beide Regeln richtig,
wenn das Netz vier Blöcke von je 96 abwechselnd erhält.
Beim einzelnen Wechsel in der zweiten Hälfte sind es 78.
Ohne Wiederholung der alten Frage gelingen 36.

Bei [28 neuen Starts mit sieben weiteren Fragepaaren](question_practice.md)
ist die Reihenfolge anders. Dort gelingen mit dem Einzelwechsel
615 von 1.008 Fällen und mit großen Blöcken 552.

[Versuch](question_spacing.py) · [Archiv](results/question-spacing.jsonl.xz) ·
[Fallmasken](results/question-spacing-estimates.json.gz) · [Nachrechnung](audit_question_spacing.py)

![Gemeinsame Erfolge bei sechs Abständen und beiden ersten Fragepaaren](../sensory_organization/figures/question-spacing.svg)

## Welche Beispiele sich unterscheiden

Der Anfang besteht aus 96 Übungen mit der alten Regel A und
96 mit der neuen Regel B. Die [Quellgrenze](question_confirmation.md)
beträgt jeweils 1,3 pro Frageelektrode. Die Starts 31300 bis
31302 verwenden u und f in beiden Zuordnungen. Jeder Start
liefert 36 verbundene Fälle. Das Kriterium verlangt die erste
Regel schon nach den ersten 96 Übungen und am Ende beide Regeln,
einschließlich der Fälle mit einer leeren Zielposition.

Bei `short` folgt nur B, bei `long` zweimal B. Bei den zwölf
übrigen Folgen werden dieselben 96 alten und 96 neuen
Übungen neu angeordnet. Die Reihenfolge innerhalb der
beiden Gruppen bleibt jeweils gleich. `old96` zeigt alle
alten und anschließend alle neuen, `old1` wechselt nach jedem
Beispiel mit einem alten am Anfang und einem neuen am Ende.
Für beide ist die letzte Übung identisch.

## Gleiche Lernraten

| Fortsetzung ab Übung 193 | Alt / 108 | Neu / 108 | Gemeinsam / 108 | Innere Auswahl / 108 | Übertragung / 54 |
|---|---:|---:|---:|---:|---:|
| B, 288 insgesamt | 54 | 102 | 54 | 60 | 30 |
| B B | 36 | 102 | 36 | 42 | 21 |
| Wechsel nach 1, 4 oder 12, beide Anfänge | 102 | 78 | 78 | 84 | 42 |
| Wechsel nach 24, beide Anfänge | 102 | 84 | 84 | 90 | 45 |
| Wechsel nach 48, A zuerst | 102 | 96 | 96 | 102 | 51 |
| Wechsel nach 48, B zuerst | 102 | 90 | 90 | 96 | 48 |
| B A | 102 | 90 | 90 | 96 | 48 |
| **A B** | **102** | **102** | **102** | **108** | **54** |

Beim Vergleich von A B mit B B kommen 66 gemeinsame Fälle
hinzu. Alle 66 beruhen auf einer wieder richtigen **alten**
Regel. Vergleichen wir A B mit dem Einzelwechsel bei gleicher
Beispielzahl je Regel, kommen 24 gemeinsame Fälle hinzu.
Alle 24 beruhen auf einer wieder richtigen **neuen** Regel.
Bei beiden Vergleichen geht kein gemeinsamer Fall verloren.

Die 24 zusätzlichen Fälle betreffen ausschließlich die
Zuordnung u, f. Sie verteilen sich mit jeweils zwölf auf
die Starts 31301 und 31302. Nach A B bleibt auf 31300 ein
Unterschied zwischen innerer Auswahl und Handlung. Alle
sechs verfehlten Fälle liegen auf diesem Start.

## Regional verschiedene Lernraten

Das [Profil reverse](question_rates.md) halbiert die Lernrate
bei den vier oberen Schwellenrängen der Auswahl und den vier
unteren der Vorhersage. Nach den gemeinsamen 192 Übungen
gelingen 102 gemeinsame Fälle, bei gleichen Lernraten 90.

| Fortsetzung | Alt / 108 | Neu / 108 | Gemeinsam / 108 | Innere Auswahl / 108 | Übertragung / 54 |
|---|---:|---:|---:|---:|---:|
| B | 60 | 102 | 60 | 66 | 33 |
| B B | 33 | 102 | 33 | 36 | 18 |
| Wechsel nach 1 bis 24, beide Anfänge | 102 | 78 | 78 | 84 | 42 |
| Wechsel nach 48, A zuerst | 102 | 90 | 90 | 96 | 48 |
| Wechsel nach 48, B zuerst | 102 | 87 | 87 | 90 | 45 |
| B A | 102 | 87 | 87 | 90 | 45 |
| A B | 96 | 90 | 90 | 96 | 48 |

Das beste Ergebnis für u und f lässt sich aus dieser Suche
allein nicht verallgemeinern. Für [sieben weitere Fragepaare](PRACTICE_PLAN.md)
sind die Vergleichsfolgen vorab festgehalten. Der
[Modellaufruf mit `--practice`](question_model.md#den-übungsabstand-ändern)
testet beliebige dieser vierzehn Folgen auch mit gespeicherten
Modellständen und bewegten Bildern.

## Nachrechnung

Die zweite Auswertung rekonstruiert die Reihenfolge der Bilder
und Lehrsignale in 336 Netzläufen. Sie bestätigt 442.224
Folgen, 95.383.682 Impulse, 60.825.600 lokale Aktualisierungen
und 12.386.304 gespeicherte Gewichte.

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/question-spacing
python3 -B -m sensory_model.question_spacing "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_question_spacing "$p.jsonl.xz" "$p-estimates.json.gz"
python3 -B -m sensory_organization.question_spacing_figure
~~~
