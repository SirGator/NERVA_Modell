# Persistenter nativer Timing-Zielhost

`nerva-debian-timing-goal-online` verarbeitet Erfahrungen nacheinander in derselben nativen Simulation. Er bindet den [optionalen Timing-Zielhost](../timing_native/README.md) unverändert ein. Dessen Rezeptorzellen, Delays, lokale Lernregel und Motorquorum werden wiederverwendet.

Der Aufrufer kann die sichtbare Wirkung direkt nach einer quittierten VM-Handlung erfassen, die Rezeptorimpulse bestimmen und genau eine Erfahrung einreichen. Eine spätere Zielprobe verzweigt den aktuellen neuronalen Zustand. Sie erhält ausschließlich die Zielimpulse und führt keine Lernänderung auf dem Hauptzweig aus. Der Host öffnet keine VM und sendet keine Tastendrücke. Die Zuordnung seiner Motorgruppe zu einer tatsächlichen Bedienaktion liegt beim Aufrufer.

## Protokoll

Der Prozess liest und beantwortet jeweils genau ein JSON-Objekt pro Zeile. Nach jeder Zeile gibt er die Antwort sofort aus. EOF beendet die Sitzung.

Initialisierung mit den zwei disjunkten Gruppen aus je acht sortierten Motorports:

```json
{"op":"init","seed":93531,"learning":true,"trace_enabled":true,"collapsed_delays":false,"motor_groups":{"a":[0,1,2,3,4,5,6,7],"b":[8,9,10,11,12,13,14,15]}}
```

Die Antwort enthält `op: "init"`, `cells`, `contacts`, `graph`, `wiring` und `quorum`. Die optionalen Schalter `trace_enabled` und `collapsed_delays` verwenden dieselben Standardwerte wie im Batch-Host.

Eine Erfahrung mit gemeldeter Motorquittung und beobachteter Wirkung:

```json
{"op":"experience","episode":{"motor_ports":[0,1,2,3,4,5,6,7],"pulses":[[1115,342],[1208,344],[2315,342]],"feedback_us":25000}}
```

Die Antwort enthält `{"op":"experience","trace":{…}}`. Der Zustand behält die Gewichte und neuronalen Spuren aus diesem Simulationsintervall für das nächste bei. Für Warten bleibt die Motorportliste leer. Die jeweilige Erfahrung dauert 64.000 µs Simulationszeit. Der physische Zeitabstand zwischen den Nachrichten setzt die Simulationsuhr nicht weiter. Rezeptorereignisse sind nach Zeit und Adresse sortierte Paare mit Adressen 0–383 und relativen Zeiten 0–3.000 µs. `feedback_us` liegt zwischen 0 und 54.000 µs.

Eine reine Zielprobe:

```json
{"op":"probe","goal":{"pulses":[[1115,342],[1208,344],[2315,342]],"feedback_us":25000}}
```

Die Antwort lautet `{"op":"probe","decision":{…}}`. `decision.choice` kann `a`, `b` oder `abstain` sein. `votes` und die Rohspikes der Rezeptor-, Merkmals- und Planmotorzellen bleiben zur Kontrolle erhalten. Eine Probe enthält keine externen Motorimpulse. Sie friert Lernen auf einem isolierten Fork ein und lässt die Hauptuhr unverändert.

Ungültige Eingaben, Anfragen vor Initialisierung und ein zweites `init` liefern `{"op":"error","message":"…"}`. Der bestehende Zustand bleibt dabei erhalten. Führt der Runtime-Aufruf eine Erfahrung nur teilweise aus, bleibt die Sitzung für weitere Operationen gesperrt. Der Prozess hält den Zustand im Arbeitsspeicher. Er bietet keinen Checkpoint-Export und keinen Zustandsreset über die Eingabeschnittstelle.

## Regression

Die Regression startet separate dauerhafte Prozesse für chronologischen und vertauschten Erwerb, deaktivierte Motorspur und gleichgesetzte Laufzeiten. Sie reicht alle 96 physischen Replay-Episoden einzeln ein und vergleicht jeden Rohtrace sowie alle anfänglichen und abschließenden Zielentscheidungen mit dem [veröffentlichten Batch-Archiv](../timing_native/results/observations.json.gz). Zwei Zwischenproben und absichtlich abgewiesene Nachrichten prüfen, ob der anschließende Akquisitionsverlauf unverändert bleibt. In vier vollständigen Sitzungen stimmten 384 Erwerbstraces und 168 anfängliche beziehungsweise abschließende Zielentscheidungen exakt mit dem Batch überein. Alle acht Zwischenproben wurden konsistent beantwortet.

Im Verzeichnis `research`:

```sh
CARGO_TARGET_DIR="$PWD/target" cargo test --offline --locked --manifest-path action_effect/debian_goal_choice/online_native/Cargo.toml
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/debian_goal_choice/online_native/Cargo.toml
PYTHONPATH=. python3 action_effect/debian_goal_choice/online_native/verify.py
```
