# Räumliche Bewegungsmerkmale auf unbekannten Blender-Ansichten

Die Eingabebank enthält **84** Paare vollständiger Blender-Bildschirme. Der Pilot verwendet zwei Anordnungen derselben Körper mit vertauschter Tiefe. Die zurückgehaltene Prüfung hat vier weitere Anordnungen mit versetzten Körpern oder anderer Form, jeweils mit beiden Tiefenreihenfolgen. Ihre Kamera-Ausgangspositionen lagen außerhalb des Pilots. Keines der zurückgehaltenen Ausgangsbilder hat denselben RGB-Hash wie ein Ausgangsbild des Pilots. [Vorabplan](PLAN.md) · [Blender-Szenen](scene.py)

Ein unabhängiger Rendervorgang reproduzierte alle **84** vollständigen RGB-Bilder und beide Ergebnisarchive für alle 84 Paare exakt.

Bei den **16** zurückgehaltenen seitlichen Kameraschritten verschob sich der jeweils nähere Farbkörper horizontal um **80,01–83,95 px**, der fernere um **43,92–46,13 px**. In der Rotation bleibt das Kamerazentrum fest. Beide Bewegungsarten enthalten zusätzlich identische Bildpaare beim Warten. Die Verschiebungen stammen aus gemessenen Farbschwerpunkten. Diese Koordinaten liegen im separaten Beobachter und werden an kein Gewebe übergeben. [Externe Bildmessung](results/observer.json)

Das Modell erhält über dieselbe Rust-Transduktion wie in den vorigen Leseraumversuchen zwei vollständige tonische RGB-Pulsfolgen. Die zusätzliche `--retina`-Option setzt für diesen Versuch 32×20 rezeptive Felder. Sie behält die bisherige lokale Kontrastberechnung und die Schwellwerte bei. Vier der alten Blender-Eingaben ergaben mit dem früheren 8×8-Programm, dem neuen Standardaufruf und explizitem `--retina 8x8` bytegleiche Reizdaten. [Native Impulspaare](results/stimuli.json)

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
