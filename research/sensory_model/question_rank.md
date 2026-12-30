# Wann die regionale Verteilung der Lernraten hilft

Mit halbierter Lernrate in der unteren Hälfte der Schwellen
gelingen nach 96 neuen Übungen **787 von 864 Fällen**. Die
gleichmäßige Kontrolle erreicht 565. Der Vorsprung von 25,69
Prozentpunkten erfüllt zusammen mit der Trefferquote von
91,09 % und dem Vorteil auf 18 von 24 Starts alle drei
[vorab festgelegten Kriterien][plan]. Drei Starts enden gleich,
auf drei weiteren liegt die Kontrolle vorn.

Der Unterschied entsteht vor allem beim **ersten Lernen**.
Unter den 592 Fällen, die beide Varianten anfangs lösten,
bleiben nach 96 neuen Übungen in beiden Varianten je 586 Fälle
der alten Regel erhalten. Für beide Regeln zusammen führt in
dieser Teilmenge die gleichmäßige Kontrolle mit 565 zu 535.

[Versuch](question_rank.py) · [Archiv](results/question-rank.jsonl.xz) ·
[Einzelwerte](results/question-rank-estimates.json.gz) · [Nachrechnung](audit_question_rank.py) ·
[Vergleich derselben Fälle](rank_overlap.py)

![Gemeinsame Erfolge vor und nach dem Abgleich der anfangs gelösten Fälle](../sensory_organization/figures/question-rank.svg)

## Gleiche mittlere Lernrate, unterschiedliche Schwellen

Wir verwenden die Starts 31340 bis 31363, getrennt von der
[Vorserie](question_rates.md). In Auswahl und Vorhersage
gibt es je vier Gruppen mit je acht Schwellenrängen. Die
Grundrate bleibt bei den Motorverbindungen erhalten. Die
gleichmäßige Kontrolle verwendet an allen 8.192 Eingängen der
beiden Regionen den Faktor 0,75. Die drei folgenden Varianten
verwenden je zur Hälfte die Faktoren 0,5 und 1.

* **Unten** verlangsamt die Ränge 0 bis 3 in beiden Regionen.
* **Oben** verlangsamt die Ränge 4 bis 7 in beiden Regionen.
* **Gegenläufig** verlangsamt die Ränge 4 bis 7 in der Auswahl
  und 0 bis 3 in der Vorhersage.

Alle Netze üben zunächst 96 Mal mit w und g. Dann folgen
zwei Abschnitte mit je 96 Übungen mit u und f. Jeder Start
umfasst beide Zuordnungen der neuen Fragen und je 18 Fälle.
Die erste Phase wird für beide Zuordnungen gleich gezählt.
Ein vollständiger Fall verlangt beide Bedeutungen, beide
Reihenfolgen und die richtigen Antworten bei leeren Positionen.
Jeder gemeinsame Erfolg setzt die richtige erste Regel bereits
vor dem Weiterlernen voraus.

## Ersterwerb und Weiterlernen

**Alt** und **Neu** zählen die jeweils abrufbare Regel am
Messpunkt. **Beide** zählt die gemeinsamen Erfolge einschließlich
der Anfangsbedingung. Alle Werte haben den Nenner 864.

| Verteilung | Anfang | Alt 96 | Neu 96 | Beide 96 | Alt 192 | Neu 192 | Beide 192 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Unverändert | 864 | 858 | 771 | 771 | 402 | 864 | 402 |
| Gleichmäßig | 592 | 847 | 834 | 565 | 420 | 864 | 367 |
| Unten | 844 | 858 | 807 | 787 | 480 | 864 | 470 |
| Oben | 576 | 0 | 0 | 0 | 0 | 0 | 0 |
| Gegenläufig | 864 | 858 | 807 | 807 | 480 | 864 | 480 |

Die gegenläufige Variante erreicht die höchste Zahl gemeinsamer
Erfolge. Sie war eine Gegenprobe. Ihre 20 zusätzlichen Erfolge
gegenüber **Unten** nach 96 neuen Übungen stehen 20 zusätzlichen
Anfangserfolgen gegenüber. Für die neu geübten Fragen erreicht
sie an beiden Messpunkten jeweils dieselbe Gesamtzahl wie **Unten**.

## Was die Anfangsbedingung ausmacht

Ein zusätzlicher [Abgleich pro Fall](rank_overlap.py) trennt die
anfangs von beiden gelösten Fälle von denen, die nur **Unten**
gelangen. Er ist eine nachträgliche Beschreibung. Die Auswahl der
Teilmenge hängt selbst von der Wirkung der Lernrate ab.

| Ausgangslage | Fälle | Gleichmäßig 96 | Unten 96 | Gleichmäßig 192 | Unten 192 |
|---|---:|---:|---:|---:|---:|
| Beide lösen die erste Regel | 592 | 565 | 535 | 367 | 350 |
| Nur Unten löst die erste Regel | 252 | 0 | 252 | 0 | 120 |
| Keine löst die erste Regel | 20 | 0 | 0 | 0 | 0 |

Verlangt man nur die zwei **aktuell** richtigen Regeln und
lässt die Anfangsbedingung weg, führt nach 96 Übungen die
gleichmäßige Kontrolle mit 823 zu 807. Nach 192 Übungen führt
**Unten** mit 480 zu 420. Keine der beiden Betrachtungen
rechtfertigt den Schluss, die niedrigeren Ränge würden
bereits beherrschte Regeln generell besser erhalten.

## Reihenfolge, Verlust und Übertragung

Die Spalten u und f bezeichnen das erste Fragebild in der
Zuordnung zur zweiten Übungsfolge. Jede Zuordnung hat 432 Fälle.
Verloren und hinzugekommen zählen die gemeinsamen Erfolge
über beide Zuordnungen zwischen den beiden Zeitpunkten.

| Verteilung | u 96 | f 96 | u 192 | f 192 | Verloren | Hinzugekommen |
|---|---:|---:|---:|---:|---:|---:|
| Unverändert | 342 | 429 | 210 | 192 | 420 | 51 |
| Gleichmäßig | 272 | 293 | 195 | 172 | 222 | 24 |
| Unten | 368 | 419 | 198 | 272 | 338 | 21 |
| Oben | 0 | 0 | 0 | 0 | 0 | 0 |
| Gegenläufig | 378 | 429 | 198 | 282 | 348 | 21 |

Bei der inneren Auswahl zählen wir das exakte Elektrodenmuster
auch bei leeren Zielen. Für h, r und y gibt es keine geübte
Bewegung. Dort prüfen wir, ob das Netz die bisher ungeübten
Zeichen in beiden Reihenfolgen weiterleitet.

| Verteilung | Auswahl 96 / 864 | Auswahl 192 / 864 | Übertragung 96 / 432 | Übertragung 192 / 432 |
|---|---:|---:|---:|---:|
| Unverändert | 762 | 402 | 399 | 201 |
| Gleichmäßig | 450 | 324 | 320 | 201 |
| Unten | 774 | 462 | 397 | 237 |
| Oben | 0 | 0 | 0 | 0 |
| Gegenläufig | 804 | 477 | 405 | 240 |

## Reproduktion

Die unabhängige Prüfung erfasst 480 Netze, 1.440 Prüfstände,
588.960 Folgen, 126.207.259 Impulse, 66.355.200 lokale
Gewichtsänderungen und 17.694.720 gespeicherte Gewichte.

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/question-rank
python3 -B -m sensory_model.question_rank "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_question_rank "$p.jsonl.xz" "$p-estimates.json.gz"
python3 -B -S -m sensory_model.rank_overlap "$p-estimates.json.gz"
python3 -B -m sensory_organization.question_rank_figure
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/320e3220e076d45f8b3582b5cb5b5f02a9d70367/research/sensory_model/RANK_PLAN.md
