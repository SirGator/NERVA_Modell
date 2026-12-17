# LR-0090-I · Rezeptorform bei gleicher Fläche

**Keines der fünf Raster trennte A und B an neuen Präfixen über die
Menge aktiver Adressen des zeitlichen Differenzsignals.** Das vorab
gewählte Raster 16×4 erreichte beim ersten Schritt **0/16** bei
16/16 stillen Wartekontrollen. Die [Entscheidungsregel](results/gate.csv)
verlangte mindestens 12/16 Erfolge. Alle 16 Paare waren beidseitig
aktiv und unterschieden sich bei gleicher Impulszahl durch ihre Zeiten.

[Vorabplan](PLAN.md) · [Rust-Sensor](../../../examples/baby1_sensor.rs) ·
[Ablauf](capture.py) · [Auswertung](analysis.py) ·
[Archiv der Impulse](results/observations.json.gz)

## Gleiche Reize und gleiche Zahl möglicher Adressen

Jedes Raster erfasst alle 1.280×800 Pixel. Die 64 Felder enthalten
je 16.000 Pixel. Drei Farbkanäle und zwei Vorzeichen ergeben 384
Adressen. Die Rasterangaben bezeichnen Spalten × Zeilen. Nur die
Geometrie der gleich großen Flächen ändert sich. Der Sensor erhält
keine Tasten oder Ortsvorgaben. Der bisherige Aufruf bleibt bei 8×8.
Die neue Option `--geometry 16x4` wählt beispielsweise Felder von
80×200 Pixeln.

Jeder der [160 Debian-Zweige](../results/physical.json) durchlief
alle fünf Raster mit denselben drei RGB-Bildern. Die vier Gäste
durchliefen je acht Präfixe und fünf Handlungsfolgen. Für den ersten
Schritt verglichen wir A, B und physisches Warten. Beim zweiten
Schritt gab es nach A und B je einen eigenen Vergleich mit unverändert
wiederholtem Vorbild als Kontrolle. Die zwei ersten Darbietungen
derselben Taste stimmten innerhalb jeder Ausgangslage überein.

Die neuen Präfixe waren für den [Erwerbsversuch](../TRANSFER_PLAN.md)
zurückgehalten. Für diesen Sensorvergleich sind es bereits bekannte
Aufnahmen. Wiederholte Positionen und Zweige liefern keine unabhängigen
Bildstichproben.

## Was an den neuen Präfixen erhalten bleibt

[Ergebnisse je Fall](results/comparisons.csv) und
[Zusammenfassung](results/summary.csv) verwenden primär die
Differenz zum Vorbild mit Faktor 8. Alle Raster zeigten bei A und
B in 16/16 ersten und 32/32 zweiten Schritten exakte Zeitunterschiede.
Warten blieb in allen diesen Vergleichen still. Die A/B-Ladung war
innerhalb jedes Paars gleich. Jeder Impuls entspricht 1,125 Einheiten.
Die Impulszahlen sind Summen pro Taste, keine Anzahl von Paaren.

| Raster | Impulse je Taste Schritt 1 / 2 | Verschiedene Adressmengen Schritt 1 / 2 | Unterscheidbar in 250-µs-Bins Schritt 1 / 2 | Verschiedene erste Adressen Schritt 1 / 2 |
| --- | ---: | ---: | ---: | ---: |
| 8×8 | 48 / 96 | 0/16 · 0/32 | 0/16 · 0/32 | 0/16 · 0/32 |
| 16×4 | 48 / 112 | 0/16 · 0/32 | 0/16 · 4/32 | 0/16 · 4/32 |
| 4×16 | 48 / 96 | 0/16 · 0/32 | 16/16 · 32/32 | 0/16 · 0/32 |
| 32×2 | 48 / 112 | 0/16 · 0/32 | 0/16 · 4/32 | 0/16 · 4/32 |
| 2×32 | 48 / 96 | 0/16 · 0/32 | 16/16 · 32/32 | 0/16 · 0/32 |

Die letzte Spalte beschränkt die Auswertung auf genau einen ersten
Impuls je Seite. Eine veränderte Reihenfolge kann dabei auch mit
denselben aktiven Adressen verschiedene Erstimpulse erzeugen.
Bei den ursprünglichen Erwerbspräfixen erreichte 32×2 tatsächlich
4/16 und 16/32 verschiedene Adressmengen. Alle diese Erfolge gingen
mit ungleicher Impulszahl einher. Für die neuen Präfixe ergab sich
kein solcher Vorteil.

Der ergänzend gemessene räumliche Kontrast bei Faktor 1 blieb bei
Warten in allen Rastern aktiv. Die dort gemessenen Unterschiede sind
in den Tabellen gesondert unter `contrast_1` ausgewiesen.

## Explorative Prüfung der gemeinsamen Zeitlage

Der nachträgliche [Vergleich aller 250 ganzzahligen Phasen](results/phase_exploratory.csv)
verschiebt nur die externe Zeitmessung beider Folgen gemeinsam.
Für 4×16 und 2×32 änderte sich bei den neuen Präfixen allein durch
**+1 µs** die Trennung von 16/16 auf 0/16 und von 32/32 auf 0/32.

In diesen Rastern lagen die drei Impulse bei A nach 1.224, 1.281
und 1.291 µs, bei B nach 1.177, 1.249 und 1.292 µs. Die Grenze bei
1.250 µs trennt den zweiten Impuls nur bis zur genannten Verschiebung.
In 80/250 Phasen unterschieden sich die beiden Folgen in beiden
Rastern bei allen ersten Vergleichen. Im bisherigen 8×8-Raster waren
es 123/250, obwohl die feste Ausgangsphase dort keinen Fall trennte.

Der Befund legt als nächsten Test eine lokale zeitliche Auswertung
nahe, die gemeinsame Zeitverschiebungen und unabhängige Störungen
getrennt prüft. Hier wurden ausschließlich Impulse gemessen. Der
Versuch zeigt keine neuronale Nutzung, gelernte Erwartung oder
verbesserte Handlungsauswahl.

## Wiederholung

Ab `NERVA_Modell/research` prüfen vier Kleintests, der Vergleich
mit den historischen 8×8-Impulsen und die erneute Berechnung aller
Tabellen das öffentliche Archiv.

```bash
bash action_effect/debian_trajectories/geometry/verify.sh
```

Mit dem privaten RGB-Archiv prüft der nächste Aufruf zusätzlich
den bisherigen Standardaufruf und alle 800 Rasterverläufe.
Alle Impulse und Wiederholungskontrollen stimmten im zweiten Lauf
überein. Das öffentliche Archiv enthält keine Rohbilder.

```bash
bash action_effect/debian_trajectories/geometry/verify.sh ../../Messungen/LR-0090-I-debian-trajectories-r2
```

Auch der frühere Sensorvergleich reproduzierte nach der CLI-Erweiterung
alle 24 unterschiedlichen historischen Verläufe und 18 gepaarten
Kontrollfolgen.

```bash
bash baby1_copy/sensory_effect/verify.sh ../../Messungen/LR-0090-H-baby1-action-copy ../../Messungen/LR-0090-H-paired-effects
```
