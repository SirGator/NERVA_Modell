# Sieben Aufteilungen ändern die Aktivität, der Takt bleibt gleich

Bei 16 frühen Elektroden lösen alle sieben Aufteilungen der
Zeitregion in **936 von 936 Folgen beim zweiten Fragefragment**
aus. Auch die Schaltungen mit Schichten und Zellgruppen erreichen
das. Innerhalb des Gewebes feuern jeweils andere Zellen.
Bei 17 frühen Elektroden lösen alle untersuchten Aufteilungen
zu früh aus.

Die [Fortsetzung mit erregenden Zellen und hemmenden Ausgängen](timing_pairs.md)
prüft, wie sich das Lernen an den inneren Kontakten auswirkt.

[Versuch](time_suppression.py) · [Archiv](results/time-suppression.jsonl.xz) ·
[Auswertung](results/time-suppression-estimates.json.gz) · [Nachrechnung](audit_time_suppression.py) ·
[Aktivitätsvergleich](timing_activity.py)

## Welche Kontakte sich ändern

In der [früheren Zeitregion](orienting.md) erreichten die
Elektroden den Auslöser über 384 erregende Zellen. Jetzt
bleibt der direkte Weg zum Auslöser bestehen. Parallel dazu
erhalten 384 hemmende Zellen jeweils acht Eingänge aus dem
ersten Sehfeld und acht aus anderen Zellen der gleichen
Region. Alle sechs Auslöser empfangen die Hemmung nach
weiteren 900 µs. Das ergibt 1.321 Zellen und 30.432 Kontakte.
Bei mehreren Hemisphären führen zwei der acht inneren Kontakte
aus benachbarten Teilen eines Rings zur jeweiligen Zelle.

Die Eingänge beginnen bei 0,72, die inneren Kontakte bei 0,04.
Bei einer Schwelle von 1,08 hat eine einzelne Elektrode
zunächst zu wenig Wirkung. Zwei nah aufeinanderfolgende
können zusammen eine hemmende Antwort auslösen. Die Stärke
von dieser Zelle zum gemeinsamen Auslöser beträgt 0,095.
Die im Versuch verwendete [Lernregel][rule] akzeptiert nur
erregende Quellzellen. Die 3.072 inneren Kontakte sind zwar
im Graphen als plastisch markiert, ihr Gewicht bleibt in
diesem Versuch konstant. An den 3.072 Eingängen aus dem
Sehfeld messen wir über drei Starts und je eine Bedeutung
182.392 Gewichtsänderungen. Bei der anderen Bedeutung sind
die Gewichte des Zeitgewebes exakt gleich.

## Wo die Aufteilung sichtbar wird

Wir üben auf den Starts 31440 bis 31442 je 96 Folgen in
beiden Bedeutungen der Fragen w und g. Die 156 Eingabefolgen
pro Start werden für beide Bedeutungen wiederholt. Bei zweimal
acht frühen Elektroden im Abstand von 180 µs vergleichen wir
für jede der 468 unterschiedlichen Zeitfolgen sämtliche
Zeitpunkte und Zelladressen im neuen Gewebe. Die Referenz hat
vier Hemisphären und gemischte lokale Kontakte.

| Hemisphären oder Gewebe | Impulse im Gewebe | Abweichende Folgen / 468 | Bereits vor der Frage / 468 |
|---|---:|---:|---:|
| 1 | 134.075 | 463 | 7 |
| 2 | 134.058 | 460 | 13 |
| 3 | 134.077 | 467 | 9 |
| 4 | 134.055 | 0 | 0 |
| 6 | 134.064 | 462 | 8 |
| 8 | 134.073 | 462 | 8 |
| 16 | 134.048 | 462 | 10 |
| 4 ohne Brücken | 134.052 | 402 | 10 |
| 4 mit vier Brücken je Zelle | 134.042 | 409 | 11 |
| 4 mit zwei Zellgruppen je Teil | 134.037 | 459 | 13 |
| 4 mit vier Schichten je Teil | 134.058 | 459 | 10 |
| 4 ohne Lernen in der Zeitregion | 128.370 | 468 | 29 |

Die meisten Unterschiede treten erst bei den weiteren
Eingängen auf. Die sechs Auslöser reagieren nur einmal
pro Folge. Dadurch kann sich die spätere Aktivität des
Gewebes stark unterscheiden, ohne die Wahl noch zu ändern.

## Was selbst ein identischer Verlauf verdecken kann

Die Referenz prüft 156 Folgen je Bedeutung und Start.
Die Frage ist in drei Gruppen gestreut. Wir zählen
**Auslösung beim zweiten Fragment / unveränderte Folge
in den 675 nachgeschalteten Zellen**. Jeder Wert reicht
bis 936. Wir ziehen für den Vergleich der Impulse jeweils
die gemessene Zeitverschiebung ab.

| Variante | 13 früh | 15 früh | 16 früh | 8 und 8 | 1 bis 16 |
|---|---:|---:|---:|---:|---:|
| [Frühere Einstellung](window.md) | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 696 / 696 |
| Direkt, Schwelle 14,5 und 820 µs | 936 / 936 | 0 / 0 | 0 / 0 | 894 / 936 | 816 / 816 |
| Direkt, Schwelle 15,02 und 940 µs | 936 / 936 | 920 / 936 | 0 / 0 | 880 / 936 | 876 / 876 |
| Direkt, Schwelle 16,25 und 4.000 µs | 0 / 936 | 0 / 936 | 0 / 936 | 0 / 936 | 546 / 936 |
| Vier Hemisphären, Stärke 0 | 0 / 936 | 0 / 936 | 0 / 936 | 0 / 936 | 546 / 936 |
| Hemmung erst nach 2.200 µs | 26 / 936 | 24 / 934 | 22 / 932 | 16 / 934 | 554 / 936 |
| Hemmung 0,05 | 706 / 936 | 526 / 936 | 468 / 936 | 424 / 936 | 820 / 936 |
| **Hemmung 0,095** | 936 / 936 | 936 / 936 | 936 / 936 | 936 / 936 | 936 / 936 |
| Hemmung 0,14 | 922 / 922 | 806 / 808 | 716 / 722 | 668 / 674 | 914 / 914 |

Auch bei 14 frühen Elektroden lösen alle sieben Aufteilungen
und die eingefrorene Variante mit Stärke 0,095 in allen
936 Folgen am zweiten Fragment aus. Die Referenz mit langer
Integration allein löst in allen 936 Folgen schon beim
ersten Fragment aus. Die nachgeschalteten 675 Zellen zeigen
dennoch nach Zeitabgleich durchweg die vollständige Folge.
Deshalb unterbrechen wir im [folgenden Versuch](time_gate.md)
die Frage nach dem ersten oder zweiten Fragment.

## Nachrechnen

Die unabhängige Prüfung umfasst 120 Netze, 161.400 Folgen,
94.329.990 Impulse und 2.064.384 gespeicherte Gewichte.

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/time-suppression
python3 -B -m sensory_model.time_suppression "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_time_suppression "$p.jsonl.xz" "$p-estimates.json.gz"
python3 -B -S -m sensory_model.timing_activity
~~~

[rule]: https://github.com/SirGator/NERVA/blob/4f2a8de084ebab9c90eb8ce10b8d6f9ae9946d51/src/learning/pair_stdp.rs#L741-L745
