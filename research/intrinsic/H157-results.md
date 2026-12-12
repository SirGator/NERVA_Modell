# H157 · Die Richtung allein erklärt den Fehler nicht

[Plan](H157.md) · [Berechnung](pair_reversal.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/c66b20225d09b2b670efb598ffc0862b4ea186a2/research/validation/CheckPairReversal.lean) · [Nachlauf](H156-reproduction.md)

Bei **0 von 60 ersten freien Wahlen** änderte das Zusammenlegen
beider Richtungen die Antwort. Das ist der vor dem Unterricht
festgelegte Hauptvergleich. Die Rechnung verwendet die
eingefrorenen Netzzustände und die ersten drei Bilder jeder
[H156-Prüfung](H156-results.md). Sie löst keine Gasttasten aus.

## Welche Bildinformation bleibt erhalten?

R vertauscht für jede Achse und jeden Abstand die Codes ab und ba.
Gezählt werden unterschiedliche Einträge unter 4096 Kanälen.
Beide Einträge eines symmetrischen Paars werden weiter gezählt.
Deshalb kann die Zahl nach Addition steigen, obwohl die Zahl der
unabhängigen Koordinaten sinkt. Die Messung gilt vor der Vorlage.

| Vergleich | Original | Summe mit R | Differenz zu R | Horizontal | Vertikal | Nah | Fern |
|---|---:|---:|---:|---:|---:|---:|---:|
| Vertrautes Auftragspaar | 384 | 524 | 506 | 292 | 92 | 8 | 376 |
| Eingerückt | 360 | 514 | 512 | 288 | 72 | 7 | 353 |
| Klein | 418 | 598 | 582 | 331 | 87 | 25 | 393 |
| Kindly | 386 | 569 | 516 | 296 | 90 | 14 | 372 |
| Handlung am Satzende | 361 | 521 | 520 | 304 | 57 | 11 | 350 |
| Kopierauftrag gegen seine eingerückte Fassung | 211 | 320 | 308 | 57 | 154 | 14 | 197 |
| Gegenauftrag gegen seine eingerückte Fassung | 208 | 318 | 316 | 53 | 155 | 13 | 195 |

Beim vertrauten Auftragspaar liegen 376 der 384 Unterschiede bei
32 bis 96 Pixeln Abstand. Auch die relative Lage zum übrigen
Desktop kann solche Abstände verändern.

## Was ändert die erste freie Wahl?

Je Zahl sind 20 Vergleiche mit dem Original möglich. In der
letzten Spalte stehen über alle drei Zweige die richtigen und
die umgekehrten Paare der ersten Wahl. Die folgenden drei
freien Fenster bleiben bei dieser Rechnung offen.

| Ablesung | Passend | Umgekehrt | Gemischt | Richtige / umgekehrte Paare |
|---|---:|---:|---:|---:|
| Original | 0 | 0 | 0 | 0 / 0 |
| Nur vertauscht | 0 | 4 | 0 | 0 / 2 |
| Summe | 0 | 0 | 0 | 0 / 0 |
| Differenz | 4 | 4 | 4 | 0 / 0 |
| Horizontal | 0 | 0 | 0 | 0 / 0 |
| Vertikal | 4 | 0 | 0 | 0 / 0 |
| Nah, 4 bis 24 Pixel | 0 | 0 | 0 | 0 / 0 |
| Fern, 32 bis 96 Pixel | 4 | 6 | 0 | 4 / 6 |

Die vier richtigen Paare bei großer Distanz traten im passenden
Zweig bei vertrautem Text und Kindly auf. Im umgekehrten Zweig
waren dieselben vier und die zwei eingerückten Paare vertauscht.
Beim reinen Tausch waren nur die beiden Kindly-Paare umgekehrt.
Die anderen Änderungen unterschieden die Aufträge nicht.
In jeder Tabellenzelle stimmte die Zahl der Wechsel mit der Zahl
der Vorzeichenwechsel an der Vorlagenzelle im zweiten Bild überein.

Die Rechnung hält Impulse und Ankünfte aus dem Kern fest und
berechnet die Motorik ab dem identischen Anfangszustand erneut.
Der Originalweg reproduzierte alle 60 Anfänge. Wir prüften
jede Projektion sowohl am Eingang als auch an den Koeffizienten.
Rechts und unten sowie nah und fern ergaben jeweils den vollen
Strom. Summe und Differenz ergaben zusammen seinen doppelten Wert.
Lean belegt die Identitäten und die Wirkung eines beidseitigen
Tauschs. Über die Wahl entscheiden zusätzlich Abklingen,
Schwellen und Impulszeiten.

Für diese Aufnahmen blieb bei der Symmetrisierung genug
Wirkung für dieselbe, oft falsche Antwort erhalten. Das schließt
eine Wirkung der Richtung in anderen Zuständen nicht aus.
[H158](H158-results.md) untersucht die zeitliche Überlagerung.
