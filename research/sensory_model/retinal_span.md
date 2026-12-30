# Wie groß muss das Umfeld eines Zeichenpixels sein?

Bei einem Abstand von bis zu **vier Pixeln**, mindestens acht
gleichartigen Nachbarimpulsen und einer schwächeren Hemmung der
Ausrichtung bleiben auf den vorhandenen Aufnahmen **63 von 63
Zeichenbildern** auch mit acht zusätzlichen hellen Pixeln erhalten.
Bei neun zusätzlichen Pixeln versagt die Ausrichtung in allen 63
Bildern. Die Werte stammen aus der Suche auf bekannten Bildern.

[Versuch](retinal_span.py) · [Schaltung][native] ·
[Archiv](results/retinal-span.jsonl.xz) · [Einzelwerte](results/retinal-span-estimates.json.gz) ·
[Nachrechnung](audit_retinal_span.py)

## Drei unabhängig veränderbare Eigenschaften

Die [erste Messung mit zwei Schichten](retinal_support.md) zeigte
zwei Ursachen für Fehler. Ab drei zusätzlichen Pixeln scheiterte
bereits der Vergleich mit der erwarteten Cursorbewegung. Außerdem
genügte eine Gruppe von drei Reizen, damit sich die Impulse nach
der Ausrichtung gegenseitig stützten.

**Ausrichtung.** Jeder Widerspruch zwischen gemessenem Reiz und
Vorhersage hemmt die betroffene Verschiebung. Bei einem Eingang
von 1,25 und Schwelle 1 bleiben rund 0,25 Spielraum.
Mit Stärke 0,10 reichen drei ferne Widersprüche für die Sperre.
Mit 0,03 sind es bei den gewählten Positionen neun. Eine zu
schwache Hemmung könnte mehrere Verschiebungen passieren lassen.
Dann sperrt die schon vorhandene Konfliktzelle die Weitergabe.

**Reichweite.** Für die erste Schicht reservieren wir um jeden
aktiven Ort ein Quadrat mit bis zu 80 Nachbarn. In der Mitte
liegt der betrachtete Pixel. Jeder aktivierte Nachbarkontakt
trägt knapp 0,01 bei. Alle übrigen Kontakte im Quadrat bleiben
stumm. Die ringförmige Kontrolle lässt die acht direkt angrenzenden
Pixel aus. Die zweite Schicht kann wie zuvor den unmittelbaren
Rand eines Strichs ergänzen.

**Anzahl.** Bei einem zentralen Gewicht von 0,985 braucht es
noch zwei passende Impulse, bei 0,925 acht. Acht zusätzliche
Pixel allein haben jeweils höchstens sieben Nachbarn in der
Störgruppe. Liegen echte Zeichenpixel in ihrer Nähe, gilt
diese Grenze für die Gesamtzahl passender Impulse nicht mehr.

Je Ansicht verwenden alle acht Varianten dieselbe Anzahl
Zellen und Kontakte. Die Netze umfassen zwischen 40.279 und
71.219 Zellen sowie 204.474 bis 380.746 Kontakte. Sie lernen
die Bewegung an einem h. Beide nachfolgenden Schichten haben in
diesem Versuch feste Gewichte.

## Wann die Störung durchkommt

Wir messen pro Spalte neun Zeichen in sieben Ansichten.
Die ersten vier Prüfungen verwenden den bewegten Cursor mit
Verschiebung um einen Pixel nach rechts und oben. Die letzte
Spalte verwendet dieselbe Verschiebung bei ruhendem Cursor.
Die zusätzliche Gruppe liegt weit entfernt vom Zeichen.

| Radius | Benötigte Nachbarn | Hemmung | Ohne Störung | 3 im Winkel | 8 zusammen | 8 verteilt | 8 zusammen bei ruhendem Cursor |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2 | 0,10 | 63 | 0 | 0 | 0 | 0 |
| 1 | 2 | 0,03 | 63 | 0 | 0 | 63 | 0 |
| 1 | 8 | 0,03 | 0 | 0 | 0 | 0 | 0 |
| 4 | 2 | 0,03 | 63 | 0 | 0 | 63 | 0 |
| 4 | 8 | 0,10 | 63 | 0 | 0 | 0 | 63 |
| 4 | 8 | 0,03 | **63** | **63** | **63** | **63** | **63** |
| 3 | 8 | 0,03 | 60 | 60 | 60 | 60 | 60 |
| 2 bis 4 | 8 | 0,03 | 54 | 54 | 54 | 54 | 54 |

Die Tabelle zählt identische Elektrodenmuster. Bei Radius drei
stimmen nur 59 der 63 Pixelfelder genau überein. Bei der
ringförmigen Kontrolle sind es 53. Jeweils ein fehlerhaftes
Feld bleibt bei der Messung auf 128 Elektroden unbemerkt.
Bei Radius vier und Hemmung 0,03 bleiben mit acht Nachbarn
alle 3.428 echten Pixel erhalten. Kein weiterer gelangt durch.
Dies gilt auch bei sieben negativen Zusatzpixeln.

Bei Radius eins und acht erforderlichen Nachbarn fehlen selbst
ohne Störung 2.409 echte Pixel. Bei Radius vier und zwei
erforderlichen Nachbarn gelangen alle 504 zusätzlichen Pixel
der Achtergruppen durch. Alle drei untersuchten Eigenschaften
tragen somit zum Ergebnis bei.

Die [unabhängige Prüfung](support_replay.py) vergleicht insgesamt
6.216 Darbietungen, 19.986.019 Impulse und 27.072 Gewichtsänderungen.
1.675.763 Impulse stammen aus den beiden Nachbarschichten.
Die Erhaltung der Bilder allein belegt noch keine richtige
Bewegungswahl.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/retinal-span
python3 -B -m sensory_model.retinal_span "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_retinal_span "$p.jsonl.xz" "$p-estimates.json.gz"
~~~

Für eine eigene Messung im Verzeichnis `research` genügen die
folgenden Befehle.

~~~sh
cargo build --release --locked --example sensory_organization
d=$(mktemp -d)
python3 -B -m sensory_model.retinal_span "$d/data.jsonl.xz" --estimates "$d/totals.json.gz" \
    --binary target/release/examples/sensory_organization --folder "$d/cases" --jobs 2
~~~

[native]: https://github.com/SirGator/NERVA_Modell/blob/d1748a0f95255430eaad97a599f1a3379e1e7093/research/examples/sensory_organization/foreground/support.rs
