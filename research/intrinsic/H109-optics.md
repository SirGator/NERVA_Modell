# H109 · Wie sichtbar ist ein einzelner Buchstabe?

[Optische Auswertung](letter_optics.py) · [H105-Training](H105.md) ·
[Helligkeitskodierung](../../nerva-qemu/src/vision_encoder.rs)

**Bei unverändertem Ereignisbudget liefert das feinere Raster hier
keinen systematischen Zuwachs der gesamten Ratendifferenz.** Bei 16 × 16
liegen im Mittel 0,0614 erwartete Ereignisse zwischen einem Bild mit
dem letzten Buchstaben und demselben Bild mit schwarzer Buchstabenzelle.
Bei 128 × 128 sind es 0,0594. Hält man stattdessen den Maximalwert pro
Kanal bei 120 Hz, steigt die Differenz auf 3,7985. Dann steigt auch die
erwartete Aktivität für das gesamte Referenzbild um den Faktor 63,98.

## Was in die Messung eingeht

Aus dem H105-Training stammen alle 60 ersten Sensorbilder nach einer
extern vorgeführten Buchstabentaste. Auf `watch` und `fixed` entfallen
je sechs Beobachtungen pro Buchstabe. Die zwölf Wiederholungen eines
Buchstabens sind pixelgleich. Es liegen damit fünf verschiedene
Bildkontraste vor. Das jeweilige Sensorbild stimmt vor der Abschwächung
mit der Aufnahme unmittelbar nach dem vorherigen Tastendruck überein.

Die Rechnung verwendet die tatsächlichen 1280 × 800 Sensorbilder nach
der ganzzahligen Teilung der RGB-Werte durch fünf. Nur für die
Gegenrechnung erhält die zuletzt beschriebene 10 × 19 Pixel große
Zelle den Wert null. Der linke Rand ist `381 + 10 × (slot − 1)` im
ersten Beobachtungsfenster nach der Taste, die Zeilen sind 264 bis 282
einschließlich. Der Cursor in der nächsten Zelle und alle anderen
Pixel bleiben erhalten. Die Zahl veränderter Pixel beträgt für l, s,
p, w und d jeweils 37, 50, 66, 59 und 70. Es entsteht keine neue
Modell- oder Gastinteraktion.

## Zwei Vergleiche

Für jedes Raster berechnen wir die Helligkeitsraten mit derselben
Pixelreihenfolge und `f32`-Rundung wie im H105-Encoder. Ein Fenster
umfasst 320 ms. Die Messgröße **D** ist `0,320 s × Σ |ΔHz|` über
alle Kanäle. Das Schwärzen kann die Helligkeit nur senken. D entspricht
hier deshalb auch der Differenz der erwarteten Gesamtzahlen
von Poisson-Ereignissen vor der Refraktärzeit.

* **120 Hz je Kanal** bezeichnet den gemeinsamen theoretischen
  Maximalwert. Die höchste tatsächlich berechnete Rate der fünf
  beobachteten Bilder liegt je nach Raster bei rund 23,53 Hz.
* **Festes Budget** verwendet pro Raster einen einzigen Faktor.
  Er ist der Quotient der Ratensumme des 16er-Rasters und der
  Ratensumme des untersuchten Rasters am ersten Demonstrationsbild
  vor dem L in `watch` (Journalindex 192). Die Skalierung erfolgt auf
  den bereits berechneten Raten. Das Referenzbild erreicht so stets
  1 185,018 erwartete Ereignisse. Für alle übrigen Bilder und ihre
  Gegenrechnungen gilt derselbe Faktor. Es gibt keine nachträgliche
  Normierung jedes Bildes.

| Raster | Referenzereignisse bei 120 Hz | Faktor | Neuer Maximalwert in Hz | Mittel D bei 120 Hz | Mittel D bei festem Budget |
|---|---:|---:|---:|---:|---:|
| 16 × 16 | 1185,018 | 1,000000000 | 120,00000 | 0,061401 | 0,061401 |
| 32 × 32 | 4739,905 | 0,250008791 | 30,00105 | 0,245608 | 0,061404 |
| 64 × 64 | 18963,714 | 0,062488709 | 7,49865 | 0,980727 | 0,061284 |
| 128 × 128 | 75818,486 | 0,015629671 | 1,87556 | 3,798481 | 0,059369 |

## Ergebnisse je Zeichen

Die Spalte „Felder“ zählt Kanäle mit einer geänderten Rate. Die Summe und die
Spitze beziehen sich auf die absoluten Ratendifferenzen. Die Spitze
ist der größte Unterschied in einem einzelnen Kanal.

| Rasterbreite | Zeichen | Felder | Summe Hz | Spitze Hz | D | Spitze Hz bei festem Budget | D bei festem Budget |
|---:|---|---:|---:|---:|---:|---:|---:|
| 16 | l | 1 | 0,13529 | 0,13529 | 0,043293 | 0,13529 | 0,043293 |
| 16 | s | 1 | 0,15835 | 0,15835 | 0,050672 | 0,15835 | 0,050672 |
| 16 | p | 1 | 0,23223 | 0,23223 | 0,074314 | 0,23223 | 0,074314 |
| 16 | w | 2 | 0,20011 | 0,19506 | 0,064037 | 0,19506 | 0,064037 |
| 16 | d | 1 | 0,23341 | 0,23341 | 0,074691 | 0,23341 | 0,074691 |
| 32 | l | 2 | 0,54117 | 0,34400 | 0,173175 | 0,08600 | 0,043295 |
| 32 | s | 2 | 0,63341 | 0,34964 | 0,202690 | 0,08741 | 0,050674 |
| 32 | p | 2 | 0,92894 | 0,49694 | 0,297260 | 0,12424 | 0,074318 |
| 32 | w | 3 | 0,80047 | 0,39812 | 0,256149 | 0,09953 | 0,064040 |
| 32 | d | 2 | 0,93364 | 0,55105 | 0,298765 | 0,13777 | 0,074694 |
| 64 | l | 2 | 2,14465 | 1,32308 | 0,686288 | 0,08268 | 0,042885 |
| 64 | s | 2 | 2,52715 | 1,34480 | 0,808688 | 0,08403 | 0,050534 |
| 64 | p | 2 | 3,73214 | 2,07059 | 1,194283 | 0,12939 | 0,074629 |
| 64 | w | 3 | 3,20633 | 1,65882 | 1,026027 | 0,10366 | 0,064115 |
| 64 | d | 2 | 3,71358 | 2,11946 | 1,188346 | 0,13244 | 0,074258 |
| 128 | l | 3 | 8,44706 | 3,43529 | 2,703059 | 0,05369 | 0,042248 |
| 128 | s | 2 | 9,72437 | 4,99496 | 3,111799 | 0,07807 | 0,048636 |
| 128 | p | 3 | 14,45378 | 7,52157 | 4,625210 | 0,11756 | 0,072291 |
| 128 | w | 3 | 12,38319 | 6,63530 | 3,962622 | 0,10371 | 0,061934 |
| 128 | d | 3 | 14,34286 | 7,30756 | 4,589716 | 0,11421 | 0,071736 |

## Gegenprobe mit exakt gleich großen Flächen

Sei B die Summe der entfernten Pixelhelligkeiten mit den exakten
Koeffizienten 0,2126, 0,7152 und 0,0722 sowie dem Divisor 255.
Bei gleich großen Feldern hat jedes Feld die Fläche
`A = 1280 × 800 / n²`. Werden angeschnittene Pixel proportional
aufgeteilt, bleibt die Helligkeitssumme B erhalten. Weil jede
Änderung dasselbe Vorzeichen hat, gilt

```text
D bei 120 Hz        = 0,320 × 120 × B / A
Budgetfaktor        = 16² / n²
D bei festem Budget = 0,320 × 120 × B / 4000
```

Dieser Wert ist für jedes Zeichen unabhängig von n. Sein Mittel
über die fünf Zeichen beträgt 0,06140235. Der native Encoder
verwendet ganze Pixel. Die Zeilenblöcke sind bei 64 × 64 abwechselnd
12 oder 13 Pixel, bei 128 × 128 sind sie 6 oder 7 Pixel hoch.
Gleich helle Pixel haben dadurch je nach Position verschiedenes
Gewicht. Hinzu kommt die Rundung der Helligkeitssummen.

## Grenzen

Ein feineres Raster kann Information anders auf Kanäle verteilen,
auch wenn D gleich bleibt. Die Messung prüft die optische Differenz
zum Entfernen einer Zelle. Sie beantwortet nicht, ob zwei Buchstaben
unterschieden werden können. Zeichen, Position und bereits sichtbare
Nachbarzeichen variieren zusammen. Erwartete Ereignisse sind weder
tatsächlich gesendete Impulse noch eine Erkennungswahrscheinlichkeit.
Insbesondere ist D kein Maß für die Zahl abweichender Impulszeiten.
Die Refraktärzeit, der Verlauf des Zufallsgenerators, das rekurrente
Netz und die motorische Wahl sind hier nicht nachgebildet.

## Reproduktion

Aus `NERVA_Modell/research` mit dem abgeschlossenen H105-Archiv `T`
und einem privaten Zielverzeichnis `F` für die neue Datei genügt
folgender Aufruf.

```bash
python3 -B -m intrinsic.letter_optics "$T" "$F/optics.json"
```

Die Auswertung prüft das Trainingsmanifest, die Journalprüfsumme,
das Vorführprotokoll, die Bildkennungen und die tatsächliche
Abschwächung. Sie speichert alle 60 Zuordnungen und je Bildkontrast
die einzelnen Kanaldifferenzen. Die SHA-256-Kennung des
Referenzsensorbildes ist `d1ed18e3839396b38b148cbab97987a660d9756e10a6765e5ecd7da05105f14d`.
