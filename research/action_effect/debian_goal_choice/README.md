# Gelernte Ziele und tatsächlich ausgeführte Tasten in Debian

Im vorab festgelegten realen Versuch erreichte die gelernte Auswahl **16/16** gewünschte Tastaturfolgen, die Zufallskontrolle **10/16**. Der physische Nachfolger wurde als vollständiges 1.280×800-RGB-Bild mit dem archivierten sichtbaren Ziel verglichen. In allen acht Wartezielen enthielt sich das gelernte Modell. Nach absichtlich vertauschtem Erwerb erzeugte es in **16/16** Zielen genau das jeweils andere Tastenbild. Der Vorabplan verlangte mindestens zwölf richtige Ziele und sechs mehr als die Zufallskontrolle. Beide Kriterien wurden erfüllt.
[Vorabplan](PLAN.md) · [Entscheidung](results/decision.json) · [Quittungen und Bildhashes](results/observations.json.gz)

| Erwerb/Entscheidung | Zielbild A/B erreicht | Gegenbild erreicht | Wartebild erreicht |
| --- | ---: | ---: | ---: |
| Zeitlich passende Lernfolge | 16/16 | 0/16 | 8/8 |
| Eingefroren | 0/16 | 0/16 | 8/8 |
| Verzögerte Motorspur stumm | 0/16 | 0/16 | 8/8 |
| Ausbalanciert gemischte Zuordnung | 0/16 | 0/16 | 8/8 |
| Vertauschte Zuordnung | 0/16 | 16/16 | 8/8 |
| Zufall zwischen A und B | 10/16 | 6/16 | 0/8 |

## Gelernte Zuordnung und physische Folge

Der native Graph verknüpft tatsächlich beobachtete sensorische Wirkungen über lokale Plastizität mit einer verzögerten Spur der damaligen Motorgruppe. Bei der Probe erhält er den sensorischen Zielreiz aus einer echten Aufnahme. Die externe Auslese lässt nur eine eindeutige native Motorgruppe die zugehörige Taste drücken. Wird kein eindeutiges Quorum erreicht, wartet der Gast. Die gemessene Zielklasse wird dem Lerner nicht gegeben. Die native Auswertung vor Erwerb erkannte **0/16** gewünschte Tasten. Eine getrennte Serie mit 144 nativen Erwerbsverläufen prüfte vor der Ausführung die umgekehrte Zuordnung, die Stummschaltung der Motorspur und die Wirkung der nativen lokalen Hemmung. [Nativer Graph und Replays](native/README.md)

Farbe und Form lieferten Erwerbsverläufe. Die Prüfung verwendete vier neue Netze und je einen frisch aufgebauten Offline-Gast für Muster und Licht. Die Zielposition war die leere Textzeile. Die optisch anderen Umgebungen lieferten in dieser Position dieselben gewonnenen Zielpulse. Die physische Ausführung erfolgte über das virtuelle Tastaturgerät. Nach jeder gewählten Taste wurde der sichtbare Ausgangszustand mit der realen Löschkachel wiederhergestellt und sein RGB-Hash geprüft. Die 144 Durchläufe wurden vollständig journalisiert. Die nativen Entscheidungen wurden exakt wiederholt und alle öffentlich protokollierten Bildhashes gegen die privaten Aufnahmen geprüft. Die physische Ausführung und diese Prüfung belegen die Bildfolge des ausgeführten Befehls. Die Experimente verwenden vorgegebene visuelle Ziele. Eigenständige Zielbildung und offenes kontinuierliches Lernen in einem Gast bleiben eigene Nachweise.

## Reproduktion

Aus `NERVA_Modell/research` ausführen. Die Pfade zur privaten Messung können für einen neuen physischen Lauf abweichen. Die Rohbilder werden im privaten Laufverzeichnis gespeichert.

```bash
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/debian_goal_choice/native/Cargo.toml
python3 -B -m action_effect.debian_goal_choice.physical verify
python3 -B -m action_effect.debian_goal_choice.physical native-replay --private ../../Messungen/LR-0090-I-debian-goal-choice
```
