# Gelernte Auswahl aus einem sensorischen Ziel

Nach dem Erwerb wählte das native Gewebe in **24/24** archivierten
Debian-Tripeln die passende Motorgruppe zu beiden sensorischen Zielen.
Warten blieb in allen 24 Fällen stumm. Nach vertauschter Zuordnung im
Erwerb kehrte sich die Auswahl in **24/24** um. Vor dem Erwerb,
bei eingefrorenen Gewichten und ohne verzögerte Motoraktivität trat kein
einziges korrektes Paar auf. Jede Probe erhielt ausschließlich die
Rezeptorimpulse des Zielübergangs. Die Auswertung löste keine VM-Aktion aus.
[Vorabplan](PLAN.md) · [Primärkriterium](results/decision.json) ·
[Alle Probeentscheidungen](results/trials.csv)

| Erwerbsarm | Normale Zuordnung | Umgekehrte Zuordnung | Ruhiges Warten |
| --- | ---: | ---: | ---: |
| Chronologisch | 24/24 | 0/24 | 24/24 |
| Eingefroren | 0/24 | 0/24 | 24/24 |
| Sensorische Folgen vertauscht | 0/24 | 24/24 | 24/24 |
| Verzögerte Motoraktivität unterbrochen | 0/24 | 0/24 | 24/24 |
| Erst- und Wiederholungswege ohne Hemmung | 0/24 | 0/24 | 24/24 |
| Nur der erste Impuls je Rezeptor | 0/24 | 0/24 | 24/24 |

Ohne die lokale Hemmung und nach der Beschränkung auf den ersten Impuls
erreichten in beiden Armen je **48/48** A- und B-Proben beide Quoren.
Sie ergaben daher Enthaltung. In der Kontrollgruppe mit unterbrochener
Motoraktivität blieben die Ziele dagegen in allen Proben unterhalb beider
Quoren. Die beiden Fehlerarten und die Gewichtsereignisse sind in den
[Armzählungen](results/summary.csv) getrennt erfasst.

## Erwerb und Reichweite

Eine tatsächliche Motorentladung aktiviert den zugehörigen Planmotorport
über einen festen verzögerten Kontakt. Die Paarplastizität nutzt die
vorangehenden sensorischen Ankünfte und die lokale Entladungszeit an jedem
Kontakt von den sensorischen Merkmalszellen zu den Planmotorzellen. Die
externe Auswertung zählt die verschiedenen entladenen Planmotorzellen erst
nach der Probe je registrierter Gruppe.

Das Modell verwendet eine vorgegebene, für alle Rezeptoren gleiche
Signalverarbeitung. Der konfigurierte lokale Hemmweg kann einen späten
Erstcode bei einer Wiederholung unterdrücken. Damit unterscheidet der
Eingang die archivierten Zielimpulsformen, bevor die lernbare Projektion
eine Aktionsbeziehung erwirbt. Der gleich dosierte Arm mit nur je zwei
frühen Impulsen zeigt, dass dieser Eingang die feinen Zeitunterschiede
für die Auswahl nicht nutzte. Die sechs Debian-Szenen besitzen dieselbe
vollständige Impulsform. Die vier gepaarten Netzstarts prüfen die
Wiederholbarkeit bei neuen Ausgangsgewichten und Positionen. Transfer auf
andere visuelle Impulsformen, wechselnde Ausgangslagen und Folgen aus
mehreren Aktionen gehört nicht zum bestandenen Kriterium.
[Archiv der ursprünglichen Rezeptorfolgen](../../../baby1_copy/sensory_effect/README.md)

## Batches für einen physischen Treiber

`nerva-debian-goal-choice` liest einen JSON-Auftrag von stdin und schreibt
ein JSON-Ergebnis nach stdout. Nach jedem Prozessstart beginnt ein neuer
reproduzierbarer Graph. Eine Folge von Erwerbsepisoden verändert denselben
Zustand. Jede Probe wird vor und nach Erwerb von einem eigenen,
eingefrorenen Fork verarbeitet.

```json
{
  "seed": 93521,
  "learning": true,
  "trace_enabled": true,
  "veto": true,
  "motor_groups": {"a": [0,1,2,3,4,5,6,7], "b": [8,9,10,11,12,13,14,15]},
  "episodes": [
    {"motor_ports": [0,1,2,3,4,5,6,7], "pulses": [[1175,342],[1248,344]], "feedback_us": 25000}
  ],
  "probes": [
    {"pulses": [[1175,342],[1248,344]], "feedback_us": 25000},
    {"pulses": [], "feedback_us": 25000}
  ]
}
```

- `motor_groups` registriert die Aktionsidentität außerhalb der Simulation.
  Es sind zwei disjunkte Gruppen mit je acht sortierten Ports aus 0–15
  erforderlich. `motor_ports` enthält die quittierten Ports einer einzelnen
  realen Erwerbserfahrung. Die leere Liste steht für Warten.
- `pulses` enthält strikt lexikografisch sortierte Paare aus Zeit relativ
  zum Bildbeginn in 0–3.000 µs und Adresse in 0–383. Die feste Impulsamplitude
  beträgt 1,125. `feedback_us` ist der Bildbeginn relativ zum Episodenstart
  in 0–54.000 µs. Bei `25000` entspricht die Zeitordnung dem geprüften
  Protokoll. Die Zielimpulse sind die Differenz zwischen Vorbild und
  gewünschtem Folgebild, keine unverarbeitete Einzelaufnahme.
- `trace_enabled` und `veto` sind optional und standardmäßig aktiv. Bei
  Deaktivierung bleibt die Kontaktzahl gleich. Zielproben erlauben nur die
  Feldnamen `pulses` und `feedback_us`.
- `before` und `after` liefern je Probe `choice` als `a`, `b` oder `abstain`,
  die Stimmen `votes.a` und `votes.b` sowie Spikepaare `[µs,Index]` für
  `motors`, `receptors`, `onsets`, `features`, `inhibition` und `plan`.
  `changes` zählt protokollierte Gewichtsänderungen. In `acquisition` stehen
  die gleichen Spurfelder ohne Auslese. `graph` ist der Hash des
  Ausgangsgraphen vor den Eingriffen, `quorum` beträgt sechs. Insgesamt
  besitzt der Graph 1.952 Zellen und 14.608 Kontaktplätze.

Aus `NERVA_Modell/research` reproduzieren die Befehle beide Rust-Tests und
die 144 nativen Erwerbsläufe, einschließlich des Vergleichs aller
archivierten Spikefolgen und Zählungen der Gewichtsänderungen.

```bash
cargo test --offline --locked --release --manifest-path action_effect/debian_goal_choice/native/Cargo.toml --target-dir target
cargo build --offline --locked --release --manifest-path action_effect/debian_goal_choice/native/Cargo.toml --target-dir target
python3 -m action_effect.debian_goal_choice.native.study verify
python3 -m action_effect.debian_goal_choice.native.study replay
```
