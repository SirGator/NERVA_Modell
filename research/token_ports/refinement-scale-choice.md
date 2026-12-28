# Kalibrierung auf die Spur eines einzelnen Spikes

Bei unveränderter [lokaler Partnerwahl](refinement-partner.md)
verbessert sich die Leistung auf 40 neuen Graphen von 5.523 auf
**6.004 von 7.680 vollständig gelösten Positionen**. Das sind 481
zusätzliche Lösungen mit Gewinn auf 32 Graphen. Die stärkere
Referenz mit vorgegebener Paarung und festem Faktor 1/7 liegt
bei 6.550. Das [Gesamtkriterium](refinement-scale-choice-protocol.md)
ist verfehlt.

## Auswahl auf zehn Graphen

Auf den Graphen 22491 bis 22500 sind höchstens 1.920 vollständige
Positionen und 7.680 richtige Einzelentscheidungen möglich.

| Normierung bei gleicher lokaler Wahl | Vollständig | Einzeln |
|---|---:|---:|
| Regionaler Mittelwert der geschätzten Faktoren | 1.543 | 7.166 |
| Mittlerer Beitrag eines Spikes | 1.511 | 7.108 |
| Effektivwert eines Spikes | 1.554 | 7.183 |
| Unmittelbarer Beitrag eines Spikes | 1.399 | 6.996 |

Beim gewählten Verfahren misst jeder Ausgang während der ersten
64 Paarungen am ausgewählten Nachbarn den größten späteren
Spurzuwachs $m$. Die Lernregel verwendet als Faktor
$\min(1,\sqrt{(1-\exp(-2))/2}/m)$ bei positivem $m$. Der Zähler
ist der Effektivwert der exponentiell abklingenden Spur eines
Spikes bei gleichverteiltem Auftreten im Fenster einer Zeitkonstante.
Das ist eine Modellannahme. Die Synapsen übertragen bei der
späteren Prüfung ihre gewöhnlichen Ströme.

## Bestätigung auf 40 weiteren Graphen

[Getrennte Prüfung](refinement_scale_choice/confirmation) auf
22501 bis 22540. Eine vollständige Position verlangt vier richtige
Antworten an demselben Bild mit vier unterschiedlichen gelernten
Zuordnungen.

| Auswahl und Normierung | 160 | 190 | 235 | 255 | Gesamt / 7.680 | Einzeln / 30.720 |
|---|---:|---:|---:|---:|---:|---:|
| Vorgabe mit 1/7 | 1.641 | 1.642 | 1.642 | 1.625 | 6.550 | 29.230 |
| Lokale Wahl mit 1/7 | 1.482 | 1.484 | 1.482 | 1.481 | 5.929 | 28.436 |
| Eigene Regression | 1.389 | 1.388 | 1.392 | 1.354 | 5.523 | 27.750 |
| Weitergabe der Faktoren an andere Ausgänge | 1.360 | 1.361 | 1.360 | 1.377 | 5.458 | 27.680 |
| Lokale Wahl mit Effektivwert | 1.489 | 1.491 | 1.491 | 1.533 | 6.004 | 28.460 |
| Zeitlich versetzt | 1 | 1 | 1 | 1 | 4 | 1.076 |
| Zufällige neue Quellen | 9 | 9 | 9 | 14 | 41 | 7.600 |
| Neue Erregung gesperrt | 0 | 0 | 0 | 0 | 0 | 0 |
| Neue Hemmung gesperrt | 1.437 | 1.438 | 1.437 | 1.438 | 5.750 | 28.037 |

Die Effektivwertregel gewinnt gegenüber der eigenen Regression,
den zufälligen Quellen, der Verschiebung und der Sperre der
erregenden Kontakte jeweils nach den vereinbarten Kriterien.
Die Hemmung trägt 254 Lösungen bei, mit Vorteil auf 32 Graphen.
Gefordert waren 384. Die absolute Leistung verfehlt 6.144 um
140, und zur Vorgabe fehlen 546 bei höchstens 154 zulässigen.
Gegen dieselbe lokale Wahl mit 1/7 ergeben sich insgesamt 75
zusätzliche Lösungen, bei nur 15 Siegen und vier Gleichständen
auf Graphenebene.

## Wie stark wirkt die Wahl des Nachbarn?

622 von 640 Entscheidungen passen zur anatomischen Vorgabe,
598 von 616 bei mehreren Kandidaten. In 28 Graphen ist jede
Entscheidung richtig. Dort erreichen beide Varianten mit 1/7
identische 4.601 Lösungen, die Effektivwertregel 4.441. Alle
18 Abweichungen liegen auf den zwölf übrigen Graphen. Dort
erreicht die Vorgabe mit 1/7 insgesamt 1.949 Lösungen, die
lokale Wahl mit 1/7 nur 1.328 und mit Effektivwert 1.563.
Das ist eine nachträgliche Aufteilung. Die beiden Gruppen können
auch in anderen Eigenschaften voneinander abweichen.

Die Spitzen der vorgesehenen Quellen liegen hier sämtlich bei
rund 5,154. Damit ist der lokal berechnete Faktor bei korrekter
Wahl praktisch konstant. Ob er sich bei wechselnder Stärke
und Dauer der Eingabeimpulse sinnvoll anpasst, bleibt offen.

## Reproduktion

~~~sh
python3 -B research/token_ports/refinement_scale_choice.py
python3 -B research/token_ports/refinement_scale_choice.py --run /tmp/new-choice --jobs 6
~~~

Die [Prüfung](refinement_scale_choice.py) bestimmt die Auswahl aus
der [Entwicklungsmenge](refinement_scale_choice/development)
erneut, berechnet jeden verwendeten Faktor nach und kontrolliert
die Gleichheit von Kontakten und Gewichten bei übereinstimmenden
Zuordnungen mit 1/7. Die summierten Prozesslaufzeiten betragen
488,33 s für die Auswahl und 1.891,70 s für die Bestätigung,
maximal 21.936 bzw. 46.252 KiB RSS je Prozess.
