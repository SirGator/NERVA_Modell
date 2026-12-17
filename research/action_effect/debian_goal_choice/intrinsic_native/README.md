# Native intrinsische Motorvorschläge

Der Treiber lieferte in **6/6 Netzstarts** mindestens 24 eindeutige A- und
24 eindeutige B-Vorschläge innerhalb von jeweils 128 fest vorgegebenen
Entscheidungsfenstern. Bei ausgeschaltetem Antrieb blieben sämtliche
**768** Fenster vollständig stumm. Die Umkehr der externen Portbezeichnungen
spiegelte alle A- und B-Ausgaben bei exakt denselben Spikezeiten.

[Vorabplan](PLAN.md) · [Entscheidung](results/decision.json) · [Sitzungsdaten](results/sessions.csv) · [Rohspikes](results/observations.json.gz)

| Netzstart | A | B | Warten | Längste Folge derselben Taste |
| --- | ---: | ---: | ---: | ---: |
| 93601 | 55 | 69 | 4 | 8 |
| 93602 | 56 | 59 | 13 | 8 |
| 93603 | 57 | 64 | 7 | 7 |
| 93604 | 63 | 62 | 3 | 5 |
| 93605 | 51 | 72 | 5 | 8 |
| 93606 | 92 | 35 | 1 | 12 |
| Gesamt | 374 | 361 | 33 | |

Die längste Folge zählt aufeinanderfolgende Tastenvorschläge zwischen
beiden möglichen Tasten, wobei Wartefenster ausgelassen werden. Start
93606 zeigt trotz ausreichender Beispiele für beide Aktionen eine
deutliche Asymmetrie. In allen 768 eingeschalteten Fenstern erreichten
beide Gruppen das Quorum. Ausschließlich der zeitlich eindeutig frühere
Zeitpunkt bestimmte die gewählte Taste. In 33 Fenstern lagen die Quoren
weniger als 390 µs auseinander und der Host wartete. Die zwei Gruppen
konkurrieren in dieser Vorprüfung nur an der Auslese. Jede einzelne
Zellentladung entsteht aus kontinuierlicher intrinsischer Dynamik. Ein
neuronaler Mechanismus zur Unterdrückung konkurrierender Aktionsgruppen
ist hier offen.

Der Versuch prüfte einen reproduzierbaren nativen Ausbildungseingang für
spätere Erfahrungsversuche. Er startete keine VM, erhielt keine
sensorischen Signale und verwendete kein Lernen. Die Ergebnisse begründen
noch keine umweltabhängige Exploration oder Zielbildung.

## NDJSON-Schnittstelle

`nerva-debian-intrinsic-motor` antwortet auf jeweils eine JSON-Zeile mit
einer JSON-Zeile. Die Gruppen enthalten zwei disjunkte sortierte Listen aus
je acht verschiedenen Ports.

```json
{"op":"init","seed":93601,"drive":true,"motor_groups":{"a":[0,1,2,3,4,5,6,7],"b":[8,9,10,11,12,13,14,15]}}
{"op":"step"}
```

`init` liefert die Zell- und Kontaktzahl, den Horizontrahmen sowie die
Zeit- und Quorumparameter. `step` lässt den nativen Treiber um ein Fenster
fortschreiten. Die Antwort enthält `opportunity`, `action` als `a`, `b`
oder `wait`, `reason`, `quorum_us` und relative Motor-Spikes als
`[µs, Port]`. Die Antwort nach ausgeschöpftem Horizont hat `op: "error"`.
Ein externer Aktuator kann spätere Tastenvorschläge ausführen und die dabei
tatsächlich quittierte Aktion mit ihrer gemessenen Wirkung an den
[separaten Timing-Lerner](../online_native/README.md) übergeben. Warten löst
keine Taste aus. Beide Prozesszustände bleiben getrennt.

## Reproduktion

Im Verzeichnis `research`:

```sh
CARGO_TARGET_DIR="$PWD/target" cargo test --offline --locked --manifest-path action_effect/debian_goal_choice/intrinsic_native/Cargo.toml
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/debian_goal_choice/intrinsic_native/Cargo.toml
PYTHONPATH=. python3 action_effect/debian_goal_choice/intrinsic_native/study.py verify
PYTHONPATH=. python3 action_effect/debian_goal_choice/intrinsic_native/study.py replay
```

Die exakte Wiederholung reproduzierte alle 18 Sitzungen und 2.304 Fenster.
