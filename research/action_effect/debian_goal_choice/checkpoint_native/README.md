# Dauerhafter Checkpoint für den nativen Timing-Zielhost

`nerva-debian-timing-goal-checkpoint` erweitert den [Online-Host](../online_native/README.md)
als separates Linux-Programm. Dieselben nativen Lernregeln und derselbe
Motor-Auslesepfad laufen nach einem neuen Prozessstart weiter. Die gespeicherten
Daten sind der serialisierte Core-Zustand und getrennte Laufzeitmetadaten
für Portbelegung, Konfiguration und Erfahrungssequenz. Der Checkpoint enthält
keine Zielauswahl des externen Versuchs, keine Gastdateien und kein VM-Abbild.

## JSON-Vertrag

Die Befehle `init` und `probe` entsprechen dem Online-Host. `init` antwortet mit
`next_sequence: 1`. Jede Erfahrung muss die exakt nächste Nummer tragen:

```json
{"op":"experience","sequence":1,"episode":{"motor_ports":[0,1,2,3,4,5,6,7],"pulses":[[1115,342],[1208,344],[2315,342]],"feedback_us":25000}}
```

Die Antwort enthält wieder den nativen `trace` sowie `next_sequence`.
`{"op":"status"}` gibt die Zahl abgeschlossener Erfahrungen, die nächste Sequenz,
die Simulationszeit und den Unterbrechungszustand zurück. Eine wiederholte oder
übersprungene Sequenz wird ohne erneute Anwendung zurückgewiesen. Die
Sequenzprüfung gilt auch nach Wiederaufnahme. Eine abgewiesene Erfahrung
verändert den Zustand vor der nächsten gültigen Eingabe nicht. Ist eine
Erfahrung erst innerhalb der nativen Simulation fehlgeschlagen, bleibt die
Sitzung wie im Online-Host gegen weitere Zustandsänderungen gesperrt.

```json
{"op":"save","path":"/tmp/nerva-run/mid.nerva","expected_next":49}
```

`expected_next` kann weggelassen werden. Falls gesetzt, muss die Nummer mit
dem aktuellen Zustand übereinstimmen. Das Zielverzeichnis muss existieren.
Eine Datei mit diesem Namen darf noch nicht existieren. Der Host schreibt
zuerst eine private temporäre Datei im selben Verzeichnis, synchronisiert
sie, veröffentlicht sie ohne Überschreibmöglichkeit und synchronisiert
anschließend den Verzeichniseintrag. Der Rückgabewert enthält unter anderem
`bytes`, `checkpoint_hash`, `motor_groups` und `next_sequence`. Der
`checkpoint_hash` ist die 16-stellige hexadezimale FNV-1a-Prüfsumme der
serialisierten Nutzdaten für lokale Fehlererkennung. Die Regressionsmessung
dokumentiert zusätzlich SHA-256 der vollständigen Datei.

```json
{"op":"resume","path":"/tmp/nerva-run/mid.nerva","motor_groups":{"a":[0,1,2,3,4,5,6,7],"b":[8,9,10,11,12,13,14,15]},"expected_hash":"<checkpoint_hash aus save>"}
```

`resume` ist nur in einem uninitialisierten Prozess zulässig. Die Portbindung
muss dem Checkpoint exakt entsprechen. `expected_hash` ist optional und
erlaubt das Festlegen auf den erwarteten Checkpoint. `{"op":"verify","path":"…"}`
prüft read-only Format, Größe, Prüfsumme, native Core-Invarianten und die
feste Graphstruktur, ohne eine Sitzung zu initialisieren oder zu ändern.
Es akzeptiert ebenfalls das optionale `expected_hash`. Lokale reguläre
Eingabedateien sind auf 64 MiB begrenzt. Symlinks und andere Dateitypen
werden abgewiesen.

Der Host rekonstruiert beim Laden den exakten Startgraphen aus Netzseed und
Delay-Konfiguration. Er vergleicht alle Zellen und alle Kontaktidentitäten,
Endpunkte, Laufzeiten und festen Parameter. Gelernte Gewichte dürfen sich
innerhalb der im Modell definierten Schranken unterscheiden. Der Core prüft
separat numerische Zustände und Scheduler-Referenzen. Der gespeicherte
Zeitschritt muss einem vollständig abgeschlossenen Erfahrungsintervall
entsprechen. Ein Checkpoint gilt gemeinsam mit der passenden externen
Gast- und Eingabechronik. Ein späterer Gastzustand wird durch Wiederaufnahme
des neuronalen Checkpoints nicht zurückgesetzt.

## Überprüfung

Die Regression pausiert während einer veröffentlichten 96-Episoden-Serie
nach Episode 48, beendet den Hostprozess und setzt die zweite Hälfte in
einem frischen Prozess fort. Sie vergleicht alle späteren Rohtraces und
Zielentscheidungen mit einem gleichzeitig ausgeführten ununterbrochenen
Lauf und dem veröffentlichten Batch-Archiv. Die Probe am Speicherpunkt
wird am wiederaufgenommenen Zustand erneut geprüft. Die 48 verbleibenden
Rohtraces, alle 21 abschließenden Ziele und die Zwischenprobe stimmten exakt
überein. Die Checkpoint-Datei hatte 17.510.741 Bytes. Zusätzliche Kontrollen
decken fehlerhafte Portbindungen, doppelte und übersprungene Sequenzen,
doppelte Speicherziele, falsche Prüfsummen, Übergröße, gekürzte Dateien
und einen absichtlich veränderten Graphen mit gültiger Prüfsumme ab.

Im Verzeichnis `research`:

```sh
CARGO_TARGET_DIR="$PWD/target" cargo test --offline --locked --manifest-path action_effect/debian_goal_choice/checkpoint_native/Cargo.toml
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/debian_goal_choice/checkpoint_native/Cargo.toml
PYTHONPATH=. python3 action_effect/debian_goal_choice/checkpoint_native/verify.py
```

Der Regressionslauf schreibt ausschließlich in einem temporären Verzeichnis.
In [verification.json](results/verification.json) stehen Messwerte und
Dateihashes. Checkpoint-Blobs werden nicht versioniert.
