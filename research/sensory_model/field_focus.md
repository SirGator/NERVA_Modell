# Wenn die Vorhersage den Bildrand festlegt

Die neue Schaltung hält bei acht hellen Störpixeln am Rand
**96 von 96** Elektrodenmustern unverändert. Ohne die lokale
Hemmung gelingen genau vier. Die gleiche Hemmung schneidet aber
echte Zeichen ab, sobald sie über den gelernten Rand hinausragen.

![Gemessene Pixel am linken Rand beim fetten z](../sensory_organization/figures/focus.svg)

[Versuch](field_focus.py) · [Schaltung](../examples/sensory_organization/foreground/alignment.rs) ·
[Archiv](results/field-focus.jsonl.xz) · [Einzelwerte](results/field-focus-estimates.json.gz) ·
[Unabhängige Prüfung](audit_field_focus.py)

## Wie die lokale Hemmung entsteht

Auf die [vorherige Prüfung](field_transfer.md) folgt eine
offene Suche an denselben 16 Zeichen in sechs Ansichten. Die
Vorstufe sieht einmal die Cursorbewegung ohne Zeichen. Danach
bleiben die Gewichte eingefroren. Alle sieben Schaltungen haben
gleich viele Zellen und Kontakte. Die gelernte Vorhersage und
die beiden Nachbarschichten stimmen überein.

Für jeden Bildort kommen zwei hemmende Zellen hinzu, eine je
Kontrastrichtung. Wählt das Netz eine Verschiebung, erreicht
ein gemeinsamer Impuls jede dieser Zellen. Gleichzeitig kann
die ausgerichtete Vorhersage am selben Ort diesen Impuls
unterdrücken. Das geschieht nach 301 µs. Fehlt die passende
Vorhersage, hemmt die Zelle nach 341 µs die Weiterleitung aus
der zweiten Nachbarschicht. Ohne gewählte Verschiebung bleibt
der neue Weg inaktiv.

Ein helles Zeichen auf dem vorher dunklen Teil des Cursorfeldes
verringert die erwartete Verdunklung. Darum wird der positive
Restimpuls dort durch die negative Vorhersage freigegeben.
Bei gleicher Polarität oder ohne örtliche Freigabe gehen
selbst bei sauberer Bewegung alle 96 Muster verloren. Die
Kontrolle mit abgetrenntem Eingang behält alle 96.

## Wie viele Störpixel sind möglich?

Die Tabelle zählt vollständig richtige Elektrodenmuster von 96.
Der Wert in der zweiten Spalte gibt die Hemmung der jeweiligen
Verschiebung durch einen örtlichen Widerspruch an. Zusätzliche
Pixel sind hier hell. Im ruhenden Bild ohne Zusatz stimmen bei
allen Varianten alle Muster.

| Örtliche Freigabe | Hemmung | Bewegung allein | 8 am Rand | 8 fern | 9 fern | 16 fern | 17 fern | 24 fern | 26 fern |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Eingang abgetrennt | 0,015 | 96 | 4 | 96 | 0 | 0 | 0 | 0 | 0 |
| Keine | 0,015 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Gleiches Vorzeichen | 0,015 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Gegenzeichen | 0,030 | 96 | 96 | 96 | 0 | 0 | 0 | 0 | 0 |
| **Gegenzeichen** | **0,015** | **96** | **96** | **96** | **96** | **96** | 0 | 0 | 0 |
| Gegenzeichen | 0,010 | 92 | 96 | 96 | 96 | 96 | 96 | 96 | 0 |
| Gegenzeichen | 0,005 | 0 | 0 | 0 | 0 | 0 | 0 | 90 | 94 |

Bei 0,015 gelingt die Ausrichtung bis einschließlich des
geprüften Blocks aus 16 entfernten Pixeln. Bei 17 bleibt
jede Verschiebung unter der Schwelle. Am Rand bleiben in der
abgetrennten Kontrolle 729 helle Störpixel erhalten. Mit der
örtlichen Freigabe verschwinden alle, und jedes Zeichenpixel
bleibt erhalten. Acht dunkle Pixel am Rand entfernt bereits
die abgetrennte Kontrolle vollständig.

Bei 0,010 melden sich in vier sauberen Bildern mehrere
Verschiebungen zugleich, bei 0,005 in allen 96. Dann sperrt die
Konkurrenz die Ausrichtung. Zusatzpixel können den Konflikt
auflösen, indem sie schwächere Kandidaten unter die Schwelle
drücken. Das erklärt den Anstieg bei großen Störungen.

## Wenn das Zeichen selbst die Grenze überschreitet

Wir verschieben das Zeichen ohne zusätzliche Pixel um vier
Pixel nach links gegenüber dem Cursor. Bei 0,015 gelingt die
Ausrichtung noch in 37 Bildern. Die abgetrennte Kontrolle
überträgt diese 37 Zeichen vollständig. Die lokale Hemmung
entfernt in denselben Bildern **415 echte Pixel**. Kein einziges
Muster bleibt exakt. Bei 36 Pixeln Versatz scheitert bereits
die Ausrichtung in beiden Varianten.

Der Vorteil setzt damit eine räumliche Beziehung zwischen Ziel
und vorhergesagter Bewegung voraus. Die Bilder dieser Suche
eignen sich zur Wahl eines Versuchsmodus. Ob der Gewinn auch
am Ende einer längeren Kette bis zu den Motorzellen sichtbar
bleibt, erfordert eine eigene Messung.

## Reproduktion

Die unabhängige Rekonstruktion kontrolliert 8.190 Darbietungen
mit 47.615.353 Impulsen, darunter 7.045.938 in den zusätzlichen
hemmenden Zellen. Sie prüft 26.880 Gewichtsänderungen und
221.816 gespeicherte Gewichte.

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/field-focus
python3 -B -m sensory_model.field_focus "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_field_focus "$p.jsonl.xz" "$p-estimates.json.gz"
python3 -B -m sensory_organization.focus_figure
~~~
