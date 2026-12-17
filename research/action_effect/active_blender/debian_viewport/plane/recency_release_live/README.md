# Frühe motorische Freigabe im Blender-Gast

Die intakte Freigabe erreichte 6 Kamerastellungen und 10 neue gerichtete
Übergänge. Mit unterbrochenem Hemmungsweg waren es 5 und 4. Beide Arme
bewegten die Kamera 16-mal. Damit erfüllte der intakte Arm das vorab
festgelegte Erkundungskriterium dieses gepaarten Piloten. [Sitzungen](results/sessions.csv)

| Bedingung | Stellungen | Neue Übergänge | Neue horizontale Übergänge | Bewegungen / 32 | Randanschläge | Warten |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Frühe Freigabe, Hemmungsweg intakt | 6 | 10 | 6 | 16 | 16 | 0 |
| Frühe Freigabe, Hemmungsweg unterbrochen | 5 | 4 | 3 | 16 | 16 | 0 |

Netzstart 95821 durchlief in zwei frischen Debian-Gästen denselben archivierten
Vorlauf mit 16 bestätigten Erfahrungen. Anschließend wählte jeder Arm 32-mal.
Beide Arme nutzten die neue Freigabeschaltung und dieselben Budgets. Beim
Schnitt wurden die hemmenden Ankünfte an der Freigabezelle unterbrochen.
[Vorab festgelegter Versuchsplan](PLAN.md)

## Erste abweichende Wahl bei gleichem Bild

Beide Arme bewegten die Kamera zunächst nach oben. Der intakte Arm erhöhte
dabei ausschließlich an diesem Motorport die Gewichte von 115 Kontakten.
Der Schnittarm meldete null Änderungen an der Wiederholungsspur. Vor der
zweiten Wahl waren die Bildhashes und tonischen Rezeptorimpulse gleich.
Im Schnittarm gewann `up` mit 19.001 µs. Im intakten Arm erreichte `up`
sein Quorum erst bei 35.001 µs. Die drei anderen Quorumszeiten blieben
gleich und `right` gewann mit 19.081 µs. Beide Gäste bestätigten die jeweils
ausgeführte Bewegung. [Quoren und Gewichte](results/summary.json), [Einzelne Schritte](results/steps.csv)

Im früheren Live-Pilot mit gestaffelter Erregung verzeichnete der intakte Arm
6 Stellungen, 8 neue Übergänge, 15 Bewegungen und 10 Wartefälle. Der damalige
Zufallsarm erreichte 14 Stellungen, 20 neue Übergänge und 23 Bewegungen.
Das sind frühere Aufnahmen. Beide neuen Arme hatten null Wartefälle, und
ihre späteren Besuchsverläufe unterschieden sich. Der Vergleich umfasst
einen Netzstart und eine Szene. [Früherer Live-Pilot](../recency_live/README.md)

Die optische Markermessung bestätigte alle 64 Gelegenheiten. Alle 32
Kamerabewegungen und keine der 32 stationären Gelegenheiten lieferten
phasische Rezeptorimpulse. [Optische Messungen](results/pixels.json.gz)

## Reproduktion

Aus `NERVA_Modell/research` laufen die gezielten Tests und die Auswertung des
öffentlichen Archivs ohne VM, Rohbilder oder nativen Host.

```bash
pilot=action_effect.active_blender.debian_viewport.plane.recency_release_live
python3 -B -m unittest "$pilot.test_release_live"
python3 -B -m "$pilot.verify" verify
```

Mit `--binary "$native_host"` wiederholt `verify` die 32 archivierten
Übungsschritte und alle 64 nativen Vorschlags- und Quittungspaare bytegenau.
Verwendet wurde das Paket `research/action_effect/affordance_native_opponent`
aus `945446bc9558a982d20a56359cc7f2d63ece0430`, Binär-SHA-256
`b8f412c04bc4eb5814e639cd49918ad8ef93a27ced8b8ac3612dec41a8831612`.
[Quellstand des nativen Hosts](https://github.com/SirGator/NERVA_Modell/tree/945446bc9558a982d20a56359cc7f2d63ece0430/research/action_effect/affordance_native_opponent)

Der Laborabgleich ergänzt `--private "$private_run" --pilot "$prior_capture"`
und `--assets "$guest_assets"` mit `--binary`. Er prüft die originalen
QMP-Quittungen, Bilder und daraus neu berechneten Rezeptorfolgen. Für eine
frische Aufnahme zeigt `capture --help` die Angaben zum vorhandenen
Debian-Mediensatz. Das öffentliche Archiv enthält Reizpakete, native Antworten,
Messwerte und Prüfsummen. Die originalen RGB-Bilder verbleiben im privaten
Labor. [Reiz- und Antwortarchiv](results/observations.json.gz)
