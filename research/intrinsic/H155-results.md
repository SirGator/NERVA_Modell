# H155 · Die Grenze der gerichteten Bildpaare

[Plan](H155.md) · [Felder](ordered_fields.py) · [Nachlauf](order_probe.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/a08b2f4312a83fde1d666b4b1c0303a386b731bc/research/validation/CheckOrderedFields.lean)

Ein Wort kann an anderer Stelle dieselben kleinen Bildmuster
erzeugen. Mit einem zweiten Feld rechts oder unter dem ersten
lassen sich manche Vertauschungen wieder unterscheiden. Dieser
Vorteil hat einen Preis. Auch andere Elemente des Desktops
werden zu Nachbarn, wenn die Schrift näher an sie rückt.

## Was ändert der Einzug?

Auf allen 24 ersten Eingabebildern, die in [H152](H152-results.md)
mit ihrer eingerückten Ansicht verglichen wurden, änderten sich
folgende Anzahlen von Kanälen. Die Bereiche umfassen alle
Vorlagen, Formulierungen und Größen einschließlich der Abweichung
an der Mousepad-Schaltfläche. Die Anzahlen gelten je Vergleich.

| Messung | Kleinster Unterschied | Größter Unterschied |
|---|---:|---:|
| 4096 Helligkeiten | 47 | 124 |
| 512 Häufigkeiten von 3×3-Feldern | 0 | 0 |
| Gerichtete Paare vor Quantisierung | 251 | 315 |
| Gerichtete Paare nach Quantisierung | 180 | 242 |

Eine Verschiebung des Auftrags ist keine Verschiebung des
gesamten Bilds. Dass auch der Rand und strukturierte Nachbarn
eine Rolle spielen, folgt schon aus der Definition der Paare.
Wie viel davon jeweils auf einzelne Nachbarn entfällt, wurde hier
nicht getrennt.

## Reaktion der nachgerechneten Motorik

Auf den sechs Unterrichtszweigen von [H149](H149-results.md)
variierten jeweils 2025 der 4096 neuen Kanäle. Die Signale
entstanden aus 15 776 640 Paaren je vollständigem Bild. Wir
tauschten die Ablesung ab der Vorschau aus. Die folgenden
Einträge zeigen nur die erste freie Wahl. Die zwölf Einträge pro
Ansicht folgen in dieser Reihenfolge aufeinander. Zuerst kommen
die vertrauten Sätze, dann die gleich langen, dann die kurzen.
Pro Satzpaar folgen w mit Kopierauftrag und Stille, dann x mit
Kopierauftrag und Stille. Ein Strich bedeutet eine Pause.

| Unterricht | Groß links | Groß eingerückt | Klein links und eingerückt |
|---|---|---|---|
| Passend ABBA | `w-x- wwxx ----` | `w-x- wwxx ----` | `---- ---- ----` |
| Passend BAAB | `w-x- wwxx ----` | `w-x- wwxx ----` | `---- ---- ----` |
| Verkehrt ABBA | `-w-x ---x wwxx` | `-w-x ---- wwxx` | `wwxx wwxx wwxx` |
| Verkehrt BAAB | `-w-x ---- wwxx` | `-w-x ---- wwxx` | `wwxx wwxx wwxx` |
| Gemischt ABBA | `w-x- wwxx ----` | `w-x- wwxx ----` | `---- ---- ----` |
| Gemischt BAAB | `wwxx wwxx wwxx` | `wwxx wwxx wwxx` | `wwxx wwxx wwxx` |

Bei passender Vorführung blieben die zwei vertrauten Paare
auch nach Einzug richtig. Bei den beiden langen Paaren führte
die neue Ablesung jeweils auch bei der Aufforderung zur Stille
zu einer Kopie. Die gemischte Folge ABBA produzierte genau
dieselben Antworten. Unter verkehrter Vorführung ABBA entfiel
durch den Einzug eine Kopie von x. Über die sechs Rechnungen
und 24 Einzüge war das der einzige Wechsel. Bei kleiner Schrift
gelang unter passender Vorführung kein einziges Paar.

Der Vergleich ist an die gemessenen Eingänge der Motorik von
H152 gebunden. Er rekonstruiert keine alternative Entwicklung
des gesamten Netzes. Wir prüften alle gespeicherten
Helligkeitsstatistiken gegen die sechs Unterrichtsfolgen,
alle Ströme gegen eine zweite Rechnung über die Zeit und die
ursprüngliche Ablesung mit passender Reihenfolge ABBA gegen
die 144 Vorschau-, Vorlagen- und ersten freien Fenster.
Die Gegenproben haben keine neuen Aktionen im Gast erzeugt.

## Was kann Lean hier entscheiden?

Wenn eine Umordnung die gerichteten Paare einschließlich
fehlender Nachbarn erhält, bleiben ihre Anzahlen und damit
die quantisierten Werte erhalten. Ein konstruiertes Beispiel
mit zwei Markierungen in Spalte 5 und 10 zeigt bei Abstand 4
unterschiedliche Ausgänge, obwohl alle einzelnen Häufigkeiten
und alle kürzeren Rechtsabstände übereinstimmen. Umgekehrt
gibt es zwei verschiedene 1280×800-Bilder mit Markierungen in
Spalte 98 und 196, die in sämtlichen 4096 Kanälen identisch
bleiben. Zudem können vier und fünf Vorkommen nach der
Quantisierung denselben Wert ergeben.

Die tatsächlichen Grenzen für Wortstellung untersucht
[H156](H156.md) mit denselben Wörtern in vertauschter Reihenfolge.
Für den Nachlauf von H155 werden die privaten Archive H149 und
H152 und ihre Vorgänger wie bei [H152](H152-reproduction.md)
benötigt. Aus NERVA_Modell/research ausführen.

```bash
export OPENBLAS_NUM_THREADS=1
python -B -m unittest intrinsic.test_ordered_fields
python -B -m intrinsic.order_probe "$ROOT/H152" "$CHECK/H155.json"
```
