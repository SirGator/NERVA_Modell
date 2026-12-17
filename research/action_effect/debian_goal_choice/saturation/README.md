# Physisch quittierte Tasten bei sichtbarer Textsättigung

Der gekreuzte Sättigungseffekt trat in einem isolierten Debian-Gast zuverlässig
auf. Der vorhandene Differenzsensor verfehlte das Primärkriterium. Er erhielt
alle tatsächlichen Bildfolgen, erzeugte aber in allen **16 sichtbaren
Tasteneffekten** weder mit Faktor 1 noch mit Faktor 8 einen Differenzimpuls.

| Physische Bedingung | Fälle | Bestätigte HID-Taste | Verändertes RGB | Differenz ×8 aktiv |
| --- | ---: | ---: | ---: | ---: |
| Gegentaste im gesättigten Text | 16 | 16 | 16 | 0 |
| Gleiche Taste im gesättigten Text | 16 | 16 | 0 | 0 |
| Warteaufruf | 16 | 0 | 0 | 0 |
| Beobachtung ohne Aktuatoraufruf | 16 | 0 | 0 | 0 |

[Vorabplan](PLAN.md) · [Primärentscheidung](results/decision.json) · [Physische Einzelbedingungen](results/physical.csv) · [Tonische Messung](results/tonic.csv) · [Messarchiv](results/observations.json.gz)

In beiden seriell im selben Gast eingestellten Hintergründen trennten
die tonischen Vorbilder des gesättigten A- und B-Texts bereits am
gewöhnlichen Kontrasteingang die aktiven Adressen. Dieselbe Ausgangslage
lieferte unabhängig von der folgenden Taste exakt denselben Code.
Vor der Taste erzeugte die unmittelbare Differenzspur in allen 64
wiederholten Vorbildern null Pulse. Die stabilen Nachaufnahmen lagen
zwischen 92,8 und 97,7 ms nach Gelegenheitsbeginn. Für jeden Fall wurde die
ursprüngliche sichtbare Ausgangslage nach der Messung exakt wiederhergestellt.

Der räumliche Kontrast behielt den sichtbaren Tasteneffekt in allen 16
Fällen als exakte Spur bei. Die aktiven Adressen unterschieden sich
nur in acht Fällen bei Kontrast ×1 und in keinem Fall bei Kontrast ×8.
Das war eine externe Nachprüfung der gespeicherten Raster. Der
[separate signed Differenzaudit](../saturation_detail/README.md) prüft
den Verlust vor und an der Schwelle genauer.

Die beiden Hintergrundbedingungen stammen aus einem einzigen Gast.
Die Aufnahmen prüfen reale quittierte HID-Effekte und die
Sensorrepräsentation. Sie enthalten kein Lernen und keine Messung
einer nachgeschalteten neuronalen Reaktion.

Im Verzeichnis `research`:

```sh
PYTHONPATH=. python3 -m action_effect.debian_goal_choice.saturation.study verify
PYTHONPATH=. python3 -m action_effect.debian_goal_choice.saturation.study replay --private PFAD
```

Der zweite Aufruf reproduzierte alle nativen Pulsfolgen aus den privaten
vollständigen RGB-Aufnahmen. Er verwendet die unveränderte
`target/release/examples/baby1_sensor` und startet keinen Gast.
