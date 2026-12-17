# Bewegungsparallaxe mit einer Kamera in Blender unter Debian

**Bei der seitlichen Fahrt verschob sich die nähere Fläche ungefähr doppelt so weit wie die fernere.** Beim Vertauschen der Tiefen wechselte die größere Verschiebung von links nach rechts. Beim Schwenken ohne Ortswechsel blieben die Bilder trotz des Tiefentauschs Schritt für Schritt bytegleich. Vor dem ersten Tastendruck zeigten alle vier Gäste denselben vollständigen Bildschirm.

[Vorabplan](PLAN.md) · [Physische Reihen](results/sessions.csv) · [Einzelschritte](results/steps.csv) · [Tiefentausch](results/paired.csv) · [Archiv](results/observations.json.gz)

## Aufbau und Kontrolle

Vier frisch gestartete Debian-Gäste öffneten Blender 4.5.3. Jeder Gast zeigte zwei frontoparallele Quadrate mit unterschiedlichen 6×6-Mustern. Die cyanfarbene Fläche blieb links, die bernsteinfarbene rechts. Der Abstand zur Kamera betrug vier oder acht Szeneneinheiten. [Die Szenenerzeugung](prepare.py) skalierte die Abmessungen und horizontalen Positionen proportional zum Abstand. Damit blieben die Strahlen zu allen Musterecken im Ausgangsbild gleich. In der Mitte war die linke Fläche 142×143 Pixel und die rechte 141×142 Pixel groß. Die gemessenen Abmessungen erfüllten die Toleranz von zwei Pixeln. Die zentralen Bilder aller vier Versuche hatten dieselbe RGB-Prüfsumme, auch mit den kleinen Rasterunterschieden zwischen linker und rechter Fläche.

Die physische Folge war in jeder Sitzung gleich. Auf drei Betätigungen von Links folgten fünf von Rechts und zwei von Links, jeweils mit einer Wartebeobachtung vor der Taste. Die Kamera konnte aus jeder der fünf Stellungen auf beide Tasten reagieren. Die bisherige Kamerasteuerung verschob sie bei jeder wirksamen Taste um 0,25 Einheiten. Die Kontrollvariante ersetzte vor dem Start des Gastes genau eine Zeile des temporären Bedienprogramms. Die Kamera blieb am Ursprung und schwenkte pro wirksamer Taste um den Winkel atan(0,25/6). Beide Varianten behielten die Grenzen −2 und +2. Alle 40 Tastendrücke hatten eine passende Freigabe und eine Kameraquittung von Blender. Alle 40 Wartefenster blieben ohne Tasteneingabe. Es gab keine abgebrochene Sitzung.

Der Start erfolgte über das [isolierte Debian-Labor](../capture.py) mit deaktivierter Netzwerkkarte, temporärem Anwendungsordner und genau zwei von QEMU als schreibgeschützt gemeldeten Medien. Es wurden höchstens zwei Gäste gleichzeitig ausgeführt. Die dauerhafte Desktop-VM war an dem Versuch unbeteiligt. Alle Rohbilder blieben außerhalb des Repositorys.

## Physische Messungen

Die Tabelle zeigt Mittelwerte der absoluten horizontalen Verschiebung pro wirksamer Taste. Jede Zeile beruht auf acht Bewegungen in derselben Sitzung. Die letzte Spalte ist der größte absolute Fehler eines horizontalen Schwerpunktversatzes gegenüber der geometrischen Vorhersage.

| Kamerabewegung | Nähere Fläche | Nah in px | Fern in px | Max. Fehler in px |
|---|---|---:|---:|---:|
| Seitliche Fahrt | links | 55,04 | 27,64 | 0,17 |
| Seitliche Fahrt | rechts | 55,32 | 27,54 | 0,55 |
| Schwenken | links | 38,31 | 38,46 | 0,90 |
| Schwenken | rechts | 38,46 | 38,31 | 0,90 |

Die externe Geometrieprüfung verwendete die Schwerpunkte der beiden Farbflächen. Die effektive Brennweite von 882,64 Pixeln stammt aus dem Abstand der beiden Schwerpunkte im zentralen Bild und dem bekannten Abstand der Blickrichtungen. Sie wurde vor dem Vergleich der Bewegungen bestimmt. Die [geometrischen Gleichungen und Toleranzen](PLAN.md) wurden vor den Aufnahmen festgelegt. Bei der Fahrt lag das gemessene Verhältnis nah zu fern zwischen 1,985 und 2,031. Beim Schwenken unterschieden sich die beiden Verschiebungsbeträge um höchstens 2,05 Pixel. Die nicht ganz gleichen Drehverschiebungen ergeben sich auch im Winkelmodell aus unterschiedlichen Blickrichtungen. Die reine Drehung um das Projektionszentrum erzeugt für dieselben Strahlen keine Information über deren räumliche Tiefe.

Die vollständigen RGB-Bilder gingen ohne Farbauswahl und ohne Ausschnitt an die Sensoren. Die Farbmessung war eine unabhängige Kontrolle. Alle 32 Bewegungen lösten kalibrierte Differenzimpulse aus. Die acht Randanschläge und die 40 Wartefenster blieben ohne Bildänderung und ohne Differenzimpulse. Bei 16 von 64 Rückbesuchen wich das Bild gegenüber dem ersten Besuch derselben Stellung um bis zu zwei Pixel und eine Kanalstufe ab. Die Tonik blieb in beiden Auflösungen für dieselbe Stellung innerhalb jedes Gastes exakt gleich.

Beim Schwenken stimmten alle 20 Bildpaare nach Tiefentausch in RGB, Tonik und kalibrierter Differenzantwort überein. Bei der Fahrt unterschieden sich nach dem Tausch sämtliche acht Differenzantworten zu den wirksamen Tasten. Die tonischen Antworten am Zielort unterschieden sich außerhalb der Mitte, einschließlich der Wartebeobachtungen. Ein Folgetest sollte deshalb die Reaktion auf ein einzelnes seitliches Bild von der Auswertung einer zeitlichen Folge trennen. Die Blickposition allein kann in einer so kleinen festen Bildfamilie ein Hinweis sein.

## Weiterleitung im nativen Gewebe

Der unveränderte native Bewegungsgraph verarbeitete alle 80 Bildpaare als zwei vollständige 32×20-Impulsfolgen. Er erhielt weder Kamerakoordinaten noch Markierungen der Flächen. In der extern gerichteten Auswertung trugen die lokalen Bewegungsantworten für **16/16** seitliche Fahrten mehr schnelle Versatzspikes an der näheren Fläche. Die Auswertung verwendete dafür das bekannte Vorzeichen des jeweiligen Tastenschritts. Die lokalen Zellen antworteten bei jeder Fahrt auch in Gegenrichtung.

In den nachgelagerten Gruppen erreichte nur der Arm mit der näheren Fläche rechts eine richtige Paarordnung bei **2/8** Schritten. Die übrigen **14/16** Translationsschritte lieferten in mindestens einer der beiden Feldregionen keine Antwort im erwarteten Vorzeichen. Die vorab verlangten sechs von acht in beiden Tiefenreihenfolgen blieben verfehlt. Bei reiner Drehung stimmten alle **20/20** vollständigen nativen Antworten nach Tiefentausch überein. Alle **48/48** stationären Schritte blieben ohne gerichtete Aktivität.

Die Trennung der Eingänge zu den Feldern ließ deren frühere Bewegungsantworten unverändert und beseitigte die Feldantworten. Beim Schnitt des Folgebildwegs entfiel die lokale Korrespondenz. Bei Umkehr der Bildreihenfolge kehrte jede lokale Antwort ihren gerichteten Versatz um. Das Budget betrug in allen Kontrollen **74.087 Zellen, 142.532 Kontakte und 40 Feldorte**. Eine zweite Ausführung reproduzierte sämtliche nativen Antworten exakt. [Prüfplan](READOUT_PLAN.md) · [Native Einzelmessungen](results/readout.json) · [Referenzgraph](https://github.com/SirGator/NERVA_Modell/blob/8d218ba91ea6cdf39b8ecaf040ad858f34515f61/research/action_effect/active_blender/local_motion/downstream/README.md)

## Weiterleitung mit zeitlich gestaffelten Ankünften

Eine optionale lokale Staffelung gab bei **16/16** seitlichen Fahrten den größeren relativen Versatz der näheren Fläche im nachgelagerten Feld wieder. Sie traf in beiden Tiefenanordnungen und bei beiden Fahrtrichtungen **8/8**. Die gleich starke Simultankontrolle gab an beiden Flächen Aktivität weiter und lag bei allen **16** Fahrten gleichauf. Beide Varianten erhielten dieselben **7.096** erregenden Ankünfte, hatten identische Zell- und Kontaktbudgets und erzeugten unveränderte vorgelagerte Bewegungsantworten. Die Staffelung führte zu **7.096** Feldspikes gegenüber **908** bei simultaner Ankunft. Die größte lokale Charge sank von 32 gleichzeitigen Ankünften auf eine. [Prüfplan zum Staffelvergleich](RELAY_PLAN.md) · [Einzelwerte und Prüfsummen](results/graded.json) · [Nativer Staffelgraph](https://github.com/SirGator/NERVA_Modell/blob/41351f536c4d407e7583bf71b032d28b9712c497/research/action_effect/active_blender/local_motion/downstream/RELAY.md)

Die Eingänge wurden anhand fester lokaler Abstände, Zeilen und Rezeptorkanäle in 40-µs-Phasen verteilt. Die beiden Kontrollarme besaßen dieselben neuen Gewichte und neuronalen Zeitkonstanten. Bei identischen Drehbildern nach Tiefentausch blieb die Ausgabe in beiden Armen gleich. Die Staffelung allein konnte auch den kleinen optischen Unterschied der Schwenkbewegungen keiner Tiefenordnung zuordnen. Die räumliche Zuordnung zu den Flächen und das zu erwartende Vorzeichen standen weiterhin nur in der Auswertung. Der Nachweis betrifft die Weiterleitung relativer Bewegungsinformation in diesem Aufbau. [Lean-Modell der Ereigniserhaltung bei getrennten Ankunftsfenstern](https://github.com/SirGator/NERVA_Math/blob/6e87d399d904ebb39e796be06f97d1f4b12994b5/research/investigations/Baby1ArrivalBins.md)

Alle **960** graphischen Durchläufe, einschließlich der Eingriffskontrollen, stimmten in einer vollständigen Wiederholung exakt überein. Für die Wiederholung im verlinkten Staffel-Commit `cargo build --release --locked` im Verzeichnis `research/action_effect/active_blender/local_motion/downstream` ausführen und aus `NERVA_Modell/research` die Erfassung starten.

```bash
python3 -B -m action_effect.active_blender.debian_viewport.parallax.graded \
  --binary /pfad/zum/nerva-active-blender-motion-downstream \
  --output /pfad/zur/neuen/graded.json --verify-against \
  action_effect/active_blender/debian_viewport/parallax/results/graded.json
```

## Aussagebereich

Die Farbe der tatsächlich näheren Fläche wechselt beim Tausch. Feste Form, Textur, Position und Tastensequenz erlauben weiterhin einfache Wiedererkennung. Die vier Sitzungen sind jeweils eine Messreihe unter einer Bedingung. Der native Graph nutzt feste Gewichte. Erlernte Tiefenwahrnehmung, selbstständige Aktionswahl und Übertragung auf neue Objekte bleiben offen.

Eine weitere physische Bildfamilie mit neuen Texturen, anderen Ansichtspositionen und vertauschten Farben enthält acht zusammenhängende Folgen aus zwei Tastenbewegungen. Vier gepaarte Vergleiche halten jeweils eines der beiden ersten Bilder in der zeitlichen Rezeptordarstellung gleich. Die beiden ausgewerteten Bewegungen lassen sich so zwischen Tiefenanordnungen vergleichen. [Unabhängige Blender-Aufnahmen](family_transfer/README.md) · [Plan für eine erlernte Vorhersage vor dem dritten Bild](FORECAST_PLAN.md) · [Lean-Modell der gespiegelten Parallaxe](https://github.com/SirGator/NERVA_Math/blob/c8973c748d35894c9ebf76f58325afe0d5098dac/research/investigations/Baby1SymmetricParallax.md)

Nach lokalem Erwerb sagte ein neuer nativer Graph auf diesen Folgen die Richtung vor dem dritten Bild bei **8/8** Fortsetzungen und **8/8** Gegenwahlen richtig voraus. Die relative Ordnung gelang bei **3/8** und **6/8**. Bei gleichem A und B veränderte allein die nächste Motorkopie das überwiegende Vorzeichen der Vorhersage. Die Kontrolle ohne Lernen und die Kontrolle ohne lokale Quittung blieben vor dem dritten Bild stumm. Das Gesamtkriterium verfehlte der Graph durch die unzuverlässige Versatzordnung der Fortsetzungen. [Blinder Lernversuch und Kontaktanalyse](FORECAST.md)

Eine weitere kontrollierte Prüfung hielt die visuelle Vorgeschichte gleich und änderte bei gleicher Richtung die nächste Schrittweite. Örtlich geteilte, durch sensorische Bestätigung erworbene Kontakte unterschieden die Schrittweite in **8/16** blinden Paaren. Eingefrorene Gewichte und eine Trennung der Bestätigung ergaben **0/16**, beim Vertauschen der örtlichen Bestätigung zwischen benachbarten Feldern waren es **3/16**. Mehrfachrouten und fehlende Antworten bei kurzer Linksfahrt verhinderten das Gesamtkriterium. [Schrittweitenlernen bei identischem Bildpräfix](STEP_FORECAST.md)

## Datenformat und Wiederholung

Im öffentlichen Archiv beschreiben `sessions[]` mit `scene` und `condition` die vier Gäste. Die Einträge in `rows` enthalten unter anderem die physische Taste beziehungsweise `wait`, Druck und Freigabe, die Blender-Meldung sowie `before` und `after` als SHA256 der RGB-Daten. `coarse[hash]` und `stimuli[hash]` enthalten die 8×8- und 32×20-Impulsfolgen mit Zeit in µs und signierter Adresse. Die Liste `phasic` verknüpft das geordnete Bildpaar `pair` mit der bisherigen Antwort `old` und der kalibrierten Folge `pulse`. Unter `panels[hash]` stehen externe Messungen beider Flächen in absoluten Bildschirmkoordinaten, ausgehend von links oben. Die Geometrie, Kamerameldungen und Szenenkennungen gehören nur in die Versuchsauswertung.

Beide Impulsauflösungen, Differenzantworten und Messwerte wurden aus den privaten Bilddaten vollständig erneut berechnet und stimmten exakt überein. Die SHA256 des komprimierten Archivs lautet `40672093705c8710e67bdd951e72a2e47b4691f51fec832cb5b2bde721fd9649`. Die öffentlichen Tests und die vollständige Tabellenprüfung laufen ab `NERVA_Modell/research`.

```bash
m=action_effect.active_blender.debian_viewport.parallax
python3 -B -m unittest "$m.test_parallax"
python3 -B -m "$m.verify" verify
python3 -B -m "$m.readout" --binary /pfad/zum/nerva-active-blender-motion-downstream \
  --output /pfad/zur/neuen/readout.json --verify-against \
  action_effect/active_blender/debian_viewport/parallax/results/readout.json
```

Der folgende Gegencheck benötigt die ursprünglichen privaten Bildarchive, Szenen, Anwendungsmedien und [Sensorprogramme](../transfer/README.md). Der Archivprüfer startet keine Gäste.

```bash
root=../../Messungen/LR-0090-I-active-vision
assets="$root/viewport-assets"
sensor="$root/motion-build/release/examples/baby1_sensor"
python3 -B -m "$m.export" verify --private "$root/viewport-parallax" \
  --assets "$assets" --sensor "$sensor"
```

Eine neue physische Aufnahme verwendet einen frischen privaten Ordner. Eigene Szenendateien und reale Anzeigezeiten können andere Prüfsummen ergeben. Die vier Sitzungen werden in einem getrennten Archiv gespeichert.

```bash
umask 077
fresh="$root/viewport-parallax-repeat"
mkdir "$fresh" && mkdir "$fresh/scenes"
BLENDER_USER_CONFIG="$(realpath "$fresh/scenes")" \
  "$root/tool/blender-4.5.3-linux-x64/blender" --background --factory-startup \
  --disable-autoexec --python-exit-code 1 \
  --python action_effect/active_blender/debian_viewport/parallax/prepare.py -- "$fresh/scenes"
python3 -B -m "$m.capture" --private "$fresh" --assets "$assets"
python3 -B -m "$m.export" record --archive "$fresh/observations.json.gz" \
  --private "$fresh" --assets "$assets" --sensor "$sensor"
```
