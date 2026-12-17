# Erlernte Bewegungsrichtung aus der Motorkopie

**Eine bestätigte Taste genügte nach dem lokalen Erwerb für eine
frühe Richtungsvorhersage.** Beide Netze sagten die Richtung aller
16 zurückgehaltenen seitlichen Kamerabewegungen korrekt voraus.
Die erste Prognose entstand jeweils im elften Übungsschritt.
Der zweite Bildreiz war zu diesem Zeitpunkt noch nicht in der
Simulation eingeplant.

**Die Vorhersage scheiterte an allen 46 Randanschlägen.** Für
die 50 sichtbaren Wechsel der aufgezeichneten Debian-Gäste stimmte
das Vorzeichen. Jede weitere gleichgerichtete Taste an einer
Bildgrenze löste weiterhin eine Bewegungserwartung aus. Werden auch
die blockierten Tasten bewertet, stimmen 50 von 96 Prognosen.
Ein prinzipiell stummes System erhält hier 46 von 96 Treffern.

## Was erworben wurde

Die beiden Arme mit intaktem Lernen erhielten je 16 tatsächliche
Übergänge aus dem angeleiteten Vorlauf der
[Debian-Gäste](https://github.com/SirGator/NERVA_Modell/tree/3ca810c2a3a05cc513f960a5c745c7096c76dfc1/research/action_effect/active_blender/debian_choice).
Acht Hin- und Rückwege verbanden die Bildmitte bei Start 95601 mit
dem rechten Nachbarbild und bei 95602 mit dem linken. Je Taste waren
somit nur ein Ausgangsbild und eine Wirkung zu sehen. Für diese neue
Messung wurden die Bildschirmabzüge nochmals mit der tonischen
32×20-Transduktion erfasst. [Übungsimpulse und Hardwarecodes](results/exposure.json.gz)

Die [Messung](study.py) legt die tatsächliche, im Gast bestätigte
Motorkopie an. Der [Rust-Host](src/main.rs) sieht zwei zeitlich
getrennte vollständige Impulslisten und die Nummer der kopierten
Motorgruppe. Er führt keine Taste aus. Für die zusätzlichen
Kameraperspektiven stammen die Motornummern aus dem aufgenommenen
Kamerapfad. Es gibt dort keine Hardwarequittung. Erwartete Richtungen
und Bildinformationen wie die Kameraposition bleiben beim externen
Beobachter. Dies ist ein Replay nach einer abgeschlossenen physischen
Sitzung. Keine dieser Prognosen hat deren Tastenwahl beeinflusst.

| Bedingung beim Erwerb | Passende Frühantworten bei 16 Translationen je Endzustand | Reaktion |
| --- | ---: | --- |
| Intakte Motorkopie und sensorische Ankunft | 16 | beide Richtungen passend |
| Eingefrorene Gewichte | 0 | stumm |
| Jede Kopie je viermal mit jeder Bewegung | 0 | stumm |
| Kopien durchgehend getauscht | 0 | 16 entgegengesetzte Antworten |
| Beobachtungskontakte unterbrochen | 0 | stumm |
| Nur visuelle Beobachtung | 0 | stumm |

Die Zahlen gelten jeweils für beide Übungsfolgen. Die [Entscheidung](results/gates.json)
folgt den [vorab festgelegten Anforderungen](PLAN.md).
Alle [Bedingungen](results/groups.csv) verwendeten dieselben Bildfolgen,
Zellzahlen und Kontaktzahlen. Die vorgelagerten Richtungsspitzen und
die Aktivitäten der Summenzellen stimmten bei gleichen Bildern in
allen Armen überein. Das Vertauschen aller Kopien führte anschließend
bei unveränderter Testzuordnung zur Umkehr jeder Prognose. Das
balancierte Mischen hielt die Anzahl motorischer Impulse konstant.

Auf den 16 weiteren Rotationen pro Endzustand lagen ebenfalls
16 richtige Frühantworten vor. Je 16 echte Wartefälle mit
unveränderter Kamera und ohne Motorkopie blieben stumm. Diese
Wartefälle sind von quittierten Anschlägen am Rand zu unterscheiden.
Jede der beiden Prüfungen verwendete dieselben Testbilder. Die zwei
Lernverläufe liefern keine zusätzlichen unabhängigen Bildstichproben.
Die 50 sichtbaren Debian-Schritte enthalten acht verschiedene
gerichtete Übergänge, die 46 Randfälle zwei verschiedene Bildpaare.

## Neuronaler Weg und Zeitordnung

Der Host übernimmt den vollständigen Graphen der
[lokalen Bewegungsschaltung](../native/README.md) und erweitert ihn
vor dem Start auf 73.941 Zellen und 132.514 Kontakte. Jede lokale
Richtungszelle erregt die passende Summenzelle. Über ein hemmendes
Zwischenneuron trifft ein gleich großer Gegenbeitrag mit derselben
Verzögerung auf der anderen Summenzelle ein. Die Gruppierung der
Merkmale nach Richtung ist vorgegeben. Beide motorischen Gruppen
haben je acht Zellen mit anfangs identischen Kontakten zu beiden
Vorhersagezellen. Nur diese 32 Gewichte sind plastisch.

| Zeitpunkt im 64-ms-Fenster | Vorgang |
| --- | --- |
| 1–3.000 µs | Erstes Bild |
| 4.000 µs | Kopie der bestätigten Taste |
| 4.100 µs | Eintreffen der motorischen Beiträge und gegebenenfalls früher Spike |
| 8.000 µs | Prognose ausgelesen, anschließend zweite Reizfolge eingeplant |
| 8.001–11.000 µs | Zweites Bild |
| 12.500 µs | Lokale Richtungsmerkmale |
| 12.700 µs | Sensorische Summenzellen |
| 12.800 µs | Bestätigungskontakt und später Spike der Vorhersagezelle |

Die vorhandene NERVA-Regel
[`PairStdp.with_arrival_confirmation`](https://github.com/SirGator/NERVA/blob/6080dca17177925178b4e64656757a212420207e/src/learning/arrival_confirmation.rs)
benutzt eine eigene signalisierende Synapse für die spätere
Beobachtung. Der frühe Spike kann sich selbst keine Bestätigung
geben. Im Versuch löste jede tatsächliche Zustellung über diese
Synapse auch einen späten postsynaptischen Spike aus. Maßgeblich
für die Regel ist die Zustellung. Ein späterer Feuervorgang allein
genügt dafür nicht.

Bei der nächsten Ankunft am selben Motorkontakt wirkt die frühere
Bestätigung als Schritt von +0,030, ihr Ausbleiben als −0,022. Die
vorhandene weiche Gewichtsbegrenzung dämpft diese Sollschritte.
Der ausgelieferte Impuls behält die Stärke vom Absendezeitpunkt.
Deshalb liegt die Summe der acht bestätigten Gewichte nach vier
Änderungen in Schritt 9 bzw. 10 bereits über eins, der erste frühe
Spike folgt erst in Schritt 11 bzw. 12. Das jeweils letzte offene
Signal entfällt beim Einfrieren. Am Ende hatte jeder passende
Kontakt etwa 0,22649, jeder entgegengesetzte 0. Die
[Gewichtsverläufe](results/trajectory.csv) enthalten die Summen
je Richtung und Motorgruppe nach jedem Zeitfenster.

## Gültigkeit und nächster Test

Die Vorhersage hängt in diesem Graphen vor Eintreffen des zweiten
Bildes nur von der Motorgruppe und ihren erlernten Gewichten ab.
Das erste Bild hat keinen Weg zur frühen Erwartung. Ein auf derselben
Tastenbelegung beruhender Richtungswechsel kann deshalb auch bei
anderen Objektformen gelingen. Ob die aktuelle Ansicht den Schritt
zulässt, kann dieser Pfad prinzipiell nicht aus dem Bild erschließen.
Auch die richtige Richtung unterscheidet in dieser Serie weder
Drehung von Translation noch nahe von fernen Objekten.

Ein Folgeversuch sollte örtliche Kontakte zwischen früher Bildaktivität
und Motorkopie mit derselben Synapsenzahl wie bei einer räumlichen
Permutation prüfen. Dieselbe Taste müsste im Inneren zuverlässig
eine Bewegung und am bekannten Rand ihr Ausbleiben vorhersagen.
Zur Übertragung wären zusätzlich untrainierte Randansichten,
veränderte Oberflächen und gleiche Tasten bei geänderter Wirkung
erforderlich.

## Reproduktion

Die [Testpaare](results/tests.json.gz) und die
[kompletten neuronalen Antworten](results/traces.json.gz)
ermöglichen eine eigenständige Prüfung ab `NERVA_Modell/research`.
Rohbilder, ein laufender Gast und Blender werden dafür nicht benötigt.
Die Skripte prüfen vor jeder Prognose die Summe der abgesendeten
Gewichte. Aus jeder vorherigen sensorischen Bestätigung rekonstruieren
sie die erwartete Richtung und die gedämpfte Größe des nächsten
Gewichtsschritts mit einer absoluten Toleranz von 10⁻⁷. Die erneute
Ausführung vergleicht alle tatsächlich gespeicherten 32-Bit-Werte
und Impulszeitpunkte exakt. Alle zwölf Sitzungen mit 192
Erwerbsfenstern, 24 Vorabproben und 1.152 nachträglichen
[Abfragen](results/probes.csv.gz) stimmten in der Wiederholung überein.

```bash
exp=action_effect/active_blender/local_motion/copy_forecast
bash "$exp/verify.sh"
export CARGO_TARGET_DIR="$PWD/target"
cargo test --locked --offline --release --manifest-path "$exp/Cargo.toml"
cargo build --locked --offline --release --manifest-path "$exp/Cargo.toml"
bash "$exp/verify.sh" "$CARGO_TARGET_DIR/release/nerva-copy-forecast"
```

Der [öffentliche Datensatz](https://github.com/SirGator/NERVA_Modell/tree/51144a9b3d3f1a117e60c9710f11c0678fa82e33/research/action_effect/active_blender)
kann optional in einem separaten Checkout `DATA_REPO` gegengeprüft
werden. Beide Repositories verwenden NERVA als Geschwisterverzeichnis.
Für die erneute Transduktion der Übungsbilder sind zusätzlich der
ursprüngliche Sensor und die privaten Gastabzüge erforderlich.

```bash
m=action_effect.active_blender.local_motion.copy_forecast
data="$DATA_REPO/research/action_effect/active_blender"
python3 -B -m "$m.corpus" verify --data "$data"
python3 -B -m "$m.corpus" verify --data "$data" \
    --sensor "$SENSOR" --private "$PRIVATE/debian-choice"
```

In einer frischen Arbeitskopie ohne den Ergebnisordner erzeugen
`corpus record` mit denselben drei Eingaben, `study record --binary`
mit dem gebauten Programm und `analyze write` die veröffentlichten
Messungen und Tabellen.
