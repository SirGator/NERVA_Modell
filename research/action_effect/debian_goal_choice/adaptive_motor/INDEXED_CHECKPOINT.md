# Checkpoints für zwei bis vier Motorgruppen

Der optionale Host speichert den nativen Netzwerkzustand nach einer vollständig verarbeiteten Rückmeldung. Die Ablage enthält die neuronalen Zustände, synaptischen Zustände und Gewichte, bereits geplante Ankünfte, lokale Reserven und noch offene Lernevidenz. Beim Wiederaufnehmen müssen Startwert, Modus, Motorgruppen, Merkmalsweg, Schutzregel und Nummer der abgeschlossenen Entscheidung übereinstimmen. Die Vorlage prüft Zellen, Kontakte, Leitungszeiten, feste Gewichte und gesperrte Pfade. Das Netzwerk läuft anschließend bei der nächsten Entscheidung weiter.

`save` erwartet einen noch unbenutzten privaten Ablagepfad und die abgeschlossene Entscheidung in `expected_completed`. Die Antwort liefert `checkpoint_hash` und die Nummer der nächsten Entscheidung. `resume` benötigt einen neuen Hostprozess und denselben Pfad, die Speicherquittung und die Initialisierungsparameter des ursprünglichen Prozesses. Das versionierte Binärformat bewahrt die Unterscheidung zwischen benannten und indizierten Motorgruppen. Die ältere geordnete Zweigruppenversion verwendet ihren eigenen Host und ihr eigenes Format.

Die Kennung in `checkpoint/file.rs` versioniert die Serialisierung und die Bedeutung der gespeicherten Zustände. Eine inkompatible Änderung an der lokalen Lernregel oder den Zeiteinheiten erfordert eine neue Kennung.

```json
{"op":"save","path":"/tmp/nerva-run/state.bin","expected_completed":200}
```

Der Rust-Test verarbeitet vor und nach Wiederherstellung bestätigte Rückmeldungen über vier Ports. Die nachfolgenden Ausgaben und die beiden Abschlussdateien müssen exakt übereinstimmen. Eine Wiederaufnahme mit abweichender Eingangsführung wird zurückgewiesen. Die Reproduktion des physischen Leseraum-Replays gehört zur zusammengehörigen Versuchsauswertung im Hauptbranch. Der Checkpoint speichert das neuronale Gewebe. Eine physische Gastsitzung besitzt einen eigenen fortlaufenden Zustand und muss an derselben Gelegenheit wieder angebunden werden.

```bash
CARGO_TARGET_DIR="$PWD/research/target" cargo test --offline --locked --release --manifest-path research/action_effect/debian_goal_choice/adaptive_motor/Cargo.toml
```
