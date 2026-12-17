# Räumliche Bewegungsmerkmale auf unbekannten Blender-Ansichten

Die Eingabebank enthält **84** Paare vollständiger Blender-Bildschirme. Der Pilot verwendet zwei Anordnungen derselben Körper mit vertauschter Tiefe. Die zurückgehaltene Prüfung hat vier weitere Anordnungen mit versetzten Körpern oder anderer Form, jeweils mit beiden Tiefenreihenfolgen. Ihre Kamera-Ausgangspositionen lagen außerhalb des Pilots. Keines der zurückgehaltenen Ausgangsbilder hat denselben RGB-Hash wie ein Ausgangsbild des Pilots. [Vorabplan](PLAN.md) · [Blender-Szenen](scene.py)

Ein unabhängiger Rendervorgang reproduzierte alle **84** vollständigen RGB-Bilder und beide Ergebnisarchive für alle 84 Paare exakt.

Bei den **16** zurückgehaltenen seitlichen Kameraschritten verschob sich der jeweils nähere Farbkörper horizontal um **80,01–83,95 px**, der fernere um **43,92–46,13 px**. In der Rotation bleibt das Kamerazentrum fest. Beide Bewegungsarten enthalten zusätzlich identische Bildpaare beim Warten. Die Verschiebungen stammen aus gemessenen Farbschwerpunkten. Diese Koordinaten liegen im separaten Beobachter und werden an kein Gewebe übergeben. [Externe Bildmessung](results/observer.json)

Das Modell erhält über dieselbe Rust-Transduktion wie in den vorigen Leseraumversuchen zwei vollständige tonische RGB-Pulsfolgen. Die zusätzliche `--retina`-Option setzt für diesen Versuch 32×20 rezeptive Felder. Sie behält die bisherige lokale Kontrastberechnung und die Schwellwerte bei. Vier der alten Blender-Eingaben ergaben mit dem früheren 8×8-Programm, dem neuen Standardaufruf und explizitem `--retina 8x8` bytegleiche Reizdaten. [Native Impulspaare](results/stimuli.json)

Eine feste lokale Koinzidenzschaltung erzeugte die korrekte Bewegungsrichtung bei **16/16** zurückgehaltenen Translationen und **16/16** Drehungen mit festem Zentrum. Bei permutiertem zweitem Eingang waren es **1/16** und **2/16**. Alle **28** Wartepaare und **252** Versuche mit zeitlich unterbrochenem Eingang blieben an der Richtungsausgabe stumm. Die Umkehr der beiden Zeitbilder kehrte jedes Richtungsmerkmal um. Die feste Konnektivität benötigte 59.281 Zellen und 88.560 Kontakte je Arm. Alle 504 nativen Durchläufe waren exakt reproduzierbar. [Schaltung, Kontrollen und Ergebnisse](https://github.com/SirGator/NERVA_Modell/blob/f73e7a590b048b546419298b224b808a826392e2/research/action_effect/active_blender/local_motion/native/README.md)

In einer getrennten externen Auswertung hatte der schnellere, nähere Farbkörper in **16/16** Translationen einen höheren Anteil an um zwei Rasterfelder versetzten Ausgaben. Die Auswertung nutzt die physisch gemessenen Bildschwerpunkte. In den mathematischen Modellen bleibt der lokale Vergleich bei gemeinsamer Verschiebung sichtbarer Bildpunkte erhalten. Wiederholte Texturen erlauben mehrere Versätze. Der Ausschnitt kann mögliche Unterscheidungen verlieren. [Lean-Sätze und Gegenbeispiele](https://github.com/SirGator/NERVA_Math/blob/0432c79d55923d602beeea3417db49fd47986a50/research/investigations/Baby1RetinalOffset.md)

## Reproduktion

Aus `research` mit Blender 4.5.3 und dem lokalen NERVA-Kern als Geschwisterrepository:

```bash
task=action_effect/active_blender/local_motion
blender --background --factory-startup --python-exit-code 1 \
  --python "$task/scene.py" -- /pfad/zur/neuen/ausgabe
export CARGO_TARGET_DIR=/pfad/zum/separaten/build
cargo test --offline --locked --release --example baby1_sensor
cargo build --offline --locked --release --example baby1_sensor
python3 -B -m action_effect.active_blender.local_motion.export replay \
  --sensor "$CARGO_TARGET_DIR/release/examples/baby1_sensor" \
  --rendered /pfad/zur/neuen/ausgabe
```
