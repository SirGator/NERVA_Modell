# Welche Bildantworten erhält die gelernte Hemmung?

**6.365 von 7.680 Positionen** bestehen nach lokaler Wahl der
Zeichen- und Bildkontakte alle vier Zuordnungen. Nach einer Sperre
der neu gebildeten hemmenden Bildkontakte sind es 5.943. Die
Untersuchung der [Lernfenster](refinement-grouping-protocol.md)
selbst ergibt bei gleichem nominellen Ratenbudget keinen ausreichend
großen Vorteil der breiten Fenster.

## Lernen bei gleicher Vorgeschichte

Die 40 Graphen beginnen mit 256 Erkundungen auf schwarzem Bild.
Jede innere Zelle außerhalb der Zeichenports erhält mit einer
Wahrscheinlichkeit von 1/32 einen Impuls. Auf 3.103 eindeutige
Zeichen folgt die Rückmeldung über das jeweilige Eingabeneuron.
Die lokale Regel wählt aus 375 bis 408 erregenden Kandidaten
alle 160 erwarteten Partner. Die Kontaktstärke startet bei 0,35.
Darauf folgen 64 Bild-Zeichen-Paare und 256 weitere Paarungen mit
Gewichtsänderungen je Zuordnung. Kandidaten, Vergleichspartner,
Reihenfolge der Bilder und Startkontakte stimmen überein.

| Paare / Rate | 160 | 190 | 235 | 255 | Vollständig | Einzeln / 30.720 |
|---|---:|---:|---:|---:|---:|---:|
| 16 / 0,010 | 1.586 | 1.586 | 1.588 | 1.605 | 6.365 | 28.955 |
| 32 / 0,020 | 1.583 | 1.583 | 1.585 | 1.617 | 6.368 | 28.958 |
| 64 / 0,040 | 1.590 | 1.590 | 1.591 | 1.621 | 6.392 | 28.986 |
| 16 / 0,005 | 1.473 | 1.473 | 1.472 | 1.413 | 5.831 | 28.283 |
| 32 / 0,010 | 1.471 | 1.471 | 1.470 | 1.416 | 5.828 | 28.303 |
| 64 / 0,020 | 1.489 | 1.490 | 1.489 | 1.434 | 5.902 | 28.413 |
| 64 / 0,010 | 1.301 | 1.299 | 1.298 | 1.148 | 5.046 | 27.009 |
| Referenz mit E gesperrt | 0 | 0 | 0 | 0 | 0 | 0 |
| Referenz mit I gesperrt | 1.496 | 1.496 | 1.498 | 1.453 | 5.943 | 28.291 |

Die vier mittleren Spalten stehen für Bildhelligkeiten. Der
Hauptvergleich 64 / 0,040 gegen 16 / 0,010 ergibt +27 auf 22
positiven Graphen. Bei halbem Ratenbudget sind es +71 auf 23.
Beide verfehlen die gesetzte Grenze. Eine feste Rate 0,010 bei nur
vier statt 16 Aktualisierungen kostet 1.319 Lösungen. Anders als
im [neutralen Versuch](https://github.com/SirGator/NERVA/blob/c0a3518/docs/research/local-grouping.md)
enthält hier bereits das kleinste Fenster gleich viele Beispiele
aller vier Klassen.

## Akuter Eingriff an derselben Stelle der Trajektorie

Die Sperre der neuen I-Kontakte erfolgt nur für die einzelne
Prüfung. Alle Bildvarianten starten aus derselben unveränderten
Vorgeschichte. Der intakte Graph gewinnt insgesamt 422 vollständige
Positionen auf 33 positiven Graphen. Die folgende nachträgliche
Aufteilung erklärt den Saldo von 664 zusätzlichen Einzelantworten.
Eine richtige Antwort setzt aktive Zielzellen und den eindeutigen
Höchstwert der Zielspur voraus.

| Mit Hemmung | Ohne Hemmung richtig | Ohne Hemmung Ziel aktiv und unterlegen | Ohne Hemmung Ziel stumm |
|---|---:|---:|---:|
| Richtig | 28.097 | 858 | 0 |
| Ziel aktiv und unterlegen | 19 | 562 | 0 |
| Ziel stumm | 175 | 13 | 996 |

In 858 Fällen sorgt die Hemmung für eine richtige Entscheidung,
obwohl das Ziel in beiden Zweigen aktiv ist. Gleichzeitig entfallen
175 richtige Antworten auf Fälle, in denen das Ziel erst bei
gesperrter Hemmung feuert. Eine Verstärkung sämtlicher hemmender
Kontakte ist daraus nicht ableitbar. Die Sperre untersucht die
fertige Schaltung. Die [Ersetzung der Quellen vor dem Lernen](refinement-circuit.md)
untersucht eine andere Frage.

## Reproduktion

~~~sh
python3 -B research/token_ports/refinement_grouping.py
python3 -B research/token_ports/refinement_grouping.py --run NEU --jobs 6
~~~

Die [Messungen](refinement_grouping/) benötigten summiert 1.927,47 s
über 40 Prozesse, höchstens 22.676 KiB RSS je Prozess. Der Test
verwendet isoliert erzeugte Bilder und vier Zeichen. Allgemeine
Sprach- oder Bilderkennung ist damit nicht belegt.
