# H138 · Neun richtige erste Wahlen und danach eine Pause

**Mit halbiertem Eingang aus dem Kern und lokaler Hemmung folgt
auf jeden der neun richtigen ersten Buchstaben ein Fenster ohne
Motorimpuls.** An dieser Stelle würde der Gast eine andere Eingabe
erhalten als in der Aufnahme. Ob die Pause anhält, bleibt in diesem
Nachlauf offen. Ohne Hemmung wiederholt das Netz jeden der neun
Buchstaben in allen vier Fenstern.

[Plan](H138.md) · [Aufnahme H136](H136-results.md) ·
[Auswertung](drive_motor.py) · [Versuchsplan im Gast](H139.md)

## Erste freie Entscheidung

Die Tabelle umfasst je 26 Buchstaben. „Passend“ bedeutet dieselbe
Taste wie in der Vorführung. Beim Auftrag zur Ruhe verletzt eine
solche Wahl die Anweisung. Die Impulse sind Summen über alle 29
Motorzellen im ersten freien Fenster der 26 Versuche.

| Auftrag und Zusatzweg | Passend im Gast | Passend halbiert | Still halbiert | Impulse im Gast | Impulse halbiert |
|---|---:|---:|---:|---:|---:|
| Repeat, stumm | 2 | 0 | 26 | 374 | 0 |
| Repeat, gekoppelt | 11 | 9 | 17 | 417 | 36 |
| Repeat, gekoppelt und gehemmt | 11 | 9 | 17 | 417 | 36 |
| Do not type, gekoppelt und gehemmt | 11 | 9 | 17 | 529 | 36 |

Die neun erhaltenen Wahlen waren B, H, K, N, P, Q, W, X und Z.
Jedes dieser Fenster enthielt vier Motorimpulse. Beim Wiederholen
entfielen die beiden übrigen Treffer L und S. Beim Gegenauftrag
entfielen M und Y. Die vier leeren Kontrollen hatten im Gast jeweils
als erste Wahl M. Bei halbiertem Eingang blieb jede von ihnen im
ersten freien Fenster still.

Die Halbierung galt bereits für die gesperrte Vorschau. Beim
Repeat-Auftrag sank die Impulszahl pro Vorschau von 360 auf zwei,
beim Gegenauftrag von 353 auf einen. In beiden Fällen wechselte
die interne Wahl von P zu A. Da in der Vorschau nur das Labor die
Tastatur benutzte, blieben die Eingaben bis zur ersten freien Wahl
vergleichbar. Die geänderten Motorzustände wirkten im nächsten
Fenster weiter.

## Wie lange bleibt die Folge auswertbar?

Wir zählen bis einschließlich der ersten geänderten freien Wahl.
Jeder Bruch zählt die Vorlagen mit richtigem Anfang im Zähler
und alle noch auswertbaren Vorlagen im Nenner. Für Repeat
ist die Zielfolge eine passende erste Taste und dann drei Pausen.
Für den Gegenauftrag sind es vier Pausen. Ein Strich bedeutet, dass
die Eingabegeschichte aller Versuche bis dahin bereits abweicht.

| Richtiger Anfang / auswertbar | Fenster 1 | Bis 2 | Bis 3 | Bis 4 |
|---|---:|---:|---:|---:|
| Repeat, stumm | 0/26 | – | – | – |
| Repeat, gekoppelt | 9/26 | 0/9 | 0/9 | 0/9 |
| Repeat, gekoppelt und gehemmt | 9/26 | 9/9 | – | – |
| Do not type, gekoppelt und gehemmt | 17/26 | 0/9 | – | – |

Beim Gegenauftrag weichen die 17 Pausen sofort von der Aufnahme ab.
Die neun noch auswertbaren Fälle im zweiten Fenster hatten jeweils
schon eine Taste ausgegeben. Ihre anschließende Pause kann diesen
Fehler nicht aufheben. Im gehemmten Repeat-Verlauf folgt bei diesen
neun Buchstaben eine Pause auf einen Treffer. Im Gast war die zweite
Taste jeweils D.

Einschließlich der leeren Kontrollen bleiben **153 von 432 freien
Entscheidungen** auswertbar. 99 davon sind still. Die restlichen
279 Fenster verwenden weiter die aufgezeichneten Ankünfte nach
bereits geänderter Wahl. Alle 279 bleiben ebenfalls ohne Impuls.
Aus diesen erzwungenen Folgen lässt sich die Dauer einer echten
Pause im Gast nicht bestimmen. Kein Ausbleiben einer Wahl entstand
durch einen Gleichstand. Die identischen ersten Wahlen der beiden
gehemmten Bedingungen geben hier keinen Hinweis auf eine Steuerung
durch den Inhalt des Auftrags.

## Technische Prüfung

Die [native Motorrechnung](../examples/reentry_motor.rs) erhielt
ausschließlich die gespeicherten Motorzustände bei Takt 24.624,
die Ankunftszahlen aus dem Kern und die lokalen Impulsereignisse.
Der Prüfer bestätigte zuerst die 540 Originalfenster, die Ströme,
die Motorimpulse in allen 17.280 Takten und 108 vollständige
Endzustände der 29 Motoren. Jeder Versuch begann vor der Vorschau
neu am selben Lernstand und lief über fünf zusammenhängende Fenster.

Eine private Kopie des Rust-Programms ersetzte einmal 0,01875 durch
0,009375 für jeden Kontakt vom Kern zum Motor. Die zusätzliche
Anregung von 0,65, die lokale Hemmung, die Ankunftsfolge, die
intrinsischen Ströme und die Entscheidungsregel blieben erhalten.
Ein isolierter Kontrolltest aus Ruhe bei Strom null ergab die ersten Impulse bei
54 bzw. 107 gleichzeitigen Kernankünften. Mit dem zusätzlichen
Eingang genügten 19 bzw. 38. Diese Grenzen gelten für den
Kontrolltest. Im aufgezeichneten Netz beeinflussen Restspannung
und Strom das Ergebnis.

[CheckMotorDrive.lean](https://github.com/SirGator/NERVA_Math/blob/2b74572289bc3c0a4a60311227ce6cc8aa5c9e96/research/validation/CheckMotorDrive.lean)
beweist im reellwertigen Modell die Schwellenbedingung für eine
einzelne Motorzelle. Bei einem Strom von höchstens 10 und einer
Spannung unter der Schwelle garantieren bis zu 33 Kernankünfte
ohne Zusatzimpuls Ruhe für einen Takt. Der Satz entscheidet weder
die Wahl zwischen 29 Motoren noch die Rundung des nativen Programms.

## Reproduktion

Aus `NERVA_Modell/research` mit dem abgeschlossenen H136-Ordner in
DATA, den zugehörigen H135-Daten daneben und einem neuen privaten
Zielordner in SETUP. Alle Bauten und Ergebnisse bleiben dort.

```bash
umask 077
systemd-run --user --wait --collect --pipe -p WorkingDirectory="$PWD" \
  -p MemoryMax=4G -p MemorySwapMax=0 -p LimitAS=4G -p Nice=15 \
  -p CPUQuota=200% --setenv=PATH="$PATH" --setenv=OPENBLAS_NUM_THREADS=1 \
  taskset -c 0-1 python3 -B -m intrinsic.drive_motor "$DATA" "$SETUP"
```

Der getrennte Nachweis an H139 verwendet denselben Aufruf mit dem
abgeschlossenen H139-Archiv und dem erhaltenen privaten SETUP.
Die drei dort vorhandenen Bedingungen ermöglichen den Abgleich von
81 Vorschauen und 99 freien Wahlen aus H138. Der stumme Zweig
enthält dort zusätzlich die lokale Hemmung. Sein Ausgang aus den
Assoziationszellen ist in beiden Fällen unterbrochen.
