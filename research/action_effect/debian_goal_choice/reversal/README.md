# Umlernen einer bereits erworbenen Ziel-Aktions-Zuordnung

**Widersprechende Erfahrungen machten die gelernte Auswahl mehrdeutig.**
Nach 24 ursprünglichen Erwerbsblöcken wählten alle 12 Netzstarts beide
passenden Aktionen. Nach
48 Blöcken mit vertauschten Folgen erreichten in allen 24 Zielproben beide
Motorgruppen ihr Quorum. Die Auslese enthielt sich. Nach weiteren 48 Blöcken
mit der wiederhergestellten ursprünglichen Zuordnung blieb das Ergebnis
gleich. Die Kontrolle ohne Umkehr behielt die richtige Wahl in 12/12
Netzen an jedem erhobenen Zeitpunkt.
[Vorabplan](PLAN.md) · [Primärentscheidung](results/decision.json) ·
[Alle Messzeitpunkte](results/summary.csv)

| Zeitpunkt im Umkehrarm | Ursprüngliche Zuordnung | Umgekehrte Zuordnung | Ziele mit beiden Quoren |
| --- | ---: | ---: | ---: |
| Ende des gemeinsamen Erwerbs | 12/12 | 0/12 | 0/24 |
| 4 vertauschte Blöcke | 12/12 | 0/12 | 0/24 |
| 12 vertauschte Blöcke | 0/12 | 0/12 | 12/24 |
| 24 vertauschte Blöcke | 0/12 | 0/12 | 24/24 |
| 48 vertauschte Blöcke | 0/12 | 0/12 | 24/24 |
| 48 Blöcke mit wiederhergestellter Zuordnung | 0/12 | 0/12 | 24/24 |

Nach dem gemeinsamen Erwerb erreichte jede A- und B-Probe mindestens
ein Quorum. Der Leistungsverlust entstand durch Mitaktivierung. Alle
276 Warteproben blieben ohne Planmotor-Spike. Nach dem 24. vertauschten
Block und während der gesamten Wiederherstellung protokollierte
der Host keine weiteren Gewichtsänderungen. Die Protokolle enthalten
Änderungszähler und Spikefolgen. Der Endwert jedes Kontakts und seine
Plastizitätsspur sind damit nicht direkt gemessen.
[Zielproben je Netzstart](results/checkpoints.csv)

Eine ergänzende Auswertung der Spikezeiten zeigt, dass die erste
Mitaktivierung am gemessenen Zwischenpunkt bei zwölf vertauschten Blöcken
in allen Netzen das Ziel A betrifft. Sobald beide Motorgruppen ein Quorum
erreichen, fällt die Entladung ihrer jeweils sechsten verschiedenen Zelle
in allen gespeicherten Zielforks auf denselben Simulationszeitpunkt.
Ein Ausleser allein nach dem früheren Quorum hätte in diesen Proben keine
der beiden Aktionen zeitlich bevorzugen können.
[Rohspuren je Ziel](results/observations.json.gz)

Beide Arme erhielten je Block dieselben physischen Pulsfolgen mit den
gleichen Gesamtdosen und denselben Motorereignissen. Die Zuordnung zwischen
Motorport und sensorischer Folge wurde im Umkehrarm vertauscht. Pro
Netzstart entsprechen alle Zustandsmessungen jeweils einer einzeln
gestarteten kumulativen Simulation. In dieser Simulation laufen sämtliche
vorangehenden Erwerbsepisoden ohne Reset. Insgesamt waren die 252
Vergleiche der kanonisch serialisierten Erwerbsspuren in kürzeren Batches
und längeren Referenzen bytegleich. Die Messung belegt dadurch die
Wiederholbarkeit der exportierten Präfixe. Sie exportiert keinen nativen
Checkpoint, der sämtliche internen Variablen direkt vergleichen würde.
[Rohspuren und Prüfsummen](results/observations.json.gz) ·
[Unveränderter Rust-Host](../native/README.md)

Die empirische Aussage gilt für die archivierte Impulsform und genau
diese zwei Ziel-Aktions-Beziehungen. Die bereits beobachtete Umkehr am
frisch initialisierten Graphen und die fehlende Umkehr nach Erwerb
beantworten verschiedene Fragen. Hier bleibt zu prüfen, ob eine rein
lokale Konkurrenz unter gleicher Ladung eine selektive Abwertung
vorhandener Pfade ermöglicht und den chronologischen Erhalt bewahrt.

## Reproduktion

Aus `NERVA_Modell/research` baut die erste Zeile den unveränderten Host.
`verify` prüft die gespeicherten Tabellen und Präfix-Prüfsummen. `replay`
wiederholt alle 264 kumulativen nativen Jobs bis zur gleichen Probeausgabe.

```bash
cargo build --offline --locked --release --manifest-path action_effect/debian_goal_choice/native/Cargo.toml --target-dir target
python3 -m action_effect.debian_goal_choice.reversal.study verify
python3 -m action_effect.debian_goal_choice.reversal.study replay
```
