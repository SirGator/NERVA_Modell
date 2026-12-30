# Die Zahl gemeinsamer Eingänge erklärt den Erhalt nur zum Teil

NERVA erhält nach dem Weiterlernen mit einer einzelnen
räumlichen Karte **54 von 54 Fällen für beide Regeln** oder
**keinen einzigen**. Für diesen Unterschied reicht der Tausch
der beiden neuen Fragebilder. Die gemeinsam genutzten
Elektroden und die Gesamtzahl aller Übungsbeispiele bleiben
dabei gleich.

[Versuch](question_layout.py) · [Daten](results/question-layout.jsonl.xz) ·
[Einzelwerte](results/question-layout-estimates.json.gz) · [Nachrechnung](audit_question_layout.py)

## Welche Zuordnungen zusammenpassen

In dieser offenen Suche verwenden wir die drei Starts der
[Vorserie](question_memory.md). NERVA lernt erst mit w und g
und anschließend mit u und f. In der Spalte **u zuerst** steht
u für die zuvor mit g geübte Position und f für die von w.
Bei **f zuerst** steht f für die vorherige Position von g
und u für die von w. Beide Regeln werden jeweils auch mit
der entgegengesetzten Bedeutung geübt. Die Namen der Spalten
bezeichnen die Zuordnung der beiden Fragen zu den Übungsfolgen.
Pro Folge erscheint nur eine Frage.

Alle Bilder einer Folge verwenden dieselbe der [fünf
Messungen](retinal_field.md). Jede Schaltung hat die gleichen
Schwellen, einschließlich der ursprünglichen Motorschwellen
von 0,105 bis 0,41. Die Auswahlschwelle ist 1,025, die
Vorhersageschwellen liegen zwischen 0,21 und 0,45. Jede
Quellzelle teilt das Gewicht 1,3 auf die lernenden Verbindungen
für die beiden Regionen auf.

| Bildmessung | Gemeinsame Adressen | Erste Regel nach 96 / 54 | Beide am Ende mit u zuerst / 54 | Beide am Ende mit f zuerst / 54 | Innere Übertragung auf h, r und y mit u / f zuerst, je 27 |
|---|---:|---:|---:|---:|---:|
| Lokal | 36 | 54 | 33 | 21 | 18 / 12 |
| Einzelne Karte | 47 | 54 | 0 | 54 | 0 / 27 |
| Zwei breite Karten | 42 | 48 | 30 | 0 | 18 / 0 |
| Zwei schmale Karten | 42 | 36 | 0 | 0 | 0 / 0 |
| Breit und schmal | 42 | 45 | 9 | 0 | 9 / 0 |

Wir zählen die gemeinsam aktiven Adressen über alle Fragen der
Übungsansichten. Ein gemeinsamer Erfolg setzt wie in der
Vorserie voraus, dass die erste Regel schon nach 96 Übungen
gelungen ist und am Ende desselben Falls beide Regeln gelingen.

Bei der einzelnen Karte teilen sich w und u 19 in der Übung
aktive Adressen, w und f zehn, g und u zwölf und g und f 24.
Ordnen wir w und u sowie g und f jeweils derselben Position zu,
fallen die größeren Überschneidungen auf gleiche Anforderungen.
Schon vor der ersten Übung mit f und u sind 12 von 54 Fällen
für die neue Zuordnung vollständig richtig. Bei den restlichen
42 Fällen gelingt das erst im späteren Verlauf. Beim Tausch
sind am Ende alle 54 Fälle für die neue Regel richtig und
kein Fall für die erste.

Das zeigt die Abhängigkeit von der konkreten Bildpaarung.
Aus dieser Suche lässt sich keine allgemein überlegene
Messung ableiten. Die [getrennte Prüfung der Gewichtsgrenzen](QUESTION_PLAN.md)
bleibt bei der unveränderten lokalen Messung und bei u zuerst.
Bei der [Verteilung der Lernraten](question_rates.md) prüfen
wir wieder beide Zuordnungen der Fragebilder.

## Reproduktion

Die unabhängige Prüfung liest die tatsächlich gemessenen
Elektroden aus den beiden Bildarchiven. Sie rekonstruiert
73.620 Folgen, 16.277.682 Impulse und 8.294.400 synaptische
Aktualisierungen in 60 Netzen. Die lokale Messung mit u zuerst
wiederholt die ursprüngliche Bedingung der Vorserie exakt.

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/question-layout
python3 -B -m sensory_model.question_layout "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_question_layout "$p.jsonl.xz" "$p-estimates.json.gz"
~~~
