# LR-0090-I · Eine Rückkehr vermeiden und eine wirksame Alternative wählen

**Der Vergleichspfad bremste bei sämtlichen 144 ursprünglichen
Ankünften gezielt den Rückweg. Mit vier konkurrierenden Tasten
gelang der Wechsel zwischen den beiden wirksamen Ausgängen nur
in 1 von 48 Paaren.** Bei den sieben zuvor nicht im Vorhersageversuch
verwendeten Zentren gelang er in 0 von 42 Paaren. Bei drei wirksamen
Ausgängen kam die verlangte Fortsetzung mit derselben Taste in 6 von 24
Paaren zustande. Das [Gesamtkriterium](results/gates.json) ist
verfehlt. Gegen alle Kontrollen gleichzeitig gewann das Gewebe in
einem von sechs Starts. Für beide Teilprüfungen betrug der Median der
vollständigen Paare mit zeitlichem Nachweis null.

## Warum der Rückweg ausblieb und oft keine wirksame Taste gewann

Ein Paar verlangt **beide** Fortsetzungen P → Q → R und R → Q → P.
Im Original gaben beide Kandidaten vor der ersten Motorentscheidung
jeweils exakt die gemessene Menge signierter Rezeptoradressen ihres
Effekts wieder. Die frühesten Spikezeiten der Sinneswirkung selbst
sind kein Gegenstand dieser Gleichheit. Nur der Motorimpuls des
Rückweges verzögerte sich in beiden Richtungen um genau 16 ms. Eine
Unterbrechung der letzten hemmenden Synapsen beseitigte die
Verzögerung bei unverändertem Vorhersage- und Vergleichssignal.

| Zwei wirksame Ausgänge, Original | Vollständige Paare / 48 | Sichtbare Wahl / 96 | Rückweg / 96 | Taste ohne Wirkung / 96 |
| --- | ---: | ---: | ---: | ---: |
| Intakt | 1 | 15 | 0 | 81 |
| Hemmung abgetrennt | 0 | 28 | 14 | 68 |
| Sensorische Spur fehlt | 0 | 28 | 14 | 68 |
| Spuren innerhalb des Paares gekreuzt | 0 | 15 | 15 | 81 |
| Spuren innerhalb derselben Taste permutiert | 0 | 23 | 9 | 73 |
| Eingefroren | 0 | 28 | 14 | 68 |

Rückwege zählen als sichtbare Änderungen. Entfielen die 14 Rückwege
durch die Hemmung, so gewann nur einmal die jeweils andere wirksame
Taste. Bei den übrigen 13 Entscheidungen ging die sichtbare Wirkung
verloren. Die ursprüngliche Präferenz der Motoranschlüsse erklärt
diesen Befund innerhalb der gemessenen Fälle. Die beiden benötigten
Tasten lagen bei abgetrennter Hemmung nur in sieben der insgesamt
72 Paarvergleiche auf den ersten beiden Rängen. Exakt diese sieben
Paare gelangen. Bei allen 65 anderen Paaren lag eine dritte Taste
vor mindestens einem der beiden geforderten Gewinner.
[Vorab ergänzte Rangdiagnose](PRIORITY.md) · [Daten](results/priority.csv)

Das ist ein starker Nachteil bei ansonsten wirkungslosen Tasten.
Bei drei wirksamen Ausgängen waren von 48 einzelnen Entscheidungen
20 die erwünschte Fortsetzung und sechs eine andere sichtbare
Aktion. 22 Tasten blieben wirkungslos. In den eingefrorenen Netzen
fehlten Vorhersagen in 144 von 144 ursprünglichen Ankunftsproben.
Die Anschlüsse gaben dennoch 144 Entscheidungen und keinen
Wartefall aus, darunter 82 Tasten ohne Wirkung. Alle real beobachteten
Zustände erlauben mindestens zwei sichtbare Änderungen. Einen
physischen Zustand ganz ohne wirksame Aktion gibt es in diesem
Korpus nicht. [Kontrollen](results/absence.csv)

## Übertrag auf neue Aufnahmen

Die Vorhersageraster aller vier Anschlüsse waren auf beiden neuen
Darstellungen in sämtlichen 144 Richtungen unverändert gegenüber
dem Original. Bei keiner der Richtungen entsprachen jedoch **beide**
vorhergesagten Adressmengen exakt den geänderten physischen Wirkungen.
Mit neuer Schrift und Farbe feuerte der Vergleich am Rückweg in
132 von 144 Richtungen früh genug. Bei verschobenem Inhalt waren es
96 von 144. Auf der verschobenen Darstellung gelangen zwar wiederum
sechs vollständige Wiederholungspaare. Nur vier davon zeigten in
beiden Richtungen das verlangte zeitliche Vergleichssignal.
Gleiche Gewinnerzahlen können unterschiedliche Mechanismen verdecken.
[Adressmessung](results/addresses.csv) · [Paarergebnisse](results/pairs.csv) ·
[Sechs Starts](results/seeds.csv) · [Gesamttabelle](results/summary.csv)

Ein naheliegender Folgetest bindet den frühen Zugriff auf den
Motoranschluss an die lokal erlernte Vorhersage einer Wirkung und
behält den späten Zugang für Wege ohne Vorhersage bei. Die aktuelle
Messung überprüft den Verlust durch die Konkurrenz. Ob ein
Vorhersagevorrang die Wahl verbessert, benötigt einen gesonderten
Vergleich.

## Was der Vergleich isoliert

Die [physische Matrix](../affordance_lab/README.md) stammt aus dem
Debian-Leseraum. Der [Versuchsplan](PLAN.md) wählt vorab alle acht
Paarungen, bei denen genau zwei Tasten von Q wegführen und beide
Nachbarn wieder nach Q führen. Vier weitere Paare prüfen, ob eine
erneute Betätigung derselben Taste im richtigen Moment über Q hinaus
führt. Elf weitere Paare stehen lediglich im
[Verzeichnis der gemessenen Übergänge](results/topology.csv).

Für jedes Zentrum wird ein eigenes Netz achtmal mit allen vier
physischen Wirkungen dieses Zentrums konfrontiert. Die Tastenfolge
ist beim Erwerb vorgegeben. Jede Episode nutzt die vollständigen
tonischen Impulse des Ausgangsbildes, eine bestätigte Motorkopie
und die signierten Differenzimpulse des gemessenen Folgepaares.
Die [native Schaltung](https://github.com/SirGator/NERVA_Modell/blob/79909277385b2176b552f71f1a1356433d7326ee/research/action_effect/affordance_native_opponent/README.md)
hat in der hier benutzten Vierkanalversion 11.157 Zellen und 1.206.544
Kontakte. Sie lernt die Vorhersage je Kandidat über lokale synaptische
Änderungen. Die Zuordnung gegensinniger Rezeptoradressen und die
Verzögerung durch den Vergleichspfad sind konstruiert.

Für die erste Abfrage spielen wir den gemessenen vorherigen
Tastendruck P → Q und seine sensorische Folge auf einer Kopie des
erlernten Zustands ein. Für die zweite verwenden wir R → Q auf einer
weiteren Kopie desselben Zustands. Das tonische Bild Q und sämtliche
erworbenen Gewichte sind identisch. Jede aktuelle Wahl entsteht vor
einer möglichen nächsten Ausführung. Die Probe erhält keine Auskunft
über wirksame Tasten, Rückwege oder Alternativen. Nur die externe
Auswertung vergleicht den Gewinner mit der physischen Matrix.

Sechs gekoppelte Starts liefern je zwölf Vergleiche. Innerhalb jedes
Starts teilen die Graphen Initialisierung, Tastenbindung, motorischen
Vorrang und Übungsreihenfolge. Der Versuch prüft weder das gleichzeitige
Lernen aller Ansichten in einem Graphen noch die selbstständige Anfahrt
zum jeweiligen Zentrum.

## Messdaten und Reproduktion

Die sechs Archive `results/native-95111.json.gz` bis
`results/native-95116.json.gz` enthalten pro Start alle 24 Sitzungen.
Sie binden [Plan](PLAN.md), [Rangdiagnose](PRIORITY.md),
[Auswahl](fixture.py), [Ablauf](study.py) und die beiden physischen
Korpora über Prüfsummen. Aus dem Original und den
[beiden getrennten Darstellungen](../affordance_transfer/README.md)
erzeugt die Prüfung jede Anfrage neu und verifiziert ihren Hash.
Die vollständigen nativen Antworten umfassen alle
[4.608 Erwerbsquittungen](results/acquisition.csv) und 1.584 Abfragen
einschließlich der Vorproben und der identischen letzten Kontrollabfrage.
Die Auswertung prüft die erste sensorische Ankunft pro Adresse,
die Motorkopien, die physischen Eingaben der Vorgeschichte,
die Quorumentscheidungen und die unveränderten Vorhersagen beim
Relaisschnitt. Das Archiv enthält keine Rohbilder.

Alle elf Tests und die erneute Berechnung der Tabellen bestanden.
Die vollständige unabhängige Ausführung der 144 Sitzungen mit demselben
nativen Programm reproduzierte alle Antworten exakt. Die erste Serie
dauerte mit sechs parallelen Prozessen knapp sechs Minuten zuzüglich
des Vorlaufs. Die Wiederholung benötigte mit vier Prozessen gut acht
Minuten. Die öffentliche Prüfung läuft ab `NERVA_Modell/research`.

```bash
exp=action_effect/affordance_opponent_probe
bash "$exp/verify.sh"
```

Der native Vergleich benötigt einen separaten Checkout des
[Hoststands](https://github.com/SirGator/NERVA_Modell/tree/79909277385b2176b552f71f1a1356433d7326ee/research/action_effect/affordance_native_opponent)
mit derselben lokalen NERVA-Abhängigkeit wie das Modellrepository.
`OPPONENT_REPO` bezeichnet dessen Wurzel. Ein abweichender Binärhash
wird bei einer unabhängigen Kompilierung gemeldet. Die Prüfung
verlangt in jedem Fall exakte Übereinstimmung aller Anfragen und
Antworten. Optional beschränkt ein zweites Argument nach dem Programm
den Vergleich auf einen der sechs Starts.

```bash
host="$OPPONENT_REPO/research"
cargo build --offline --locked --release --target-dir "$host/target" \
    --manifest-path "$host/action_effect/affordance_native_opponent/Cargo.toml"
binary="$host/target/release/nerva-affordance-opponent"
bash "$exp/verify.sh" "$binary"
```

Für eine neue Serie in einer separaten Arbeitskopie bleibt die
vorab veröffentlichte `results/topology.csv` erhalten. Der Aufruf
`record` schützt vorhandene Sitzungsarchive. Ein frisches Verzeichnis
außerhalb des Modellrepositorys hält die einzelnen Sitzungen fest.
Der technische Vorlauf verwendet die erste reguläre Kombination und
wird bei unveränderten Prüfsummen direkt wiederverwendet.

```bash
m=action_effect.affordance_opponent_probe
work="$(mktemp -d)"
python3 -B -m "$m.study" smoke --binary "$binary" --scratch "$work"
python3 -B -m "$m.study" record --binary "$binary" --scratch "$work"
python3 -B -m "$m.analysis" write
bash "$exp/verify.sh"
```

## Technischer Anschluss für spätere selbstständige Entscheidungen

[loop.py](loop.py) bildet einen getrennten Versuch mit einer
fortgesetzten Sitzung pro Arm ab. Die drei nativen Arme sehen beim
Erwerb dieselben zwei Blöcke von je 84 Originalerfahrungen. Der
Beginn der anschließenden Tätigkeit ist das Anfangsbild der gewählten
Darstellung. Nach jeder selbst gewählten Taste folgt ausschließlich
das Paar aus der gemessenen Umgebung inklusive der physischen
Differenzimpulse. Warten erhält das aktuelle Bild ohne Ausführung.
Auch eine wirkungslose Taste wird mit dem echten Anschluss bestätigt.
Die aufgezeichnete Umgebung wird ohne Rücksetzung innerhalb der
Handlungsfolge fortgesetzt. Die gleichverteilte Kontrolle wählt
ausschließlich tatsächliche Tasten.

Ein technischer Vorlauf mit Start 95171 prüfte den Datenaustausch
für je vier Möglichkeiten im Original. Alle drei nativen Varianten
betätigten viermal eine wirkungslose Taste. Die Zufallsfolge hatte
drei sichtbare Effekte. Diese kurze Prüfung mit einem einzigen Start
hat kein eigenes Verhaltenskriterium und gehört zu keinem der
Paarvergleiche. Sie lässt keine Aussage über längerfristige Erkundung
zu. Eine größere Folgestudie und der Übertrag einer selbst gewählten
Folge auf eine neue Darstellung bleiben offen.

```bash
python3 -B -m "$m.loop" record --binary "$binary" --view original \
    --seed 95171 --steps 4 --output "$work/connector.json.gz"
python3 -B -m "$m.loop" verify --view original \
    --seed 95171 --steps 4 --output "$work/connector.json.gz"
```
