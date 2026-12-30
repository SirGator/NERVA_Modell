# Wenn die Frage nach zwei Fragmenten abbricht

Die [Vorserie zur Hemmung](time_suppression.md) zeigte
unterschiedliche Auslösezeitpunkte bei gleichen Antworten.
Um die Folgen zu messen, lassen wir in einem Teil der
Prüfungen die Frage unvollständig. Zwei der neun Varianten
lassen bei allen Abbrüchen die nachgeschalteten Zellen still
und übertragen bei 22 frühen Eingängen das Fragebild in der
vorgesehenen Zeit. **Nur eine** erhält zugleich alle späteren
Impulse der Zeichen.

[Versuch](time_gate.py) · [Archiv](results/time-gate.jsonl.xz) ·
[Auswertung](results/time-gate-estimates.json.gz) · [Nachrechnung](audit_time_gate.py)

## Ausgleich der frühen Eingänge

Wir verwenden dieselben drei Entwicklungsstarts 31440 bis
31442. Jede Frage und jedes Zeichen erreichen das Netz über
24 Elektroden. Zuerst kommen 16 oder 22 fremde Elektroden,
dann die eigentliche Frage in drei Teilen. Das erste Fragment
hat neun bis elf Elektroden und das zweite acht oder neun.
Insgesamt liegen also vor dem dritten Fragment höchstens 20
der 24 Elektroden vor. Die neue Schwelle von 22,25 liegt
darüber. Bei einer Integrationszeit von 5.000 µs kann das
dritte Fragment die Schwelle erreichen.

Ein Problem bleibt bei dieser langen Integration. Wenn
die Frage beginnt, ist noch ein Teil der Ladung von der
Störung vorhanden. Deshalb bekommt der gemeinsame Auslöser
zusätzlich zum direkten Eingang nach 50 µs eine hemmende
Kopie nach 920 µs. Nach der Differenz von 870 µs bleiben
ungefähr `exp(−870 / 5000) ≈ 0,8403` der Ladung übrig.
Jede der 128 zusätzlichen Zellen schickt deshalb einen
hemmenden Impuls der Stärke 0,84. Die Verbindung von der
Elektrode zum Kurzzeitspeicher wird gleichzeitig auf 330 µs
verlängert. Das hält die Zeichen auseinander, wenn der Takt
erst nach dem dritten Fragment startet.

## Was aus 936 Eingaben je Bedingung wird

Jede Zeile verwendet dieselben 96 Übungen pro Bedeutung vor
der Prüfung. Die Spalten zu vollständigen Fragen zählen
**Auslösung am dritten Fragment / identische nachgeschaltete
Folge**. Beim Abbruch zählen wir die Zahl unerwünschter
Auslösungen nach dem ersten und nach dem zweiten Fragment.
Der Vorimpuls besteht beim Abbruch immer aus 22 Elektroden.

| Schaltung | 16 früh | 22 früh | 11 und 11 | 1 bis 22 | Abbruch 1 / 2 |
|---|---:|---:|---:|---:|---:|
| Hemmende Kopie, 330 µs | 936 / 936 | 936 / 936 | 936 / 936 | 936 / 936 | 0 / 0 |
| Hemmende Kopie, 100 µs | 936 / 18 | 936 / 18 | 936 / 18 | 936 / 18 | 0 / 0 |
| Direkte Summation | 0 / 478 | 0 / 0 | 0 / 0 | 244 / 540 | 936 / 936 |
| Kopie mit Gewicht null | 0 / 478 | 0 / 0 | 0 / 0 | 244 / 540 | 936 / 936 |
| Kopie mit 2.200 µs Ausgangsverzögerung | 0 / 352 | 0 / 0 | 0 / 4 | 194 / 432 | 910 / 910 |
| Kopie für das zweite Fragment | 0 / 936 | 0 / 0 | 0 / 0 | 0 / 702 | 936 / 936 |
| Vier Hemisphären für das zweite Fragment | 0 / 936 | 0 / 0 | 0 / 0 | 0 / 702 | 936 / 936 |
| Vier Hemisphären für das dritte Fragment | 778 / 876 | 862 / 898 | 862 / 896 | 820 / 890 | 0 / 74 |
| Vier Hemisphären mit stärkerer Hemmung | 896 / 896 | 36 / 36 | 26 / 26 | 792 / 792 | 0 / 0 |

Die beiden Varianten für das zweite Fragment haben die
Schwelle 16,25 und eine Integrationszeit von 4.000 µs.
Bei 16 frühen Elektroden lösen sie wie vorgesehen vor dem
dritten Fragment aus. Bei 22 frühen Elektroden lösen beide
schon auf die Störung aus. In den letzten zwei Zeilen
erhält jede der sechs Auslösezellen von jeder aktiven
Gewebezelle einen hemmenden Impuls der Stärke 0,095 oder
0,13. Die Zahl aktiver Gewebezellen hängt von der konkreten
Auswahl der frühen Elektroden ab. Bei 23 gleichzeitigen
Elektroden lösen alle neun Varianten zu früh aus.

Die [unabhängige Nachrechnung](audit_time_gate.py) umfasst
54 Netze, 72.630 Folgen und 29.677.589 Impulse.
Die [Prüfung auf 24 neuen Starts](time_gate_confirmation.md)
trennt die Wirkung der Hemmung von der Laufzeit zum Speicher.

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/time-gate
python3 -B -m sensory_model.time_gate "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_time_gate "$p.jsonl.xz" "$p-estimates.json.gz"
~~~
