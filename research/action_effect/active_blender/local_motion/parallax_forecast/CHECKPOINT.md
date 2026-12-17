# Dauerhafter Checkpoint des nativen Vorhersagehosts

Eine neue Ausführung kann denselben neuronalen Zustand weitertrainieren.
Der Checkpoint enthält den nativen Simulationszustand samt lokalem PairSTDP,
Kontakten, Zeitankern und noch nicht verbuchten Bestätigungen. Der Host
speichert nach einer abgeschlossenen Folge bei leerem Ereignisplan. Er erfasst
den Lernzustand vor dem Einfrieren für diagnostische Proben. Erst wenn der
gesamte Auftrag erfolgreich abgeschlossen ist, veröffentlicht der Host die
Datei atomar. Eine vorhandene Zieldatei bleibt geschützt.

Die Eingabe verwendet dieselben JSON-Aufträge wie die
[adressgebundene](README.md) und die [Kohortenschaltung](COHORT.md). Ohne
Checkpoint-Optionen bleibt die bisherige Ein- und Ausgabe erhalten.

```bash
"$host" --checkpoint-out "$checkpoint" < erstes_segment.json > erster_lauf.json
"$host" --resume "$checkpoint" --expect-completed 2 \
  --expect-hash "$hash" --checkpoint-out "$weiterer_checkpoint" \
  < fortsetzung.json > fortsetzung_lauf.json
```

`--expect-completed` verlangt die Zahl der Erfahrungen, die bereits in der
Datei enthalten sind. `--expect-hash` ist optional. Der Hash kann aus dem
`checkpoint`-Abschnitt der ersten Antwort übernommen werden. `training` in
der Fortsetzung enthält die nächsten Erfahrungen in ihrer tatsächlichen
Reihenfolge. Nach `--resume` bleiben `architecture` und `control` gleich.
Beim Speichern sind Aufträge mit `probes: []` zulässig. Die zusätzliche
`checkpoint`-Quittung enthält `completed`, `last_batch_us`, `bytes` und `hash`.

Das Dateiformat umfasst eine Versionskennung, Nutzdatenlänge und eine
64-Bit-FNV-1a-Prüfsumme. Der Host liest ausschließlich reguläre Dateien von
höchstens 128 MiB. Bei Wiederaufnahme rekonstruiert er die Schaltung anhand
der Modellkonfiguration und prüft feste Zellparameter, Kontaktidentitäten,
Laufzeiten, feste Gewichte, Grenzen plastischer Gewichte und die feste
Lernregelkonfiguration. Der gespeicherte letzte tatsächlich ausgeführte
Ereigniszeitpunkt muss zum bestätigten Erfahrungsfenster gehören. Außenwelt
und Reizchronik werden separat fortgeführt.

## Überprüfung

Der Cold-Start-Test trennt eine synthetische Folge nach zwei von sechs
Erfahrungen. In einem neuen Prozess werden noch offene Bestätigungen beim
nächsten geeigneten Kontakt wirksam. Die vier verbleibenden Erwerbsspuren,
drei diagnostischen Proben und der terminale Checkpoint stimmen exakt mit
dem durchgehenden Lauf überein. Weitere Prüfungen lehnen eine abweichende
Folgenummer, einen falschen Hash, eine andere Kohortenarchitektur, eine
andere Erwerbsbedingung, abgeschnittene Daten, eine bestehende Zieldatei
sowie veränderte Kontakte und eine geänderte Lernregel ab.

```bash
crate=research/action_effect/active_blender/local_motion/parallax_forecast/Cargo.toml
cargo test --offline --locked --release --manifest-path "$crate"
```

Die Prüfung verwendet synthetische Bildfolgen und einen vollständig nativen
Neustart. Ein fortgesetzter physischer Blender-Lauf ist ein separater Versuch.
