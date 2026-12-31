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

## Treffer auf zurückgehaltenen Bildern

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

## Reproduktion

Die [verdichteten Messwerte](intrinsic-exposure.json.gz) enthalten Modell- und
Panelprüfsummen, Rohdatenprüfsummen und alle Armvergleiche. Der Test prüft
die ursprünglichen Kennzahlen gegen [das Pilotarchiv](intrinsic-results.json.gz).
Die vollständige Wiederholung benötigt die lokalen Checkpoints in
`target/intrinsic-pilot/14853` und das versiegelte Bildarchiv.
Aus dem Verzeichnis `research` ausführen.

```sh
OPENBLAS_NUM_THREADS=1 python3 -B -m unittest observatory.test_intrinsic_exposure
OPENBLAS_NUM_THREADS=1 python3 -B -m observatory.intrinsic_exposure ../../.nerva-runs/free01 --build
```

Die Messung verwendet NERVA `4f2a8de` und schreibt in `target/intrinsic-clamped`.
Die Originaldateien und der Gast bleiben unverändert.
