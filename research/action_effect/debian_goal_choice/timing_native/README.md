# Inverse Aktionswahl aus gleich dosierten Debian-Zeitreizen

Der native Graph erreichte **8/8 vollständige Zieltripel** nach chronologischem Erwerb. Bei einem vorgegebenen visuellen Effekt reaktivierte er die zugehörige Motorgruppe aus der Zeitstruktur der Rezeptorpulse. Beide Tastenziele erreichten je acht von acht Stimmen bei null Stimmen für die andere Gruppe. Warten war in 8/8 Tripeln stumm. Nach vollständig vertauschtem Erwerb kehrten sich alle 8/8 Entscheidungen um.

[Vorabplan](PLAN.md) · [Primärentscheidung](results/decision.json) · [Auswertung](results/summary.csv) · [Einzelproben](results/trials.csv) · [Rohspikes](results/observations.json.gz)

| Erwerbsarm | Vollständige Tripel gemäß physischer Zuordnung | Gemäß umgekehrter Zuordnung | Stummes Warten |
| --- | ---: | ---: | ---: |
| Chronologisch | 8/8 | 0/8 | 8/8 |
| Eingefroren | 0/8 | 0/8 | 8/8 |
| Ohne verzögerte Motorspur | 0/8 | 0/8 | 8/8 |
| Ausbalanciert gemischt | 0/8 | 0/8 | 8/8 |
| Vertauscht | 0/8 | 8/8 | 8/8 |
| Gleiche Laufzeiten der Zeitbank | 0/8 | 0/8 | 8/8 |

Vor Erwerb fiel in allen acht nativen Zieltripeln die Wahl auf Enthaltung. Die gleich dosierten A- und B-Effekte bestanden jeweils aus drei Rezeptorpulsen mit gleichen Adressen und unterschiedlicher Zeitstruktur. Die feste [Koinzidenzbank](../../debian_timing/README.md) wandelte sie in unterschiedliche aktive Merkmalszellen um. Während des Erwerbs bestätigten die Rohspikes jeden vorgesehenen Motorport bei 22.000 µs und dessen Planmotorspur bei 31.500 µs. Bei deaktivierter Spur fehlte das spätere Signal trotz unveränderter Motor- und Sensorimpulse. In der ausschließlich visuellen Zielprobe gab es keinen Motorimpuls. Das native Planquorum trat bei 26.931 µs für A und 26.901 µs für B auf, etwa 4,6 ms vor der Zeitlage der beim Erwerb verwendeten Spur. Alle Proben waren eingefroren.

Die sechs Vergleichsarme erhielten dieselben 8.480 Zellen und 274.192 Kontakte. Der gemischte Arm änderte Gewichte, ohne danach ein Tastenziel bis zum Quorum zu reaktivieren. Der Eingriff mit gleichen Laufzeiten ließ in diesem Aufbau bereits die sensorischen Merkmalsantworten ausfallen. Die gegenläufige Wahl nach vertauschtem Erwerb trennt gelernte Zuordnung von einer vorgegebenen Zuordnung im Sensorpfad.

| Gehaltene Probe nach chronologischem Erwerb | Vollständige Zieltripel |
| --- | ---: |
| Physische Aufnahmen mit neuem Hintergrund und Präfix | 8/8 |
| Synthetischer gemeinsamer Zeitversatz um ±40 µs | 8/8 |
| Synthetischer relativer Zeitversatz je nach Adresse um ±1 µs | 8/8 |
| Synthetischer Versatz um eine Kachel | 0/4 |

Die beiden gehaltenen physischen Zustände ergeben dieselben differentiellen Rezeptorraster wie die Erwerbszustände. Die vier Netzstarts und zwei physischen Aufnahmen prüfen Wiederholbarkeit eines Paars von Zeitcodes. Die zwei kleinen synthetischen Zeitinterventionen blieben in denselben Lag-Slots. Beim räumlichen Versatz entstand wieder ein sensorisches Merkmal, aber an einem anderen Träger. Das erworbene Motorquorum übertrug sich nicht. Dieser Offlineversuch prüft die Wahl zu einem vorgegebenen Ziel aus physisch gewonnenen Daten. Er selbst führt keine gewählte Taste in Debian aus und prüft keine selbstständige Zielbildung.

## Schnittstelle und Reproduktion

Der separate Host `nerva-debian-timing-goal-choice` übernimmt `seed`, `learning`, das optionale `trace_enabled`, `motor_groups`, `episodes` und `probes` des bisherigen inversen Hosts. Neu ist `collapsed_delays` mit Standardwert `false`. Der Erst-/Wiederholungspfad des alten Hosts behält seinen bisherigen `veto`-Schalter. Der Timing-Host liefert `choice` und `votes` sowie die Raster `motors`, `receptors`, `features` und `plan`. `wiring` enthält den initialen Kontaktbestand ohne Laufzeiten, `graph` schließt sie mit ein.

Im Verzeichnis `research`:

```sh
CARGO_TARGET_DIR="$PWD/target" cargo test --offline --locked --manifest-path action_effect/debian_goal_choice/timing_native/Cargo.toml
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/debian_goal_choice/timing_native/Cargo.toml
PYTHONPATH=. python3 action_effect/debian_goal_choice/timing_native/study.py verify
PYTHONPATH=. python3 action_effect/debian_goal_choice/timing_native/study.py replay
```

Die Reproduktion verwendet die archivierten physischen Pulssequenzen. Sie benötigt keine privaten RGB-Aufnahmen und startet keine VM.
