# Festgelegte Motorschwellen für die neuen Bilder

Aus den [35 bisherigen Zeichengruppen](results/retinal-roles.jsonl.xz)
folgt gemäß [Plan](GLYPH_PLAN.md) die **gemischte räumliche Messung**
als Hauptvergleich zur lokalen Messung. Die Werte stammen aus der
[offenen Kalibrierung](results/retinal-roles-thresholds.json.gz)
an den bekannten Bildern. Die angegebenen Trefferquoten sind
Schätzungen aus der gespeicherten Motorerregung.

| Messung | Untere Schwelle | Obere Schwelle | Richtige Bewegung | Stille bei ungeübten Zeichen | Mittel |
|---|---:|---:|---:|---:|---:|
| Lokal | 0,235 | 0,380 | 91,43 % | 86,98 % | 89,21 % |
| Eine Karte | 0,295 | 0,440 | 93,57 % | 99,68 % | 96,63 % |
| Zwei breite Karten | 0,290 | 0,435 | 82,62 % | 86,67 % | 84,64 % |
| Zwei schmale Karten | 0,240 | 0,385 | 90,48 % | 100,00 % | 95,24 % |
| Gemischte Karten | 0,260 | 0,405 | 94,52 % | 99,68 % | 97,10 % |

Die [neuen Vorlagen](results/glyph-inputs.json.gz) ergeben
jeweils 24 Elektrodenimpulse. In der doppelten breiten Karte
teilen sich t und f in der Übungsansicht mit Liberation Mono
dasselbe Muster. In der fetten Prüfvorlage gilt das für l und t.
Diese Fälle bleiben im [Versuch](glyph_roles.py). Die
[unabhängige Kontrolle](audit_glyph_field.py) vergleicht
die 96 Rasterbilder für alle fünf Messungen mit den
[archivierten Impulsen](results/glyph-field.jsonl.xz).
Sie umfasst 540 Darbietungen mit 389.925 Impulsen. Es gibt
hier keine Gewichtsänderungen in der Vorstufe.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/retinal-roles
python3 -B -m sensory_model.retinal_roles "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_retinal_roles "$p.jsonl.xz" "$p-estimates.json.gz"
python3 -B -m sensory_model.retinal_thresholds "$p.jsonl.xz" "$p-estimates.json.gz" "$p-thresholds.json.gz"
p=sensory_model/results/glyph-field
python3 -B -m sensory_model.glyph_field "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_glyph_field "$p.jsonl.xz" "$p-estimates.json.gz"
~~~

Der [Generator](glyph_inputs.py) zeichnet die Vorlagen aus
lokalen Schriftdateien. Für die Wiederholung der Messung reichen
die gespeicherten Kontraste aus. Die Schriften werden nur zum
erneuten Erzeugen der Kontraste benötigt.
