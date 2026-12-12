# H123 · Bei schwachem Eingang mehr, bei starkem weniger Impulse

**Die eingebaute lokale Homöostase verringert die motorische
Stille bei denselben Eingängen aus dem Mischarm.** Von 72 Fenstern
außerhalb der Bildschirmwechsel blieben ohne Regelung 63 still.
Mit der Standardrate waren es ebenfalls 63, mit Rate 0,1 noch
34 und mit Rate 1 noch 22. Am stärkeren Helligkeitseingang sank
die Impulszahl bei denselben beiden schnelleren Raten.

[Vorabplan](H123.md) · [Native Motorrechnung](../examples/terminal_regulation.rs) ·
[Auswertung](route_regulation.py) · [Folgeversuch im Gast](H124.md)

### Was wurde tatsächlich nachgerechnet?

Für jeden der 29 Motoren nahmen wir den gespeicherten Zustand vor
dem jeweiligen Versuch und alle tatsächlichen Ankünfte des Kerns.
Die abgeschaltete Regelung reproduzierte in allen 1.080 Fenstern
die Impulse aller Motorzellen zu jedem der 34.560 Zeitpunkte,
sämtliche Ausleseentscheidungen und die Motorzustände an allen
30 Speicherpunkten. Die Prüfung umfasst die 14 kurzen Fortsetzungen
von H106 und jeweils vier Trainingsverläufe von H114 und H120 mit
je zwei Speicherpunkten. Die interne Uhr der aktiven Vergleichsläufe
beginnt bei der Freigabe der Regelung nach den 48 früheren Takten.

Die aktuelle lokale Feuerschätzung jeder Zelle und ihre eigene
Eingangsstärke bestimmen, wie sich ihr Strom verändert. Nach jeweils
100 ms führt die native Regel einen Wartungsschritt aus. Es gibt
weder eine Auswahl bevorzugter Motoren noch einen Erfolgseingang.
Die zugehörige [Lean-Prüfung](https://github.com/SirGator/NERVA_Math/blob/738c0bd46e42e54882bb7bbca9257b5e3fc847d6/research/validation/CheckTerminalRegulation.lean)
begrenzt im idealisierten Modell das Gleichgewicht auf höchstens
0,5 bei Schwelle 1. Ohne weitere Impulse bleibt ein zuvor
unterschwelliges Potential unterschwellig. Für die erste Sekunde
beträgt bei identischen Eingangsimpulsen und gemeinsamen Resets die
zusätzliche positive Verschiebung höchstens 0,0001, 0,01 bzw. 0,1.
Ein großer Feuerüberschuss kann den Strom stärker senken.

### Acht Übungsdurchgänge bei einer Million Kernzellen

Je 72 freie Fenster außerhalb der acht unmittelbaren Wiederherstellungen
in H114. Die drei Zahlen pro Feld sind **stille Fenster / Impulszahl
der 29 Motoren zusammen / Zahl verschiedener gewählter Tasten**.

| Eingang | Aus | Rate 0,001 | Rate 0,1 | Rate 1 |
|---|---:|---:|---:|---:|
| light | 0 / 16.663 / 25 | 0 / 16.372 / 25 | 0 / 5.744 / 28 | 0 / 3.198 / 28 |
| dim | 66 / 6 / 5 | 66 / 6 / 5 | 14 / 1.269 / 24 | 0 / 3.118 / 29 |
| mixed | 63 / 17 / 8 | 63 / 18 / 8 | 34 / 174 / 20 | 22 / 928 / 22 |
| frozen | 63 / 17 / 8 | 63 / 18 / 8 | 34 / 172 / 19 | 20 / 945 / 22 |

Alle drei plastischen H120-Gruppen reproduzierten in diesen
Kennzahlen die mixed-Zeile. Die H120-Kontrolle mit festen
Gewichten reproduzierte die frozen-Zeile. In H120 stammen die
Ankünfte aus einer veränderten Verschaltung mit gleicher Tastenfolge.
Die Übereinstimmung ist keine Replikation mit neuen Startwerten.

Im Mischarm entfielen direkt nach den acht Wiederherstellungen
ohne Regelung 927 Motorimpulse auf acht Fenster. Mit Rate 0,001
waren es 927, mit 0,1 waren es 1.171 und mit 1 waren es 1.140.
Die Zahl der Impulse bei den übrigen 72 Fenstern nahm stärker zu.
Der mittlere Endstrom im Mischarm betrug bei den drei Raten rund
0,10, 6,17 und 8,10. Die Begrenzung auf ±25 griff dort nie.
Bei voller Helligkeit und Rate 1 gab es 21 Zellwartungen am
unteren Rand. Bei festem Eingang ist die Änderung der Impulszahl
also von der örtlichen Vorgeschichte abhängig.

### Kurzzeitkontrolle aus dem früheren Größenvergleich

Pro Größe wurden für zwei Aufgaben je vier Fenster aus [H106](H106-results.md)
nachgerechnet. Hier gelangte eine andere, gröbere Helligkeitssensorik
ins Netz. Die Tabelle zählt abweichende Entscheidungen unter
fortgesetzt vorgegebenen Originalankünften von acht insgesamt.

| Kernzellen | Rate 0,001 | Rate 0,1 | Rate 1 |
|---:|---:|---:|---:|
| 100.000 | 0 | 4 | 4 |
| 1 Mio. | 0 | 5 | 6 |
| 5 Mio. | 0 | 4 | 7 |
| 10 Mio. | 0 | 0 | 5 |
| 25 Mio. | 1 | 2 | 2 |
| 50 Mio. | 0 | 2 | 7 |
| 100 Mio. | 0 | 5 | 7 |

Bei 100 Millionen Kernzellen kamen ursprünglich 1.527 Motorimpulse
zustande. Bei den drei Raten waren es 1.527, 1.458 und 1.003.
Die aktive Rechnung betraf hier nur die Motorzellen. Der große Kern
wurde nicht erneut simuliert. Ab der ersten abweichenden Entscheidung
sind die verwendeten Folgeeingänge nicht als eine Erfahrung des
geänderten Netzes interpretierbar. Der Vergleich liefert keine
Aussage über richtiges Tippen, Lernen oder eine Intelligenzschwelle.

### Wiederholung

I enthält die überprüften Aufnahmen aller drei Studien. Der
Auswerter liest auch die großen Zustandsdateien als Datenstrom
zur Integritätskontrolle und lädt nur das begrenzte Kopfstück.
EXE verweist auf das gebaute Programm, L ist ein neuer privater
Ordner. Alle drei Rust-Prüfungen bestanden.

```bash
umask 077
cargo test --locked --offline --release --example terminal_regulation
cargo build --locked --offline --release --example terminal_regulation
for name in H106 H114 H120
do
  python3 -B -m intrinsic.route_regulation "$I/$name" "$EXE" "$L/$name"
done
```
