# Acht entfernte Zusatzpixel bleiben bei 96 neuen Bildern ohne Wirkung

Bei allen **96 von 96** Vorlagen bleiben nach einer
Cursorbewegung und acht zusätzlichen hellen Pixeln an einem
entfernten Ort genau dieselben 24 Elektroden aktiv wie beim
ruhenden Original. Auch jedes einzelne Pixel des Zeichens
bleibt erhalten. Die vorher festgelegte Grenze lag bei 92.
Acht helle Pixel direkt am Rand lassen dieses Ergebnis auf
**4 von 96** fallen.

[Plan](FIELD_TRANSFER_PLAN.md) · [Versuch](field_transfer.py) ·
[Archiv](results/field-transfer.jsonl.xz) · [Einzelwerte](results/field-transfer-estimates.json.gz) ·
[Nachrechnung](audit_field_transfer.py)

## Wie die Vorstufe lernt und was wir prüfen

Die [festgelegten Nachbarschichten](retinal_span.md) wurden an
den vorhandenen Desktopbildern ausgewählt. Jetzt prüfen wir
[16 andere Buchstaben in je sechs Ansichten](GLYPH_PLAN.md).
Die Bildänderungen entstehen aus lokal gerasterten Schriftzeichen
und zwei nebeneinanderliegenden Rechtecken von jeweils 16 mal
20 Pixeln. Das Netz übt einmal die Cursorbewegung. Danach bleiben
die Gewichte unverändert. Wir versetzen die Bewegung um einen
Pixel nach rechts und einen nach oben. Das Ziel ist das
vollständige Muster des ursprünglichen Zeichens.

Die Tabelle zählt für jede Bedingung, bei wie vielen der 96
Vorlagen die gesamte Elektrodenmenge stimmt. Die erste Zahlenkolonne
zählt dieselbe Vorlage sowohl im ruhenden Bild als auch mit acht
entfernten hellen Pixeln nach der Bewegung. Ohne Bewegung stimmt
das Muster bei allen Bedingungen 96 Mal.

| Nachbarschichten | Hemmung je Widerspruch | Übung | Ruhend und 8 hell fern | Bewegung allein | 8 dunkel fern | 8 hell am Rand | 8 dunkel am Rand | 9 hell fern |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| Keine | 0,10 | Cursor | 0 | 96 | 0 | 0 | 0 | 0 |
| Keine | 0,03 | Cursor | 0 | 96 | 0 | 0 | 0 | 0 |
| Zwei | 0,10 | Cursor | 0 | 96 | 0 | 0 | 0 | 0 |
| Zwei | 0,03 | Cursor | **96** | **96** | **96** | **4** | **96** | **0** |
| Zwei | 0,03 | Cursor und f | 80 | 82 | 80 | 4 | 80 | 0 |

## Was die Kontrollen zeigen

- **Ausrichtung.** Bei Hemmung 0,10 genügen die acht zusätzlichen
  Pixel, um die passende Verschiebung zu sperren. Bei 0,03 gelingt
  die Ausrichtung in allen 96 Bildern. Ohne Nachbarschichten bleiben
  dann alle 768 zusätzlichen Pixel erhalten und jedes gemessene
  Elektrodenmuster ändert sich. Bei neun Pixeln scheitert die
  Ausrichtung auch mit 0,03.
- **Räumliche Nähe.** Nach erfolgreicher Ausrichtung vermitteln
  die Schichten gegenseitige Unterstützung gleichgerichteter
  Impulse. Am Rand bleiben deshalb 729 von 768 zusätzlichen hellen
  Pixeln aktiv. Kein echtes Zeichenpixel fehlt. Nur beim l in vier
  Ansichten bleibt das Elektrodenmuster exakt. Negative
  Zusatzimpulse am selben Ort passieren die Schichten nie.
- **Erste Erfahrung.** Zeigen wir schon beim Lernen das f, treten
  die zusätzlichen Ausfälle mit entfernten Pixeln ausschließlich
  in der fetten Ansicht auf. Dort scheitern alle 16 Zeichen an der
  Ausrichtung. Ohne Störpixel bleiben dort zwei Elektrodenmuster
  erhalten. Die fünf übrigen Ansichten erfüllen beide Kontrollen
  vollständig.

Wir messen die Reizweiterleitung bis zur Elektrode. Die Leistung
der [nachfolgenden Bewegungsauswahl](glyph_roles.md) bleibt eine
eigene Frage. Eine naheliegende Folgeprüfung nutzt die gelernte
Bewegungsvorhersage zur räumlichen Hemmung außerhalb der
vorhergesagten Änderung. Dabei kann ein echtes Zeichen am Rand
ebenfalls an Information verlieren.

## Reproduktion

Die unabhängige Rekonstruktion prüft 3.450 Darbietungen mit
14.734.399 Impulsen, 19.185 Gewichtsänderungen und 94.656
gespeicherten Gewichten. Sie setzt die Rechtecke und die
Störpixel erneut zusammen und prüft die gewählten Elektroden.

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/field-transfer
python3 -B -m sensory_model.field_transfer "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_field_transfer "$p.jsonl.xz" "$p-estimates.json.gz"
~~~
