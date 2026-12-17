# Erhalt überlappender Anker während des Umlernens

Das [vorab festgelegte Teilkriterium](PLAN.md) wurde erfüllt. In **8/8 neuen Netzstarts** mit überlappenden Eingaben erwarb die lokale Ankunftsbestätigung beide Hauptzuordnungen und beide Anker. Sie passte anschließend die Hauptzuordnungen zweimal an und behielt die beiden Anker bei beiden späteren Prüfungen. Die Anker wurden während der 48 weiteren Blöcke weder wiederholt noch als Reiz zum Lernen vorgelegt. Die Abfragen liefen auf verworfenen Zustandskopien. Alle Warteproben waren stumm.

| Eingänge und Lernregel | Beide Familien erworben | Hauptfamilie umgelernt und wiederhergestellt | Beide Anker erhalten | Gemeinsamer Erfolg |
| --- | ---: | ---: | ---: | ---: |
| Überlappend, Ankunftsbestätigung | 8/8 | 8/8 | 8/8 | 8/8 |
| Überlappend, Paarlernen | 8/8 | 0/8 | 8/8 | 0/8 |
| Getrennt, Ankunftsbestätigung | 8/8 | 8/8 | 8/8 | 8/8 |
| Getrennt, Paarlernen | 8/8 | 0/8 | 8/8 | 0/8 |

In der überlappenden Bedingung wurde ein gemeinsamer Merkmalsträger tatsächlich in beiden Reizfamilien aktiviert. Die Motorpopulationen und ihre Ausgangsbedingungen waren in beiden Familien dieselben. Ankererhalt gelang auch mit Paarlernen. Der gemessene Vorteil der Bestätigung lag in der zusätzlichen Anpassung der Hauptzuordnung. In beiden chronologischen Kontrollen behielten sämtliche Netzstarts alle ursprünglichen Zuordnungen.

Die Anker sind synthetische Verschiebungen aufgenommener Rezeptorimpulse. Beide Familien wurden zunächst gemeinsam erworben. Getestet wurde der Erhalt bei späterer Änderung einer Familie über 9,216 simulierte Sekunden, bezogen auf 144 weitere Erfahrungsfenster à 64 ms. Eigenständiger Erwerb weiterer Fähigkeiten, Erhalt unter größeren Überlagerungen und Dauerbetrieb benötigen separate Prüfungen.

[Auswertung](results/summary.json) · [Antwortspuren und Quellenprüfsummen](results/observations.json.gz)

Aus `NERVA_Modell/research` ausführen.

```bash
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/debian_goal_choice/arrival_live_native/Cargo.toml
python3 -B -m action_effect.debian_goal_choice.interference.study replay
```
