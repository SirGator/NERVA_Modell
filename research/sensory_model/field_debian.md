# Die örtliche Hemmung braucht eine erkannte Bewegung

Bei einer Cursorbewegung bleiben in **63 von 63 Bildern** beide
Elektrodenmuster trotz acht heller Störpixel am Rand vollständig
erhalten. Ohne Cursorbewegung bleibt genau **eines von 63** erhalten.
Die Aufnahme des r in der Ansicht `zoom2` ist der einzige Erfolg
im Stillstand. In den übrigen Bildern bleiben insgesamt 483
zusätzliche Pixel aktiv.

Mit einer [weiteren Kontrastschicht](field_contrast.md) gelingen
bei dieser Störung inzwischen alle 63 ruhenden Bilder. In einer
zweiten Bildsammlung treten an der oberen Kante weitere Fehler auf.

[Versuch](field_debian.py) · [Archiv](results/field-debian.jsonl.xz) ·
[Einzelwerte](results/field-debian-estimates.json.gz) · [Nachrechnung](audit_field_debian.py)

## Von der Aufnahme zu den beiden Bildfeldern

Wir verwenden [sieben Debian-Ansichten](../sensory_field/README.md)
mit je neun Zeichen. Je Ansicht lernt die Vorstufe einmal an
der Änderung des Bilds beim Schreiben von h. Die Prüfungen
verschieben alle Bilder um einen Pixel nach rechts und einen
nach oben. Als Referenz dient dasselbe Zeichen ohne Cursorbewegung
am ursprünglichen Ort. Keine Prüfung verändert Gewichte.

Die Schaltung erhält die gemessenen RGB-Änderungen. Sie bildet
aus den verbleibenden Impulsen eine [gemischte räumliche
Messung](retinal_field.md) und eine lokale Messung. Jedes Bild
muss sämtliche 48 Elektroden der Referenz in der richtigen
Hälfte anregen. Ein zweites Maß vergleicht jeden einzelnen
positiven und negativen Pixel vor der Kompression. Beide Maße
liefern hier dieselben Fallzahlen.

## Störungen am Rand und in der Ferne

Alle drei Schaltungen besitzen je Ansicht gleich viele Zellen
und Kontakte. Die ersten beiden unterbrechen den Antrieb der
neuen hemmenden Zellen. Die dritte verwendet die in der
[Vorserie](field_focus.md) gewählte örtliche Freigabe mit
entgegengesetztem Vorzeichen. In der Tabelle stehen die Zahlen
vollständig erhaltener Bilder von jeweils 63.

| Cursor | Hemmung je Widerspruch | Örtliche Freigabe | Sauber | 8 am Rand | 8 fern | 16 fern | 17 fern |
|---|---:|---|---:|---:|---:|---:|---:|
| Bewegt | 0,030 | abgetrennt | 63 | 1 | 63 | 0 | 0 |
| Bewegt | 0,015 | abgetrennt | 63 | 1 | 63 | 0 | 0 |
| Bewegt | 0,015 | verbunden | 63 | **63** | 63 | **63** | 0 |
| Ruhend | 0,030 | abgetrennt | 63 | 1 | 63 | 0 | 0 |
| Ruhend | 0,015 | abgetrennt | 63 | 1 | 63 | 0 | 0 |
| Ruhend | 0,015 | verbunden | 63 | 1 | 63 | 0 | 0 |

Mit 16 hellen Pixeln in der Ferne schafft die geringere Hemmung
die Voraussetzung für eine richtige Ausrichtung. Erst die
örtliche Freigabe entfernt danach alle 1.008 Zusatzpixel.
Bei 17 Pixeln bleibt die Ausrichtung in allen 63 bewegten
Bildern aus. Im Stillstand gelangen alle 1.071 Zusatzpixel
durch die beiden Nachbarschichten. Dort fehlt der Impuls der
gewählten Verschiebung, der die örtliche Hemmung antreibt.

Das erklärt die Lücke zur [Demonstration mit wechselndem
Cursor](README.md#zwei-bildfelder-und-örtliche-hemmung-kombinieren).
Dort wechseln die Bilder der Folge zwischen beiden Bedingungen.
Bei der Vorstufe mit zwei Bildfeldern und örtlicher Hemmung
erreichen 192 von 384 Entscheidungen mit acht Randpixeln
die exakte innere Auswahl. 240 Bewegungen stimmen. Allein an
der Bewegung wäre ein Teil der Bildfehler unsichtbar geblieben.
Die Ansicht und die Bildmuster waren aus früheren Versuchen bekannt.

## Reproduktion

Die unabhängige Rekonstruktion kontrolliert 2.142 Darbietungen
mit 5.368.036 Impulsen, 10.152 Gewichtsänderungen und 67.812
gespeicherten Gewichten. Sie setzt die Störpixel aus der Lage
der Aufnahme zusammen und prüft beide Elektrodenmengen.

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/field-debian
python3 -B -m sensory_model.field_debian "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_field_debian "$p.jsonl.xz" "$p-estimates.json.gz"
~~~
