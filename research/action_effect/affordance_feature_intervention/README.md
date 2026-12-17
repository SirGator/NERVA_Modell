# LR-0090-I · Unterbrechung ortsfester Merkmalswege

Die Verschiebung von Anwendungsinhalten ließ nach Lernen auf Originalbildern in **112/126** Reserve-Proben alle nützlichen Motorbremsen feuern. Aus demselben trainierten Zustand wurden vier sensorisch identische Zustandskopien geprüft. Ein Fork blieb intakt. Je ein weiterer unterbrach die Kontakte von direkten Rezeptorzellen oder lokalen Laufzeitkombinationen zu den motorischen Bremszellen. Der vierte unterbrach alle Ausgänge der Motorbremsen. Alle Forks erhielten ausschließlich das aktuelle Vorbild. Die Elternprozesse erlebten dieselben 168 physischen Originalwirkungen wie im [ersten Abrufversuch](../affordance_visual_reuse/README.md).

| Reservespur | Original | Neue Schrift und Farbe | Verschobener Inhalt |
| --- | ---: | ---: | ---: |
| Intakt | 120/126 | 114/126 | 54/126 |
| Direkte Merkmalskontakte unterbrochen | 120/126 | 113/126 | 69/126 |
| Kontakte der Laufzeitkombinationen unterbrochen | 119/126 | 115/126 | 96/126 |
| Alle Motorbremsausgänge unterbrochen | 76/126 | 76/126 | 76/126 |

Der gezielte Eingriff in die Laufzeitkombinationen erfüllte das vorab festgelegte Kriterium. Alle **6/6** Netzstarts verbesserten sich auf der verschobenen Darstellung. Die Summe stieg um **42** wirksame Entscheidungen und im Original ging eine wirksame Entscheidung verloren. Mit Standardplastizität veränderte derselbe Eingriff die Ergebnisse von **121/126** auf **121/126** im Original, von **112/126** auf **115/126** bei Schrift- und Farbwechsel und von **71/126** auf **103/126** bei Versatz. Im eingefrorenen Arm blieb jede Entscheidung unter sämtlichen Eingriffen gleich. Die gemessene Aktivität direkter Rezeptorzellen und Laufzeitkombinationen blieb in den Forks exakt gleich. Die Intervention veränderte ihre Wirkung auf die nachgeschaltete Bremse.

Das spricht für einen kausalen Anteil des ortsgebundenen Zeitmerkmalpfads an der Fehlhemmung in diesen Zuständen. Das Abschalten aller Motorbremsausgänge verminderte den bereits gelernten Abruf im Original deutlich. Die beiden selektiven Eingriffe schalten unterschiedliche Kontaktmassen ab. Der Vergleich testet physische Ansichten in getrennten Proben mit fixierter Lerngeschichte. Eine lernfähige, räumlich tolerantere Nutzung von Zeitmerkmalen und ihr Nutzen bei selbst gewählten fortlaufenden Handlungen bleiben offen.

Alle **18** Erwerbsverläufe mit **3.024** Erfahrungen und **4.536** intakten oder unterbrochenen Proben wurden mit einem zweiten nativen Durchlauf exakt wiederholt. Gegen den direkten Elternstand blieben acht benannte und acht indizierte Protokollverläufe bytegleich. Die unabhängigen Tests der beiden lokalen Schutzregeln und ihrer Wiederauswertung nach veränderten Effekten waren erfolgreich.

[Vorab festgelegte Kriterien](PLAN.md) · [Ergebnisse je Netzstart und Eingriff](results/summary.json) · [Native Proben](results/observations.json.gz)

## Reproduktion

Den [versionierten Diagnosehost](https://github.com/SirGator/NERVA_Modell/commit/74f0cd6ff756a61f72dc8772ce912306865f1313) in einem separaten Checkout bauen. Der Host benötigt das NERVA-Kernrepository als Geschwisterverzeichnis. Die Eingriffe im Test verwenden die optionale `probe`-Konfiguration und verwerfen alle Änderungen am Fork. Der Rust-Test vergleicht den serialisierten Elternzustand vor und nach den Diagnoseaufrufen.

```bash
CARGO_TARGET_DIR="$PWD/research/target" cargo test --offline --locked --release --manifest-path research/action_effect/debian_goal_choice/adaptive_motor/Cargo.toml
CARGO_TARGET_DIR="$PWD/research/target" cargo build --offline --locked --release --manifest-path research/action_effect/debian_goal_choice/adaptive_motor/Cargo.toml
```

Für die Messprüfung in das `research`-Verzeichnis des Checkouts mit diesem Bericht wechseln. Die Auswertung kann dort direkt aus dem Archiv wiederholt werden. Der native Vergleich verwendet den separat gebauten Host.

```bash
python3 -B -m action_effect.affordance_feature_intervention.study verify
python3 -B -m action_effect.affordance_feature_intervention.study replay --binary /pfad/zum/nerva-contextual-motor
```
