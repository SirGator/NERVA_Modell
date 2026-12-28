# Stärke der neu gebildeten Pfade pro Ausgang

Auf den zehn bisherigen [Entwicklungsgraphen](refinement-current.md)
liegen bei unverändertem Grundstrom die Summen neu gebildeter Gewichte
je Ausgang nach der Übung zwischen 0,434 und 1,500. Der Median ist
0,840. Kann eine lokale Normierung die stille oder falsche Antwort
reduzieren, ohne das erlaubte Gewicht zu erhöhen?

Nach 64 Paaren und 16 weiteren Zyklen mit zentrierter Anpassung
wie bisher, ohne Stromänderung, normieren wir einmalig die neu
gebildeten Kontakte zu den vier Ausgängen. Jede Zelle bestimmt
einen Faktor aus ihren eigenen eingehenden Gewichten. Das Verhältnis
der einzelnen Beträge einschließlich der Hemmung bleibt gleich.
Für die Summen E und I der positiven Beträge je Polarität vergleichen
wir drei Bezugsgrößen und jeweils fünf Ziele T.

| Größe S | Ziele |
|---|---|
| E + I | 0,8 / 1,0 / 1,2 / 1,4 / 1,5 |
| E | 0,7 / 0,85 / 1,0 / 1,15 / 1,3 |
| E − I | 0,65 / 0,8 / 0,95 / 1,1 / 1,25 |

    Faktor = min(T / S, 1,5 / (E + I), 0,25 / größtes Gewicht)

Bei S ≤ 0 bleibt der Faktor eins. Leere und stumme Eingänge bleiben
leer oder stumm. Die Regel benutzt keine Bilder oder Symbolfolge.
Die vier Eingänge, alle alten Kontakte und laufende Impulse behalten
ihre Stärke. Die ursprüngliche Bedingung erhält Faktor eins.

## Vorab festgelegte Auswertung

Umgekehrte Reihenfolge in allen drei Phasen. Entwicklung auf 15341
bis 15350. Auswahl nach Punkten, vollständigen Bildern, Einzeltreffern,
dann der Reihenfolge in der Tabelle. Für die Bestätigung auf 15351 bis
15370 gelten wieder 672 von 960 vollständigen Bildern und mindestens
240 mehr als bei ausbleibender Bildung, zufälligen Quellen gleicher
Polarität und unabhängiger Benennung. Gegen die ursprüngliche Bedingung
fordern wir 96 zusätzliche Punkte, 14 von 20 siegreichen Starts und
mindestens gleich viele Einzeltreffer. Zusätzlich messen wir die Sperre
der neuen E- und I-Kontakte.

Eine weitere Kontrolle sucht pro gelerntem Netz einen einzigen
gemeinsamen Faktor für alle vier Ausgänge, der mit den gleichen
Obergrenzen die gleiche Gesamtstärke über die vier Zellen erreicht.
Für einen spezifischen Vorteil der lokalen Verteilung verlangen wir
48 Punkte mehr und Siege auf mindestens 14 Graphen. Diese Kontrolle
nutzt Informationen aller vier Ausgänge und dient nur dem Vergleich.
Wir protokollieren alle Gewichte vor und nach der Anpassung sowie
Spikes, Stille und zusätzliche aktive Ausgänge.
