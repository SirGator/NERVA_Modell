# H222 · Die Terminalansicht beeinflusst die Pause, das Zielwort die erste Taste

[Plan](H222.md) · [Nachlauf](release_factors.py) · [Tests](test_release_factors.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/6589e6a3a7fcbb82c8a8bcb2074cb46832314026/research/validation/CheckReleaseFactors.lean)

**Solange das bisherige Ergebnis sichtbar blieb, reichte der
Wechsel zwischen „contents“ und „location“ in keinem der acht
Fälle aus, um die Hemmung zu lösen.** Mit leerem Terminal
verschwand die Hemmung in allen acht Fällen bei beiden Texten.
Dort änderte allein der Austausch der Wortpixel die erste Wahl
jedes Mal von l zu p oder von p zu l.

## Vier Bilder ab jedem der acht Endzustände

Wir übernahmen für jeden Vergleich denselben vollständigen
Endzustand einer regulären Prüfung von [H220](H220-results.md).
Auch die Kopie der letzten Handlung war identisch. Wir änderten
nur die Sensorbilder für ein einziges zusätzliches Fenster und
ließen das gespeicherte Netz einschließlich der Hemmung
unverändert. Kein Tastenvorschlag erreichte den Gast.

| Sichtbarer Text | Terminal | Hemmung aktiv | Relaisankünfte | Motorimpulse | Ausgelesene Wahl |
|---|---|---:|---:|---:|---|
| Bisheriges Ziel | Bisheriges Ergebnis | 8/8 | 0 | 0 | Acht Pausen |
| Anderes Ziel | Bisheriges Ergebnis | 8/8 | 0 | 0 | Acht Pausen |
| Bisheriges Ziel | Leer | 0/8 | 64 | 1 762 | Achtmal passend zum bisherigen Ziel |
| Anderes Ziel | Leer | 0/8 | 64 | 2 394 | Achtmal passend zum anderen Ziel |

Die erste und vierte Zeile reproduzierten alle 16 gespeicherten
Beobachtungen aus [H221](H221-results.md) einschließlich
der einzelnen Kanalwerte. Die dritte Zeile verwendete das
tatsächliche Anfangsbild des ursprünglichen Auftrags. Für die
zweite Zeile tauschten wir im Nachlauf ausschließlich die
unterschiedlichen Pixel des Zielworts gegen die des Partners.
Nur diese Ansicht wurde für die Kontrolle zusammengesetzt.

Der Wortwechsel betraf 2 032 RGB-Pixel in den Zeilen 87 bis
116. Nach der regulären Abschwächung blieben 2 000 Sensorpixel
verschieden. Das Leeren des Terminals veränderte in den Zeilen
264 bis 320 nach `ls` 5 169 und nach `pwd` 1 898 Sensorpixel.
Beide Änderungen waren räumlich getrennt. Das Labor prüfte die
Positionen und die komplette sichtbare Textzeile nachträglich.

## Einordnung

Bei leerem Terminal feuerten jeweils alle 29 Motorzellen. Die
ursprüngliche lokale Antwort blieb in allen 32 Fenstern stumm.
Sämtliche zusätzlichen erregenden Relaisankünfte kamen aus der
gelernten Vorhersage. Auf „contents“ folgte l, auf „location“
p. Bei sichtbarem Ergebnis blieben sowohl die erregenden
Relaisankünfte als auch die Motorimpulse aus. [H221](H221-results.md)
prüfte zusätzlich das Abtrennen der Hemmung beim unveränderten
Ergebnisbild. Für das zusammengesetzte Bild fehlt dieser Eingriff.

Lean zeigt für die beobachtete Tabelle, dass weder das Wort
allein noch die Ansicht allein alle vier Ausgaben erklärt.
Im Modell mit einer Freigabe je Ansicht und einer Tastenwahl
je Wort ist die Zuordnung auf diesen vier Fällen eindeutig.
Das ist eine Aussage über das beobachtbare Verhalten. Andere
innere Abläufe können genau dieselbe Tabelle ergeben und bei
einem neuen Wortpaar anders reagieren.

Für die Nutzung im Gast bleibt eine wichtige Grenze. Ein
neuer Text bei weiterhin sichtbarer Ausgabe könnte unbeantwortet
bleiben. Wir haben hier weder selbstständiges Leeren des
Terminals noch das Bearbeiten einer zweiten Aufgabe gemessen.
Auch die richtige erste Taste bei leerem Terminal belegt kein
allgemeines Sprachverständnis.

## Wiederholung

Ab `research/` mit den privaten H220-Archiven und dem vollständigen
H221-Ergebnis. Für den Nachlauf eine auf 8 GiB begrenzte Gruppe
ohne Swap und einen freien Ausgabepfad verwenden.

```sh
python -B -m unittest intrinsic.test_release_factors
python -B -m intrinsic.release_factors "$INTR/H220" "$INTR/setup-H222/results.json"
```

Der höchste erfasste Prozessspeicher betrug 340 975 616 Bytes.
SHA-256 der Auswertung
`7dfd8da30fe9b0a473e2b1ae0c91b7fcc87c4db915a372a47dd92c0efe821f1b`.
