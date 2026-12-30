# Das Fragepaar verändert die Wirkung der Übungsreihenfolge

Für **kn** erhält der Einzelwechsel beide Regeln in **426 von 432**
Fällen. Große Blöcke erreichen 324. Bei **oq** kehrt sich der
Unterschied um. Hier erreicht der Einzelwechsel 90 Fälle, die
großen Blöcke 234. Der Vorteil des Einzelwechsels ist bei kn
auf allen zwölf Starts größer als bei oq.

Über alle sieben Paare gewinnt der Einzelwechsel 126 von
3.024 Fällen hinzu. Das sind 4,17 Prozentpunkte bei sieben
günstigeren Starts. Damit verfehlt er beide vorab festgelegten
Grenzen für eine allgemeine Empfehlung.

[Versuchsplan vor dem ersten Lauf][plan] · [Versuch](question_forms.py) ·
[Archiv](results/question-forms.jsonl.xz) · [Fallmasken](results/question-forms-estimates.json.gz) ·
[Nachrechnung](audit_question_forms.py) · [Veränderte Fälle](practice_difference.py)

![Gemeinsame Erfolge beim Einzelwechsel gegenüber großen Blöcken nach Fragepaar und Start](../sensory_organization/figures/question-forms.svg)

## An welcher Regel scheitert der gemeinsame Erfolg?

Beide Übungsfolgen beginnen mit 96 alten und 96 neuen Beispielen.
Ab Übung 193 folgen nochmals 96 alte und 96 neue Beispiele.
Beim Einzelwechsel kommt jeweils ein altes und ein neues Beispiel.
Bei großen Blöcken kommen zuerst alle alten, dann alle neuen
Beispiele. In beiden Fällen ist auch die letzte Übung identisch.

* **426 Fälle gelingen nur beim Einzelwechsel.** Bei großen
  Blöcken fehlt in jedem dieser Fälle die alte Regel. Die
  neue ist jeweils abrufbar.
* **300 Fälle gelingen nur bei großen Blöcken.** Beim Einzelwechsel
  fehlt jeweils die neue Regel, während die alte erhalten ist.
* 1.470 Fälle gelingen nach beiden Übungsfolgen. 828 gelingen
  nach keiner der beiden.

Bei kn lernt das Modell die zweite Regel unter beiden Bedingungen
in allen 432 Fällen. Der Unterschied entsteht beim Erhalt der
ersten. Bei oq bleibt beim Einzelwechsel die erste Regel in allen
432 Fällen erhalten. Nur in 90 gelingt zugleich die zweite.
Wer nur den Erhalt der alten Antwort misst, könnte diesen Verlauf
als besonders erfolgreich ansehen.

## Beide Zuordnungen an identischen Starts

Die [erste Serie](question_practice.md) verteilte sieben Fragepaare
auf verschiedene Starts. Hier übt jeder der zwölf Starts jedes Paar.
Die anfänglichen Übungen mit w und g, die Impulsfolgen und die
drei Gewichtsfelder sind bei gleicher Bedeutung bis Übung 96
identisch. Für ein bestimmtes zweites Paar und dessen Zuordnung
stimmen die beiden Übungsfolgen bis einschließlich Übung 192
überein. Nach diesem Zeitpunkt ändert sich nur die Reihenfolge.

Ein Fall umfasst ein Zeichenpaar in einer neuen Ansicht mit beiden
Bedeutungen und beiden Anordnungen. Er verlangt die richtige
Bewegung und Stille bei leeren Zielen. Die erste Regel muss
nach 96 Übungen gelingen und beide nach 384. Alle 3.024 Fälle
erfüllen die Anfangsbedingung. Die Zuordnung der neuen Fragen
zur Bildposition wird in einem zweiten Durchgang vertauscht.
So ergeben sich je Netzstart sechs Zeichenpaare mal drei
Ansichten mal zwei Zuordnungen, insgesamt 36 Fälle je Fragepaar.

| Paar | Alt einzeln | Neu einzeln | Beide einzeln | Alt in Blöcken | Neu in Blöcken | Beide in Blöcken |
|---|---:|---:|---:|---:|---:|---:|
| ab | 354 | 402 | 324 | 222 | 432 | 222 |
| de | 360 | 294 | 222 | 288 | 348 | 204 |
| kn | 426 | 432 | 426 | 324 | 432 | 324 |
| lp | 276 | 426 | 270 | 216 | 432 | 216 |
| oq | 432 | 90 | 90 | 378 | 282 | 234 |
| ts | 432 | 420 | 420 | 372 | 432 | 372 |
| vz | 216 | 360 | 144 | 216 | 414 | 198 |
| **Gesamt** | **2.496** | **2.424** | **1.896** | **2.016** | **2.772** | **1.770** |

### Übertragung auf h, r und y

Die innere Auswahl verlangt, dass die richtigen Elektroden
vollständig weitergeleitet werden. Für die drei zusätzlichen
Zeichen hat das Modell keine Bewegungen gelernt. Auch hier
muss die Weiterleitung für die alte und neue Regel gelingen.

| Paar | Innere Auswahl einzeln / 432 | Innere Auswahl in Blöcken / 432 | Übertragung einzeln / 216 | Übertragung in Blöcken / 216 |
|---|---:|---:|---:|---:|
| ab | 324 | 222 | 165 | 111 |
| de | 222 | 204 | 114 | 105 |
| kn | 426 | 324 | 213 | 165 |
| lp | 270 | 216 | 138 | 108 |
| oq | 90 | 234 | 45 | 120 |
| ts | 420 | 372 | 210 | 186 |
| vz | 144 | 198 | 72 | 99 |
| **Gesamt** | **1.896** | **1.770** | **957** | **894** |

## Welche Erwartungen bestehen die Prüfung?

Der Unterschied zwischen kn und oq beträgt 246 von 432
Fällen, also **56,94 Prozentpunkte**. Die Differenz ist bei
zwölf von zwölf Starts positiv. Gefordert waren zehn Punkte
und neun Starts. Diese erste Erwartung ist erfüllt.

Beim Durchschnitt über alle Paare waren fünf Punkte und
neun günstigere Starts gefordert. Bei sieben Starts liegt
der Einzelwechsel vorne, bei drei die großen Blöcke und bei
zwei liegen beide gleichauf. Die zweite Erwartung bleibt offen.
Die zwölf Netzstarts sind die Einheiten dieses Vergleichs.
Die vielen Einzelantworten hängen voneinander ab. Der Versuch
trennt die Wirkung der Bildpaare von der Auswahl der Starts.
Welche Merkmale der gemessenen Bilder dafür verantwortlich sind,
bleibt offen.

## Nachrechnen

Die unabhängige Auswertung prüft 672 Netzläufe mit 889.056
Folgen, 193.820.505 Impulsen und 24.772.608 gespeicherten
Gewichten. Sie vergleicht auch die Zustände vor dem Wechsel
und nach dem gemeinsamen Übungsanfang.

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/question-forms
python3 -B -m sensory_model.question_forms "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_question_forms "$p.jsonl.xz" "$p-estimates.json.gz"
python3 -B -S -m sensory_model.practice_difference
python3 -B -m sensory_organization.question_forms_figure
~~~

In der Ausgabe von `practice_difference` beziehen sich Gewinne
auf die großen Blöcke. Die [Anleitung](question_model.md#den-übungsabstand-ändern)
zeigt die Wiederholung am gespeicherten Modell. Für den direkten
Vergleich `--seed 31480` mit `--questions kn` oder `--questions oq`
jeweils mit `--practice old1` und `--practice old96` kombinieren.
Die Umkehrungen heißen `nk` und `qo`.

[plan]: https://github.com/SirGator/NERVA_Modell/blob/2629456248beb194ab2adbba93fe0c2c07c0a214/research/sensory_model/FORMS_PLAN.md
