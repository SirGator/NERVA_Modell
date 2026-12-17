# Native lokale Bewegungsmerkmale auf der Blender-Netzhaut

Das feste native Koinzidenzgewebe erkannte die physisch gemessene Richtung bei **16/16** Translationen aus zurückgehaltenen Szenen und Ausgangsposen. In diesen Aufnahmen lagen alle 16 beobachteten Markerzentren in anderen Rasterzellen als die zehn Pilotzentren. Eine räumliche Permutation des späteren Anschlusses behielt nur **1/16** korrekte Richtungen. Der normierte Richtungsabstand lag intakt zwischen 0,529 und 0,901. [Vorabplan](PLAN.md) · [Native Ereignisse](results/observations.json.gz) · [Auswertung](results/summary.json)

| Physische Aufnahmen | Intakte Richtung | Permutierter späterer Anschluss |
| --- | ---: | ---: |
| Pilot, Translation | 12/12 | 1/12 |
| Pilot, Drehung | 12/12 | 2/12 |
| Zurückgehaltene Translation | 16/16 | 1/16 |
| Zurückgehaltene Drehung | 16/16 | 2/16 |

Alle **28** unveränderten Aufnahmen blieben am Richtungsausgang stumm. Pro unverändertem Paar entstanden zuvor 324–380 native Koinzidenzspikes. Die örtlich gegenläufigen Kandidaten hemmten sich vor der Auslese gegenseitig. Beide Zeitwegschnitte und die verspätete Zufuhr blieben in zusammen **252** Proben stumm, während die tatsächlich eingespeisten signierten Adressen abgetastet wurden. Beim Vertauschen der beiden Bilder kehrten sich in **84/84** Paaren alle lokalen Richtungsmerkmale exakt um.

## Nativer Messpfad

Alle Schaltungen haben **59.281 Zellen und 88.560 Kontakte**. Für jede Netzhautzeile und jeden der sechs signierten Farbkanäle wiederholt sich dieselbe Verschaltung mit horizontalem Abstand von einer oder zwei Zellen. Die Koinzidenz trat bei 12.100 µs der Simulation auf. Nach dem lokalen hemmenden Vergleich lagen die nativen Richtungsspikes bei 12.500 µs. Die Rasterdatei enthält für jeden Spike die Startposition, den signierten Farbkanal und den Offset. Erst die Auswertung fasst diese Spikes zu einem Richtungsabstand zusammen. Die Schaltung hat die gleichförmige Verschaltung als Ausgangsbedingung. Der Befund betrifft daher räumlichen Transfer dieser vorgegebenen Merkmale.

## Getrennte Auswertung der Geschwindigkeit

Im externen Markerfenster hatte der näher liegende Marker bei **16/16** gehaltenen Translationen den höheren Anteil an Spikes mit zwei Rasterzellen Abstand. Der Median betrug 0,731 für den nahen und 0,366 für den fernen Marker. Die markergestützten Fenster werden ausschließlich nach der nativen Ausgabe angewandt. Die Kamera am festen Drehzentrum erzeugte ebenfalls gerichtete Merkmale. Die richtunggebenden Spikes allein unterscheiden deshalb Translation und Drehung noch nicht. Die Markerdiagnose liefert keine Tiefenmessung oder nativen Objektgrenzen. [Physische Rezeptorimpulse](https://github.com/SirGator/NERVA_Modell/blob/f9bc3805243f9524e16c914c6ef1687700b4bec4/research/action_effect/active_blender/local_motion/results/stimuli.json) · [Unabhängige Markermessung](https://github.com/SirGator/NERVA_Modell/blob/f9bc3805243f9524e16c914c6ef1687700b4bec4/research/action_effect/active_blender/local_motion/results/observer.json)

## Reproduktion

Das Eingabearchiv liegt in `main` ab Commit `f9bc3805243f9524e16c914c6ef1687700b4bec4`. `DATA_REPO` verweist auf diesen separaten Checkout des Modell-Repositories. Für den Build muss der NERVA-Kern als Geschwisterrepository des Rust-Checkouts vorliegen. Ab `research` des Rust-Checkouts:

```bash
CARGO_TARGET_DIR="$PWD/target" cargo test --offline --locked --release --manifest-path action_effect/active_blender/local_motion/native/Cargo.toml
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/active_blender/local_motion/native/Cargo.toml
data="$DATA_REPO/research/action_effect/active_blender/local_motion/results"
study=action_effect.active_blender.local_motion.native.study
python3 -B -m "$study" verify --stimuli "$data/stimuli.json" --observer "$data/observer.json"
python3 -B -m "$study" replay --stimuli "$data/stimuli.json" --observer "$data/observer.json"
```
