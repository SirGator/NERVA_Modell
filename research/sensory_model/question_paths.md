# Welche früheren Antworten lassen sich noch abrufen?

In **285 von 864 Fällen** stellt mindestens einer von zwei
Eingriffen die frühere Antwort in beiden Vorgeschichten wieder
her. Die Eingriffe erreichen meist verschiedene Fälle. Die
höhere Vorhersageschwelle hilft allein in 189 Fällen. Die
Gewichtsgrenze erreicht 81 weitere, die mit der Schwelle
ausgefallen waren. Nur 15 Fälle bestehen beide getrennten
Prüfungen.

Ein einzelner gescheiterter Abruf hätte einen Teil der noch
nutzbaren Information übersehen. Auch die 579 Fälle ohne
Rückkehr lassen offen, welche Spuren vom ersten Lernen
erhalten sind.

[Vorab veröffentlichter Plan][plan] · [Versuch](question_paths.py) ·
[Archiv](results/question-paths.jsonl.xz) · [Fallmasken](results/question-paths-estimates.json.gz) ·
[Nachrechnung](audit_question_paths.py) · [Mit bewegten RGB-Bildern prüfen](question_cap.md)

![Für jede Ansicht und jeden der 24 Starts sind gemeinsame, getrennte und fehlende Rückkehrfälle gezeigt](../sensory_organization/figures/question-paths.svg)

## Wie wir die Fälle einander zuordnen

Auf den 24 neuen Starts 31580 bis 31603 lernen zwei
Vorgeschichten zuerst 96 Mal an w und g mit gegensätzlichen
Bedeutungen. Beide sehen anschließend dieselben 192 Beispiele
mit u und f. In einem zweiten Durchgang sind u und f vertauscht.
Die Gewichte sind beim Lernen an den Zielzellen begrenzt.
Jede Messung beginnt nach exakt denselben Lernimpulsen,
Gewichtsbegrenzungen und Zwischenständen. Wir vergleichen alle
gelernten Gewichte vor dem Eingriff. Es gibt keine neue Übung.

* Bei der [Schwellenprobe](question_shift_confirmation.md) liegen
  die Schwellen der 32 Vorhersagezellen auf einer Kopie um
  0,55 höher. Alle 20.192 Gewichte bleiben erhalten.
* Bei der [Gewichtsprobe](question_recall.md) begrenzen wir
  die Summe der Gewichte von jeder Frageelektrode zur Auswahl
  und Vorhersage auf 1,3. Die Motorverbindungen und die
  gespeicherten Gewichte des Originals bleiben erhalten.

Ein vollständiger Fall verlangt beide Bedeutungen der Fragen,
beide Zeichenreihenfolgen und Stille bei leerer Zielposition.
Die sechs Zeichenpaare, drei neuen Ansichten und zwei
Zuordnungen von u und f ergeben 36 Fälle je Start. Beide
Vorgeschichten müssen anfangs ihre jeweilige Regel beherrscht
haben und nach dem Weiterlernen daran scheitern. Erst wenn
beide nach demselben Eingriff ihre eigene alte Regel wieder
zeigen, zählt eine Rückkehr.

Die Anfangsbedingung erfüllen 858 Fälle. Sechs Fälle in
`bold` bei Start 31586 fehlen von Anfang an. Alle 858 fallen
nach dem Weiterlernen in beiden Vorgeschichten aus. Alle
864 Fälle bleiben im Nenner. Wir zählen die sechs anfänglichen
Misserfolge bei den Fällen ohne Rückkehr.

## Dieselben Fälle, unterschiedliche Wirkung

| Vollständige Bewegungen | Nur Schwelle | Nur Grenze | Beide einzeln | Keine Rückkehr |
|---|---:|---:|---:|---:|
| zoom2 | 0 | 0 | 0 | 288 |
| joint | 45 | 81 | 15 | 147 |
| bold | 144 | 0 | 0 | 144 |
| **Alle Ansichten** | **189** | **81** | **15** | **579** |
| davon u, f | 102 | 36 | 12 | 282 |
| davon f, u | 87 | 45 | 3 | 297 |

Die Schwelle bringt in der ersten Vorgeschichte 346 Fälle zurück,
die Gewichtsgrenze 186. Mit der Gegenprobe sind es noch 204 und
96. Auf 23 der 24 Starts kehrt mindestens ein Fall zurück. Auf
Start 31589 gelingt es mit keinem der beiden Eingriffe. Die
gemeinsamen 15 Fälle verteilen sich auf drei Starts.

| Vorab festgelegter Vergleich | Unterschied | Positive Starts | Mindestwerte |
|---|---:|---:|---|
| Ausschließlich Schwelle | 189 / 864 (21,88 %) | 17 | 5 %, 12 Starts |
| Ausschließlich Gewichtsgrenze | 81 / 864 (9,38 %) | 13 | 5 %, 12 Starts |
| Vorteil der Schwelle in bold | 144 / 288 (50 Punkte) | 15 | 10 Punkte, 12 Starts |
| Vorteil der Gewichtsgrenze in joint | 36 / 288 (12,5 Punkte) | 12 | 10 Punkte, 12 Starts |

Beide Prüfungen mit je zwei Bedingungen erreichen die
festgelegten Grenzen. Beim Vergleich in `joint` sind es
genau die geforderten zwölf Starts mit einem Vorsprung.
Die 36 Fälle eines Starts hängen zusammen. Die Befunde gelten
für diese Anordnung und die beiden gewählten Einstellungen.

## Was kommt im Inneren an?

| Gegenprobe | Nur Schwelle | Nur Grenze | Beide einzeln | Keine Rückkehr |
|---|---:|---:|---:|---:|
| Innere Auswahl bekannter Zeichen | 177 | 96 | 0 | 591 |
| Übertragung auf h, r und y | 77 | 51 | 10 | 294 |

Obwohl bei 15 der vollständigen Bewegungen beide Eingriffe
wirken, erfüllt kein Fall die beiden Gegenproben für eine
exakte innere Auswahl. Unterschiedliche Aktivitätsmuster können
hier dieselbe richtige Bewegung ergeben. Bei den ungeübten
Zeichen haben wir nur die innere Auswahl geprüft. Dort
überstehen zehn von 432 Fällen beide Eingriffe.

## Welche Regel bleibt nach dem Eingriff verfügbar?

In der ersten Vorgeschichte löst die Kopie mit Gewichtsgrenze
372 Fälle der neuen Regel. 42 davon gelingen auch für die
alte Regel. Alle 42 liegen in `joint` bei der Zuordnung f, u.
Die höhere Schwelle löst in dieser Vorgeschichte keinen
vollständigen Fall der neuen Regel. Bei beiden Eingriffen gibt
es **keine Rückkehr mit gleichzeitigem Erhalt der neuen Regel
in beiden Vorgeschichten**.

Die Zahl 285 beschreibt zwei getrennte Versuche am selben
Zustand. Um diese Fälle im Betrieb zu lösen, müsste das
Modell selbst eine geeignete Einstellung finden oder beide
Regeln von vornherein stabil halten. Das wurde hier nicht
geprüft.

## Nachrechnung

Die zweite Auswertung spielt 384 Netzläufe mit 531.264
Folgen, 121.517.130 Impulsen und 110.592 Lernschritten
durch. Sie prüft die 12.288 veränderten Schwellen und die
192 Kopien mit begrenzten Gewichten und zählt jeden Fall
unabhängig von der ersten Auswertung.

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/question-paths
python3 -B -m sensory_model.question_paths "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_question_paths "$p.jsonl.xz" "$p-estimates.json.gz"
python3 -B -m sensory_organization.question_paths_figure
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/50775b72f7a568726f888ca5a5066b9b959cd778/research/sensory_model/PATHS_PLAN.md
