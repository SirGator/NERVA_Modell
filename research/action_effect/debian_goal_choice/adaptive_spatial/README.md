# Räumliche Reichweite der sensorischen Bestätigung

Das [vorab festgelegte Kriterium](PLAN.md) wurde erfüllt. Die räumlich lokale Bestätigung mit zuvor beobachteter Feldaktivität wählte in **16/16** Proben die nützliche Taste, jeweils in Muster und Licht. Das galt ohne Zusatzpulse, bei entfernter Störung und bei Störung im Nachbarfeld. Die breit konvergierende Bedingung wurde durch beide Störungen auf **7/16** gesenkt. Die ungeprüft lokale Auswertung fehlender Reize führte in allen 16 Fällen auch zur Hemmung der nützlichen Taste.

| Beobachtungspfad | Ohne Zusatzpulse | Entfernte Zusatzpulse | Zusatzpulse im Nachbarfeld |
| --- | ---: | ---: | ---: |
| Räumlich lokal, zuvor beobachtete Feldaktivität | 16/16 | 16/16 | 16/16 |
| Breit konvergierend, zuvor beobachtete Feldaktivität | 16/16 | 7/16 | 7/16 |
| Räumlich lokal, ohne vorherige Feldaktivität | 8/16 | 8/16 | 8/16 |

Die Zahlen gelten je Prüfhintergrund. Alle drei Varianten hatten **27.061 Zellen und 88.336 Kontakte**. Die Kontaktwege unterscheiden sich ausschließlich durch den Ort der Beobachtungsquelle am Bremskontakt. Das vorhandene native Gewebe leitete die beobachteten Änderungen unabhängig von den Varianten weiter. Bei entfernten Zusatzpulsen erreichten die **144/144** wirkungslosen Tastendurchläufe Feld 22, bei der nahen Störung erreichten sie Feld 61. Die echte Tastenwirkung erreichte Feld 62 in **144/144** Durchläufen je Bedingung. Bei den wirkungslosen Tasten blieb Feld 62 stumm. Dadurch blieb der lokal beobachtete Unterschied erhalten. Die Zahlen zu den Feldern stammen aus dem Ereignisprotokoll des Gewebes. Bildeingabe, Lerneinheit und physische Zuordnungen enthalten keine feste Text- oder Tastenklassifikation.

Die Angabe gilt für den bekannten physischen Reizkorpus mit künstlich hinzugefügten räumlich getrennten Pulsen und kontrollierter Erfahrungsfolge. Der Fall eines fremden Reizes im selben empfangenden Feld bleibt offen. Der gleiche physische Lernversuch für diese Variante steht aus. Die historische Standardkonfiguration reproduziert weiterhin exakt alle 60 archivierten Motorverläufe und ihre Probe-Forks. Die Optionen dieses Forschungsstands liegen in einem separaten Branch, sodass die früheren Veröffentlichungen ihre ursprüngliche Quell- und Binäridentität behalten.

[Beobachtungen](results/observations.json.gz) · [Rohzählungen](results/summary.json)

Aus `NERVA_Modell/research` auf diesem Branch ausführen.

```bash
CARGO_TARGET_DIR="$PWD/target" cargo test --offline --locked --release --manifest-path action_effect/debian_goal_choice/adaptive_motor/Cargo.toml
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/debian_goal_choice/adaptive_motor/Cargo.toml
python3 -B -m action_effect.debian_goal_choice.adaptive_spatial.study replay
python3 -B -m action_effect.debian_goal_choice.adaptive_spatial.study legacy
```
