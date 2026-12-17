# Bewegungsrichtung nach den freien Kameraschritten

Die lokale Schaltung lieferte für **alle acht verschiedenen sichtbaren
Bildwechsel** das richtige Vorzeichen. Bei den zwei unterschiedlichen
unveränderten Bildpaaren an den Grenzen feuerte keine Richtungszelle.
Die [sechs physischen Verläufe](../README.md) enthielten insgesamt
96 Entscheidungen mit genau diesen zehn Bildpaaren.

**Die Messung ist retrospektiv.** Bei der ursprünglichen Wahl nutzte
die Motorik den gröberen Eingang. Das feinere Raster und das
Bewegungsgewebe wurden erst anschließend auf die gespeicherten
Debian-Bilder angewandt. Die ursprüngliche Erfolgsprüfung bleibt
verfehlt. Eine Wirkung der Bewegungssignale auf die Motorwahl ist offen.

| Ursprung der Handlung | Richtung korrekt bei Bildwechsel | Keine Richtungsspikes am Rand |
| --- | ---: | ---: |
| Aktiv lernendes Gewebe | 22/22 | 10/10 |
| Eingefrorenes Gewebe | 4/4 | 28/28 |
| Gleichverteilte Zufallswahl | 24/24 | 8/8 |
| Unterschiedliche geordnete RGB-Paare über alle Arme | 8/8 | 2/2 |

## Wie die Prüfung funktioniert

Alle physischen Ereignisse stammen aus den Schritten 17 bis 32 des
jeweiligen Gasts. Die 16 angeleiteten Erfahrungen vor jeder Folge
bleiben ausgeschlossen. Der [Export](export.py) vergleicht jeden Eintrag
mit dem ursprünglichen Journal und verifiziert jede RGB-Datei über
ihre SHA-256-Prüfsumme. Die fünf unterschiedlichen Vollbilder durchlaufen
den passiven Rust-Sensor mit 32×20 rezeptiven Feldern zu je 40×40 Pixeln.
Die tonischen Kontrastimpulse enthalten Zeitpunkt und vorzeichenbehaftete
RGB-Adresse. Für beide Bilder eines Paares gilt dieselbe Regel.

Die [Zeitreihen](results/stimuli.json) enthalten zur externen Zuordnung
Startwert, Bedingung, Schritt, Taste, Kamerastufe und Bildprüfsummen.
Die [separate Beobachterdatei](results/observer.json) enthält die
Sollrichtung auf der Netzhaut. Bei fester Kameraausrichtung hat sie
das entgegengesetzte Vorzeichen der tatsächlichen Kamerabewegung.
Ein bestätigter Tastendruck gegen die Grenze ergibt null.
Der [Adapter](motion.py) übergibt an den
[nativen Bewegungsdetektor](https://github.com/SirGator/NERVA_Modell/tree/38e7b8dd1518d2c3d48a06391601dee36a998555/research/action_effect/active_blender/local_motion/native)
nur die beiden Impulslisten `before` und `after` sowie den Kontrollmodus
für den gesamten Durchlauf.

Die feste Verschaltung hat 59.281 Zellen und 88.560 Kontakte. Jeder
Schritt startet von derselben Ausgangskopie. Der Beobachter wertet
erst nach dem Versuch das Vorzeichen der Differenz aus rechts- und
linksgerichteten Ausgabespikes, geteilt durch ihre Gesamtzahl.
Werte mit Betrag unter 0,10 und leere Ausgaben gelten als unbestimmt.
Die [Festlegung](PLAN.md) beschreibt die getrennte Prüfung auf jede
Aktivität bei identischen Bildern.

## Kontrollen und Grenzen

Mit permutierten Spalten des späteren Bildes waren 47 der 50
Bewegungsantworten unbestimmt, drei hatten das falsche Vorzeichen.
Bei den 46 Randfällen trat jeweils mindestens ein Richtungsspike
auf. Davon überschritten 25 die Schwelle für eine Richtungsentscheidung.
Das Abschalten jeder der beiden Zuleitungen und die Verzögerung
der zweiten ergaben jeweils 96 stumme Ausgaben. Die Zeitumkehr
kehrte jedes lokale Merkmal um, einschließlich des zugehörigen
neuen Startorts.

Die 96 Bildpaare wurden in jedem der sechs Durchläufe vollständig
vorgelegt. Für gleiche vollständige RGB-Paare waren die Antworten
einschließlich aller lokalen Spikes identisch. Nur diese identischen
Einträge teilen sich Speicher im [Archiv](results/motion.json.gz).
Alle 576 Antworten wurden nativ reproduziert. Die [Einzelschritte](results/steps.csv)
und die [Zusammenfassung](results/summary.json) unterscheiden die
Häufigkeiten im Verlauf von der Zahl verschiedener Bildpaare.

Die Resultate beschreiben das Auslesen bekannter Bewegungen aus
einer einzigen Szene. Die 50 sichtbaren Wechsel liefern acht
verschiedene geordnete Paare. Die lokale Anordnung und die möglichen
Abstände sind vorgegeben. Ein künftiger Versuch könnte den
Bewegungspfad bei denselben physischen Vorläufen für die
Motorentscheidung freigeben und mit gleich großen, zeitlich
unterbrochenen und räumlich permutierten Wegen vergleichen.

## Reproduktion

Ab `NERVA_Modell/research` prüfen fünf Tests und zwei Auswertungen
die öffentlichen Artefakte ohne Zugriff auf die Bilder.

```bash
m=action_effect.active_blender.debian_choice.retina32
python3 -B -m unittest "$m.test_export"
python3 -B -m "$m.export" verify
python3 -B -m "$m.motion" verify
```

Für den zweiten nativen Vergleich das oben angegebene Programm im
separaten Checkout `MOTION_REPO` bauen. Es benötigt keine Bilder.

```bash
native="$MOTION_REPO/research/action_effect/active_blender/local_motion/native"
build="$(mktemp -d)"
cargo build --offline --locked --release --target-dir "$build" --manifest-path "$native/Cargo.toml"
python3 -B -m "$m.motion" verify --binary "$build/release/nerva-active-blender-motion"
```

Ein vollständiger erneuter Rezeptorexport setzt das private
Bildarchiv der ursprünglichen Gäste voraus. Er startet keine neuen Gäste.

```bash
cargo build --offline --locked --release --target-dir "$build" --example baby1_sensor
python3 -B -m "$m.export" verify --sensor "$build/release/examples/baby1_sensor" \
    --private ../../Messungen/LR-0090-I-active-vision/debian-choice
```

Auf einer separaten Arbeitskopie ohne den Ergebnisordner dieser
Teilmessung erzeugen `export record` und danach `motion record`
mit den ursprünglichen Programmen die entsprechenden Dateien.
