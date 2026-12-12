# H147 · Vier Pixel verschieben die späte Motorentscheidung

**Bei einer Verschiebung der Anweisung um vier Pixel nach rechts
verschwand der einzige späte Unterschied aus H146.** Bei einem
und zwei Pixeln blieb er erhalten. Bei allen größeren geprüften
Verschiebungen blieb die Motorik in diesem Fenster bei beiden
Anweisungen still.

[Versuchsplan](H147.md) · [Nachlauf](tail_position.py)
· [Wahl nach der Löschung](H146-results.md)

## Eingänge der Rücktastenmotorzelle

Wir zeigen den zehnten 10-ms-Takt des dritten leeren Fensters.
Dort feuerte bei der ursprünglichen Position genau ein Motor.
Die letzte Spalte zählt die Impulse der Rücktastenmotorzelle
im gesamten Fenster. Jede Wertepaarung nennt zuerst Kopieren,
dann Stillbleiben.

| Verschiebung nach rechts | Kernankünfte im zehnten Takt | Kernankünfte in 32 Takten | Motorimpulse |
|---|---:|---:|---:|
| 0 Pixel | 23 / 20 | 405 / 405 | 1 / 0 |
| 1 Pixel | 23 / 20 | 408 / 407 | 1 / 0 |
| 2 Pixel | 23 / 21 | 409 / 408 | 1 / 0 |
| 4 Pixel | 21 / 21 | 409 / 409 | 0 / 0 |
| 8 Pixel | 21 / 20 | 401 / 408 | 0 / 0 |
| 16 Pixel | 21 / 20 | 404 / 408 | 0 / 0 |
| 32 Pixel | 21 / 20 | 404 / 405 | 0 / 0 |
| 64 Pixel | 20 / 20 | 409 / 409 | 0 / 0 |

Die Ladung der Rücktastenleitung betrug im zehnten Takt bei
allen 16 Verläufen 21.066 von 65.536 Einheiten. Die örtlichen
Impulse blieben ebenfalls gleich. Beim Erscheinen von H
feuerte die H-Zelle und beim Löschen die Rücktastenzelle.
Die Kernankünfte änderten sich. Der Summenwert über das
Fenster allein erklärt die Wahl nicht. Die Tabelle zeigt
keinen isolierten Eingriff an einem einzelnen Takt.

## Gesamter Ablauf

Die gesperrte Vorschau ergab beim Kopierauftrag immer A.
Beim Ruheauftrag ergab sie bei einem und vier Pixeln Stille,
bei 16 Pixeln D und bei 32 Pixeln P, sonst A. Bei der sichtbaren
Vorlage war die interne Wahl immer H. In den ersten beiden
leeren Fenstern gewann immer die Rücktaste. Das vierte leere
Fenster blieb in allen Nachläufen still.

Das vollständige Netz lief ohne Gast und ohne neue Rückmeldungen.
Der Prüfer bestätigte für beide unveränderten Bilderfolgen den
gesamten Endzustand aus H146 und für alle 16 Verläufe die
unabhängige Motorrechnung. Kein Schriftpixel fiel bei den
Verschiebungen weg. Die Änderungen beim Zeigen und Löschen
des Zeichens stimmten pixelweise mit dem Original überein.

Die einzelne Abweichung ist empfindlich gegenüber der
Textposition. Sie erzeugte beim Kopierauftrag eine falsche
Rücktaste. Der Versuch wurde wegen genau dieses Falls gewählt
und liefert keinen Beleg für Verständnis oder eine allgemeine
Aussage über die Ortsabhängigkeit anderer Fähigkeiten.

Aus `NERVA_Modell/research` mit dem H145-Programm, dem
H141-Archiv daneben und den Ergebnissen der H144- und
H146-Nachläufe.

```bash
umask 077
export OPENBLAS_NUM_THREADS=1
python3 -B -m intrinsic.tail_position "$DATA" "$MOTORS" "$DELAY/delay.json" "$OUT/position.json"
```
