# Geänderte Blender-Szene für die Prüfung von Bewegungsvorhersagen

**Die beiden neuen Debian-Gäste lieferten acht zusammenhängende Bildfolgen mit vertauschten Tiefen.** Keine RGB-Prüfsumme, keine vollständige tonische Impulsfolge und keine tonische Adressmenge der beiden Sensorauflösungen kommt in der [ursprünglichen Erscheinungsfamilie](https://github.com/SirGator/NERVA_Modell/tree/596b18a2e574b1611458ad2de78383eac0762c75/research/action_effect/active_blender/debian_viewport/parallax) vor. Der Versuch stellt unabhängige physische Eingaben für spätere Lernprüfungen bereit. Die Kamerafahrten selbst waren vorgegeben.

[Plan](PLAN.md) · [Archiv](results/observations.json.gz) · [Alle Schritte](results/steps.csv) · [Einzelne Bildrollen](results/roles.csv) · [Prüfergebnisse](results/summary.json)

## Wie die beiden Vergleichsgruppen funktionieren

Die Kamera fuhr horizontal aus beiden Richtungen durch die Mitte. Zwei aufeinanderfolgende Tasten ergeben drei Bilder A, B und C. Für eine Vorhersage darf das Modell zuerst A und B sowie die tatsächlich ausgeführten Bewegungskopien sehen. Bild C und die zweite Differenzantwort bleiben bis zur Prüfung der frühen Vorhersage verborgen. In jeder Zeile der Tabelle gibt es eine Aufnahme je Tiefenbelegung.

| Gruppe | Fahrt | Kamerastellungen A, B, C | Gemessene Schritte | Identische Tonik | Identische RGB-Bytes an dieser Rolle |
|---|---|---|---|---|---|
| `inner` | Rechts | −1, 0, +1 | 7, 8 | B | ja |
| `inner` | Links | +1, 0, −1 | 13, 14 | B | nein |
| `outer` | Rechts | 0, +1, +2 | 8, 9 | A | ja |
| `outer` | Links | 0, −1, −2 | 14, 15 | A | nein |

Die volle Tonik einschließlich der Ankunftszeiten und die bloße Adressmenge waren bei 8×8 und 32×20 an den vier angegebenen Rollen gleich und bei den übrigen acht verschieden. Beim Durchfahren der Mitte nach links unterschieden sich die beiden zentralen Vollbilder an einem Pixel um eine Kanalstufe. Dieselbe Aufnahme geht dort in zwei Dreierfolgen ein. Nach rechts waren die zentralen Vollbilder exakt gleich. Die beiden Startbilder vor dem ersten Tastendruck waren ebenfalls bytegleich.

Damit reicht für die Unterscheidung der beiden Tiefenanordnungen in den inneren Folgen das aktuelle Bild B allein nicht aus. In den äußeren Folgen gilt dieselbe Einschränkung für das frühere Bild A. Das gilt bei identischem vorherigem Modellzustand und identischen übrigen Eingängen. Die Zusammenschau schließt den Wechsel zwischen einfachen Einbildstrategien nicht aus. Da die zweite Taste in diesen Folgen die erste wiederholt, kann die bisherige Bewegungsrichtung auch ohne eine zweite Kopie fortgeschrieben werden. Für den Nachweis der Abhängigkeit von der zweiten Handlung wären zusätzliche Gegenproben mit identischer Vorgeschichte und entgegengesetztem Motorimpuls nötig. Die Vollaufnahmen enthalten beide Tasten aus allen fünf Stellungen. Rekombinierte Anschlussschritte wären gesondert als solche zu kennzeichnen.

## Physische Messungen

Die Farben wechselten die Seiten. Links befindet sich die bernsteinfarbene Fläche mit Mittelpunkt bei etwa (395, 310) Pixeln, rechts die cyanfarbene bei (660, 434). Beide Texturen, ihre Helligkeiten und die vertikale und horizontale Anordnung wurden vorab verändert. `near_left` bedeutet hier Bernstein in vier Einheiten Entfernung, `near_right` Cyan in vier Einheiten Entfernung. Die jeweils andere Fläche liegt acht Einheiten entfernt. Im Ausgangsbild waren die Flächen 141×141 und 143×142 Pixel groß.

Blender 4.5.3 lief je Tiefenbelegung in einem frischen, netzlosen Debian-Gast mit zwei schreibgeschützten Medien. Die unveränderte Kamerasteuerung bewegte die Kamera pro wirksamem Tastendruck um 0,25 Einheiten. Alle 28 Pfeiltasten hatten die richtige Druck- und Freigabequittung und die passende Meldung der Blender-Anwendung. Es gab keine abgebrochene Sitzung.

| Szene | Bewegungen | Nah, mittlere Verschiebung in px | Fern, mittlere Verschiebung in px | Größte Abweichung vom geometrischen Modell in px |
|---|---:|---:|---:|---:|
| `near_left` | 12 | 55,25 | 27,63 | 0,43 |
| `near_right` | 12 | 55,10 | 27,74 | 0,42 |

Der externe Beobachter maß die Farbschwerpunkte. Die Sensoren erhielten die vollständigen Bildschirmaufnahmen. Die kalibrierte Differenzantwort enthielt bei jeder der 24 Bewegungen 54 bis 71 Impulse. Alle vier Randanschläge und zehn Wartefenster blieben ohne Differenzimpulse. Bei 13 von 30 Wiederbeobachtungen derselben Kamerastellung änderten sich gegenüber dem ersten Besuch bis zu 26 Pixel um maximal eine Kanalstufe. Die vollständigen tonischen Zeitfolgen beider Auflösungen blieben für dieselbe Stellung stabil. Diese Messung prüft eine einzige neue Bildfamilie. Die überlappenden Dreierfolgen liefern keine acht unabhängigen Stichproben.

## Unveränderter Relay auf der neuen Bildfamilie

Die zuvor festgelegte serielle Weiterleitung übertrug die optische Reihenfolge bei allen **24/24** Bewegungen auf die nachgelagerten Gruppen. Die gleiche Schaltung mit simultanen Ankünften lag in **24/24** Fällen gleichauf. Die ursprüngliche Feldschaltung erreichte **12/24**. Beide Staffelvarianten empfingen dieselben **5.136** erregenden Feldkontakte bei gleichem Zell- und Synapsenbudget. Seriell entstanden **5.136** Feldspikes, simultan **668**. Alle 14 stationären Schritte blieben stumm. Die Auswertung verwendete die Richtung der Kamerafahrt und die gemessenen Flächenpositionen erst nach der neuronalen Messung. [Unveränderte Schaltung](../README.md#weiterleitung-mit-zeitlich-gestaffelten-ankünften) · [Arme und native Prüfsummen](results/graded.json)

In den acht beobachteten Übergängen von B zu C ergab der serielle Relay **8/8** richtige Reihenfolgen nach dem Eintreffen von C. Die bisherige Schaltung erreichte **4/8**, die Simultankontrolle **0/8**. Damit liegt ein geeigneter neuronaler Messpfad für das spätere sensorische Ergebnis der Vorhersage vor. Der Versuch enthielt dabei noch keine Vorhersage vor C. [Plan für den blinden Erwerbsversuch](../FORECAST_PLAN.md)

## Daten und Reproduktion

Unter `triples` stehen die Felder `scene`, `kind`, `key`, `steps`, `a`, `b`, `c`. Die letzten drei sind SHA256 der RGB-Daten. `sessions[].rows` umfasst alle tatsächlich beobachteten Schritte. Die Nummern in `steps` beginnen bei eins. Die Eingänge `coarse[hash]` und `stimuli[hash]` enthalten Impulspaare aus Zeit in µs und signierter Rezeptoradresse für 8×8 und 32×20. `phasic` verknüpft das geordnete Bildpaar `pair` mit der früheren Folge `old` und der kalibrierten Folge `pulse`. Szene, Bildrollen, Kameraposition, Bildprüfsummen und `panels` sind externe Angaben. Die SHA256 des komprimierten Archivs lautet `5adf721513df048d742cfe65025240b0a10c3a7bb7166a3ad5040caeab8f678e`.

Die folgenden Befehle prüfen das veröffentlichte Archiv und die Tabellen ab `NERVA_Modell/research`.

```bash
m=action_effect.active_blender.debian_viewport.parallax.family_transfer
python3 -B -m unittest "$m.test_transfer"
python3 -B -m "$m.verify" verify
```

Die vollständige private Neuauslese ergab identische Ergebnisse. Dazu sind die ursprünglichen privaten Bilddateien und die [bisherigen Anwendungsmedien und Sensorprogramme](../README.md) erforderlich.

```bash
root=../../Messungen/LR-0090-I-active-vision
assets="$root/viewport-assets"
sensor="$root/motion-build/release/examples/baby1_sensor"
python3 -B -m "$m.export" verify --private "$root/viewport-parallax-family" \
  --assets "$assets" --sensor "$sensor"
```

Eine neue physische Sitzung benötigt einen eigenen privaten Ordner. Eigene Szenendateien und reale Anzeigezeiten können andere Prüfsummen ergeben.

```bash
umask 077
fresh="$root/viewport-parallax-family-repeat"
mkdir "$fresh" && mkdir "$fresh/scenes"
BLENDER_USER_CONFIG="$(realpath "$fresh/scenes")" \
  "$root/tool/blender-4.5.3-linux-x64/blender" --background --factory-startup \
  --disable-autoexec --python-exit-code 1 \
  --python action_effect/active_blender/debian_viewport/parallax/family_transfer/prepare.py -- "$fresh/scenes"
python3 -B -m "$m.capture" --private "$fresh" --assets "$assets"
python3 -B -m "$m.export" record --archive "$fresh/observations.json.gz" \
  --private "$fresh" --assets "$assets" --sensor "$sensor"
```
