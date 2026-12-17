# Zwei bis vier Motorgruppen

Der native Kontextmotor kann zwei bis vier gleich große Motorgruppen betreiben. Jede Gruppe erhält acht individuelle Motorzellen. Der Host gibt einen Vorschlag aus, wenn eine Gruppe im Auslesefenster sechs verschiedene Motorzellen rekrutiert und ihr Quorum mindestens 390 µs vor dem nächstschnelleren liegt. Bei fehlendem Quorum oder einem geringeren Abstand folgt `"wait"`. Die Zuordnung zu physischen Tasten liegt beim aufrufenden Experiment.

`init.motor_groups` akzeptiert das bekannte Objekt mit `a` und `b` oder ein Array mit zwei bis vier Gruppen. Zu K Gruppen gehören die individuellen Ports 0 bis 8K−1, jeweils genau einmal und innerhalb jeder Gruppe aufsteigend sortiert. Ein Array wählt das folgende Protokoll.

| Feld | Indexierte Gruppen |
| --- | --- |
| `propose.action`, `probe.action`, `feedback.motor` | Ganzzahliger Gruppenindex oder `"wait"` |
| `quorum_us`, `brakes` | Arrays in Gruppenreihenfolge |
| `spikes` | Relative Zeit in µs und individueller Motorport |
| `motor_copy` | Relative Zeit in µs und quittierter Gruppenindex |

`feedback.motor` quittiert die tatsächlich ausgeführte Aktion. Versuchskontrollen können daher einen anderen Port ausführen als den nativen Vorschlag. Bei `"wait"` fehlt die Aktionskopie. Der Versuch kann weiterhin einen sensorischen Rücklauf bei `"wait"` melden. Die Modi `local`, `frozen`, `copy_off`, `legacy` und `late` teilen bei gleichem K denselben Graphen. `field`, `field_global` und `field_raw` behalten ihren bisherigen räumlichen Beobachtungsbereich.

| Gruppen | Zellen | Synapsenkontakte |
| ---: | ---: | ---: |
| 2 | 26.997 | 87.952 |
| 3 | 35.455 | 121.752 |
| 4 | 43.913 | 155.552 |

Die drei räumlichen Modi ergänzen in jeder Zeile 64 Beobachtungszellen und 384 Kontakte. Jede weitere Motorgruppe ergänzt acht Motorzellen, je eine Aktionskopie- und Motorhemmzelle sowie für jede der 8.448 tonischen Merkmalszellen eine lokale Hemmzelle mit vier Kontakten. Acht weitere Kontakte verbinden die Motorhemmzelle mit ihrer Gruppe. Die Lernregel verwendet dieselben lokalen Eingänge und Zeitfenster wie beim A/B-Modell. Die Graphkosten steigen mit jeder Gruppe. Vergleiche von Lernkontrollen halten deshalb die Gruppenzahl fest.

## Überprüfung

In 24 indexierten Testverläufen wurden alle Gruppenzahlen und alle acht Modi geprüft. In sechs synthetischen Erfahrungen ohne sensorische Folge konnte der lokale Modus ausschließlich die Hemmung der quittierten Gruppe verstärken. Es gab 15 Gewichtsänderungen und danach ein Hemmspike dieser Gruppe in der Probe. Eingefrorene Läufe und unterbrochene Aktionskopien änderten die Gewichte nicht. Der Test prüft die Adressierung der lokalen Regel anhand kontrolliert aufgeprägter Aktionen.

Die 60 archivierten A/B-Verläufe und 72 räumlichen Verläufe reproduzierten ihre gespeicherten nativen Ausgaben exakt. Ein zusätzlicher Vergleich reproduzierte in allen acht Modi die benannten A/B-Antworten bytegenau über zwei Binärdateien. [Ursprünglicher A/B-Versuch](README.md) · [Räumlicher Referenzversuch](../adaptive_spatial/README.md)

```bash
CARGO_TARGET_DIR="$PWD/target" cargo test --offline --locked --release --manifest-path action_effect/debian_goal_choice/adaptive_motor/Cargo.toml
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/debian_goal_choice/adaptive_motor/Cargo.toml
python3 -B -m action_effect.debian_goal_choice.adaptive_motor.check_ports
```

Für den Bytevergleich akzeptiert `check_ports` eine aus Revision `0707af2` gebaute Referenzdatei über `--baseline`. Revision `7d7cc9b` stellt die zuerst verwendete Viergruppen-Binärquelle für den Vergleich über `--prior-indexed` bereit. Der anschließende Protokollfix betrifft die Formaterkennung zweigliedriger Arrays.
