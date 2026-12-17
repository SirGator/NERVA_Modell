# Gleiche Bildvorgeschichte, zwei mögliche Schrittweiten

**Alle 32 Vergleiche hatten bei gleicher erster Taste dieselben beiden tonischen Eingaben und dieselbe erste Differenzantwort.** Erst nach der zweiten Taste unterschieden sich die gemessenen Sensorimpulse. Der größere Schritt erzeugte in jedem Paar auf beiden Flächen die größere Verschiebung. Damit enthält das Archiv physisch überprüfte Gegenproben für eine spätere Vorhersage des Bewegungsbetrags.

[Versuchsplan](PLAN.md) · [Beobachtungen](results/observations.json.gz) · [Paarvergleiche](results/matched.csv) · [Prüfsummen jedes Tripels](results/digests.csv) · [Tiefentausch](results/swaps.csv) · [Einzelschritte](results/steps.csv)

## Was die spätere Vorhersage unterscheiden muss

In jeder Dreierfolge stammen A, B und C aus zwei aufeinanderfolgenden, tatsächlich quittierten Tasten in der gleichen Richtung. Pro Vergleich sind A, B und die erste Motorkopie für beide Gewebeproben dieselben. Die beiden möglichen zweiten Tasten bewegen die Kamera um 0,20 beziehungsweise 0,30 Einheiten. Bei einem späteren Versuch mit identischen Zustandskopien kann das Gewebe vor der Einspeisung von C die Größe dieses nächsten Schrittes nur bei Zugang zu zusätzlicher Information wie der zweiten Motorkopie unterscheiden. Beide Handlungen haben dasselbe Richtungsvorzeichen. Auch die relative Reihenfolge von nah und fern bleibt bei beiden Handlungen erhalten. Eine richtige Rangfolge allein genügt damit nicht zum Nachweis einer Vorhersage der Schrittweite.

Die [zwei neuen Erscheinungsfamilien](prepare.py) haben andere Blickrichtungen, Farben und Texturen als beide vorherigen Versuche. Die Familie `source` ist für den Erwerb vorgesehen. Die Familie `heldout` ist die davon getrennte Prüfung. Jede enthält eine Belegung mit der näheren Fläche links und eine mit der näheren Fläche rechts. Die Bilder der beiden Familien überschneiden sich weder untereinander noch mit der [ersten Parallaxenstudie](../README.md) oder der [vorherigen Übertragungsstudie](../family_transfer/README.md) in den vollständigen RGB-Prüfsummen, tonischen Zeitfolgen oder tonischen Adressmengen beider Auflösungen. Die Prüfung umfasst die gesamte frühere Bildmenge einschließlich der Drehungen.

| Physischer Vergleich je Familie | Erwerbsfamilie | Prüffamilie |
|---|---:|---:|
| Dreierfolgen | 32 | 32 |
| Paare mit gleichem A und B, RGB-Bytes | 15/16 | 12/16 |
| Paare mit gleichem A und B, vollständige Impulszeiten bei 8×8 und 32×20 | 16/16 | 16/16 |
| Paare mit gleicher erster kalibrierter Differenzantwort | 16/16 | 16/16 |
| Paare mit verschiedenen C-Zeitfolgen und verschiedenen zweiten Differenzantworten | 16/16 | 16/16 |
| Paare mit größerer Verschiebung beider Flächen bei längerer Fahrt | 16/16 | 16/16 |

Die Gleichheit aller 32 Vorgeschichten gilt auf Sensorebene. Bei fünf Vergleichen waren die zugrunde liegenden RGB-Vorgeschichten nicht vollständig bytegleich. Bei 49 von 200 Wiederbesuchen veränderten sich gegenüber dem ersten Bild einer Kamerastellung bis zu zwei Pixel um eine Kanalstufe. Die vollständigen tonischen Zeitfolgen blieben bei jeder Wiederholung in beiden Auflösungen gleich. Alle Bilder gingen unverändert an die Sensoren.

## Kontrollen

* Beide Bewegungsrichtungen und alle vier Kombinationen der beiden Schrittweiten wurden in jeder Szene und beiden Gruppen erfasst. Kurze und lange Folgeschritte sind bei jeder ersten Taste gleich häufig. Die frühere Schrittweite verrät daher die Größe der nächsten Bewegung nicht.
* Beim Tiefentausch in den inneren Folgen ist B identisch, in den äußeren A. Die jeweils anderen beiden Eingaben unterscheiden sich. Alle 32 Tiefenvergleiche erfüllten diese Kontrolle bei beiden tonischen Zeitfolgen. Die Bilder der ersten Mittelstellung waren über die Tiefenbelegungen derselben Familie jeweils bytegleich.
* In einer ergänzenden Prüfung führten die beiden äußeren Fahrten 0,20 gefolgt von 0,30 und 0,30 gefolgt von 0,20 in allen acht Vergleichen zu denselben A- und C-Toniken bei verschiedenem B. Ihre Gesamtstrecke betrug 0,50 Einheiten. [Die zusätzliche Auswertung](prefix_audit.py) vergleicht sowohl diese Endpunkte als auch die einzeln berechneten Prüfsummen der beiden Ausgangsbilder pro Wahl.

Die Chronologie ist fest vorgegeben. Mehrere Dreierfolgen teilen Schritte. Die Nutzbarkeit im Modell sollte auf eingefrorenen Kopien mit identischem Anfangszustand und demselben Zeitplan geprüft werden. Der Blockindex, die Dauer der Messung, die Kameraposition und der Reihenname könnten sonst zur Unterscheidung beitragen. Diese vier Gäste liefern eine neue Prüffamilie. Die 64 überlappenden Dreierfolgen sind keine 64 unabhängigen Aufnahmefamilien.

## Tatsächliche Bildbewegung und zeitlicher Ablauf

Vier frische Debian-Gäste zeichneten in Blender 4.5.3 dieselbe horizontale Kamerafahrt auf. Es liefen höchstens zwei Gäste gleichzeitig. Pro Sitzung wurden die deaktivierte Netzwerkanbindung im Startskript sowie zwei schreibgeschützte Medien über QEMU geprüft. Die dauerhafte Desktop-VM war unbeteiligt. Die 208 Pfeiltasten hatten jeweils Druck, Freigabe und eine passende Blender-Quittung. Die 32 Wartefenster blieben ohne Tasteneingabe. Es gab keinen Ersatzlauf.

Die folgende Tabelle enthält mittlere Beträge der gemessenen Verschiebung in Pixeln. Jeder Eintrag je Familie beruht auf 48 wirksamen Schritten je Schrittweite. Die Sollwerte wurden vorab mit der bisherigen effektiven Brennweite von 882,5 Pixeln bestimmt.

| Schritt | Soll nah / fern | Erwerbsfamilie nah / fern | Prüffamilie nah / fern |
|---|---:|---:|---:|
| 0,20 | 44,13 / 22,06 | 44,06 / 22,04 | 44,14 / 22,08 |
| 0,30 | 66,19 / 33,09 | 66,13 / 33,06 | 66,22 / 33,12 |

Die Tiefen betragen 4 und 8 Einheiten. Die Größen beider Flächen wurden proportional zum Abstand gewählt. Die externe Bildmessung ermittelte die Brennweite aus der Trennung der beiden Schwerpunkte im zentralen Bild. Gegenüber der geometrischen Vorhersage mit den gemessenen Brennweiten blieben alle Abweichungen unter 0,47 Pixeln. Die kalibrierte Differenzantwort erkannte alle 192 Bewegungen und blieb bei allen 16 Randanschlägen und allen 32 Wartefenstern aus.

Die [Anzeigezeiten](results/timing.csv) umfassen die ausgeführte Eingabe, die Quittung, das Abwarten stabiler Bildschirmabzüge und die Bereitschaftsprüfung. Sie messen eine Laufzeit auf dem Host. Das Kameramodell springt bei einer Taste zur nächsten Stellung. Die tatsächlich manipulierte Größe ist eine Strecke. Das Archiv gestattet keine Aussage über kontinuierliche Geschwindigkeiten oder die Dauer der Wahrnehmung im Gewebe.

| Gelegenheit | Anzahl | Median in ms | Minimum bis Maximum in ms |
|---|---:|---:|---:|
| Bewegung um 0,20 | 96 | 995,735 | 970,303 bis 1.096,195 |
| Bewegung um 0,30 | 96 | 995,831 | 968,464 bis 1.096,189 |
| Randanschlag | 16 | 995,037 | 968,750 bis 996,258 |
| Warten | 32 | 321,025 | 319,472 bis 345,507 |

## Verwendung des Archivs

`sessions[]` enthält die vier vollständigen Abläufe. Die Objekte in `rows` enthalten die reale Taste, die Gerätequittung, den Zustand der Kamera, die Dauer `display_us` und die seit Beginn der Folge vergangene Zeit `elapsed_us`. Die Kamerazahlen entsprechen Zehnteln einer Szeneneinheit. Port 0 ist Rechts (+0,20), Port 1 Unten (−0,30), Port 2 Links (−0,20) und Port 3 Oben (+0,30). Alle vier Tasten bewegen die Kamera horizontal.

Unter `triples[]` stehen `family`, `scene`, `kind`, `direction`, `key1`, `key2`, `port1`, `port2`, `steps` und die Bildprüfsummen `a`, `b`, `c`. Die beiden Zahlen in `steps` sind die ab eins gezählten tatsächlichen Tastenpositionen im jeweiligen Sitzungsprotokoll einschließlich aller Wartefenster. `coarse[hash]` und `stimuli[hash]` liefern die signierten tonischen 8×8- und 32×20-Impulsfolgen als Paare aus Mikrosekunden und Adresse. `phasic` verknüpft das geordnete Bildpaar `pair` mit der kalibrierten Folge `pulse` und der früheren Folge `old`. `panels` enthält ausschließlich externe Bildmaße.

Für die Vorhersage sind die beiden Portkennungen getrennte Ereignisse. Zulässig sind vor der Abgabe der Antwort nur die beiden ersten Reize und die entsprechenden Handlungskopien. Das dritte Bild und die Wirkung des zweiten Tastendrucks bleiben verborgen. Die übrigen Angaben gehören in den Beobachter. [Prüfplan für den Lernversuch](../STEP_FORECAST_PLAN.md)

## Bildfolge nach der zweiten Aktion als sensorische Referenz

Der unveränderte serielle Graph unterscheidet nach Eintreffen des dritten Bildes beide Schrittweiten in **16/16** Paaren der Erwerbsfamilie und **16/16** der Prüffamilie. Die simultane Kontrolle erreicht **0/16** und **1/16**. Der ursprüngliche Graph erreicht **5/16** und **10/16**. Die beiden gleichbudgetigen Staffelarme unterscheiden sich in der Ankunftszeit derselben lokalen Afferenzen. Die Auswertung nutzt in beiden Bewegungsvarianten dieselbe räumliche Apertur im mittleren Bild und das gleiche Richtungszeichen. Die vollständige Wiederholung reproduzierte alle nativen Antworten. [Natives Relay und Quellen](../README.md#weiterleitung-mit-zeitlich-gestaffelten-ankünften) · [Vorher festgelegte Auswertung und Einzelwerte](results/relay.json)

Vor Bild C unterschied ein lokal lernendes Gewebe die beiden Schrittweiten in **8/16** blinden Paaren. Eingefrorene und ohne Bestätigung erwerbende Kontrollen erreichten **0/16**. Die acht Ausfälle betrafen die kürzere Linksfahrt und zeigten das Ausbleiben einer der beiden örtlichen Flächenantworten. [Erwerb und Diagnoseschnitte](../STEP_FORECAST.md)

## Wiederholung

Die SHA256 des komprimierten Archivs lautet `b1440113927f1415bd127d84e9c075fc0fb2d5b7312c2179ee3fb5cb5b0b348f`. Die komplette zweite Auslese aus den privaten RGB-Dateien stimmte mit dem Archiv überein. Die öffentlichen Prüfungen laufen ab `NERVA_Modell/research`.

```bash
m=action_effect.active_blender.debian_viewport.parallax.step_transfer
python3 -B -m unittest "$m.test_steps"
python3 -B -m "$m.verify" verify
python3 -B -m "$m.prefix_audit" verify
```

Der vollständige Gegencheck benötigt die ursprünglichen privaten Bilddateien sowie die [festgelegten Sensorprogramme und Medien](../README.md). Eine weitere physische Messung benötigt einen frischen privaten Ordner. Eigene Szenendateien und reale Anzeigezeiten können andere Prüfsummen aufweisen.

```bash
umask 077
root=../../Messungen/LR-0090-I-active-vision
assets="$root/viewport-assets"
sensor="$root/motion-build/release/examples/baby1_sensor"
python3 -B -m "$m.export" verify --private "$root/viewport-parallax-step" \
  --assets "$assets" --sensor "$sensor"

fresh="$root/viewport-parallax-step-repeat"
mkdir "$fresh" && mkdir "$fresh/scenes"
BLENDER_USER_CONFIG="$(realpath "$fresh/scenes")" \
  "$root/tool/blender-4.5.3-linux-x64/blender" --background --factory-startup \
  --disable-autoexec --python-exit-code 1 \
  --python action_effect/active_blender/debian_viewport/parallax/step_transfer/prepare.py -- "$fresh/scenes"
python3 -B -m "$m.capture" --private "$fresh" --assets "$assets"
python3 -B -m "$m.export" record --archive "$fresh/observations.json.gz" \
  --private "$fresh" --assets "$assets" --sensor "$sensor"
```
