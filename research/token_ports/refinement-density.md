# Die Bildleistung folgt überwiegend den entstandenen Kontakten

Bei ungerichteter Anregung der inneren Zellen mit Dichte 1/32
gelingen auf 40 neuen Graphen **6.070 von 7.680 Bildpositionen**.
Die bisherige Dichte 1/8 erzielt 5.005. Der Unterschied von 1.065
verteilt sich auf 23 Siege, fünf Gleichstände und zwölf Niederlagen.
Damit verfehlt er die geforderten 26 Siege. Auch die
[Hauptkriterien](refinement-density-protocol.md) werden verfehlt.
Es fehlen 74 vollständige Lösungen bis 6.144, und die Lücke zur
vorgegebenen Verbindung beträgt 372 bei höchstens 154 erlaubten.

## Tausch nach der Erkundung

Die [Wiederholung](refinement-transfer.md) umfasst die Graphen
22741 bis 22780. Die 128 Erkundungen auf schwarzem Bild enden
für beide Dichten nach 12,8 s. Die Pulse bei 1/32 sind stets
eine Teilmenge der Pulse bei 1/8, ohne direkte Anregung der
acht Ports. Jede eindeutig ausgegebene Zeichenaktivität wird
erst im zweiten Fenster über den zugehörigen Eingangsport
zurückgemeldet. Wir übernehmen die vorgeschlagenen neuen
Verbindungen einschließlich ihrer aus Korrelation berechneten
Stärken wahlweise in den einen oder den anderen Zustand des
gleichen Startgraphen. Erst danach beginnen die 320 Bildpaare.

| Zustand nach der Erkundung | Kontakte von 1/32 | Kontakte von 1/8 |
|---|---:|---:|
| 1/32 | 6.070 | 4.994 |
| 1/8 | 6.098 | 5.005 |

Die mittlere Differenz zugunsten der Kontakte aus 1/32 beträgt
1.084,5 Lösungen, die zugunsten des übrigen Zustands aus 1/32
beträgt −19,5. Beide addieren sich zum beobachteten Unterschied.
Die Differenz der Zeileneffekte ist −17. Die Kontaktwahl
einschließlich Stärke gewinnt auf 23 Graphen, der Zustand auf
sieben. Die Schwelle für einen gesicherten Vorteil erreicht
keiner dieser Vergleiche.

## Wie entstehen die Unterschiede?

Unter 374 bis 408 möglichen Quellen kommen bei 1/32 aus 1.616
eindeutigen Ausgaben 159 richtige und eine falsche Verbindung
zustande. Bei 1/8 entstehen aus 4.016 Ausgaben 157 richtige und
drei falsche. Die Korrelation ergibt 154 bzw. 104 richtige
Stärken ab 0,25. Die lokale visuelle Regel findet nach den
ersten 64 Bildpaaren bei 1/32 in 630 von 640 Fällen den richtigen
Partner, bei 1/8 in 598. Bei fester Stärke von 0,35 bleibt für
die dünnere Dichte ein Abstand von 160 Positionen zur vollständig
vorgegebenen Zuordnung. Dieser Unterschied entsteht in einem
einzigen Graphen. Auf den übrigen 39 sind Gewichte, Antworten
und Entscheidungen gleich.

| Variante | Einzeln / 30.720 | Vollständig / 7.680 |
|---|---:|---:|
| 1/32 Korrelation | 28.656 | 6.070 |
| 1/8 Korrelation | 27.311 | 5.005 |
| 1/32 konstante Stärke | 28.843 | 6.282 |
| 1/8 konstante Stärke | 28.652 | 6.084 |
| 1/32 Steigung | 5.733 | 0 |
| 1/32 vorgegebene Kontakte | 29.140 | 6.442 |
| 1/32 ohne Kontakte | 79 | 0 |
| 1/32 entkoppelte Rückmeldung | 1.117 | 0 |
| 1/32 verschobene Rückmeldung | 85 | 0 |
| 1/32 zufällige visuelle Quellen | 9.439 | 145 |
| 1/32 neue visuelle E-Kontakte gesperrt | 0 | 0 |
| 1/32 neue visuelle I-Kontakte gesperrt | 28.091 | 5.692 |

Bei der erwarteten Gegendrehung der verschobenen Rückmeldung
ergeben sich 6.366 vollständige Lösungen mit 39 Siegen über die
unverschobene Wertung. Die Sperre der neuen hemmenden Bildkontakte
kostet auf 35 Graphen insgesamt 378 Lösungen. Das sind sechs
weniger als vorab gefordert. Bei gleichbleibender Korrelation
können sich verbleibende Auswahlfehler und zu schwache richtige
Kontakte überlagern. Längere Erkundung mit unveränderter
Kontaktstärke ist ein möglicher separater Test.

## Reproduktion

~~~sh
python3 -B research/token_ports/refinement_transfer.py --density
python3 -B research/token_ports/refinement_transfer.py --density --run /tmp/new-density --jobs 6
~~~

Die [Messreihen](refinement_density) wurden mit sechs parallelen
Simulationen erzeugt, summiert 3.156,89 s Laufzeit über alle 40
Graphen bei maximal 23.548 KiB RSS pro Prozess. Die Auswertung des
ursprünglichen Versuchs ist nach der Erweiterung unverändert.
