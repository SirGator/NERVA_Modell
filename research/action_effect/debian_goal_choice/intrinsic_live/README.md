# Erwerb aus intrinsisch ausgelösten Handlungen in Debian

Zwei isolierte Debian-Gäste verarbeiteten **256/256** vom nativen
Motortreiber gewählte Gelegenheiten. Die **241 Tastendrücke** wurden
physisch quittiert. Die übrigen 15 Gelegenheiten ergaben Warten ohne Taste.
Jede sensorische Zeitspur für die Lernenden entstand aus den tatsächlich
gespeicherten vollständigen Vorher- und Nachherbildern. Alle gemessenen
Wirkungsbilder glichen den vorab geprüften Referenzen. Beide Ausgangsbilder
ließen sich nach jeder Erfahrung wiederherstellen.

[Vorabplan](PLAN.md) · [Entscheidung](results/decision.json) · [Erwerbszahlen](results/training.csv) · [Physische Zielproben](results/goals.csv) · [Messarchiv](results/observations.json.gz)

| Gast und nativer Start | A | B | Warten | Fehlende Quittung oder Lernzustellung |
| --- | ---: | ---: | ---: | ---: |
| Muster mit `baa`, 93811 | 75 | 46 | 7 | 0 |
| Licht mit `ababa`, 93812 | 63 | 57 | 8 | 0 |

In allen 256 Fenstern erreichten beide Motorgruppen ihr Quorum. Der
[vorhandene intrinsische Treiber](../intrinsic_native/README.md) wählte
über den Zeitabstand der Quoren. Zu enge Quoren ergaben Warten. Die
externe Brücke führte höchstens den tatsächlich ausgegebenen Vorschlag
aus und quittierte nur diese Motorgruppe im separaten Lerngewebe.
Weder Bilddaten noch Lernen wirken auf den Treiber zurück. Rücksetzungen
per Löschkachel blieben aus der Lernchronik ausgeschlossen.

## Physische Zielprüfung

| Erwerbs- oder Auswahlbedingung | Richtiges Tastenziel | Warteziel ohne Taste |
| --- | ---: | ---: |
| Chronologischer Erwerb aus nativen Vorschlägen | 4/4 | 2/2 |
| Gleiche Erlebnisse, Gewichte eingefroren | 0/4 | 2/2 |
| Gleiche Erlebnisse, verzögerte Motorspur stumm | 0/4 | 2/2 |
| Unabhängige Zufallswahl unter A, B und Warten | 0/4 | 0/2 |

Vor Erwerb und nach 32 Gelegenheiten wählten beide Lernarme für beide
Tastenziele Enthaltung. In der Probe nach 64 Gelegenheiten erschienen
jeweils die passenden A-Ausgaben. Nach 96 waren A und B in beiden Gästen
korrekt. Nach 128 Gelegenheiten führte die Brücke die nativen
Probeentscheidungen physisch aus. Alle vier erwarteten Tastenzielbilder
und beide Wartebilder wurden exakt getroffen. Die vier physischen
Tastenzielproben pro Bedingung sind ein kleiner gepaarter Pilot. Die
unabhängige Zufallsauswahl war in diesen vier Versuchen erfolglos.

Gemessen wurde damit Erwerb aus selbst erzeugten Aktionen bei kontrolliert
wiederhergestellter Schreibposition. Die anschließenden visuellen Ziele
wurden gestellt. Der Versuch prüft weder eine Änderung der spontanen
Handlungsverteilung durch Erfahrungen noch Generalisierung auf bisher
ungesehene Rezeptorcodes.

## Reproduktion

Im Verzeichnis `research`:

```sh
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/debian_goal_choice/intrinsic_native/Cargo.toml
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/debian_goal_choice/online_native/Cargo.toml
cargo build --offline --locked --release --example baby1_sensor
PYTHONPATH=. python3 -m action_effect.debian_goal_choice.intrinsic_live.study verify
PYTHONPATH=. python3 -m action_effect.debian_goal_choice.intrinsic_live.study replay
```

Der native Replay wiederholt die Motorvorschläge, Lerntraces und verworfenen
Zielproben. Mit `--private PFAD` werden zusätzlich physische Bildhashes geprüft
und die Rezeptorpulse aus den echten RGB-Paaren neu gebildet. Die Rohbilder
bleiben im privaten Messverzeichnis. Der Replay startet keine VM.
