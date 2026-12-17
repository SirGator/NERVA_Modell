# Native Weiterleitung regionaler Bewegungsstärke

Die regionale Schaltung übertrug die lokalen Bewegungssignale bis zu einer gemeinsamen nativen Ausgabe. Ihr vorab festgelegter Test auf Unterscheidung der sichtbaren Translations- und Drehmuster **verfehlte beide Kriterien**. Bei zurückgehaltener Translation erzeugten **6/16** Proben genau die physisch korrekte Richtungsausgabe, gegenüber mindestens 12 benötigten. Bei Drehung am festen Kamerazentrum erzeugten **6/16** Proben irgendeine Ausgabe, gegenüber höchstens 4 erlaubten. [Vorabplan](PLAN.md) · [Native Raster](results/observations.json.gz) · [Auswertung](results/summary.json)

| Gruppe | Nur richtige Richtung | Beide Richtungen | Nur falsche Richtung | Stumm |
| --- | ---: | ---: | ---: | ---: |
| Pilot, Translation | 9 | 0 | 0 | 3 |
| Pilot, Drehung | 0 | 0 | 0 | 12 |
| Zurückgehaltene Translation | 6 | 6 | 1 | 3 |
| Zurückgehaltene Drehung | 4 | 0 | 2 | 10 |

## Kausale Weiterleitung

Die 84 Eingangspaare reproduzierten in allen Eingriffsarmen die jeweils passenden Rezeptor- und Bewegungsraster des archivierten Gewebes. Bei 28 intakten Paaren entstanden nachfolgende native Mischspikes. Jeder einzelne Schnitt zwischen Bewegung und Feld, zwischen schnellen Feldern und ihrer Meldung sowie zwischen langsameren Feldern und ihrer Meldung beseitigte diese Ausgabe. Beim jeweiligen Meldungsschnitt blieben beide Feldraster und die Meldung der anderen Klasse erhalten. Alle **336** geschnittenen Proben und alle **28** unveränderten Bilder blieben am Ende der Schaltung stumm.

Die Raumfelder feuerten bei 13.100 µs der Simulation, ihre Meldeschwellen bei 13.300 µs und die gemeinsame Ausgabe bei 13.500 µs. Alle Arme verwenden **74.087 Zellen, 142.532 Kontakte und 40** gleichförmig angeordnete Felder. Die räumlichen 5×5-Felder im Abstand von vier Zellen und die erregenden beziehungsweise hemmenden Gewichte 0,22 und 0,24 sind feste Entwurfsentscheidungen. Die Schaltung erhält die Bildimpulse durch vorhandene native synaptische Anschlüsse. Die physischen Markermessungen dienen der späteren Auswertung.

Bei sechs gehaltenen Translationen waren in den Feldern beide Richtungskombinationen gleichzeitig stark genug für Mischspikes. Das frühere globale Richtungsmaß der lokalen Ausgaben hatte diese Translationen korrekt eingeordnet. Diese zusätzliche regionale Schaltung verwirft konkurrierende Gegenrichtungen bislang nicht zuverlässig. Die Drehkontrolle erzeugte zudem regionale Offsetunterschiede. Der Versuch belegt die kausale Nutzung lokaler Richtungsspikes in nachfolgenden Zellen. Die Stärke dieser beiden generischen Offsetklassen reicht für die gewünschte Unterscheidung der Aufnahmebedingungen nicht aus. [Ursprüngliche lokale Bewegungsausgabe](../native/README.md)

## Reproduktion

Das separate `DATA_REPO` enthält die Rezeptor- und Beobachterarchive aus [Model-Commit `f9bc380`](https://github.com/SirGator/NERVA_Modell/tree/f9bc3805243f9524e16c914c6ef1687700b4bec4/research/action_effect/active_blender/local_motion/results). Für den Build liegt der NERVA-Kern als Geschwisterrepository des Rust-Checkouts. Ab dessen `research`-Verzeichnis:

```bash
CARGO_TARGET_DIR="$PWD/target" cargo test --offline --locked --release --manifest-path action_effect/active_blender/local_motion/downstream/Cargo.toml
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/active_blender/local_motion/downstream/Cargo.toml
data="$DATA_REPO/research/action_effect/active_blender/local_motion/results"
study=action_effect.active_blender.local_motion.downstream.study
python3 -B -m "$study" verify --stimuli "$data/stimuli.json" --observer "$data/observer.json"
python3 -B -m "$study" replay --stimuli "$data/stimuli.json" --observer "$data/observer.json"
```
