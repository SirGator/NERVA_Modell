# Welche nicht vorgegebenen Ausgaben führen zu brauchbaren Kontakten?

**19 von 20 Graphen** finden alle vier Partner, obwohl keiner
der acht Ports einen Anregungsimpuls zur Erkundung erhält. Die
Rückmeldung des eigenen Zeichens reizt jeweils erst im nächsten
Fenster ein Eingabeneuron. Es gibt anfangs keine direkte
Verbindung zwischen den Zeichenports. Die Bildantwort nach der
Bildung der Kontakte wird separat geprüft.

## Beobachtung, Auswahl und Stärke

[Vorab festgelegt](refinement-gain-protocol.md) wurden die 20
Startwerte 22681 bis 22700, drei anatomische Bedingungen, vier
Arten der Erkundung und zwei Längen. Die ersten 32 Ereignisse
jedes Versuchs sind identisch zum Anfang der 128er-Folge.
Ein Ereignis umfasst zwei Fenster von je 50 ms. Die größere
Anregungsdichte stimuliert im Mittel 63 der 504 inneren Zellen.
Das ist externe, ungerichtete Anregung. Die Wahl der Aktivität
am Ausgang entsteht im Netz.

Für alle richtigen Kontakte ist die bisherige regularisierte
Steigung kleiner als 0,25. Die Alternative verwendet erst nach
der Partnerwahl $0{,}35\max(0,r)$ mit der lokalen Korrelation
zwischen früherer Ausgangsaktivität und späterer Quellantwort.
Für jede Bedingung werden nur diese neuen Gewichte in eine
eigene Kopie eingesetzt. Der alte Wert und die konstante
Kontrolle sind hier rechnerische Vergleiche. Die
[mathematische Auswertung](https://github.com/SirGator/NERVA_Math/blob/main/docs/local-feedback.md)
erklärt die Empfindlichkeit der Steigung gegenüber der Amplitude.

| Anatomie, 128 Ereignisse | Anregung | Eindeutige Ausgaben / 2560 | Alle vier richtig / 20 | Richtig / 80 | Falsch | Fehlen | Richtig ab 0,25 mit Korrelation |
|---|---|---:|---:|---:|---:|---:|---:|
| bisher | innen 1/32 | 598 | 13 | 72 | 0 | 8 | 70 |
| bisher | innen 1/8 | 1711 | 15 | 74 | 0 | 6 | 51 |
| starker Zufluss | innen 1/32 | 850 | 18 | 77 | 1 | 2 | 76 |
| starker Zufluss | innen 1/8 | 2074 | 19 | 79 | 1 | 0 | 44 |
| starker visueller Zufluss | innen 1/32 | 876 | 18 | 78 | 1 | 1 | 74 |
| starker visueller Zufluss | innen 1/8 | 2084 | 18 | 78 | 2 | 0 | 46 |
| starker visueller Zufluss | Bild 1/2 | 541 | 1 | 33 | 0 | 47 | 33 |

Ein starker Zufluss ist eine vorhandene aktive erregende Verbindung
mit Gewicht mindestens 0,25 aus dem Inneren. Für die visuelle
Variante muss deren Quelle zusätzlich eine Verbindung zur
Netzhaut haben. Dies kann andere Eigenschaften der ausgewählten
Ausgänge mitändern. Die visuellen Reize allein erreichen in
keiner Bedingung mehr als 33 richtige Partner. Die
[Auswertung](refinement_gain.py) gibt alle 24 Zeilen aus.

## Entscheidung

Der festgelegte Vorrang vollständiger Graphen wählt **starker
Zufluss, innen 1/8, 128 Ereignisse**. Die Korrelation bringt
44 weitere richtige und einen falschen Kontakt weniger über die
Schwelle. Die konstante Zuweisung 0,35 hebt alle 79 richtigen
und auch die eine falsche Verbindung über diese Schwelle. Bei
1/32 bleiben zwei Kontakte aus, aber 76 richtige und kein
falscher Kontakt sind stark. Diese zweite Bedingung ist für den
Bildtest ein diagnostischer Vergleich. Ob 0,25 überhaupt nötig
ist, folgt aus dieser Zählung nicht.

## Reproduktion

~~~sh
python3 -B research/token_ports/refinement_gain.py
python3 -B research/token_ports/refinement_gain.py --run /tmp/sensory-gain-new --jobs 6
~~~

Die Prüfung rekonstruiert aus den [Rohdaten](refinement_gain)
die Impulsfolgen, eindeutigen Antworten, erlaubten Kandidaten,
Kovarianzen, gewählten Quellen und Gewichte. Die drei Gruppen
benötigten summiert je 29,37, 29,58 und 29,55 Prozess-Wandsekunden
über je 20 Läufe. Die höchsten gemeldeten RSS waren 21.088,
117.772 und 118.652 KiB. Der Prozessstart kann Speicher des
Python-Elternprozesses nach der Archivierung miterfassen.
Daraus lässt sich kein Unterschied des Netzspeichers ableiten.
