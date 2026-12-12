# H105 · Warum gewinnen manche Tasten so oft?

[Versuchsplan](H105.md) · [Offline-Auswertung](terminal_bias.py) ·
[Tastenzuordnung](../examples/hundred/terminal.rs) ·
[Kern und visuelle Eingänge](../examples/hundred.rs) ·
[Gewichtsverlauf](H105-weights.md)

**Die fünf Tasten mit dem stärksten geschätzten visuellen Eingang auf
dem Startbild waren F, E, J, Z und X.** Auf diese fünf entfielen
314 der 428 gesendeten Trainingstasten und 117 der 128 Testtasten.
Die drei Motoren für P, W und D feuerten im Training zusammen
7 130-mal, gewannen jedoch in keinem der 432 eigenen Fenster.
Auch in den Tests blieb ihre Gewinnzahl null.

## Messfrage und festgelegte Referenz

Die fehlenden Gewinne für P, W und D waren vor dieser Nachauswertung
bekannt. Vor dem Vergleich der 29 Ports wurden das erste echte
Trainingsbild, die folgende Formel und Spearmans Rangkorrelation
festgelegt. Es gibt keine Schätzung von Parametern aus den Gewinnen,
keine Anpassung einzelner Tasten und keinen weiteren Modelllauf.

Für jede Taste bezieht der Motor seine Impulse von 256 verschiedenen
erregenden Kernzellen, je 32 aus jeder der acht Regionen. Die
Quellgruppen der Tasten überlappen sich nicht. Jede Kernzelle sieht
genau einen der 256 Rezeptoren. Bei Seed 71 verteilen sich die 256
Quellen einer Taste je nach Port auf 147 bis 173 verschiedene
Rezeptoren. Dieselbe Rezeptorzelle kann also mehrere Quellen versorgen.

Das erste Sensorbild ist das aufgenommene RGB-Vollbild, dessen
Farbwerte vor der Messung ganzzahlig durch fünf geteilt wurden.
Die [Helligkeitskodierung](../../nerva-qemu/src/vision_encoder.rs)
bildet 16 × 16 Felder von je 80 × 50 Pixeln. Sie mittelt pro Feld
`(0.2126 R + 0.7152 G + 0.0722 B) / 255` in Rasterreihenfolge und
multipliziert mit 120 Hz. Für jede Quellzelle liefert die H103-Funktion
`code(i, 71)` mit den unteren acht Bits den Kanal und den nächsten
16 Bits den Faktor `g = 0.65 + bits × (0.7 / 65536)`.

Für jede Taste summieren wir über ihre 256 Quellen die Produkte
`0.010 s × Rate in Hz × g`. Der Wert **E** ist die ideale mittlere
direkte visuelle Eingangssumme pro 10-ms-Takt vor der Refraktärzeit
der Sensorneuronen. Er beschreibt die Poisson-Raten eines stehenden
Bildes. Die beobachteten **Ankünfte** sind dagegen die tatsächlichen
Impulse der 256 Kernzellen am jeweiligen Motor. Dazwischen wirken
Sensorzustand, Schwellen, feste Verstärkungen, rekurrente Erregung
und Hemmung, Handlungskopien und gegebenenfalls Plastizität.
E und Ankunftszahl haben unterschiedliche Einheiten.

## Vergleich je Arm

Die Auswertung berücksichtigt alle eigenen Fenster einschließlich
Stille. Die 144 Fenster externer Vorführungen zählen nicht mit.
Jede Korrelation vergleicht die 29 Tasten. Gleichstände erhalten den
mittleren Rang. Die drei mittleren Ergebnisspalten beziehen sich auf
E und die gemessenen mittleren Ankünfte pro Takt, die Gesamtzahl der
Motorimpulse bzw. die Zahl gewonnener Fenster. Die letzte Spalte
ersetzt das Startbild durch die tatsächlich aufgenommene Ansicht vor
Eingabe des Auftrags. Fenster, Desktop und Terminal bleiben sichtbar.

| Phase | Arm | Fenster | Still | ρ Ankünfte | ρ Impulse | ρ Gewinne | ρ Ankünfte ohne Auftrag |
|---|---|---:|---:|---:|---:|---:|---:|
| Training | free | 192 | 2 | 0,951 | 0,946 | 0,829 | 0,952 |
| Training | watch | 120 | 1 | 0,953 | 0,953 | 0,831 | 0,955 |
| Training | fixed | 120 | 1 | 0,947 | 0,951 | 0,824 | 0,950 |
| Training | gesamt | 432 | 4 | 0,951 | 0,953 | 0,842 | 0,953 |
| Tests | base | 32 | 0 | 0,937 | 0,904 | 0,636 | 0,934 |
| Tests | free | 32 | 0 | 0,942 | 0,937 | 0,663 | 0,944 |
| Tests | watch | 32 | 0 | 0,939 | 0,923 | 0,660 | 0,941 |
| Tests | fixed | 32 | 0 | 0,935 | 0,919 | 0,614 | 0,937 |
| Tests | gesamt | 128 | 0 | 0,948 | 0,924 | 0,756 | 0,950 |

Das Startbild und die Ansicht ohne Auftrag unterscheiden sich in
18 der 256 Raten. Die Beziehungen zu den Ankunftszahlen sind fast
gleich stark. Als weitere beschreibende Vergleiche erreichen die
ungewichteten Ratensummen über alle Trainings- bzw. Testfenster
ρ = 0,746 bzw. 0,746. Für die Summe der Verstärkungsfaktoren
allein sind es 0,494 bzw. 0,461.

## Messwerte aller Tasten

Die Reihenfolge folgt allein dem Referenzwert E. Für Training und
Tests sind die Ankünfte je Takt sowie die Gesamtzahlen von
Motorimpulsen und Gewinnen über alle Arme angegeben.

| Rang | Taste | E | Training Ankünfte | Impulse | Gewinne | Tests Ankünfte | Impulse | Gewinne |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | f | 39,612 | 25,482 | 3323 | 71 | 25,996 | 1038 | 16 |
| 2 | e | 39,176 | 25,542 | 3302 | 62 | 26,021 | 1027 | 28 |
| 3 | j | 38,899 | 25,496 | 3298 | 57 | 25,821 | 1020 | 19 |
| 4 | z | 38,841 | 25,347 | 3225 | 42 | 25,950 | 1004 | 31 |
| 5 | x | 38,698 | 25,649 | 3369 | 82 | 25,692 | 1010 | 23 |
| 6 | r | 37,988 | 24,386 | 2968 | 14 | 24,712 | 898 | 1 |
| 7 | s | 37,961 | 24,678 | 3065 | 26 | 24,729 | 906 | 1 |
| 8 | k | 37,817 | 24,568 | 3006 | 17 | 24,355 | 870 | 0 |
| 9 | u | 37,799 | 23,982 | 2834 | 6 | 24,717 | 895 | 0 |
| 10 | ret | 37,682 | 24,730 | 3076 | 24 | 24,899 | 923 | 4 |
| 11 | q | 37,460 | 23,952 | 2828 | 2 | 24,184 | 850 | 1 |
| 12 | b | 36,926 | 23,150 | 2554 | 0 | 23,769 | 794 | 0 |
| 13 | a | 36,828 | 23,799 | 2752 | 0 | 23,896 | 831 | 2 |
| 14 | v | 36,753 | 23,598 | 2696 | 4 | 24,083 | 844 | 0 |
| 15 | spc | 36,690 | 23,362 | 2623 | 2 | 23,696 | 813 | 0 |
| 16 | p | 36,684 | 23,386 | 2643 | 0 | 24,082 | 829 | 0 |
| 17 | l | 36,569 | 24,362 | 2935 | 13 | 24,671 | 911 | 2 |
| 18 | d | 36,440 | 23,005 | 2503 | 0 | 23,521 | 780 | 0 |
| 19 | backspace | 36,345 | 23,880 | 2815 | 5 | 24,097 | 865 | 0 |
| 20 | n | 35,990 | 22,873 | 2438 | 0 | 23,265 | 752 | 0 |
| 21 | y | 35,964 | 22,644 | 2375 | 0 | 23,020 | 749 | 0 |
| 22 | h | 35,840 | 22,614 | 2355 | 0 | 23,119 | 745 | 0 |
| 23 | o | 35,528 | 22,466 | 2319 | 0 | 22,639 | 705 | 0 |
| 24 | t | 35,052 | 22,719 | 2408 | 1 | 23,443 | 795 | 0 |
| 25 | i | 35,034 | 22,322 | 2302 | 0 | 22,781 | 700 | 0 |
| 26 | g | 34,940 | 22,345 | 2301 | 0 | 22,496 | 700 | 0 |
| 27 | c | 34,501 | 22,145 | 2204 | 0 | 22,827 | 708 | 0 |
| 28 | m | 34,243 | 22,026 | 2148 | 0 | 22,452 | 683 | 0 |
| 29 | w | 33,473 | 21,469 | 1984 | 0 | 21,990 | 644 | 0 |

## Was der Zusammenhang offenlässt

W hat den niedrigsten Referenzwert. P und D liegen auf den Plätzen 16
und 18. Dazwischen liegt L mit 13 Trainingsgewinnen. Die Rangfolge
erfasst eine ausgeprägte Asymmetrie, legt aber die einzelne Ausgabe
nicht fest. Der Decoder vergleicht pro Fenster zuerst die
Motorimpulszahlen, dann den frühesten Impuls und schließlich die
Summe der Ankünfte. Stille und verbleibende Gleichstände ergeben keine
Taste. Der Mittelwert einer Taste enthält diese Konkurrenz nicht.

Alle Arme teilen die Quellzuordnung und denselben Seed. Die Bilder
ändern sich während der Versuche, die hier verwendete Referenz bleibt
fest. A und D übernehmen zudem ihren Motorzustand aus H103, während
die übrigen Motoren beim Ausbau neu angelegt wurden. Die Messung
trennt Einflüsse der Bildverteilung, des Netzverlaufs und der
Quellenauswahl nicht kausal. Sie belegt weder eine Unmöglichkeit,
P, W oder D zu tippen, noch einen Lernerfolg oder eine Verbesserung
durch eine andere Tastenzuordnung.

## Reproduktion

Aus `NERVA_Modell/research` mit dem abgeschlossenen privaten
H105-Archiv `H` und dem lokalen Ausgabeverzeichnis `D` genügt die
folgende Auswertung.

```bash
python3 -B -m intrinsic.terminal_bias "$H" > "$D/bias.json"
```

Der Auswerter prüft die Quellidentität, die Journalprüfsummen, beide
Referenzbilder, Fensterrollen, Taktfolge, Motorzählungen und den
Decoder. Die JSON-Datei führt alle Messwerte in der Reihenfolge
`ports`, getrennt nach Arm und Phase. Der SHA-256-Schlüssel des
verwendeten Sensorbilds lautet
`d1ed18e3839396b38b148cbab97987a660d9756e10a6765e5ecd7da05105f14d`.
Bilder und Einzelprotokolle bleiben lokal.
