# Räumliche Bewegungsmerkmale auf unbekannten Blender-Ansichten

Die Eingabebank enthält **84** Paare vollständiger Blender-Bildschirme. Der Pilot verwendet zwei Anordnungen derselben Körper mit vertauschter Tiefe. Die zurückgehaltene Prüfung hat vier weitere Anordnungen mit versetzten Körpern oder anderer Form, jeweils mit beiden Tiefenreihenfolgen. Ihre Kamera-Ausgangspositionen lagen außerhalb des Pilots. Keines der zurückgehaltenen Ausgangsbilder hat denselben RGB-Hash wie ein Ausgangsbild des Pilots. [Vorabplan](PLAN.md) · [Blender-Szenen](scene.py)

Ein unabhängiger Rendervorgang reproduzierte alle **84** vollständigen RGB-Bilder und beide Ergebnisarchive für alle 84 Paare exakt.

Bei den **16** zurückgehaltenen seitlichen Kameraschritten verschob sich der jeweils nähere Farbkörper horizontal um **80,01–83,95 px**, der fernere um **43,92–46,13 px**. In der Rotation bleibt das Kamerazentrum fest. Beide Bewegungsarten enthalten zusätzlich identische Bildpaare beim Warten. Die Verschiebungen stammen aus gemessenen Farbschwerpunkten. Diese Koordinaten liegen im separaten Beobachter und werden an kein Gewebe übergeben. [Externe Bildmessung](results/observer.json)

Das Modell erhält über dieselbe Rust-Transduktion wie in den vorigen Leseraumversuchen zwei vollständige tonische RGB-Pulsfolgen. Die zusätzliche `--retina`-Option setzt für diesen Versuch 32×20 rezeptive Felder. Sie behält die bisherige lokale Kontrastberechnung und die Schwellwerte bei. Vier der alten Blender-Eingaben ergaben mit dem früheren 8×8-Programm, dem neuen Standardaufruf und explizitem `--retina 8x8` bytegleiche Reizdaten. [Native Impulspaare](results/stimuli.json)

Eine feste lokale Koinzidenzschaltung erzeugte die korrekte Bewegungsrichtung bei **16/16** zurückgehaltenen Translationen und **16/16** Drehungen mit festem Zentrum. Bei permutiertem zweitem Eingang waren es **1/16** und **2/16**. Alle **28** Wartepaare und **252** Versuche mit zeitlich unterbrochenem Eingang blieben an der Richtungsausgabe stumm. Die Umkehr der beiden Zeitbilder kehrte jedes Richtungsmerkmal um. Die feste Konnektivität benötigte 59.281 Zellen und 88.560 Kontakte je Arm. Alle 504 nativen Durchläufe waren exakt reproduzierbar. [Schaltung, Kontrollen und Ergebnisse](https://github.com/SirGator/NERVA_Modell/blob/a6329d6ed529c9a3bb043ab861df6fe0f39bdba1/research/action_effect/active_blender/local_motion/native/README.md)

In einer getrennten externen Auswertung hatte der schnellere, nähere Farbkörper in **16/16** Translationen einen höheren Anteil an um zwei Rasterfelder versetzten Ausgaben. Die Auswertung nutzt die physisch gemessenen Bildschwerpunkte. In den mathematischen Modellen bleibt der lokale Vergleich bei gemeinsamer Verschiebung sichtbarer Bildpunkte erhalten. Wiederholte Texturen erlauben mehrere Versätze. Der Ausschnitt kann mögliche Unterscheidungen verlieren. [Lean-Sätze und Gegenbeispiele](https://github.com/SirGator/NERVA_Math/blob/0432c79d55923d602beeea3417db49fd47986a50/research/investigations/Baby1RetinalOffset.md)

Eine nachgeschaltete native Schaltung verglich die Versatzstärken über 40 überlappende Felder. Drei getrennte Schnitte beseitigten alle **28** intakten Mischsignale bei unveränderten vorgelagerten Bewegungsantworten. Die vorab festgelegte Trennung von Translation und Drehung scheiterte. Nur **6/16** neue Translationen aktivierten ausschließlich das korrekte Richtungssignal, bei weiteren sechs feuerten beide Richtungen. **6/16** Drehungen erzeugten ebenfalls eine Mischung. Alle 420 Durchläufe waren exakt reproduzierbar. [Nachgelagerte native Nutzung und gescheitertes Trennkriterium](https://github.com/SirGator/NERVA_Modell/blob/8d218ba91ea6cdf39b8ecaf040ad858f34515f61/research/action_effect/active_blender/local_motion/downstream/README.md)

Lean konstruiert für zwei gleich tiefe Punkte bei reiner Drehung unterschiedliche horizontale Geschwindigkeiten. Eine passende Translation bei verschiedenen Tiefen erzeugt im Beispiel exakt dieselben horizontalen Projektionen vor und nach dem Schritt. Die beiden Beträge reichen im Modell bei unbekannter Kamerabewegung nicht aus, um die Tiefenordnung zu erschließen. [Formales Gegenbeispiel zur Mehrdeutigkeit](https://github.com/SirGator/NERVA_Math/blob/cd8aada43fd61a9b3b15e18f235b585b6812e2b2/research/investigations/Baby1YawAmbiguity.md)

In einer zweiten Erweiterung bestätigten die nachgelagerten sensorischen Spikes 32 lokale plastische Kontakte zur Motorkopie. Mit je 16 quittierten Übungsbewegungen lernten beide Sitzungen die richtige Richtung für **16/16** neue Translationen und **16/16** Drehungen. Ein ausbalanciertes Mischen der Kopien, eingefrorene Gewichte und eine Unterbrechung der sensorischen Bestätigung ließen die frühe Vorhersage stumm. Die durchgehende Vertauschung der Kopien kehrte alle Richtungsprognosen um. Der erworbene Pfad erwartete weiterhin an **46/46** blockierten Tastendrücken eine Bewegung. Er besitzt derzeit nur vorhersagende Eingänge aus der Motorkopie. [Lokaler Erwerb, Kontrollen und Randfälle](https://github.com/SirGator/NERVA_Modell/blob/8fdd820548318a5fa1a6d5d01339463922b3b074/research/action_effect/active_blender/local_motion/copy_forecast/README.md)

Im nachfolgenden experimentellen Graphen bildeten tonische Rezeptorimpulse und bestätigte Motorkopie lokal einen Koinzidenzreiz. Bestätigte Bewegung und das Ausbleiben einer Bestätigung änderten die betreffenden Synapsen in entgegengesetzte Richtungen. In drei Starts sagte der Graph bei **12/12** Proben aus zwei gelernten Blender-Randansichten richtig voraus, ob die jeweilige Taste Bewegung erzeugt. Eingefroren und im älteren motorabhängigen Graphen waren es **6/12**. Der Tausch allein des bereits sichtbaren Bildsignals vertauschte alle zwölf Voraussagen. Beim Abschalten der frühen Bildzuleitung blieben sie stumm. Beim Auslassen des Folgeframes blieben die erlernten Voraussagen erhalten. An **18/18** gehaltenen Mittel- und Zwischenproben blieb die Voraussage stumm. Die Daten stammen aus einer einzigen Szene mit wiederholtem Erwerb im Replay. [Kontextabhängiger Erwerb, Gegenproben und Transfergrenze](https://github.com/SirGator/NERVA_Modell/blob/54fa89f5eeb7159fb3b4eec202d6bf4632ad6ae9/research/action_effect/active_blender/local_motion/context_copy_forecast/README.md)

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
