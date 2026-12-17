# Erfahrung verändert den nächsten nativen Motorvorschlag

Das [vorab festgelegte Replay](PLAN.md) bestand in beiden Hintergründen. In zwölf neuen Netzstarts wählte das lernende Gewebe jeweils **24/24** nützliche Vorschläge auf eingefrorenen Ausgangszuständen mit verworfener Fortsetzung. In beiden sichtbaren Ausgangslagen war die jeweils andere Taste nützlich. Nur der Motorweg der im betreffenden Kontext wirkungslosen Taste wurde gehemmt. Das gleiche physische Zeichen blieb im jeweils anderen Kontext nutzbar.

| Zustand nach dem Replay-Erwerb | Nützliche Entscheidungen Muster | Nützliche Entscheidungen Licht | Hemmung der nützlichen Taste je Hintergrund |
| --- | ---: | ---: | ---: |
| Lokale Bestätigung der ausgebliebenen Wirkung | 24/24 | 24/24 | 0/24 |
| Eingefroren | 10/24 | 10/24 | 0/24 |
| Motorankunft unterbrochen | 10/24 | 10/24 | 0/24 |
| Ursprünglicher stummer Differenzweg | 12/24 | 12/24 | 24/24 |
| Verspätete Sensoreingabe | 12/24 | 12/24 | 24/24 |

Die lokale Regel sieht lediglich ihre drei Eingangsleitungen. Tonische Merkmale und verspätete Effektspikes bleiben getrennt. Der phasische Eingang durchläuft den vorhandenen sensorischen Relay- und Empfängerpfad. Die wirkungsvollen Tastenbeobachtungen lösten in allen **216** Lernfenstern des lokalen Arms native Effektaktivität aus. Alle 216 wirkungslosen Trainingsfenster blieben am Beobachtungseingang stumm. Verspätete Eingaben erreichten diesen Eingang ebenfalls in 216 Fällen. Sie kamen nach dem zulässigen Fenster und verhinderten die unspezifische Hemmung daher nicht. Der Kopie-Unterbruch und der eingefrorene Arm erzeugten keine Gewichtsänderungen.

Alle Bedingungen hatten **26.997 Zellen und 87.952 Kontakte**. Die Lage der Zellen und die Verschaltung wurden beim Lernen beibehalten. Die Funktionsprobe verbindet den echten sensorischen Pfad mit einer experimentellen kontextgebundenen Hemmung und den intrinsischen Motorpopulationen. Im Erwerb wurden die quittierten Tastenabfolgen kontrolliert vorgegeben. Licht verwendet eine zurückgehaltene Aufnahme desselben Versuchsaufbaus mit vertrauten lokalen Merkmalen. Die Modellgrenzen betreffen insbesondere Umgang mit sichtbarer Fremdbewegung, Gedächtnisinterferenz über längere Phasen sowie den selbst erzeugten Erwerb in fortlaufenden Gastläufen.

**Reproduktion.** Alle 60 fortlaufenden Verläufe und ihre Probe-Forks waren exakt wiederholbar. Der Befehl unten vergleicht die nativen Ausgaben mit dem Archiv. Der Modus `adaptive_motor.study replay` prüft zusätzlich die Prüfsummen der ursprünglich verwendeten Quellen und Binärdatei. [Beobachtungen](results/observations.json.gz) · [Rohzählungen](results/summary.json) · [Indexiertes Motorprotokoll](INDEXED.md)

```bash
CARGO_TARGET_DIR="$PWD/target" cargo test --offline --locked --release --manifest-path action_effect/debian_goal_choice/adaptive_motor/Cargo.toml
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/debian_goal_choice/adaptive_motor/Cargo.toml
python3 -B -m action_effect.debian_goal_choice.adaptive_spatial.study legacy
```
