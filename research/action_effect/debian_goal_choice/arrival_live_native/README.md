# Persistenter Host für lokale Ankunftsbestätigung

`nerva-debian-goal-arrival-live` verarbeitet eingereichte Erfahrungen
fortlaufend in derselben Rust-Simulation. Er übernimmt Rezeptor- und
Merkmalsgewebe, Ablauf eines Erfahrungsfensters, Motorquorum, Diagnosefork
und Inventar aus dem bisherigen nativen Zielhost. Die Ankunftsregel und
ihre vier experimentellen Zustände entsprechen dem veröffentlichten
Batch-Versuch.
[Nativer Zielhost](../native/README.md) · [Ankunftsversuch](../arrival/README.md)

## Protokoll

Der Prozess liest ein UTF-8-JSON-Objekt pro Zeile, schreibt unmittelbar ein
JSON-Objekt als Antwort und hält den Zustand bis zum Ende der Eingabe.

```json
{"op":"init","seed":93601,"mode":"confirmed","motor_groups":{"a":[0,1,2,3,4,5,6,7],"b":[8,9,10,11,12,13,14,15]}}
{"op":"experience","episode":{"motor_ports":[0,1,2,3,4,5,6,7],"pulses":[[1175,342],[1248,344]],"feedback_us":25000}}
{"op":"probe","goal":{"pulses":[[1175,342],[1248,344]],"feedback_us":25000}}
```

- `init` akzeptiert zwei disjunkte Gruppen mit je acht verschiedenen,
  aufsteigend sortierten Anschlüssen von 0 bis 15. Die Antwort enthält
  `op`, `cells`, `contacts`, `graph` und `quorum`. Das Inventar des
  Ausgangsgraphen bezieht sich auf den Netzstart vor dem jeweiligen
  Eingriff. Es umfasst 1.952 Zellen, 14.608 Kontaktplätze und ein Quorum
  von sechs Zellen pro Gruppe.
- `experience` übernimmt die Motorquittung als sortierte Liste
  verschiedener Ports. Die leere Liste steht für Warten. `pulses` enthält
  strikt lexikografisch sortierte Paare aus Zeit ab Bildbeginn in
  0–3.000 µs und Rezeptoradresse in 0–383. `feedback_us` bezeichnet den
  Bildbeginn im Simulationsintervall und liegt zwischen 0 und 54.000 µs.
  Jedes Intervall dauert 64.000 µs. Die Antwort enthält `trace` mit den
  nativen `motors`, `receptors`, `onsets`, `features`, `inhibition`, `plan`
  und der Anzahl `changes`. Zwischen Nachrichten bleibt die
  Simulationsuhr stehen.
- `probe` verarbeitet ausschließlich `pulses` und `feedback_us` auf
  einem eingefrorenen Fork des aktuellen Zustands. Die Antwort enthält
  `decision` mit den Spikefolgen, `votes` und `choice` (`a`, `b` oder
  `abstain`). Der Aufrufer ordnet die Gruppe bei Bedarf einer physischen
  Aktion zu. Uhr, Spuren und Gewichte des fortgesetzten Zustands bleiben
  bei der Probe erhalten.

`pair` nutzt die bisherige Paarplastizität. `confirmed` nutzt das
Ankunftsfenster von 8.000 µs mit Potenzierung 0,030 und Depression 0,022.
Es berücksichtigt an jeder Planmotorzelle deren ankommende Kopie und
lokale Merkmalskontakte. `disconnected` trennt diese Motor-zu-Plan-Kontakte
bei derselben Regel. `frozen` hält die Gewichte bei intakter Verbindung
fest. Die Kontrollarme verwenden dieselbe Zahl von Kontaktplätzen.

Bei unzulässigen Nachrichten liefert der Host ein `error`-Objekt mit
`message`. Dazu gehören ungültige Port- oder Rezeptordaten, Anfragen ohne
Initialisierung und ein zweites `init`. Solche Eingabefehler wirken sich
auf spätere gültige Nachrichten nicht aus. Ein Runtime-Fehler nach dem
Beginn eines Erfahrungsfensters sperrt weitere Sitzungsoperationen.

## Wiederholung

Der Vergleich reicht alle veröffentlichten 360 Erfahrungsfenster pro
Verlauf einzeln ein und vergleicht jeden Rohtrace sowie alle drei Ziele
vor Erwerb und an sechs folgenden Prüfpunkten. Er fügt ungültige
Erfahrungsdaten und eine zweite Initialisierung ein, bevor er die
folgenden Proben mit dem unveränderten Batch-Archiv vergleicht.
In allen 96 Sitzungen stimmten 34.560 Erfahrungstraces und 2.016
Probeentscheidungen einschließlich ihrer Spikefolgen exakt überein.

Aus `NERVA_Modell/research`:

```bash
cargo test --offline --locked --release --manifest-path action_effect/debian_goal_choice/arrival_live_native/Cargo.toml --target-dir target
cargo build --offline --locked --release --manifest-path action_effect/debian_goal_choice/arrival_live_native/Cargo.toml --target-dir target
python3 -B -m action_effect.debian_goal_choice.arrival_live_native.verify
```
