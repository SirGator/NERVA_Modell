# LR-0090-I · Abruf gleich dosierter Debian-Effekte aus relativen Spikezeiten

Die native Verzögerungsbank trennte die realen A- und B-Effekte auf der Ausgabeebene. **4/4 Netzstarts** lernten aus der chronologischen Kopplung, die beiden passenden Ausgabemuster allein aus der Aktionskopie zu reaktivieren. Vor dem Erwerb, bei eingefrorenem Lernen, ausbalanciert gemischter Zuordnung und gleichgesetzten Delay-Slots gelang das jeweils in **0/4** Fällen. Jeder Arm verwendete 24.608 Zellen, 161.296 Kontakte und 192 Rezeptorimpulse pro Erwerbsverlauf.

[Vorabplan](PLAN.md) · [Primärentscheidung](results/decision.json) · [Zusammenfassung](results/summary.csv) · [Trial-Auswertung](results/trials.csv) · [Native Raster](results/observations.json.gz)

## Von der Reizzeit zum abrufbaren Zellmuster

Die [physisch erfassten A- und B-Effekte](../debian_trajectories/README.md) erzeugten je drei Pulse an genau denselben Adressen. Auf der verwendeten Sensorkachel traf der erste Puls an Adresse 344 bei A 93 µs und bei B 108 µs nach dem ersten Puls an 342 ein. Die native Schaltung erhielt die vollständigen Raster. Die für jede Kachel und jedes gleichpolige Farbpaar identische Verzögerungsbasis löste in diesem Fall die Slots bei 96 und 112 µs aus. Die Ausgabemengen bestanden jeweils aus genau einer anderen Zelle. Die Signale lassen sich deshalb an dieser Stelle auch bei gleicher Gesamtaktivität unterscheiden.

| Bedingung | Frühe Ausgabe A | Frühe Ausgabe B | Vollständiger Abruf |
| --- | --- | --- | ---: |
| Chronologisch | Zelle 7198 | Zelle 7199 | 4/4 |
| Eingefroren | stumm | stumm | 0/4 |
| Gemischte Zuordnung | 7198 und 7199 | 7198 und 7199 | 0/4 |
| Gleiche Laufzeiten | stumm | stumm | 0/4 |

Die vollständige motorisch ausgelöste Ausgabe lag bei 23.100 µs, knapp 3 ms vor dem frühesten möglichen realen Rezeptorimpuls. In den Abrufproben blieb die Sensorik stumm. Warten war still. Eine kausale Kopieverschiebung verzögerte die Ausgabe auf 43.100 µs und ließ das vorher festgelegte frühe Fenster still. Der gemischte Arm lernte beide Repräsentationen für beide Quittungen. Seine Aktivität reichte daher für selektiven Abruf nicht aus. Beim Eingriff in die Delaybasis waren die Sensorpulse selbst weiter unterscheidbar, doch die native nachgeschaltete Referenzausgabe blieb aus.

## Replikation und Geltungsbereich

| Probe nach chronologischem Erwerb | Unterschiedliche sensorische Ausgabereferenzen | Vollständiger Abruf |
| --- | ---: | ---: |
| Physisch gehaltene erste Schritte | 64/64 | 64/64 |
| Physisch gehaltene zweite Schritte | 128/128 | 128/128 |
| Alle Pulse um ±40 µs versetzt | 8/8 | 8/8 |
| Alternierende Adressen relativ um ±1 µs versetzt | 8/8 | 8/8 |
| Gleiches Raster eine Sensorkachel rechts | 4/4 | 0/4 |

Alle physischen gehaltenen Szenen ergaben denselben A/B/Warten-Zeitcode wie der Erwerb. Die 64 und 128 Prüfungen zeigen Wiederholung über die aufgezeichneten Ausgangslagen und jeweils vier Netzstarts. Sie liefern keine unabhängigen neuen Zeitcodes. Die gezielten kleinen Zeitverschiebungen und der räumliche Versatz sind synthetische Probeinterventionen. Der räumlich verschobene sensorische Input blieb trennbar, aktivierte aber andere Zellen als das zuvor gelernte motorische Muster.

Der Versuch zeigt, dass lokale Plastizität einen vorgelagerten nativen Zeitcode mit einer Aktionskopie verknüpfen und nachgeschaltete Zellen vor Rückmeldung aktivieren kann. Die Detektoren und die symmetrische Laufzeitbasis sind vorgegeben. Lernen veränderte die Verbindungen von Aktionskopie zu Vorhersage. Der Versuch zeigt weder Erwerb dieser Detektoren noch Übertragung auf neue räumliche Träger, selbst gewählte Aktionen oder ein geschlossenes System im laufenden Debian-Desktop.

## Reproduktion

Im Verzeichnis `research`:

```sh
CARGO_TARGET_DIR="$PWD/target" cargo test --offline --locked --manifest-path action_effect/debian_timing/Cargo.toml
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/debian_timing/Cargo.toml
PYTHONPATH=. python3 action_effect/debian_timing/study.py verify
PYTHONPATH=. python3 action_effect/debian_timing/study.py replay
```

Der optionale Host `target/release/nerva-debian-timing` verwendet die [bisherige JSON-Replay-Schnittstelle](../debian_recall/PROTOCOL.md) mit einem zusätzlichen erforderlichen booleschen Feld `collapsed_delays`. Im Ergebnis prüft `wiring` die festen Kontakte ohne Laufzeiten, `graph` schließt sie mit ein. Die Zellindexdarstellung der drei tieferen Ebenen folgt der Kachel-, Farbpaar- und Lag-Reihenfolge in [main.rs](src/main.rs). Der alte Host bleibt separat. Für Wiederholung genügen die veröffentlichten Impuls- und Versuchsarchive.
