# Wer liefert der Zelle ihr lokales Vergleichssignal?

Die vorhandene Paarungsregel findet den anatomisch vorgesehenen
Nachbarn in **632 von 640 Entscheidungen**. Dennoch verfehlt das
Verfahren das [vorab festgelegte Ziel](refinement-partner-protocol.md).
Mit eigener Wahl und eigener Stärke gelingen 5.480 vollständige
Lösungen. Die Referenz erreicht 6.414. Der größte gemessene Verlust
entsteht schon bei der Schätzung der Stärke am richtigen Nachbarn.

## Kontrolle der Auswahl

Jede der vier Ausgangszellen hat im Verarbeitungsnetz einen bis
acht direkt verbundenen erregenden Vorgänger. Insgesamt gibt es
52 Entscheidungen ohne Alternativen. Bei wenigstens zwei Vorgängern
stimmen **580 von 588** Entscheidungen mit der vorher festgelegten
Portpaarung überein. In 299 Fällen haben mehrere Kandidaten positive
Evidenz. Es gibt keine Rückfälle auf das eigene Signal. Viermal
gewinnt eine andere Quelle mit einer Spitzenspur unter 1,4, viermal
eine mit einer Spitze über 5. Die vorgesehenen Quellen haben Spitzen
zwischen 4,79 und 5,16.

Dabei sind 40 unabhängige Startgraphen 22451 bis 22490 jeweils
viermal mit verschobenen Bild-Zeichen-Zuordnungen ausgebildet.
Die gewählten Eingabe- und Ausgabeneuronen verbinden schon vor
dem Versuch starke Synapsen. Die lokale Auswahl nutzt allein
Vorgängerkennungen und spätere Aktivitäten, ohne diese Portliste
oder die vorhandenen Gewichte zu lesen. Das prüft die Identifikation
eines Nachbarn in einer bestimmten Anatomie. Die freie Entstehung
der Portpaarung bleibt offen.

## Gemeinsame Leistung aller vier Zuordnungen

Für jede Position müssen bei unverändertem Bild alle vier verschieden
trainierten Zuordnungen richtig sein. Eine Einzelentscheidung verlangt
einen Spike am richtigen Ausgang und dessen eindeutige Führung bei der
Spur. Pro Helligkeit sind 1.920 vollständige Positionen möglich.

| Vergleich beim Lernen | 160 | 190 | 235 | 255 | Gesamt / 7.680 | Einzeln / 30.720 |
|---|---:|---:|---:|---:|---:|---:|
| Eigene Aktivität | 1.432 | 1.431 | 1.431 | 1.283 | 5.577 | 27.826 |
| Vorgabe, 1/7 | 1.617 | 1.617 | 1.618 | 1.562 | 6.414 | 29.160 |
| Vorgabe, geschätzte Stärke | 1.404 | 1.404 | 1.405 | 1.363 | 5.576 | 28.030 |
| Lokale Wahl, 1/7 | 1.545 | 1.547 | 1.546 | 1.494 | 6.132 | 28.794 |
| Lokale Wahl und Stärke | 1.382 | 1.383 | 1.385 | 1.330 | 5.480 | 27.882 |
| Zeitlich um ein Beispiel verschoben | 0 | 0 | 0 | 0 | 0 | 1.094 |
| Zufällige neue Quellen | 26 | 25 | 24 | 40 | 115 | 9.278 |
| Neue Erregung gesperrt | 0 | 0 | 0 | 0 | 0 | 13 |
| Neue Hemmung gesperrt | 1.233 | 1.234 | 1.232 | 1.156 | 4.855 | 26.959 |

Mit lokaler Wahl und Stärke ist die Schaltung auf allen 40 Graphen
besser als nach Verschiebung, Quellentausch oder Sperre der neuen
Erregung. Die Sperre der neuen Hemmung kostet 625 Lösungen mit
Verlusten auf 35 Graphen. Alle vier Eingriffe erreichen die dafür
vorab verlangten Unterschiede. Gegenüber der Vorgabe mit 1/7 gibt
es nur drei Siege und insgesamt 934 fehlende Lösungen. Zulässig
waren 154 fehlende bei mindestens 6.144 vollständigen Lösungen.

## Stärke und zeitliche Zuordnung

Mit dem vorgeschriebenen Nachbarn kostet der Wechsel von 1/7 zur
lokalen Regression 838 Lösungen. Mit freier Wahl kostet er 652.
Bei der Regression am vorgeschriebenen Nachbarn liegen die Faktoren
zwischen 0,069 und 0,275 mit Median 0,126 und Mittel 0,145. Der
Mittelwert liegt nahe 1/7. Die Streuung ist groß, obwohl die Spitzen
der vorgesehenen Quellen sehr ähnlich sind. Ob eine gemeinsame
Kalibrierung diese Unterschiede verringert, ist getrennt zu prüfen.

Die Auswahl und das Vergleichssignal dienen der Entwicklung neuer
Verbindungen. In der Prüfung wirkt das gelernte Netz ohne weitere
Zeichenimpulse. Die vorhandene [Belichtungsregel und frühe
synaptische Abschwächung](refinement-assembly.md) laufen durchgehend.

## Reproduktion

~~~sh
python3 -B research/token_ports/refinement_partner.py
python3 -B research/token_ports/refinement_partner.py --run /tmp/new-partner --jobs 6
~~~

Die [Auswertung](refinement_partner.py) berechnet die Kovarianzen,
Stärken und Gewinner aus den [64 späteren Beobachtungen je
Kandidat](refinement_partner/choices.tsv.xz) nach. Sie prüft
[Kontaktbudgets](refinement_partner/edges.tsv.xz), gemeinsame
Prüfverläufe und [Entscheidungen](refinement_partner/results.tsv.xz).
Die [Messung](refinement_partner/resources.tsv) ergibt 1.863,57 s
summierte Prozesslaufzeit bei bis zu sechs parallelen Prozessen
mit maximal 21.780 KiB RSS je Prozess.
