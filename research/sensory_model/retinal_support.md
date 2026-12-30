# Wann die Nachbarschaft einen Strich rettet

Bei einem oder zwei zusätzlichen Pixeln erhalten **zwei aufeinanderfolgende
Zellschichten alle 63 Zeichenbilder**. Das gilt für das gesamte Feld der
übertragenen Pixel und alle 24 Elektroden der [gemischten räumlichen
Messung](retinal_field.md). Ohne seitliche Kontakte der zweiten Schicht
gehen neun echte Pixel in sechs Bildern verloren. Darunter sind die
beiden Enden des unteren Strichs von i.

[Versuch](retinal_support.py) · [Schaltung][native] ·
[Archiv](results/retinal-support.jsonl.xz) · [Einzelwerte](results/retinal-support-estimates.json.gz) ·
[Nachrechnung](audit_retinal_support.py)

![Das i mit fehlenden, erhaltenen und zusätzlichen Pixeln sowie die Zahl unveränderter Bilder](../sensory_organization/figures/retinal_support.svg)

## Was die Schichten tun

Je Ansicht lernt das Netz die Cursorbewegung an einer Darbietung
von h. Die Vorhersage und ihre Korrektur ergeben nach 301 µs
ein Feld positiver und negativer Restimpulse. Die beiden neuen
Schichten erhalten ausschließlich diese Impulse. Sie verwenden
die vorhandenen NERVA-Zellen mit Schwelle 1 und getrennte Wege
für positiven und negativen Kontrast.

1. In der ersten Schicht trifft der lokale Impuls mit Stärke
   0,88 und jeder gleichartige Nachbar mit knapp 0,08 ein. Ein
   zentraler Impuls und mindestens zwei der acht Nachbarn lösen
   nach 321 µs einen Impuls aus. Die acht Nachbarn zusammen
   reichen ohne zentralen Impuls nicht aus.
2. In der zweiten Schicht hat der ursprüngliche Impuls Stärke
   0,94. Ein Impuls aus der ersten Schicht am gleichen Ort oder
   unmittelbar daneben ergänzt knapp 0,08. So kann auch der
   schwach gestützte Rand eines Strichs nach 341 µs feuern.
   Ohne den eigenen ursprünglichen Impuls bleibt die Zelle still.
3. Die Elektroden messen die zweite Schicht. Die Abbildung in
   eine breite und eine schmale Karte bleibt in allen Versuchen
   gleich. Ein Name oder ein erwartetes Bild ist für die beiden
   Schichten nicht verfügbar.

Pro aktivem Bildausschnitt liegen für alle sechs Bedingungen
dieselben Kontaktplätze und Zellen vor. Im kleinsten Netz sind
das 35.587 Zellen und 131.058 Kontakte, im größten 66.527 und
247.726. Das umfasst auch die Vorstufe. Bei der direkten
Kontrolle geben beide Schichten jeden lokalen Impuls weiter.
Die erste Schicht kann außerdem durch Veränderung des zentralen
Gewichts einen Nachbarn (0,96) oder drei Nachbarn (0,80) verlangen.

## Was zusätzliches Lernen verändert

Bei der lernenden Variante können sich die Verbindungen von
jedem Restimpuls zur ersten Schicht am gleichen Ort durch die
vorhandene Paarplastizität verstärken. Nach einer Darbietung
haben 3.155 Kontakte über sieben Ansichten ihr Gewicht von 0,88
auf rund 0,99015 erhöht. An diesen Orten genügt jetzt schon
ein gleichartiger Nachbar.

| Zusatzreiz nach der Cursorverschiebung | Feste Schichten / 63 | Mit lokaler Plastizität / 63 |
|---|---:|---:|
| Keiner | 63 | 63 |
| Ein ferner negativer oder positiver Pixel | je 63 | je 63 |
| Zwei ferne negative oder positive Pixel | je 63 | je 63 |
| Zwei positive Pixel am früheren Cursorort | 63 | 63 |
| Zwei negative Pixel am früheren Cursorort | 63 | **0** |
| Drei positive Pixel in einer Ecke | 0 | 0 |

Die beiden negativen Zusatzpixel liegen an der linken Kante des
ursprünglichen Cursors. Nach dem Wechsel um einen Pixel nach
rechts und einen nach oben überdecken sie keinen Bildwechsel.
Alle 126 Zusatzpixel gelangen nach der Lernphase durch. Von
1.512 Elektrodenimpulsen stimmen 778 mit der sauberen Vorlage
überein. Das Vorzeichen und die Position der frühen Erfahrung
bestimmen damit eine konkrete Schwachstelle.

## Zwei verschiedene Fehler bei drei Pixeln

Bei drei entfernten positiven Pixeln im Winkel scheitert die
vorgelagerte Ausrichtung der bewegten Aufnahme in allen 63
Bildern. Die nachfolgenden Schichten sehen schon ein falsches
Eingangsfeld. Bei **ruhendem** Cursor gelangt dagegen eine
horizontale Dreierreihe durch die beiden Schichten. Ihre Mitte
erhält zwei Nachbarimpulse. Bei zwei positiven und einem
negativen Pixel im Winkel bleibt die Übertragung in allen
63 Fällen exakt. Ein Quadrat aus vier gleichartigen Pixeln
wird in allen 63 Fällen weitergeleitet.

Die [unabhängige Nachrechnung](support_replay.py) prüft
4.662 Darbietungen mit 13.554.192 Impulsen, darunter 848.208
in den beiden neuen Schichten. Sie vergleicht 23.459 Änderungen
und 107.544 Endgewichte. Die Messung betrifft die Vorstufe.
Die Wirkung auf unbekannte Schriftbilder und Bewegungen wird
gesondert geprüft.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/retinal-support
python3 -B -m sensory_model.retinal_support "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_retinal_support "$p.jsonl.xz" "$p-estimates.json.gz"
python3 -B -m sensory_organization.retinal_support_figure
~~~

Eine neue Messung lässt sich im Verzeichnis `research` starten.

~~~sh
cargo build --release --locked --example sensory_organization
d=$(mktemp -d)
python3 -B -m sensory_model.retinal_support "$d/data.jsonl.xz" --estimates "$d/totals.json.gz" \
    --binary target/release/examples/sensory_organization --folder "$d/cases" --jobs 2
~~~

[native]: https://github.com/SirGator/NERVA_Modell/blob/daf762e3519dd99ded57c6c6484cefda6d2ac5b2/research/examples/sensory_organization/foreground/support.rs
