# Wie viel vom ersten Bild bleibt bei gleichem Kameraeingang?

Bei gleichen Endbildern erzeugte die Kamera im [ursprünglichen Versuch](INTRINSIC.md)
nach unterschiedlichen ersten Bildern **in jedem Vergleich andere Impulsfolgen**.
Nach Angleichung des Kamerazustands erreichte die Auslese aus den 256 Kernzellen
für Wiederholung oder Wechsel 44 bis 49 richtige Antworten von 96.
Der Erwartungswert beim Raten beträgt 48.

## Gleiche Pulse bei erhaltener neuronaler Dynamik

Wir prüften die elf archivierten Kopien nach 600 Sekunden zusätzlicher Modellzeit
bei Fenster 14.853. Identisch blieben die 96 Hintergrundbilder, 24 Kalibrierpaare
aus Abschnitt 2 und 24 unbekannten Testpaare aus Abschnitt 4. Lernen, struktureller
Umbau und Homöostase waren in den Diagnosekopien aus. Jede Folge begann auf einer
eigenen Kopie des gemeinsamen Zustands. Beide Bilder dauerten je 50 ms.

Nach dem ersten Bild übernahm jede Kopie ausschließlich Bildkodierer,
Belichtungszustand, Verstärkung und Poisson-Generator einer gleich alten Kopie,
die zuvor 50 ms einheitliches Grau (RGB 128) gesehen hatte. Die Rückübertragung
des ursprünglichen Kamerazustands auf einer Kontrollkopie reproduzierte
den vollständigen Ausgangszustand. Neuronale Warteschlangen, Erregung und
kurzfristige synaptische Dynamik blieben erhalten. Ein schwarzes Zwischenbild
von 1 µs ließ ausstehende Eingänge über die Sehfasern ankommen. Die Zeitkontrolle
erhielt dasselbe Zwischenbild mit der eigenen Kamera.

Das [native Prüfprogramm](../examples/intrinsic_clamped.rs) verglich für jedes
Endbild die Kanalraten bitweise und die vollständigen geordneten Listen der
erzeugten Pulse und ihrer Ankünfte nach Zeitpunkt, Kanal oder Zielzelle und
Amplitudenbits. Je Arm gab es 48 Bildpaare mit je drei Endbildern
(Original, getauschte Hälften, Grau). In Original und Zeitkontrolle unterschieden
sich alle drei Messreihen in jeweils **144 von 144** Vergleichen.
Nach Angleichung unterschieden sie sich in **0 von 144** Vergleichen.

## Nach zehn Minuten auf zurückgehaltenen Bildern

Die ersten drei Spalten prüfen Wiederholung gegen Wechsel im zweiten Bild.
Bei gleichem Endbild wurden beide möglichen Vorgänger präsentiert.
Die letzte Spalte prüft die hellere Seite des vorigen Bilds während des
einheitlich grauen zweiten Bilds bei angeglichener Kamera.

| Arm | Original /96 | Zeitkontrolle /96 | Angeglichen /96 | Voriges Bild /48 |
|---|---:|---:|---:|---:|
| A | 50 | 50 | 45 | 28 |
| B | 48 | 48 | 49 | 19 |
| C | 53 | 53 | 48 | 24 |
| D | 52 | 53 | 47 | 29 |
| E | 46 | 45 | 48 | 26 |
| F | 50 | 51 | 47 | 29 |
| G | 50 | 50 | 44 | 24 |
| H | 48 | 46 | 49 | 27 |
| Cplain | 45 | 46 | 44 | 30 |
| Epos | 51 | 49 | 47 | 24 |
| Intakt | 50 | 49 | 47 | 20 |

Die [Auswertung](intrinsic_exposure.py) berechnet die mittleren Aktivitätsmuster
beider Klassen für jeden Arm und jede Bedingung getrennt. Sie ordnet jedes
Testmuster dem näheren Mittelwert zu. Beim Vorzeichenwechsel bleiben alle
Antworten eines Bildpaars zusammen. Der kleinste zweiseitige Tauschwert für die
Änderung der Folgeerkennung gegenüber der Zeitkontrolle beträgt 0,267.
Für die frühere Bildseite auf Grau beträgt er gegen Zufall mindestens 0,109.
Bei allen elf Armen unterschieden sich dabei die Kernmuster in allen 24 Testpaaren.
Der vorherige Reiz beeinflusst also die Aktivität. Eine verlässlich übertragbare
Kodierung seiner helleren Seite ist mit dieser Auslese nicht belegt.

Die Intervention vereinheitlicht Belichtung und Zufallsphase gemeinsam.
Die Ergebnisse trennen deren Einzelbeiträge nicht. Alle Arme teilen eine
Vorgeschichte, ähnliche Szenen bleiben möglich. Die kürzeren Zeitabschnitte
0–5, 5–20 und 20–50 ms sind explorativ.

## Nach 30 Minuten auf denselben Bildern

**Der Vorsprung von H gegenüber C schrumpft von neun auf zwei Treffer.**
Am Modellfenster 38.853 hatten alle Arme zusätzlich 1.800 Sekunden gelernt.
Die Originalbilder aus Abschnitt 4 gehörten jetzt zur bisherigen Erfahrung.
Die Trennung von Kalibrierung und Test der Auslese blieb erhalten. Diese
Wiederholungsmessung prüft die Entwicklung am festen Bildsatz.

| Arm | Original /96 | Zeitkontrolle /96 | Angeglichen /96 | Voriges Bild /48 |
|---|---:|---:|---:|---:|
| A | 50 | 50 | 49 | 24 |
| B | 52 | 52 | 48 | 25 |
| C | 50 | 48 | 45 | 27 |
| D | 46 | 43 | 51 | 22 |
| E | 46 | 49 | 52 | 23 |
| F | 44 | 47 | 47 | 20 |
| G | 55 | 49 | 45 | 23 |
| H | 59 | 57 | 47 | 24 |
| Cplain | 56 | 55 | 52 | 18 |
| Epos | 50 | 46 | 43 | 26 |
| Intakt | 54 | 53 | 50 | 25 |

Der Abstand H gegen C blieb bei gleicher Verzögerung zunächst bei +9.
Nach Kameraangleichung lag H mit 47/96 knapp unter dem Erwartungswert beim
Raten. Der zweiseitige Tauschwert für H gegen C beträgt dann 0,791.
Für die Änderung des Abstands um −7 über dieselben 24 Bildpaare beträgt er
0,240. Der Rückgang von H allein von 57 auf 47 ergab 0,0397. Dieser
Einzelvergleich ist explorativ, weil H erst durch seinen hohen Originalwert
unter elf Armen auffiel. Ein spezifischer Vorteil von H bleibt unbelegt.

Erneut gab es je Arm in beiden Vergleichsbedingungen 144/144 unterschiedliche
Impulsfolgen und nach Angleichung 0/144. Auf Grau unterschieden sich die
Kernmuster je nach Vorgänger bei A noch in 3/24 Bildpaaren, bei den übrigen
Armen in 24/24. Die [separaten Messwerte](intrinsic-exposure-30.json.gz)
enthalten auch die Zeitstempel. Die Datenerhebung mit vier parallelen
Prozessen dauerte 105,157 Sekunden realer Zeit.

## Nach 60 Minuten auf denselben Bildern

Bei gleicher Kamera erreichen die elf Zweige 45 bis 51 von 96 Treffern.
Die [Stundenauswertung](INTRINSIC_HOUR.md) verbindet die
[Kameramesswerte](intrinsic-exposure-60.json.gz) mit dem Erhalt
der Helligkeitsinformation und den Änderungen der Kontakte.

## Reproduktion

Die [verdichteten Messwerte](intrinsic-exposure.json.gz) enthalten Modell- und
Panelprüfsummen, Rohdatenprüfsummen und alle Armvergleiche. Der Test prüft
die ursprünglichen Kennzahlen gegen [das Pilotarchiv](intrinsic-results.json.gz)
und [die spätere Messung](intrinsic-duration.json.gz).
Die vollständige Wiederholung benötigt die lokalen Checkpoints in
`target/intrinsic-pilot` und das versiegelte Bildarchiv.
Aus dem Verzeichnis `research` ausführen.

```sh
OPENBLAS_NUM_THREADS=1 python3 -B -m unittest observatory.test_intrinsic_exposure
OPENBLAS_NUM_THREADS=1 python3 -B -m observatory.intrinsic_exposure ../../.nerva-runs/free01 --build
OPENBLAS_NUM_THREADS=1 python3 -B -m observatory.intrinsic_exposure ../../.nerva-runs/free01 --offset 38853 --workers 4
```

Die Messung verwendet NERVA `4f2a8de` und schreibt in `target/intrinsic-clamped`.
Die Originaldateien und der Gast bleiben unverändert.
