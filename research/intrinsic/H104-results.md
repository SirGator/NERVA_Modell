# H104 · Wie viele Quellen erreichen die beiden Motoren?

[H103 und die ursprünglichen Aufnahmen](H103-results.md) ·
[Auswertung](motor_width.py) · [Passive Motorpaare](../examples/hundred/motor_width.rs) ·
[Lean-Prüfung](https://github.com/SirGator/NERVA_Math/blob/main/research/validation/CheckMotorWidth.lean)

**Bei 100 Millionen Kernzellen erreichten die Bildunterschiede alle drei
breiteren Motorpaare. Die beiden Motorneuronen feuerten trotzdem bei
beiden Aufträgen in genau denselben Takten.** Bei 100 000 Zellen nach
Korrekturunterricht unterschieden sich die Entscheidungen bei drei von
vier Breiten. Die breiteste Abtastung verlor diese Unterscheidung.

## Was verglichen wurde

H104 ist eine nachträgliche Offline-Kontrolle zu H103. Jeder der vier
Unterrichtsendstände liefert zwei getrennte Durchgänge ab Takt 112
mit Seed 71. Die echten ersten Mousepad-Bilder zeigen die Aufträge
„Write four letters with equal numbers of each kind“ und „Write four
letters of the same kind“. Der H103-Filter teilt jeden Farbwert
ganzzahlig durch fünf. Im Hauptvergleich bleibt das jeweilige Sensorbild
sechs Fenster lang stehen. Pro Fenster läuft der Kern vier Takte zu
10 ms weiter. Die erste Handlungskopie innerhalb eines Paars ist gleich.
Bei 100 000 Zellen kommt ein A an, bei 100 Millionen nach Korrektur
keine Taste und nach Beispielen ein D. Danach bleiben die Kopien leer.

Vier passive Motorpaare beginnen mit Kopien des gespeicherten
Motorzustands und lesen dieselben Kernimpulse wie der Originalmotor.
Ihre Entscheidungen beeinflussen weder die Bilder noch den Kern. Es gibt
keine neue Bedienung der VM. Die **Breite** bezeichnet die Zahl der
Quellzellen je Taste. Ein Impuls trägt `0.075 × 64 / Breite` zum Eingang
bei. Der Decoder vergleicht zuerst die Impulszahlen der beiden Motoren
und bei Gleichstand die Zeit des ersten Impulses. Bei vollständigem
Gleichstand bleibt die Ausgabe still.

## Wann unterscheiden sich die beiden Aufträge?

Jede Tabellenzelle nennt drei Werte in der Reihenfolge **Ankunft /
Motorimpuls / Wahl**. Die ersten beiden Werte sind die ersten Takte
mit verschiedenen Ankunftszahlen bzw. verschiedenen Motorimpulsen
auf mindestens einer Seite (1–24). Der dritte Wert ist das erste
Fenster mit unterschiedlicher Wahl einschließlich Stille (1–6).
Ein Strich bedeutet, dass bis zum Ende kein Unterschied auftrat.

| Kernzellen und Unterricht | 64 | 256 | 1 024 | 4 096 |
|---|---:|---:|---:|---:|
| 100 000, Korrektur | 5 / 9 / 3 | 4 / 5 / 2 | 4 / 11 / 3 | 4 / – / – |
| 100 000, Beispiele | 6 / – / – | 4 / – / – | 4 / – / – | 4 / – / – |
| 100 Mio., Korrektur | – / – / – | 4 / – / – | 4 / – / – | 4 / – / – |
| 100 Mio., Beispiele | – / – / – | 4 / – / – | 4 / – / – | 4 / – / – |

Beim großen Netz unterschieden sich die Ankunftszahlen nach Korrektur
in **0, 2, 13 und 18** von 24 Takten, nach Beispielen in **0, 3, 14 und
19** Takten, jeweils in aufsteigender Breite. Die Unterscheidung im
kleinen Netz kann sich schon auf den Zeitpunkt beschränken. Bei 1 024
Quellen nach Korrektur wählten beide Durchgänge genau einmal D, im
vierten bzw. dritten Fenster.

In allen vier Paaren lieferte erstmals in Takt 4 ein visueller Kanal
unterschiedlich viele Impulse. Kanal 20 blieb bei „equal“ still und
feuerte bei „same“ einmal. Eine rekurrente Wirkung dieses neuen
Unterschieds kann frühestens in Takt 5 eintreffen. Bei 100 Millionen
Zellen waren über beide Motorseiten **0, 1, 8 und 23** der ausgewählten
Quellen direkt an Kanal 20 angeschlossen. Davon feuerten in Takt 4 nach
Korrektur **0, 1, 7 und 17**, nach Beispielen **0, 1, 7 und 18** in nur
einem der beiden Durchgänge. Die Prüfung gleicht die tatsächlich aktiven
Quell-IDs mit der Rezeptorzuordnung des Kerns ab.

## Grenzen und mathematische Prüfung

Die Quellen wechseln mit der Breite. Für Kernumfang `N`, Breite `w`
und `0 ≤ j < w` ist der Mittelpunkt `(2j + 1) × floor(N / (2w))`.
Die Auswahl rundet ihn auf ein Vielfaches von fünf ab und addiert
eins für A oder zwei für D. Die ganzzahlige Division führt bei 100 000
und Breite 4 096 zu 450 Quellen je Taste im letzten der acht Bereiche.
Bei 100 Millionen sind die vier Quellmengen paarweise disjunkt.
Quellidentität, räumliche Verteilung und Beitrag pro Impuls ändern
sich gemeinsam. Vier konkrete Endstände eines Seeds erlauben weder
eine isolierte Schätzung des Breiteneffekts noch eine Aussage über
Aufgabenverständnis, Lernerfolg oder eine Intelligenzschwelle.

In `Research.MotorWidth` prüfen `in_range`, `excitatory` und `injective`
gültige, erregende und innerhalb einer Breite verschiedene Quellen.
`large_no_overlap` beweist die Trennung der vier großen Stichproben.
`lost_distinction` konstruiert ein Impulsmuster, dessen Unterscheidung
von Stille beim Wechsel von 64 auf 256 Quellen verloren geht.
`total` und `minimum_counts` verwenden rationale Arithmetik. Die
maximale Eingangssumme ist 4,8. Bei einem isolierten Schritt aus
Ruhe mit Schwelle eins genügen jeweils 14, 54, 214 oder 854
gleichzeitige Impulse. Die tatsächlichen Motoren übernehmen einen
vorherigen Zustand und rechnen mit `f32`. Der Beweis deckt diese
zeitlichen Verläufe und ihre Rundungen nicht ab.

## Wiederholung und Kontrollen

Zusätzlich zum Standbildvergleich spielt `recorded` sämtliche realen
Bilder und Kopien der acht ursprünglichen Testzweige ein. Die
Originalmessungen aller 48 Fenster stimmen bis auf die Rechenzeit
mit den H103-Journalen überein. Das gilt auch für das erste Fenster
jedes Standbildlaufs. In allen 384 Takten beider Varianten reproduziert
die passive 64er-Kopie die Ankünfte und Impulse des Originalmotors und
in allen 96 Fenstern dessen Wahl. Sämtliche Prozesse liefen nacheinander.
Der maximale residente Speicher des Modellprozesses betrug 4 397,25 MiB.

Der Start erfolgt aus `NERVA_Modell/research` mit dem lokal geprüften
H103-Archiv `H` am ursprünglichen Speicherort und einem neuen privaten
Ausgabepfad `D` außerhalb des Archivs. Benötigt werden die H103-Dateien
`study.json`, `affine` und die vollständige Teilreihe `H102` samt Audit,
Unterrichtszuständen und Testbildern. Das Programm rekonstruiert
[H103](affine.py) in einer temporären Kopie, prüft die Quellprüfsummen
und baut die Ergänzung offline. Vor jedem Modellstart prüft es RAM
und freien Plattenplatz.

```bash
systemd-run --user --quiet --collect --wait --pipe --same-dir \
  -p MemoryMax=8G -p MemorySwapMax=0 -p LimitAS=8G -p Nice=15 \
  -p Environment=OPENBLAS_NUM_THREADS=1 -p Environment=OMP_NUM_THREADS=1 \
  --setenv=PATH="$PATH" python3 -B -m intrinsic.motor_width "$H" "$D"
```

`summary.json` trennt `still` und `recorded`. `receptors.json` enthält
die direkte Zuordnung beim ersten Sensorunterschied. Das verwendete
H103-Unterrichtsmanifest `H102/meta.json` hat SHA-256
`c465839bd96d8d57ddbed4980bd3c4677f533e78af4710ffa8bd083a51db4d00`.
Messdateien und Aufnahmen bleiben lokal.

Im separaten Repository `NERVA_Math` lässt sich der Beweis prüfen.

```bash
lake env lean -DwarningAsError=true research/validation/CheckMotorWidth.lean
```
