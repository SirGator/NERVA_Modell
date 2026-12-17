# Baby-1 · Nativer Graph in der Debian-Schleife

[Versuchsplan](PLAN.md) · [Sitzungsdaten](results/sessions.csv) ·
[Messarchiv](results/observations.json.gz)

Der kleine [Rust-Host](../examples/baby1_native.rs) verbindet
das sensorische LR-0090-B-Relay, 256 rekurrente
Assoziationszellen und sieben Motorgruppen in derselben
Simulation. Die Rezeptoren erhalten RGB8-Aufnahmen, das
Gewebe erhält Pulse aus den räumlichen Farbkontrasten.
Die ausgelöste Handlung wirkt im frischen Debian-Gast.
Zur Simulation gelangt das physische Folgebild.
Regionen tauschen neuronale Ereignisse über Synapsen aus.
Eine klar bestimmbare nächste Aktion entsteht am festen
Motoranschluss aus dem ersten lokal erreichten Quorum.

Der Pilot mit zwei anderen Netzstarts verwendete neutrale
zufallsbasierte 8×8-Farbraster. Jeweils 18 von 24 Frames
erzeugten eine Motorentscheidung. Alle sieben Richtungs-,
Tasten- und Klickausgänge waren aktivierbar. Der Vorlauf
prüfte lediglich den Signalweg. Er floss nicht in die
Gaststatistik ein.

Die Gastläufe verwenden das vorhandene
[Baby-0-Labor](../baby0/README.md) mit schreibgeschützter
Live-ISO, privatem QMP und deaktiviertem Netz.
Die vorhandene Entwicklungs-VM und die Baby-0-Ansicht
laufen außerhalb des Harnesses.

## Ergebnisse

Zwölf frische Gäste absolvierten insgesamt **1.152
geschlossene Schritte**. Die vorbereiteten Bilder
waren bei jeder Startdarstellung bytegleich. In allen
Armen blieben **1.539 Zellen und 26.852 Kontakte**
erhalten. Der Modellprozess wurde nach Schritt 48 aus
dem validierten Zwischenzustand fortgesetzt.

| Arm | Schritte | Sichtbare Änderungen | Wirksame Tasten/Klicks | Blockierte Bewegungen | Wiederholte unwirksame Aktionen |
| --- | ---: | ---: | ---: | ---: | ---: |
| Plastisch | 384 | 182 | 74 | 156 | 179 |
| Eingefroren | 384 | 138 | 43 | 83 | 66 |
| Zufällig | 384 | 342 | 164 | 0 | 2 |

Wirksame Tasten und Klicks wurden im Gast tatsächlich
quittiert und erzeugten eine sichtbare Änderung. Zeiger-
bewegungen zählen dafür nicht. Eine unwirksame Wiederholung
ist dieselbe Nicht-Warteaktion direkt nach sich selbst, wenn
das Bild bei dieser Ausführung gleich bleibt.

Der plastische Arm gewann bei diesem Maß gegenüber jeder
Kontrolle in **einer von vier** gepaarten Sitzungen. Das
vorab festgelegte Kriterium von drei Siegen je Kontrolle
wurde verfehlt. Im plastischen Arm entfielen je Sitzung
57 bis 75 der 96 Schritte auf die häufigste einzelne
Aktion. Zugleich entstanden 621.501 native synaptische
Änderungsereignisse. In beiden Vergleichsarmen lag deren
Zahl bei null. Die wachsende Aktivität und die lokale
Plastizität gingen in diesem Versuch also mit mehr
unwirksamen Wiederholungen einher.

### Optische Wirkung auf den nativen Graphen

Die Farb- und Formzustände erzeugten schon im eingefrorenen
Graphen bei beiden Netzstarts unterschiedliche Spikeverläufe
bis zur Motorregion und unterschiedliche erste Motoraktionen.
Die Veränderung der Auswahl geht in diesen Startproben auf
die Eingabe und vorhandene Verschaltung zurück.

In den verworfenen Kopien mit tatsächlichem Folgebild
und altem Bild unterschied sich der Spikecode am Sensor,
Relay, Empfänger und Assoziationsgewebe in **12/12**
Fällen. Die Motorantwort änderte sich in **11/12** Fällen,
die nächste tatsächlich ausgewählte Aktion in **2/12**.
Je ein solcher Wechsel trat beim plastischen und
eingefrorenen Modell auf.

Alle 1.152 nativen Antworten, die Zwischen- und Endzustände
und beide Zweige der zwölf Bildforks ließen sich aus den
Original-RGB-Aufnahmen exakt reproduzieren. Die gemessene
reale Dauer je Gast lag im Median bei 35,52 Sekunden
einschließlich Start und Prüfungen.

Der Versuch belegt die durchgehende neuronale und
physische Rückkopplung in dieser Architektur. Die
Ergebnisbreite bleibt klein. Getrennte Startdarstellungen,
reine RGB-Rückmeldung und kurze Sitzungen erlauben keine
Aussage über stabilen Kontextwechsel nach weiterem Lernen.

## Reproduktion

Aus `NERVA_Modell/research` ausführen. Für die frischen
Gäste ist das lokale Debian-Labor erforderlich. Die
versionierten Ergebnisse enthalten ausschließlich Prüfsummen
und native Telemetrie. Die ursprünglichen RGB-Aufnahmen und
Checkpoint-Dateien bleiben im privaten Messarchiv.

```bash
set -euo pipefail
umask 077
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
cargo test --offline --locked --example baby1_native -j 3
cargo build --offline --locked --release --example baby1_native -j 3
work=$(mktemp -d ../../Messungen/baby1-native-XXXXXXXX)
install -m 700 target/release/examples/baby1_native "$work/baby1_native"
export BABY0_BINARY="$work/baby1_native"
python3 -B -m baby1_native.study run "$work/guests" --workers 3
python3 -B -m baby1_native.study export "$work/guests" "$work/export"
python3 -B -m baby1_native.study verify "$work/export" --private "$work/guests"
```

Diese Prüfung benötigt weder eine VM noch ein Modellprogramm.

```bash
python3 -B -m baby1_native.study verify baby1_native/results
```
