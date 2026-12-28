# Abschwächung an den neuen Kontakten verschiebt die Fehler

Bei voller Nutzung und 8 ms Erholungszeit an allen neu gebildeten
Synapsen erreicht die Schaltung **5.013 von 7.680 vollständig benannten
Positionen**. Die statische Referenz erreicht 5.041. Der Vorteil der
[Vorauswahl](refinement-formed-protocol.md) hält auf den 40 neuen
Graphen nicht an. Beim hellsten Licht gewinnen wir 93 Positionen,
in den beiden mittleren Stufen gehen 114 verloren.

## Gleiche Ausgangsschaltung

Alle Bedingungen eines Graphen und einer Zuordnung beginnen beim
selben Zustand nach den ersten 64 Bild-Zeichen-Paaren. Der Eingriff
betrifft die kurzfristige Verfügbarkeit der neuen Kontakte. Ihre
Anzahl und ihre Quellen bleiben fest, die Gewichte werden über
256 weitere Paare mit der Nachbarregel angepasst. Die Kontrolle
mit zufälligen Quellen erhält die Polarität je Empfänger und Platz.

Die Prüfung nutzt vier Helligkeiten nach derselben Bildvorgeschichte.
Eine Position ist nur gelöst, wenn bei allen vier Zuordnungen die
Zielzelle gefeuert hat und ihre Spur am Ende des Bildes allein vorne
liegt. Gesperrt wird jeweils nur während des aktuellen Bildes.
Keine unterwegs befindliche Ankunft musste dabei gestrichen werden.

## Vorauswahl auf 22321 bis 22330

Vollständig gelöste Positionen von 1.920. Die Referenz erreicht 1.179.

| Neue Kontakte mit kurzfristigem Profil | 4 ms | 8 ms | 12 ms | 16 ms | 24 ms | 32 ms |
|---|---:|---:|---:|---:|---:|---:|
| E zum Symboleingang | 1.190 | 1.186 | 1.175 | 1.155 | 1.101 | 1.084 |
| E zum Ausgang | 1.175 | 1.200 | 1.206 | 1.168 | 1.017 | 820 |
| Alle E | 1.194 | 1.211 | 1.147 | 1.013 | 646 | 307 |
| Alle E und I | 1.194 | **1.214** | 1.154 | 1.025 | 673 | 316 |

## Bestätigung auf 22331 bis 22370

| Bedingung | 160 | 190 | 235 | 255 | Gesamt | Einzeln / 30.720 |
|---|---:|---:|---:|---:|---:|---:|
| Statisch | 429 | 1.560 | 1.711 | 1.341 | 5.041 | 24.306 |
| E zum Symboleingang | 413 | 1.517 | 1.690 | 1.386 | 5.006 | 24.273 |
| E zum Ausgang | 443 | 1.535 | 1.682 | 1.427 | 5.087 | 24.539 |
| Alle E | 422 | 1.500 | 1.646 | 1.448 | 5.016 | 24.417 |
| Alle E und I | 422 | 1.500 | 1.657 | 1.434 | **5.013** | 24.406 |
| Nur beim Lernen | 499 | 1.630 | 1.678 | 1.208 | 5.015 | 24.499 |
| Nur in der Prüfung | 360 | 1.369 | 1.597 | 1.519 | 4.845 | 23.884 |
| Zufallsquellen | 0 | 6 | 22 | 63 | 91 | 6.831 |
| Neue E gesperrt | 0 | 0 | 0 | 0 | 0 | 2 |
| Neue I gesperrt | 435 | 1.475 | 1.528 | 1.102 | 4.540 | 23.639 |

Gegenüber der Referenz gewinnt die ausgewählte Variante auf 20 von
40 Graphen. Auch die Vergleiche mit dem Einsatz nur beim Lernen
(−2, 24 Siege) und nur in der Prüfung (+168, 31 Siege) verfehlen
das Kriterium. Die Sperre der neuen I kostet 473 Positionen auf
insgesamt 36 Graphen mit positiver Wirkung der Hemmung. Die Wirkung
der erregenden Kontakte und der lokalen Quellwahl ist auf allen
Graphen positiv. Die Auswahl der wirksamen Quellen bleibt wichtig.

Am Ausgang steigt mit dem durchgehenden Profil die mittlere neue
E-Gewichtssumme von 0,941 auf 1,006, die I-Summe von 0,197 auf
0,205. Bei Licht 255 sinkt die Zahl der mitfeuernden falschen
Ausgänge von 894 auf 604, während die Zahl stiller Zielzellen von
80 auf 135 steigt. Bei 160 bleibt die Zielzelle in 4.802 von
7.680 Fällen still. Diesen Ausfall löst die geänderte Dynamik kaum.

## Ausführung

~~~sh
python3 -B research/token_ports/refinement_formed.py
python3 -B research/token_ports/refinement_formed.py --run /tmp/new-formed --jobs 6
~~~

Die erste Zeile prüft die archivierten [Vorauswahl](refinement_formed/development)
und [Bestätigung](refinement_formed/confirmation) einschließlich der
unveränderten Gewichte beim Umschalten. Die zweite erzeugt beide
Serien neu. CPU-Prozesslaufzeiten summiert 1.272,979 und 1.583,578 s,
höchste RSS 18.664 bzw. 201.948 KiB. Die Werte erfassen jeweils die
gemeldete Prozessspitze und erlauben keine Zuordnung zu einzelnen
Netzwerkzuständen. Die Tabellen sind verlustfrei XZ-komprimiert.
