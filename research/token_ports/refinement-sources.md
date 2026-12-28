# Welche Rolle spielt die Auswahl hemmender Quellen?

**Die neu entstandene Hemmung hilft.** Das Sperren aller neuen
hemmenden Verbindungen kostet 69 von 960 vollständig gelösten Bildern.
Ersetzen wir die Quellen durch andere mit ähnlicher mittlerer
Aktivität, gehen im Mittel 14 verloren. Der [vorgegebene Nachweis](refinement-sources-protocol.md)
für die konkrete Wahl hemmender Quellen wird verfehlt. Die passende
Wahl erregender Quellen ist in dieser Aufgabe entscheidend.

## Vergleich am selben trainierten Zustand

Jeder der 20 Grundgraphen 15461 bis 15480 lernt vier unterschiedliche
Benennungen. Auf 64 Zuordnungen folgen 512 weitere mit wechselnden
Masken und Lichtstärken 160 und 255. Wir prüfen die 48 vorher
unbekannten Bilder jeweils auf getrennten Kopien ohne neue Symbolreize.
Die Einzelantwort erfordert eine frische Entladung der Zielzelle und
ihre eindeutig stärkste Spur. Die Gesamtpunkte sind in allen vier
Benennungen richtig gelöste Bilder minus in allen vier verfehlte
Bilder. Für Zufallseingriffe Mittelwert aus vier Ziehungen.

| Eingriff an neuen Kontakten | Punkte | Vollständig / 960 | Einzeln / 3.840 | Ziel stumm | Weitere aktiv |
|---|---:|---:|---:|---:|---:|
| Unverändert | 571 | 577 | 3.286 | 76 | 852 |
| E gesperrt | −955 | 0 | 5 | 3.835 | 0 |
| I gesperrt | 497 | 508 | 3.133 | 68 | 1.184 |
| I an Eingängen gesperrt | 559 | 566 | 3.251 | 75 | 907 |
| I an Ausgängen gesperrt | 524 | 532 | 3.186 | 69 | 1.075 |
| E ersetzt | −922,5 | 0 | 40,75 | 3.799 | 31,25 |
| I ersetzt | 538,75 | 553 | 3.193,75 | 154 | 909,5 |
| I an Eingängen ersetzt | 561,5 | 569 | 3.250,5 | 89,5 | 875 |
| I an Ausgängen ersetzt | 552 | 564,25 | 3.238,5 | 130,5 | 848,5 |
| I nach Aktivität ersetzt | 548,25 | 563 | 3.185 | 263,75 | 732,75 |
| I-Gewichte je Empfänger vertauscht | 569,5 | 576,25 | 3.282 | 79,25 | 855,5 |

Gegenüber dem nach Aktivität gewählten Ersatz liegt die gelernte
Schaltung 22,75 Punkte und 101 Einzelantworten vorn, mit 11 gewonnenen
Graphen. Verlangt waren mindestens 48 Punkte und 14 Siege. Gegenüber
dem vollständigen Sperren der neu entstandenen Hemmung sind es
74 Punkte bei 19 Siegen. Die getrennten Sperren wirken an den Ausgängen
stärker als an den Eingängen. Die vier Eingriffe sind wegen der
rekurrenten Verbindungen nicht als additive Anteile interpretierbar.

## Wie vergleichbar waren die Ersatzquellen?

Mittlerer Zuwachs der lokalen Spike-Spur im Bildfenster, gemittelt
über alle 512 Übungspaare und die tatsächlich ausgetauschten Kontakte.
Jede Messung zählt gleich, unabhängig vom Gewicht.

| Eingriff | Kontakte mit Wiederholungen | Vorher | Ersatz | Mittlere absolute Abweichung |
|---|---:|---:|---:|---:|
| E zufällig | 76.424 | 0,61206 | 0,31649 | 0,36507 |
| I zufällig | 5.496 | 0,67015 | 0,34182 | 0,36571 |
| I ähnlich aktiv | 5.496 | 0,67015 | 0,65591 | 0,02268 |

Auch bei ähnlicher mittlerer Aktivität können die Zeitpunkte und die
Verteilung auf die vier Bilderklassen stark abweichen. Genau dieser
Ersatz erzeugt weniger aktive Konkurrenten, lässt aber die Zielzelle
häufiger stumm. Neu eingefügte Kontakte beginnen im Ruhezustand,
alle bisherigen neuronalen Zustände bleiben erhalten. Die
Gewichtsvertauschung innerhalb schon gebildeter hemmender Kontakte
ändert die Leistung wenig. Für E waren die zufälligen Quellen im
Mittel deutlich weniger aktiv. Dieser Vergleich isoliert die
Bedeutung ihrer stimulusabhängigen Spezialisierung noch nicht.

## Reproduktion

Die [Messdaten](refinement_sources) enthalten Kandidatenmengen,
Aktivitätsmittel, gesperrte Positionen, Empfänger und Gewichte sowie
die Testantworten. Das Prüfskript rekonstruiert jede einzelne
Zufallsziehung aus dem Startwert, einschließlich der Suche unter den
fünf ähnlichsten noch freien Kandidaten. In keinem Lauf mussten beim
Sperren bereits geplante Ankünfte abgebrochen werden. Summierte
Laufzeit der 20 Prozesse 373,70 s, höchstes RSS 16.920 KiB.

~~~sh
(cd Modell && cargo test --release --locked --example token_binding)
python3 -B research/token_ports/refinement_sources.py
python3 -B research/token_ports/refinement_sources.py --run /tmp/new-sources --jobs 4
~~~
