# Die gespiegelte Blender-Szene auf der vollständigen Kamerafläche

**Alle 25 Kamerastellungen erzeugten in zwei frisch gestarteten Debian-Gästen jeweils einen stabilen tonischen Impulszug.** Die native Differenzmessung registrierte alle 160 Bewegungen. Die 40 Randanschläge und 50 Wartefenster blieben ohne Differenzimpulse. Die beiden Rundgänge lieferten bei jeder der 125 vergleichbaren Eingaben dieselben sensorischen Antworten.

## Was sich gegenüber dem ersten Versuch ändert

Der [Vorabplan](PLAN.md) übernimmt die feste Euler-Folge des [ersten 5×5-Feldes](../transition_bank/README.md). Je Stellung wurden alle vier Pfeiltasten und eine Warteprobe ausgeführt. Die Priorität der Tasten wurde im zweiten Gast umgekehrt. Bei 94 der 125 Vergleiche unterschied sich der vorausgehende Eingabeschritt. Die unveränderte Kamera bewegte sich in Blender 4.5.3 pro Tastendruck um 0,25 Einheiten, je Achse begrenzt auf zwei Schritte in beide Richtungen. Je Gast waren beide Medien schreibgeschützt, die Netzwerkanbindung war deaktiviert. Alle 200 Eingaben hatten die passende Abfolge von Tastendruck, Freigabe und Blender-Meldung. Beide Gäste beendeten ihre Folge ohne Ausschluss oder Ersatzlauf.

Die [gespiegelte Szene](../../transfer/prepare.py) enthält kleinere, vertikal versetzte Körper. Sie war in der früheren Vier-Tasten-Messung mit dem Originalbild nicht enthalten. Die fünf Stellungen auf der horizontalen Mittellinie waren aus dem [früheren Zweitastenversuch](../../transfer/README.md) bekannt. An jeder dieser Stellungen gibt es mindestens ein wiedergefundenes bytegleiches RGB-Bild. Die zeitlichen Impulsfolgen stimmten dort in beiden Auflösungen überein. Für die anderen 20 Stellungen lagen bisher keine gespiegelten Messungen vor. Keine der 25 Stellungen hat einen zeitgleichen tonischen Code mit einer Stellung des ursprünglichen 5×5-Felds.

## Physische und sensorische Befunde

| Beobachtung | Bewegungen | Randanschläge | Warten |
|---|---:|---:|---:|
| Beobachtete Übergänge beider Gäste | 160 | 40 | 50 |
| Optische Prüfung beider Körper erfüllt | 160 | 40 | 50 |
| RGB-Bild verändert | 160 | 0 | 0 |
| Bisherige Differenzantwort vorhanden | 160 | 0 | 0 |
| Kalibrierte Differenzantwort vorhanden | 160 | 0 | 0 |
| Kalibrierte Impulse je Schritt | 35–54 | 0 | 0 |

Die physische Kontrollmessung prüfte beide Farbschwerpunkte im Kamerabild, einschließlich der Richtung auf der Bewegungsachse. Die neuronalen Sensoren verarbeiteten jeweils den vollständigen Bildschirm. Der verwendete Bildausschnitt für die optische Kontrolle beeinflusste weder Eingaben noch Impulse.

Bei 34 von 202 Rückbesuchen war das RGB-Bild gegenüber dem ersten Bild der Stellung im jeweiligen Gast verändert. Die Abweichung betraf höchstens sechs Pixel und maximal eine Stufe eines Farbkanals. Über beide Gäste gab es 33 verschiedene RGB-Bilder für 25 Stellungen. Die Rohbilder wurden unverändert ausgewertet. Zeitfolgen und Adressmengen blieben innerhalb jeder Stellung stabil. Unter den beiden Gästen stimmten 99 der 125 geordneten RGB-Bildpaare bytegenau überein. Sämtliche 125 Paarvergleiche stimmten bei den tonischen Vorher- und Nachherfolgen in beiden Auflösungen sowie bei der früheren und kalibrierten Differenzantwort überein. Für dieselben Startzustände und Eingabefolgen liefern beide Tabellen daher keine unabhängigen sensorischen Wiederholungen.

### Ergänzende Diagnose der Adresskollision

Bei 8×8 Feldern entstanden 24 verschiedene Mengen aktiver Adressen und 25 verschiedene zeitliche Impulsfolgen, bei 32×20 jeweils 25. [Die nachträgliche Prüfung](collision.py) zeigt für die Stellungen (1, 1) und (2, 1) dieselben 167 aktiven Adressen. Die erste Stellung erzeugte 276 Impulse und die zweite 274. Vier Adressen hatten unterschiedliche Impulszahlen. Außerdem wichen 41 Erstankunftszeiten um 1 bis 120 µs voneinander ab. Eine reine Anwesenheitsmessung verliert hier die Unterscheidung. Bereits die Impulszahl kann die beiden Fälle trennen. Ob ein nachgelagertes Gewebe diese Unterschiede nutzt, bleibt offen. Auch bei bloßer Präsenz der Adressen überschneidet sich keine der beiden Auflösungen mit der ursprünglichen Szene.

Die Kamerafolge war vorgegeben. Die vollständige Tabelle ermöglicht einen kontrollierten späteren Transfervergleich. Selbstständig gewählte Aktionen und erworbene Fähigkeiten wurden in diesem Versuch nicht geprüft.

## Daten und Prüfung

Die [vollständige Chronologie](results/observations.json.gz) verwendet das [Format des ursprünglichen Versuchs](../transition_bank/README.md). Je Eintrag unter `sessions` sind `rows` und `waits` nach `step` zusammenzuführen. `coarse[hash]` und `stimuli[hash]` liefern die signierten tonischen Impulse des jeweiligen Bildes für 8×8 und 32×20. Unter `phasic` bezeichnet `pair` das geordnete Paar der RGB-Prüfsummen, `pulse` die kalibrierte und `old` die frühere Antwort. Die Paare in den Impulsfolgen enthalten die Zeit in µs und die signierte Adresse. Die vollständigen Bilder und die Anwendungsmedien bleiben außerhalb des Repositorys.

[Einzelschritte](results/steps.csv), [Positionsvergleich](results/poses.csv), [Vergleich der Rundgänge](results/comparisons.csv) und [Zusammenfassung](results/summary.json) lassen sich ab `NERVA_Modell/research` aus den veröffentlichten Daten überprüfen. In der Positionstabelle kennzeichnet `pooled` die Vereinigung der beiden Aufnahmen. `*_in_base` prüft auf mindestens eine Übereinstimmung mit einem beliebigen Bild der ursprünglichen Szene. `*_in_horizontal` vergleicht dieselbe horizontale Kameraposition im früheren Spiegelversuch. Für die anderen 20 Positionen bleibt dieser Wert leer.

```bash
m=action_effect.active_blender.debian_viewport.plane.transition_transfer
python3 -B -m unittest "$m.test_transfer"
python3 -B -m "$m.verify" verify
python3 -B -m "$m.collision"
```

Der folgende private Gegencheck verwendet die tatsächlich aufgenommenen RGB-Daten, die drei [festgelegten Sensorprogramme](../README.md) und die [unveränderten Szenendateien](../../transfer/README.md). Für eine weitere Aufnahme in frischen Gästen benötigen die Prüfsummen dieselben Medien einschließlich der ursprünglichen `camera.blend`. Neu erzeugte Szenendateien können abweichende Prüfsummen haben. Der Zielordner der neuen Aufnahme darf noch nicht existieren.

```bash
umask 077
root=../../Messungen/LR-0090-I-active-vision
mirror="$root/viewport-transfer/scenes/mirror"
sensor="$root/motion-build/release/examples/baby1_sensor"
python3 -B -m "$m.export" verify --private "$root/viewport-plane-transfer" \
  --assets "$mirror" --sensor "$sensor"

fresh="$root/viewport-plane-transfer-repeat"
python3 -B -m "$m.capture" --private "$fresh" --assets "$mirror"
python3 -B -m "$m.export" record --archive "$fresh/observations.json.gz" \
  --private "$fresh" --assets "$mirror" --sensor "$sensor"
```

Die unabhängige Wiederholung der Auslese aus den vollständigen privaten RGB-Daten ergab dieselben Bildprüfsummen, Impulsfolgen und optischen Messwerte. Die SHA256 des komprimierten öffentlichen Archivs lautet `01f9c8cdf772153e8f7320a2a3f96a619b2f5fa575c4b019c5831295dddf538d`.
