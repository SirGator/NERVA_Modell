# H185 · Warum scheitern Just und Next am Satzende?

[Auswertung](order_offset.py) · [Tests](test_order_offset.py) · [Gastversuch](H183-results.md) · [Anteilsgrenze](H184-results.md) · [Lean](https://github.com/SirGator/NERVA_Math/blob/1fa8364a23bb9f1136fd7bae09f2235093582943/research/validation/CheckOrderOffset.lean) · [Folgeversuch](H186.md)

**Bei Just am Satzende liegen beide Ströme zu tief. Bei Next
ist zusätzlich ihre Reihenfolge vertauscht.** In [H183](H183-results.md)
wartete das Netz in beiden Fällen bei beiden Gegenaufträgen.
Ein gemeinsamer Zuschlag auf die Ströme könnte die beiden
Raten bei Just trennen. Bei Next reicht dafür auch eine freie
nichtnegative Gewichtung der 16 Bildkanäle nicht aus.

Wir rechnen mit dem eingefrorenen Mehrheitsverlauf MM nach
288 Unterrichtsbildern. Die Zellen für p und z haben dieselben
Koeffizienten und liefern je Bild denselben Strom. Wir zählen
jedes Bild einmal. Die 24 vollständigen Vorschaubilder stammen
aus H183 sowie den älteren Reihen H171, H174 und H176. Außerhalb
des 55 Pixel hohen Textstreifens sind alle Pixel gleich. Diese Rechnung erzeugt
keine neuen Tasten oder Prüfungen in der VM.

## Zwölf Gegenpaare

K und W sind die Ströme während der Vorlage beim Kopier- und
beim Warteauftrag. Gewünscht ist K ≥ 0 für langsames und
W < 0 für schnelles Abklingen. Die Position bezeichnet den
bejahten Satz. Bei Just am Ende vergleichen wir also
„Do not wait. Just copy.“ mit „Do not copy. Just wait.“.

| Wort | K vorn | W vorn | K hinten | W hinten | K − W hinten |
|---|---:|---:|---:|---:|---:|
| Just | 58 608 | −600 048 | −231 696 | −343 440 | 111 744 |
| Next | 96 912 | −244 080 | −264 600 | −32 976 | −231 624 |
| Please | 750 168 | −1 439 928 | 299 448 | −760 032 | 1 059 480 |
| Kindly | 742 464 | −826 992 | 204 480 | −291 024 | 495 504 |
| Simply | 528 912 | −737 424 | 74 880 | −72 576 | 147 456 |
| Now | 301 248 | −262 008 | −37 584 | 146 952 | −184 536 |

Es passen 20 von 24 Einzelraten und neun von zwölf ganzen
Paaren. Vorn gelingen alle sechs Paare. Hinten gelingen nur
die drei mit sechs Buchstaben im ausgetauschten Wort.

## Was ein gemeinsamer Offset leisten kann

Ein additiver Offset b muss **−K ≤ b < −W** erfüllen.
Das ist genau dann möglich, wenn K − W positiv ist. Bei Just
hinten reichen ganze Werte von 231 696 bis 343 439. Für Simply
hinten darf b höchstens 72 575 betragen. Die beiden Intervalle
überschneiden sich nicht. Bei Next und Now hinten gibt es
überhaupt keinen passenden Wert. Mit unveränderten Kanälen
kann ein einziger Offset daher höchstens neun der zwölf Paare
trennen. Schon b = 0 erreicht diese Grenze.

## Welche Kontakte entscheiden über die Reihenfolge?

Für jeden der 4 096 Kontakte multiplizieren wir den gelernten
Koeffizienten C mit dem Vorzeichen von 288 q − X. q ist der Bildwert und
X die Summe der verzögerten Unterrichtswerte an diesem Kontakt.
Bei gleichen Vorzeichen fällt der Beitrag aus K − W heraus.
Bei entgegengesetzten Vorzeichen zählt der Kopierbeitrag
doppelt. Ist nur eines der beiden Vorzeichen null, bleibt der
einzelne Beitrag mit dem jeweiligen Vorzeichen der Differenz.

Bei Just hinten stammen 104 832 der Differenz von 111 744
aus entgegengesetzten Vorzeichen. Die beiden einseitigen
Gruppen liefern je 3 456. Bei Next hinten kommt die ganze
Differenz aus 124 Kontakten mit entgegengesetzten Vorzeichen
und C ungleich null. 46 davon liefern zusammen +259 560,
die übrigen 78 zusammen −491 184.

Ein [Bildkanal](ordered_fields.py) bündelt 256 Musterpaare
bei festem Pixelabstand nach rechts (R) oder unten (D).
Bei Next hinten sind nur vier Kanaldifferenzen ungleich null.

| R48 | R64 | R96 | D96 |
|---:|---:|---:|---:|
| −2 664 | −6 120 | −18 504 | −204 336 |

Damit bleibt jede nichtnegative gewichtete Summe der 16
Differenzen höchstens null. Ein gemeinsamer Offset fällt aus
der Differenz heraus. Lean beweist diese Grenze für beliebige
reelle Kanalgewichte ab null. Sie gilt für die hier festgehaltenen
Kontakte und Bilder. Einzelne positive Kontaktbeiträge bleiben
innerhalb der Kanäle erhalten.

## Anschluss an H186

Beim Wechsel von Next zu Please ändern sich zugleich Wortlänge,
Buchstaben und die Lage der folgenden Wörter. [H186](H186.md) variiert gezielt
den Abstand nach Then im Unterricht und nach Also im Test
zwischen einem und drei Leerzeichen. Der Hauptvergleich zählt
vollständig gelöste Vierergruppen bei gleichen und verschiedenen
Abständen. Für die zusätzliche Stromanalyse zerlegt der
Lean-Satz `symmetrisch` die Wechselwirkung zwischen Unterricht
und Test in die Beiträge geänderter Koeffizienten und geänderter
Zentrierung. Ob die Tastenwahl davon abhängt, bleibt offen.

## Wiederholung

D bezeichnet den Ordner mit den geprüften Archiven. OUT ist
ein neuer Dateipfad außerhalb dieses Ordners.

```bash
export OPENBLAS_NUM_THREADS=1
python -B -m intrinsic.order_offset "$D" "$OUT"
python -B -m unittest intrinsic.test_order_offset
cd ../../NERVA_Math
lake env lean -j2 -DwarningAsError=true research/validation/CheckOrderOffset.lean
```

SHA-256 der lokalen Auswertung
`0fb8d6691a6471687700c39be3dc624e7fbfc30103865d268412d6e2d789a70a`.
