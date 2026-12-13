# H264 · Welche Nachbarstellen erhalten die erkannten Bildlagen?

[Plan](H264.md) · [Berechnung](https://github.com/SirGator/NERVA_Modell/blob/81f718c2e74cbe40fc8433c2d06eaede46dcc528/research/intrinsic/local_margins.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/bb1027e4c16fda3fe92878a4acb3f9f908e1cc21/research/validation/CheckLocalMargins.lean)

**Der größtmögliche beidseitige Rand erhielt die älteren Treffer,
schloss aber auf H261 alle zwölf Fragen aus.** Nur die Variante
mit zusätzlichem Rand rechts lieferte auf H261 und H262 zusammen
28 eindeutige richtige Vorschläge. Diese Rechnung prüft den
optischen Abruf nachträglich. Sie erzeugte keine Motorimpulse
oder Tasten.

## Kalibrierung

Die Auswertung umfasste 1 224 Aufnahmen einzelner Eingaben aus
sechs Reihen, darunter 180 verschiedene Sensorbilder. Der
Ausgangspunkt waren die 16 gespeicherten Vollbilder aus H248.
Nur die 136 Bilder des verbundenen Arms von H249 bestimmten
die neuen Grenzen. Je Gruppe trugen 64 Lagen vollständiger
Treffer zur Berechnung bei. Für jede Lage verglichen wir
lückenlos weitere Pixel nach links und rechts. Die kleinste
beobachtete Reichweite je Seite begrenzt den Rand der Gruppe.
Alle bisherigen Treffer und ihre Lagen auf H249 blieben erhalten.
Die Höchstbreite 16 ist vorgegeben.

| Gruppe in Durchlaufreihenfolge | Wechselnde Stellen | Links | Rechts |
|---|---:|---:|---:|
| Fragetext | 3 240 | 16 | 16 |
| Erster Name | 38 | 12 | 16 |
| Eingabezeile | 371 | 16 | 16 |
| Letzter Name | 27 | 16 | 2 |

Die Beschriftung der Gruppen dient der Auswertung. Das Verfahren
sieht nur Bildstellen. Lean beweist, dass dies bei den gemessenen
Grenzen die größten beidseitig zulässigen Werte sind, sofern
jede einzelne Kalibrierlage erhalten bleiben muss. Werden
verschiedene Lagen je Seite zugelassen, können einzeln
verträgliche Beschränkungen zusammen alle Lagen ausschließen.

## Erste Frage und Folgebild

Die vier Zahlen je Feld bezeichnen in dieser Reihenfolge
allein richtig, mehrere Ausgänge, allein falsch und keinen
Ausgang. H257 und H261 hatten dieselben ersten Fragebilder.
Ihre tatsächlichen ersten Tasten unterschieden sich. Die
letzte Spalte zählt alleinige Ruhevorschläge auf den Bildern
direkt nach einer richtigen ersten Taste in H257, H261 und H262
mit jeweils 6, 11 und 14 Möglichkeiten.

| Erweiterung ab zwei Pixeln | H257 und H261 je | H262 | Ruhe H257 / H261 / H262 |
|---|---|---|---|
| Keine | 10 / 2 / 0 / 0 | 12 / 4 / 0 / 0 | 6 / 11 / 14 |
| Beidseits das kleinere Maß | 0 / 0 / 0 / 12 | 4 / 0 / 0 / 12 | 0 / 0 / 4 |
| Nur links | 6 / 0 / 2 / 4 | 4 / 0 / 0 / 12 | 6 / 6 / 4 |
| Nur rechts | 12 / 0 / 0 / 0 | 16 / 0 / 0 / 0 | 6 / 11 / 14 |
| Beide Seiten bis zur jeweiligen Grenze | 0 / 0 / 0 / 12 | 4 / 0 / 0 / 12 | 0 / 0 / 4 |

Bei der Erweiterung rechts war in den vier Vergleichspaaren
von H262 für beide Reihenfolgen allein die Lage +20 zulässig.
Bei uneingeschränkter beidseitiger Erweiterung blieben dort
nur die vier Fragen zu kurzen Namen außerhalb des Tauschblocks
erhalten. Die Wahl der günstigen Seite aus dem Ergebnis wäre
eine nachträgliche Auswahl. [H265](H265.md) prüft eine
Schätzung ohne Vorgabe einer Seite.

Alle Varianten lieferten auf H249 und H252 jeweils acht richtige
Vorschläge, auf H255 zwölf richtige und vier fehlende bei
66 Pixeln Versatz. Alle 24 passenden Folgebilder dieser drei
Reihen lieferten allein Ruhe. Auf den 648 Bildern vor einer
zweiten Frage entstand in keiner Variante ein Vorschlag. Die
Ausgangsrechnung reproduzierte in allen 476 Fenstern von
H261 und H262 exakt die archivierten Treffer und Lagen.

Ab research mit privaten Aufnahmen und freiem H264.

```sh
python -B -m unittest intrinsic.test_local_margins
OPENBLAS_NUM_THREADS=1 python -B -m intrinsic.local_margins "$INTR"
```

H264/results.json hat SHA-256
`0a78bf2e34c6d24b63b32a64c9beaf0a35f0374fba263040914878330d88fe17`.
