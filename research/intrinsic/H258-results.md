# H258 · Eine zweite Taste trotz aktiver Hemmung

[Plan](H258.md) · [Nachlauf](https://github.com/SirGator/NERVA_Modell/blob/00860ebbd598abae1004e62ef40fcaca0313937e/research/intrinsic/edge_control.py) · [Tests](test_edge_control.py) · [Gastversuch](H257-results.md)

**Bei acht Antworten war gleichzeitig ein Ruhekontakt und ein
Buchstabenkontakt aktiv.** Mit der räumlichen Suche feuerte genau
eine Motorzelle. Bei der Gegenrechnung am festen Ort blieben alle
29 Motorzellen still. Die Hemmung war in beiden Fällen in sämtlichen
32 Takten aktiv. In den vier weiteren Versuchen lag keine Hemmung
an. Hier änderte die Suche, welche Taste sich durchsetzte.

## Gemeinsamer Verlauf

Wir starteten das ursprüngliche Programm H252/joined zwölfmal vom
selben H248-Lernstand wie der [Beobachter H254](H254-results.md)
im Gast. Es erhielt nur die damaligen Sensorbilder und Kopien der
eigenen Tasten. Die ersten zehn Fenster jeder Folge stimmen in
sämtlichen gemeinsamen Netzmessungen überein. Ausgenommen sind
nur die Laufzeiten und die neue Protokollierung der Versätze.
Dazu gehört auch die erste Antwort auf die Frage in Fenster 9.

Im nächsten Fenster 10 sehen beide Varianten dieselbe erste
Eingabe. Hier ändern sich erstmals Vorschlag, Relais, Motorimpuls
und Tastenausgabe. An jeder Motorzelle stimmen die Ankünfte aus
dem Kern in jedem Takt überein. In allen zwölf Fällen ändert sich
nur die Impulsfolge der jeweils zusätzlich erregten Zelle. Die
Gegenrechnung endet bei dieser Wahl nach insgesamt 132 Fenstern.

## Acht Fälle mit zwei aktiven Vorlagen

Die fünfte Stelle im ersten Ordner lautet x oder y. Eine
Ruhevorlage passt in allen drei Bildgruppen am ursprünglichen
Ort. Für eine zweite Vorlage passt die Gruppe aus 409 wechselnden
Stellen genau zehn Pixel weiter rechts. Sie umfasst Stellen des
ersten Ordners und der Eingabezeile. Die beiden übrigen Gruppen
liegen unverändert. Wir haben die gemeldeten Vorlagen mit ihren
bestätigten Ausgangskontakten im gespeicherten Zustand abgeglichen.
Die feststehende Auslese findet nur die Ruhevorlage.

Die Tabelle zeigt Fenster 10. Nummern und Takte beginnen bei null.
Die Kernankünfte beziehen sich auf die Motorzelle der zweiten
Gasttaste. Die Spalte „Vorlagen“ nennt die Indizes der Ruhevorlage
bei null und der Buchstabenvorlage bei +10. Die Gegenrechnung
ergab in jeder Zeile eine Pause.

| Nr. | Erste Taste | Zweite Gasttaste | Vorlagen Ruhe / Taste | Kernankünfte gesamt an dieser Zelle | Davon in Takt 8 |
|---:|:---:|:---:|---:|---:|---:|
| 0 | y | y | 11 / 10 | 449 | 26 |
| 1 | x | x | 9 / 8 | 494 | 20 |
| 2 | x | y | 9 / 14 | 451 | 25 |
| 3 | y | y | 11 / 12 | 449 | 26 |
| 4 | y | y | 5 / 4 | 450 | 26 |
| 5 | x | x | 7 / 6 | 494 | 20 |
| 6 | x | x | 7 / 0 | 494 | 20 |
| 7 | y | x | 5 / 2 | 490 | 20 |

Im Gast erhielt die genannte Zelle in den Takten 1 bis 8 je
einen zusätzlichen Relaisimpuls. In Takt 8 erzeugte sie den
einzigen Motorimpuls des gesamten Fensters. Sechsmal wiederholte
sich die Taste. In den Fällen 2 und 7 folgte der passende
Buchstabe auf einen falschen, ohne diesen zu entfernen.

Die [Motorintegration](quiet_build.py) gewichtet eine Ankunft
aus dem Kern mit 0,01875 und den zusätzlichen Relaisimpuls
mit 0,65. Die aktive Hemmung trägt in jedem Takt −0,65 bei.
Sie sperrt die Taste daher nicht grundsätzlich. Der Vergleich
prüft die ganze Folge der acht zusätzlichen Eingänge. Er lässt
offen, ob der letzte Eingang für sich allein genügt hätte.

## Vier Fälle ohne Ruhevorlage

Mit a an fünfter Stelle verfehlen beide Varianten schon die
erste Antwort. Im folgenden Bild passt nur bei +10 eine
Buchstabenvorlage. Die erste motorische Abweichung liegt in Takt 1.
Die letzten beiden Spalten geben alle Impulse der Motorzelle
der zweiten Gasttaste an. Bei fester Lage gewinnt jeweils eine
andere Zelle. Die Gesamtzahlen beziehen sich auf alle 29 Zellen.

| Nr. | Erste Taste | Zweite Taste Gast / fest | Motorimpulse Gast / fest | Takte der Gastzelle im Gast | Takte derselben Zelle am festen Ort |
|---:|:---:|:---:|:---:|---|---|
| 8 | h | y / q | 47 / 42 | 1, 2, 4, 6, 7, 8 | 8 |
| 9 | c | x / u | 42 / 38 | 1, 2, 4, 6, 7, 8 | 7, 14 |
| 10 | c | y / u | 43 / 38 | 1, 2, 4, 6, 7, 8 | 8 |
| 11 | h | x / q | 47 / 42 | 1, 2, 4, 6, 7, 8, 15 | 7, 14 |

## Grenzen und Wiederholung

Im Gast war der zweite Buchstabe zwölfmal passend. Der erste
blieb jedes Mal stehen. Keine der zwölf Doppelaufgaben war gelöst.
Aus der rechnerischen Pause folgt keine vollständige Lösung am
festen Ort. Die folgenden Sensorbilder hätten dann eine andere
Vorgeschichte. Die Untersuchung entstand nach den ersten
Beobachtungen des Doppelanschlags.

[Lean zur Bindung von Bildstellen](https://github.com/SirGator/NERVA_Math/blob/fb596cdfb5303f27ac114f473079fe54a90aea94/research/validation/CheckDisplacementBound.lean)
begründet die Bedingung eines gemeinsamen Versatzes.
[Lean zum Vergleich bis zur ersten Abweichung](https://github.com/SirGator/NERVA_Math/blob/441d69f88939380784eeeb7f53f67e37ff556604/research/validation/CheckGatedTransfer.lean)
beschreibt den gleichlaufenden deterministischen Fall.
Die konkreten Impulszeiten stammen aus der Messung.

Ab research mit den privaten Archiven H248, H252, H254 und H257,
einem freien Ziel H258 und einer Kontrollgruppe mit höchstens
8 GiB ohne Swap. Alle fünf neuen Tests und die sieben Tests
des gemeinsamen [Präfixvergleichs](shift_control.py) bestanden.

```sh
export OPENBLAS_NUM_THREADS=1
python -B -m unittest intrinsic.test_edge_control intrinsic.test_shift_control
python -B -m intrinsic.edge_control "$INTR"
```

| Privater Nachweis | SHA-256 |
|---|---|
| Prüfung H257 | `4ba05a6e3ba3fe837e7319141419c9bb3d6d6b9b188617f89939dcf1606e9023` |
| H258/results.json | `6ad6e2b595cb0c7baefabb9a64e83df3f30330f7b7017bd1d1fab9d6f494508c` |
