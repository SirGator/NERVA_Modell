# Wann die Reihenfolge der Bilder wirkt

Der größte mittlere Effekt der [gekreuzten Reihenfolgen](refinement-order-protocol.md)
tritt in der ersten Lernphase auf. Die umgekehrte Reihenfolge kostet
dort 2,85 von 48 vollständig benannten Bildern pro Graph. Bei der
späteren lokalen Gewichtsanpassung sind es 0,33 und beim Test 0,40.
Die Streuung zwischen den Graphen bleibt groß. Bei 3.390 von 5.421
einzelnen Fehlentscheidungen blieb die richtige Ausgabezelle während
des Bildes stumm.

## Vollständiger Vergleich

0 bedeutet ursprüngliche Folge, 1 die umgekehrte. Jede Zeile umfasst
alle 30 Netzstarts des [vorherigen Versuchs](refinement.md), dieselben
48 Bilder je Graph und vier getrennt gelernte Benennungen. Die beiden
letzten Spalten trennen die ursprünglichen Gruppen.

| Bildung | Anpassung | Test | Vollständig / 1.440 | Einzelne / 5.760 | Erste 10 / 480 | Weitere 20 / 960 |
|---|---|---|---:|---:|---:|---:|
| 0 | 0 | 0 | 1.013 | 5.152 | 388 | 625 |
| 0 | 0 | 1 | 998 | 5.125 | 374 | 624 |
| 0 | 1 | 0 | 1.021 | 5.194 | 386 | 635 |
| 0 | 1 | 1 | 1.000 | 5.129 | 376 | 624 |
| 1 | 0 | 0 | 936 | 5.041 | 359 | 577 |
| 1 | 0 | 1 | 934 | 5.032 | 360 | 574 |
| 1 | 1 | 0 | 915 | 5.007 | 338 | 577 |
| 1 | 1 | 1 | 905 | 4.979 | 344 | 561 |

Die ersten zehn Graphen erreichen über die acht Einstellungen
gemittelt 36,56 vollständige Bilder, die weiteren zwanzig 29,98.
Damit erklären sowohl die Zusammensetzung der Gruppen als auch die
Reihenfolge einen Teil des bisherigen Unterschieds. Für die spätere
Anpassung gewinnt die umgekehrte Folge auf 15 Graphen, bei zwei
herrscht Gleichstand und 13 verlieren. Ein durchgängig schädlicher
Effekt lässt sich dort nicht erkennen.

## Zellantworten

Bei Startwert 15297 liegt die Zahl vollständiger Bilder im Mittel bei
0,375, bei 15300 bei 44,25. Je Ausgabezelle gab es 384 Gelegenheiten
zur richtigen Antwort über die acht Bedingungen. Im schwächsten Netz
blieben die vier jeweils benötigten Zellen in 211, 21, 291 und 342
Fällen stumm. Im stärksten waren es 8, 9, 8 und 5. Die Beobachtung
motiviert eine Prüfung lokaler Erregbarkeit. Ein fehlender Spike
allein trennt schwache Ansteuerung, Hemmung und Refraktärzustand
noch nicht.

## Reproduktion

Die [Protokolle](refinement_order) reproduzieren alle 5.760 früheren
Testbeobachtungen der jeweils ursprünglichen Einstellung einschließlich
Zeitpunkten, Spuren und Spikezahlen exakt. Die Auswertung zählt die
30 Graphen als Wiederholungen. Die acht Bedingungen pro Graph sind
gepaart. Für die 30 Prozesse wurden summiert 633,66 s Laufzeit und
maximal 16.952 KiB RSS je Prozess gemessen.

~~~sh
python3 -B research/token_ports/refinement_order.py
python3 -B research/token_ports/refinement_order.py --run /tmp/new-order --jobs 4
~~~
