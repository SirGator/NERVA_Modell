# Wann ändern Zielbuchstabe und Cursor die Ausgabe?

Im [Dateitest REST](../observatory/REST.md) unterscheiden sich die
Aufträge a7 und d7 jeweils in einem Buchstaben. Beim interaktiv trainierten
Modell K unterscheiden sich im Verlauf zusätzlich drei Cursorbilder.
**Nur den Cursor im 21. Eingabebild auszutauschen kehrt im 22. Fenster
die Entscheidung zwischen A und Stille beidseitig um.** Dieser Unterschied
lässt sich aus dem Vergleich der ersten Bilder allein nicht erkennen.

## Vergleich auf den bewegten Originalbildern

[glyph.py](glyph.py) prüft Kalibrierung, Dateiaufträge, Modellzustände,
Rückmeldungen und Tastenfreigabe mit dem [Originalverfahren](../observatory/rest_test.py).
Alle 192 Entscheidungen stimmten beim Nachspielen mit den Originalen
überein. Das gilt auch für Anzahl und erste Ankunft der Motorimpulse
je Kanal und die SHA-256-Werte der acht Endzustände.

Die vier Paare werden bis einschließlich der ersten unterschiedlichen
Ausgabe verglichen. Stille ist eine mögliche Ausgabe. Ein abweichender
Zweig endet sofort, damit er keine fremde Tastenkopie erhält. Alle
Fensternummern in den beiden Auswertungen beginnen bei eins.

| Zustand | Erste unterschiedliche Ausgabe | Bildpaare mit Unterschied außerhalb des Zielzeichens | Durchgehender Zeichentausch reproduziert die andere Wahlfolge |
|---|---:|---|---:|
| R | 8 | keine | 2/2 |
| F | 11 | keine | 2/2 |
| K | 22 | 11, 14, 21 | 0/2 |
| Z | 8 | keine | 2/2 |

Der Tausch betrifft nur die 9 × 18 Pixel große Zelle ab (278, 86).
Pro Bildpaar unterscheiden sich dort 70 Pixel. Bei R, F und Z erzeugt
der durchgehende Tausch exakt das jeweilige Gegenbild. Die sechs
Nachläufe kontrollieren damit auch die Methode. Bei K erzeugt d im
übrigen Bild von a7 schon in Fenster 20 ein D, während beide Originale
still sind. Mit a im übrigen Bild von d7 bleibt die d7-Folge bis
einschließlich Fenster 22 erhalten.

## Wie viel bewirkt ein einzelnes Bild?

Jeder Versuch beginnt mit dem unveränderten Speicherstand vor dem
Eingriff. Nur ein Bild zeigt den anderen Buchstaben. Die letzte Spalte
zählt Fälle, die bis zum Vergleichsende die gesamte Folge des Gegenlaufs
erreichen. Bei einer früheren Abweichung ist das ausgeschlossen.

| Zustand | Versuche | Andere Impulszahl | Andere erste Ankunft | Sofort andere Wahl | Später andere Wahl | Folge wie im Gegenlauf |
|---|---:|---:|---:|---:|---:|---:|
| R | 16 | 0 | 8 | 0 | 1 | 1 |
| F | 22 | 5 | 15 | 0 | 5 | 5 |
| K | 44 | 30 | 39 | 0 | 30 | 22 |
| Z | 16 | 8 | 10 | 0 | 8 | 1 |
| **Gesamt** | **98** | **43** | **72** | **0** | **44** | **29** |

Eine fehlende Ankunft zählt beim Zeitvergleich als eigener Wert. Bei
den 44 abweichenden Entscheidungen lagen zwischen Eingriff und Wechsel
2 bis 21 Fenster. 15 Abweichungen traten schon vor dem Vergleichsende
auf. Die Beobachtungsdauer hängt vom Eingriffszeitpunkt ab. Die Fälle
teilen sich Zustände und sind keine unabhängigen Wiederholungen.

## Alle Kombinationen der drei Cursorbilder in K

[caret.py](caret.py) prüft die Position des Einfügepunkts anhand der
bereits ausgeführten Anschläge. Der einzige Unterschied außerhalb des
Zielzeichens ist in Fenster 11, 14 und 21 je eine Spalte von 18 Pixeln
bei x = 332, 341 und 368, jeweils ab y = 86. In a7 ist die Spalte weiß,
in d7 hat sie in allen drei Farbkanälen den Wert 13. Beim Austausch
jeweils nur einer solchen Spalte ändern sich drei von sechs Entscheidungen
später, zwei davon in beiden Richtungen am letzten Vergleichspunkt.

Die folgende Ergänzung ist nach diesem Befund entstanden. Eine 1 bedeutet
sichtbarer Cursor, eine 0 leerer Einfügepunkt. Die Tabelle zeigt das
letzte noch vergleichbare Fenster und die dortige Ausgabe. Bis Fenster
19 stimmen sämtliche Tastenfolgen überein.

| Cursor in 11, 14 | a7, in 21 aus | a7, in 21 an | d7, in 21 aus | d7, in 21 an |
|---|---|---|---|---|
| 0 0 | 22 A | 22 still | 20 D | 20 D |
| 0 1 | 22 A | 22 still | 20 D | 20 D |
| 1 0 | 22 A | 22 still | 22 still | 22 still |
| 1 1 | 22 still | 22 still | 22 A | 22 still |

Bei d7 und fehlendem Cursor in Fenster 11 endet der Vergleich in
Fenster 20. Das spätere Bild wird diesen Zweigen nie zugeführt. Für
jeden Einfluss zähle ich nur erreichte Vergleichspaare und fasse
identische Verläufe bis zum ersten Unterschied zusammen. Eine andere
Ausgabe bewirkten der Buchstabe in 4/6, der Cursor in Fenster 11 in
3/6, in Fenster 14 in 2/7 und in Fenster 21 in 4/6 Vergleichen.
Diese Zahlen betreffen ausschließlich die beobachteten Bilder und
Startzustände. Eine richtige Einzelantwort oder ein Verständnis der
Anweisung ist damit nicht belegt.

## Reproduktion

Aus `NERVA_Modell/research` verweist `D` auf das lokale Archiv
`Messungen/Beobachtung/20261212`. Die Befehle verwenden Bash und
den archivierten Beobachter. Es wird keine VM geöffnet.

```bash
python3 -B -m unittest reply_effect.test_replay reply_effect.test_glyph reply_effect.test_caret
umask 077
out=$(mktemp -d "$D/Zeichenwirkung-XXXXXXXX")
export NERVA_OBSERVER_BINARY="$D/symbols/observe-rate"
python3 -B -m reply_effect.glyph "$D"/rest{R,F,K,Z}{a7,d7}71 \
  --report "$D/Dialog/silence1/report.json" --jobs 6 > "$out/glyph.json"
python3 -B -m reply_effect.caret "$D"/restK{a7,d7}71 \
  --report "$D/Dialog/silence1/report.json" --jobs 4 > "$out/caret.json"
```
