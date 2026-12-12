# H144 · Wie eine frühere Zuordnung die Motorzelle noch erreicht

**Acht passende erste Tasten nach dem Löschen** sagt die
langsame Projektion für den Kopierauftrag voraus. Die gleiche
Vorhersage gilt für den Gegenauftrag. Die schnelle und die
schwache Projektion liefern jeweils keinen Treffer.

[Vorabplan](H144.md) · [Unabhängige Motorrechnung](tail_motor.py)
· [Native Motorzellen](../examples/tail_motor.rs) · [Prüfung im Gast](H145.md)

## Vergleich vor dem neuen Gastversuch

Der Nachlauf verwendet die Eingänge der Motorzellen aus den
54 abgeschlossenen [H141-Versuchen](H141-results.md). Nur die
zeitliche Wirkung der örtlichen Assoziationszellen auf die
Motoren ändert sich. Die ursprüngliche Rechnung reproduzierte
alle 324 Fenster, die Motorimpulse pro 10-ms-Takt, die internen
Wahlen und die 54 abschließenden Motorzustände. Die abweichenden
Projektionen erhielten dieselben gemessenen Kernankünfte, lokalen
Impulse und Kopien eigener Tastendrücke.

Die folgenden Anzahlen gelten für jeden der beiden Aufträge
einzeln. Die leere Kontrolle blieb in allen Profilen bei der
ersten freien Wahl still.

| Profil | Passende erste Wahl | Rücktaste | Pause | Vergleichbare Fenster je Auftrag einschließlich Kontrolle |
|---|---:|---:|---:|---:|
| H141 · acht feste Impulse | 0 | 1 | 25 | 162 |
| fast · schneller Abfall | 0 | 1 | 25 | 162 |
| slow · langsamer Abfall | 8 | 1 | 17 | 136 |
| open · langsamer Abfall ohne Unterbrechung durch eigene Taste | 8 | 1 | 17 | 136 |
| charge · langsamer Abfall mit Achtelstärke | 0 | 0 | 26 | 159 |

Die passenden ersten Tasten waren B, K, N, P, Q, W, X und Z.
Bei H feuerte die Motorzelle für H achtmal und die für die
Rücktaste 15-mal. Der bestehende Dekoder wählte die Rücktaste.
Die H141-Geschichte stimmt bis dahin überein. Im nächsten
Fenster sagt slow daher noch H voraus, open erneut eine
Rücktaste. Bei den acht anderen Anschlägen endet die
Vorhersage schon mit der ersten freien Entscheidung. Die
neuen Bildschirmfolgen und Rückmeldungen stehen erst nach
einem Versuch mit der tatsächlichen Tastatur fest.

## Dauer und Stärke

[Lean](https://github.com/SirGator/NERVA_Math/blob/aa45f0f26474965629610f37412a6df82c48da2a/research/validation/CheckSynapticTail.lean)
beweist Schranken, Dauer und Summe der diskreten Nachwirkung.
Ein einzelner örtlicher Impuls lädt die Verbindung für den
nächsten Takt auf 65.536 Einheiten. Alle 10 ms wird der Rest
mit 56/64 oder 63/64 multipliziert und abgerundet. Eine eigene
Rückmeldung kann die Ladung vor der Übertragung löschen.
Sie kann sie allein nie erhöhen. Bei einem neuen lokalen Impuls
kann sich die Verbindung für den Folgetakt erneut aufladen.

| Eigenschaft ohne weiteren Impuls und ohne eigene Taste | fast | slow und open | charge |
|---|---:|---:|---:|
| Ladung im ersten Takt nach 320 ms | 1.041 | 40.209 | 40.209 |
| Ladung nach 640 ms | 11 | 24.279 | 24.279 |
| Ladung nach 960 ms | 0 | 14.656 | 14.656 |
| Zahl positiver Takte | 72 | 477 | 477 |
| Gesamteingang in Einheiten von 0,65 | 7,99651 | 63,77089 | 7,97136 |

Die acht ursprünglichen Impulse entsprechen genau acht
Einheiten. Bei etwa gleicher Summe brachte die längere,
schwächere Variante keine passende erste Eingabe hervor.
Nur die Kombination aus höherer Summe und langsamem Abfall
wirkte in dieser Auswahl. Ein Vorteil der Dauer unabhängig
von der Stärke ist damit offen. Auch 477 Takte mit einer
positiven Ladung garantieren keine einzige Motorwahl.
Der Beweis beschreibt den diskreten Stromverlauf, die
Tastenprognose beruht auf den gemessenen Eingängen und den
nativen Neuronenzuständen.

## Reproduktion

Aus `NERVA_Modell/research` mit dem versiegelten H141-Archiv
und einem neuen privaten Ergebnisordner. Die Auswertung
braucht weder eine VM noch eine Aufgabenübergabe ans Modell.

```bash
umask 077
export OPENBLAS_NUM_THREADS=1
python3 -B -m intrinsic.tail_motor "$H141" "$MOTORS"
python3 -B -m unittest intrinsic.test_tail
```
