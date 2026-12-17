# Wiederholungshemmung im geschlossenen Blender-Versuch

Die lokale Hemmung veränderte die native Auswahl. Das intakte Netzwerk besuchte
6 der 25 Kamerastellungen und erschloss 8 neue gerichtete Übergänge. Mit
unterbrochenem Hemmungsweg waren es 5 Stellungen und 4 Übergänge. Die
Gleichverteilung erreichte 14 Stellungen und 20 Übergänge. Damit verfehlte die
Regel das vorab festgelegte Erkundungskriterium. [Versuchsplan](PLAN.md)

| Bedingung | Stellungen | Neue Übergänge | Neue horizontale Übergänge | Bewegungen / 32 | Randanschläge | Warten |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Intakte Hemmung, lernend | 6 | 8 | 4 | 15 | 7 | 10 |
| Hemmungsweg unterbrochen, lernend | 5 | 4 | 3 | 16 | 16 | 0 |
| Intakte Schaltung, eingefroren | 3 | 1 | 0 | 2 | 30 | 0 |
| Gleichverteilte Pfeiltasten | 14 | 20 | 9 | 23 | 9 | 0 |

Stellungen schließen die Mitte ein. Als neu zählen gerichtete Übergänge, die
außerhalb der acht gemeinsamen Übungswege lagen und in der Sitzung erstmals
auftraten. Alle drei nativen Arme begannen mit Netzstart 95821, 13.135 Zellen
und 1.222.040 Kontakten. Sie erhielten je 16 identische archivierte Erfahrungen.
Der bisherige Aktionswirkungspfad war in allen drei Armen aktiv. Der freie
Sitzungsverlauf erhielt jeweils frische Blender-Bilder aus einem eigenen
isolierten Debian-Gast. [Sitzungen](results/sessions.csv)

## Motorische Auswahl

Bei der ersten freien Bewegung wählten alle drei nativen Arme `up`. Bis dahin
waren alle neuen Spurgewichte null. Die aktuell bestätigte Bewegung änderte im
intakten Arm 115 Kontakte ausschließlich an diesem Motorport. Seine gemeldete
Gewichtssumme betrug rund 0,207. Die beiden Kontrollarme behielten null
Änderungen an der Wiederholungsspur. [Technische Ergebnisse](results/summary.json)

Der intakte Arm setzte alle vier Pfeiltasten ein. Der Schnittarm verwendete drei
und der eingefrorene Arm ausschließlich `up`. Bei allen 10 Wartegelegenheiten
des intakten Arms lagen die beiden frühesten Quoren nur 10–30 µs auseinander.
Für eine Wahl verlangt der Host mindestens 50 µs Abstand. Über die gesamten
Sitzungen lagen im intakten Arm 112 von 128 möglichen Portquoren vor 30 ms,
9 später und 7 fehlten. Im Schnittarm waren es 93, 20 und 15. Eingefroren
traten alle 128 Quoren spät auf. Diese Häufigkeiten beschreiben die jeweiligen
Besuchsverläufe nach Beginn der freien Wahl. [Schrittweise Quoren](results/steps.csv)

Alle Gäste starteten mit demselben Bildhash. Die optische Markermessung stimmte
bei allen 128 Gelegenheiten mit der quittierten Kamerabewegung beziehungsweise
dem Stillstand überein. Alle 56 Bewegungen und keine der 72 stationären
Gelegenheiten lieferten phasische Rezeptorimpulse. Bei zwei Randanschlägen im
Zufallsarm änderten sich ein beziehungsweise drei Pixel um höchstens eine
Kanalstufe, jeweils ohne phasische Impulse. Ein einzelner gepaarter Netzstart in
einer Szene erlaubt keine Schätzung über weitere Netzstarts oder Szenen.
[Optische Messungen](results/pixels.json.gz)

## Reproduktion

Aus `NERVA_Modell/research` laufen die drei gezielten Tests und die Auswertung
des öffentlichen Archivs ohne VM, Rohbilder oder Rust-Host.

```bash
pilot=action_effect.active_blender.debian_viewport.plane.recency_live
python3 -B -m unittest "$pilot.test_recency_live"
python3 -B -m "$pilot.verify" verify
```

Mit `--binary "$native_host"` wiederholt `verify` zusätzlich alle 48 archivierten
Übungserfahrungen und alle 96 nativen Vorschlags- und Quittungspaare. Der
verwendete Host stammt aus `872848d4cad1e78fc43fef24c581ce8a3416c8da`, dem
Paket `research/action_effect/affordance_native_opponent`. Der Bytevergleich
verlangt die Binärdatei mit SHA-256
`0e543e0aa51b33ad4fc73c004cf7218316ca954e7c736af67601761c01ff906c`.
[Nativer Quellstand](https://github.com/SirGator/NERVA_Modell/tree/872848d4cad1e78fc43fef24c581ce8a3416c8da/research/action_effect/affordance_native_opponent)

Für den Laborabgleich `--private "$private_run" --pilot "$prior_capture"` und
`--assets "$guest_assets"` mit `--binary` ergänzen. Das prüft zusätzlich die
originalen QMP-Quittungen, Bilder und daraus neu berechneten Rezeptorfolgen.
`capture --help` zeigt die Eingaben für eine frische Aufnahme mit dem bestehenden
Debian-Mediensatz. Das öffentliche Archiv enthält Reizpakete, native Antworten,
Messwerte und Prüfsummen. Die originalen RGB-Bilder verbleiben im privaten Labor.
[Reiz- und Antwortarchiv](results/observations.json.gz)
