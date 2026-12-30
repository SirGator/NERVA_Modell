# Laufendes NERVA-Modell

[Projektstartseite](../README.md) ·
[Modell offline bauen und prüfen](#hemisphären-und-innere-verschaltung) ·
[Langzeitforschung in der VM](../research/SENSORY_LANGZEITFORSCHUNG_GOAL.md)

`NERVA_Modell/Modell/` enthält das ausführbare visuelle Modell: Wahrnehmung, rekurrente
Verarbeitung, lokales Lernen und Aktionen über die vollständige virtuelle Tastatur.
Kontrollierte Forschungsversuche und externe Auswertungen liegen ausschließlich
im [Research-Harness](../research/README.md).

Der [Forschungsüberblick](../research/sensory_model/forschung.md)
zeigt die Unterschiede zwischen Regelübertragung, Abruf und
kurzzeitiger Bildreaktion. Die Versuche mit
[Hemisphären](../research/sensory_model/visual_hemispheres.md) und
[Lernregeln](../research/sensory_model/visual_rules.md) verwenden den
regulären Verarbeitungskern.

Das laufende Modell kann die [Zuordnung gelernter Gewichte](../research/sensory_model/visual_placement.md)
auf einer eingefrorenen Kopie prüfen. Die Methode
[`diagnostic_placement_fork`](src/model/sensory/placement.rs) trennt
visuelle Eingänge und rückläufige Verbindungen im Verarbeitungskern.
Bei einer Verschiebung bleiben die Gewichtswerte je Ziel und je
erregender oder hemmender Quellgruppe erhalten. Motorverbindungen,
Aktionskopien, Leitungslaufzeiten und bereits unterwegs befindliche
Impulse bleiben unverändert. Die [Tests](tests/visual_placement.rs)
vergleichen jeden Kontakt und den Zustand des Ausgangsmodells.
Die normale Sitzung ruft diesen Diagnoseweg nur auf ausdrückliche
Anforderung über die Rust-Methode auf.

```text
VM-Bild → Sensorik → räumlicher rekurrenter Core → Motorik → Tastatur
                       ↕ Wachstum / Pruning          │
                       ↕ STDP / Homöostase            └→ Rückführung
```

Das lokale **Live-Dashboard** zeigt Netzaktivität, VM-Bild, Tasten und
Lern-/Strukturänderungen. Es startet mit:

```bash
./NERVA_Modell/Modell/run-demo.sh gui
```

[Bedienung und Voraussetzungen](../Dashboard/README.md). Die bisherigen
Terminalaufrufe bleiben erhalten.

Vom aktiven Projektverzeichnis `DSVLM/main/` starten. Die Skripte bauen
offline; für `demo` und `smoke` werden QEMU und GNU-binutils benötigt:

```bash
./NERVA_Modell/Modell/run-demo.sh
./NERVA_Modell/Modell/run-demo.sh demo --steps 100 --seed 7
./NERVA_Modell/Modell/run-demo.sh demo --frozen
./NERVA_Modell/Modell/run-demo.sh demo --keyboard wasd
./NERVA_Modell/Modell/run-demo.sh demo --fixed-topology
./NERVA_Modell/Modell/run-demo.sh demo --no-feedback
./NERVA_Modell/Modell/run-demo.sh demo --model direct
./NERVA_Modell/Modell/run-demo.sh demo --visual-exposure
./NERVA_Modell/Modell/run-demo.sh attach /tmp/nerva-qmp.sock
./NERVA_Modell/Modell/run-demo.sh layout
./NERVA_Modell/Modell/run-demo.sh smoke
```

`demo` startet eine eigene visuelle QEMU-VM. `attach` verwendet eine vorhandene
VM. `smoke` prüft den vollständigen Weg mit echten Pixeln und allen 105 Tastencodes.
Neue Laufprotokolle und Bildschirmaufnahmen werden unter `Messungen/Modell/` abgelegt.
Die bisherigen Messläufe liegen unverändert unter `Messungen/Experimente/`.
`--visual-exposure` aktiviert bei Helligkeitskodierung die begrenzte
Verstärkung in den visuellen Rezeptorfeldern. Das Laufprotokoll hält
die Aktivierung fest. [Debian-Gegenprobe](../research/SENSORY_DESKTOP_RESEARCH.md#lokale-helligkeitsanpassung-im-wahrnehmungspfad)

## Hemisphären und innere Verschaltung

Für einen ersten Test aus dem Stammverzeichnis `NERVA_Modell` ist
weder ein laufender Gast noch ein Wechsel des Framework-Zweigs nötig.

```sh
./Modell/run-demo.sh --pinned inspect --hemispheres 4 --layers 4
xz -dc research/sensory_model/results/visual-frame.ppm.xz |
  ./Modell/run-demo.sh --pinned probe /dev/stdin --architecture hippocampal \
    --fixed-topology --hemispheres 4 --clusters 4 --learning-summary
```

Die Option `--pinned` steht vor dem Terminalbefehl. Das Skript baut
die aktuelle Modellanwendung offline mit dem festgelegten NERVA-Stand
aus dem lokalen Git-Archiv. Das hilft etwa, wenn dem ausgecheckten
Framework die Tokenports fehlen. Es braucht dazu Python, Git und
die lokal vorhandenen Rust-Abhängigkeiten. Die Bilddaten des Beispiels
liest `xz` aus dem Archiv. Für mehrere Aufrufe hintereinander kann man
anschließend direkt `research/target/release/nerva-vm` verwenden.
Ohne `--pinned` nutzt das Skript wie bisher `NERVA_VM_BINARY` oder
die aktuelle Arbeitskopie des Frameworks.

`inspect` baut dasselbe Modell wie `demo` auf und gibt vor dem ersten
Bild einen JSON-Bericht aus. Es startet keinen Gast, schreibt keine
Sitzungsdateien und gibt keine Tasten aus. Die folgenden Beispiele
beginnen in `NERVA_Modell/research`. Der erste Befehl liest den im
[Buildskript](../research/sensory_model/build.py) festgelegten NERVA-Stand
aus dem lokalen Git-Archiv des Nachbarprojekts. So kann der dortige
Arbeitszweig auch während eines Experiments unverändert bleiben.

```sh
python3 -B -S -m sensory_model.build --offline --test --vm
target/release/nerva-vm inspect
target/release/nerva-vm inspect --hemispheres 4 --layers 4 --architecture hippocampal
target/release/nerva-vm inspect --hemisphere-sizes 64,192 --clusters 4 --bridges 1
```

Ohne Angaben zur Aufteilung bleibt die räumliche Verdrahtung aktiv.
Mit `--hemispheres 1` erhält der Kern die ungeteilte Vergleichsschaltung
mit gemischter Zellreihenfolge. Für zwei oder mehr Teile verwendet das
Modell standardmäßig einen der vier ausgehenden Kernkontakte jeder
Zelle als Brücke zum nächsten Teil im Ring. Bei `--hemispheres 3`
entstehen zum Beispiel Gruppen aus 86, 85 und 85 Zellen. Exakte Größen
müssen zusammen `--processing` ergeben. Die Aufteilung setzt einen
rekurrenten Kern voraus.

Mit `--layers 4` gehen alle lokalen Kontakte in die nächste von vier
Schichten. Mit `--clusters 4` geht je Zelle ein lokaler Kontakt in die
nächste Gruppe, sofern es lokale Kontakte gibt. Jeder Teil muss sich
gleichmäßig unterteilen lassen. Der [Aufbau](src/model/hemispheres.rs)
verändert nur die Ziele innerer Kontakte. Bei vier gleich großen Teilen
und einer Brücke pro Zelle zählt `connections` je 192 lokale, 64
eingehende und 64 ausgehende Kontakte. Die 1.024 Kernkontakte enthalten
die 256 Brücken bereits.

Auch `demo`, `smoke` und `attach` verwenden diese Optionen.
Zum Test mit einem eigenen VGA-Gast und dem oben gebauten Programm
genügt bei installiertem QEMU folgender Aufruf aus `research`.

```sh
NERVA_VM_BINARY="$PWD/target/release/nerva-vm" ../Modell/run-demo.sh smoke --steps 40 --hemispheres 4 --layers 4
```

In `report.json` stehen dann unter `hemispheres` die Bauvorgabe
(`recipe`) und die gezählten Kontakte zu Beginn (`initial`) und Ende
(`final`). Die Grenzen gelten nur zu Beginn. Später können Verbindungen
entstehen und verschwinden. Für eine feste Topologie gibt es
`--fixed-topology`. Gewichtslernen bleibt dabei möglich.
Die [Tests](tests/hemisphere_cli.rs) prüfen auch asymmetrische Größen,
die automatische Regelwahl und zusammen unzulässige Optionen.

### Wie sich die anfängliche Verschaltung verändert

Mit `--core-graph` enthalten `inspect` und `probe` unter
`core_graph` auch den vollständigen Kern **vor dem ersten Bild**.
Die Gastsitzungen `demo`, `smoke` und `attach` schreiben bei
dieser Option `core-initial.json` vor dem ersten Modellschritt
und `core-final.json` nach dem letzten. Die Dateinamen stehen im
Sitzungsbericht. Ohne die Option entfallen beide Dateien.

```sh
target/release/nerva-vm inspect --hemispheres 4 --clusters 4 --core-graph
NERVA_VM_BINARY="$PWD/target/release/nerva-vm" ../Modell/run-demo.sh smoke --seed 42 --steps 40 --hemispheres 4 --clusters 4 --core-graph
```

In `cells` stehen die Zellkennung, der Ort im Modellraum und die
hemmende oder erregende Polarität. Bei einer Aufteilung gibt
`parts` die Zellkennungen in der Reihenfolge der ursprünglichen
Schichten oder Gruppen an. Im räumlichen Standardkern ist
`parts` gleich `null`. In `contacts` stehen Kennung, Quelle, Ziel,
Verzögerung in Mikrosekunden, Gewicht und die beiden Merkmale
`enabled` und `plastic` jedes Kontakts zwischen Kernzellen.

Die Kontaktkennung erlaubt zusammen mit `structure.csv` die
Unterscheidung zwischen erhaltenen, neu gebildeten und wieder
abgebauten Verbindungen. Der [Gasttest](tests/visual_qemu.rs)
rekonstruiert aus den protokollierten Änderungen die Endpunkte
jedes verbliebenen Kontakts. Im [Wachstumsversuch mit 288 Gastläufen](../research/sensory_model/visual_growth.md)
lagen bei vier Hemisphären rund drei Viertel der erhaltenen alten
Kontakte innerhalb eines Teils. Bei erhaltenen neuen Kontakten
war es knapp ein Viertel. Zum Fortsetzen eines Modells dient
der [vollständige Modellstand](#neuronalen-zustand-direkt-fortsetzen).

## Welche Lernregel ist aktiv?

`--learning-rule automatic` bleibt die Voreinstellung. Das kortikale
Profil ohne Neuromodulation verwendet dann die Paarregel. Bei aktiver
Neuromodulation oder einem hippocampalen Profil wählt das Modell die
Dreifaktorregel. Für das hippocampale Profil ist die Neuromodulation in
der laufenden Anwendung standardmäßig aktiv. `--no-neuromodulation`
schaltet dort das lokale Lernsignal aus und lässt die automatische
Regelwahl unverändert. `--learning-rule pair` und `--learning-rule three`
wählen die jeweilige Regel ausdrücklich.

```sh
target/release/nerva-vm inspect --architecture hippocampal --no-neuromodulation
target/release/nerva-vm inspect --architecture hippocampal --no-neuromodulation --learning-rule pair --hemispheres 4 --clusters 4
```

`inspect` und der Sitzungsbericht nennen die angeforderte Regel
(`requested_learning_rule`), die im Netz eingerichtete Regel
(`learning_rule`) und die Neuromodulation. Bei `--frozen` bleibt das Lernen
ausgeschaltet, auch wenn eine Regel eingerichtet ist. Der
[Gasttest](tests/visual_qemu.rs) prüft in eigenen temporären Gästen
die räumliche Schaltung, vier Teile mit Schichten und freier Entwicklung
sowie vier Teile mit Zellgruppen, fester Topologie und aktiver Paarregel.

## Ein Bild ohne Gast verarbeiten

`probe` verarbeitet ein einzelnes PPM-Bild mit binären RGB-Daten
(P6, Kanalmaximum 255). Es nutzt den regulären Sensor und das
erste 50-ms-Fenster der Anwendung. Die berechneten Tasten werden
nur im JSON-Ergebnis ausgegeben. Der Aufruf startet keine VM,
führt keine Aktion aus und speichert keinen Modellstand.

Zum Beispiel kann man das [erste Bild des VGA-Versuchs](../research/sensory_model/results/visual-frame.ppm.xz)
aus `research` mit dem oben gebauten Programm prüfen.

```sh
xz -dc sensory_model/results/visual-frame.ppm.xz | target/release/nerva-vm probe /dev/stdin --architecture hippocampal --fixed-topology --hemispheres 4 --clusters 4
```

In `frame.core` stehen Zellkennung und Zeitpunkt in Mikrosekunden
je Impuls, in `frame.motor` Motorkanal und Zeitpunkt. `frame.keys`
enthält die vorgeschlagenen Tastencodes. Mit `--learning-audit`
erscheint die unten beschriebene Beobachtung unter `learning`
im selben Ergebnis. Die Felder außerhalb von `frame` und `learning`
beschreiben wie bei `inspect` den Netzaufbau vor dem Bild.

Im [Vergleich von vier Verschaltungen auf 24 neuen Starts](../research/sensory_model/visual_frame.md)
stimmen die Impulszeitpunkte und Tasten bei direkter Speicherung
und mit Restbeträgen in allen 96 Paaren überein. Die Gewichtsbilanzen
zeigen dagegen bei 91 Paaren einen Unterschied. Das vollständige
Archiv lässt sich aus `research` auch ohne Gast nachrechnen.

```sh
python3 -B -S -m sensory_model.visual_frame
```

## Lernspuren und kleine Gewichtsänderungen beobachten

### Wieso bleibt der Zähler auf null?

Mit `--learning-summary` erscheint die Kurzfassung `learning_summary`
im Ergebnis von `probe` oder im `report.json` einer Gastsitzung.
Sie benötigt keine Protokolldatei je Kontakt. Das Modell beobachtet
die gleichen Integrationsschritte wie bei `--learning-audit`. Beide
Optionen lassen sich einzeln oder zusammen verwenden. Ohne diese
Optionen bleibt die Beobachtung aus.

Dieses Beispiel aus `NERVA_Modell/research` verwendet das erste Bild
des VGA-Gastes und das [oben gebaute Programm](#hemisphären-und-innere-verschaltung).
Der letzte Teil der Pipeline zeigt nur die Kurzfassung.

```sh
xz -dc sensory_model/results/visual-frame.ppm.xz |
  target/release/nerva-vm probe /dev/stdin --seed 42 --architecture hippocampal \
    --hemispheres 4 --clusters 4 --fixed-topology --learning-summary |
  python3 -c 'import json,sys; print(json.dumps(json.load(sys.stdin)["learning_summary"], indent=2))'
```

In `windows` zählt jedes abgeschlossene Bildfenster in der ersten
zutreffenden Zeile. So kann man auch einen Lauf mit wechselnden
Ursachen für ausbleibende Gewichtsänderungen untersuchen.

| Zähler | Beobachtung im Fenster |
|---|---|
| `weight_changed` | Mindestens ein einzelner Gewichtsschritt, auch bei späterer Rückkehr zum Ausgangswert |
| `no_integration` | Keine verzögerte Integration, etwa bei der Paarregel oder eingefrorenem Lernen |
| `no_signal` | Integrationen, aber in keiner davon ein lokales Lernsignal |
| `no_request` | Signal vorhanden, alle Änderungsaufträge gleich null |
| `clipped` | Eine Gewichtsgrenze hat mindestens einen Anteil abgeschnitten |
| `carry_changed` | Mindestens ein Kontakt endet mit einem anderen Restbetrag |
| `rounded_only` | Bei direkter Speicherung stehen an jedem Kontakt die angeforderten positiven und negativen Beträge vollständig unter `rounding`. Alle Restbeträge sind null. |
| `other` | Keiner dieser Fälle ist belegt |

Die Summe `requests` zählt Beiträge ungleich null,
`requests_without_change` die Beiträge ohne sofortige Änderung.
`integrations` und `signal_integrations` zählen alle verzögerten
Integrationen und den Anteil mit lokalem Lernsignal. `max_request`
ist der größte Einzelbetrag. `weight_changes` zählt sichtbare Schritte
beider Regelarten. Die Paarregel hat dabei keine verzögerten Beiträge.

Das Feld `rounding` des Frameworks enthält auch die Dämpfung in der
Nähe einer Gewichtsgrenze. Deshalb gibt es bei direkter Speicherung
eine zweite, rein numerische Prüfung unter `direct_spacing`.
Sie berücksichtigt Kontakte mit Aufträgen, die im Fenster unverändert
blieben und am Ende noch existieren. Fehlen solche Kontakte, entfällt
das Feld. `checked_requests` zählt ihre Beiträge.

Für jedes Gewicht nehmen wir den kleineren Abstand zu seinen beiden
Nachbarwerten in `f32` und halbieren ihn. Liegt der größte angeforderte
Betrag eines Kontakts vor und nach der Umwandlung in `f32` strikt
darunter, zählen alle seine Beiträge zu `below_half_gap`. Sie wären
schon bei ungedämpfter Addition einzeln zu klein. `max_ratio` gibt
das größte Verhältnis zu dieser Schwelle an. Bei Gleichstand oder
Überschreitung lässt sich aus dieser Schranke allein nichts über die
tatsächliche Veröffentlichung eines Beitrags ableiten.

Bei Start 42 zeigt die Kurzfassung 408.656 Aufträge und
`rounded_only`. Mit `--learning-rule three-accumulated` zeigen
dieselben Aufträge 108 Gewichtsänderungen. Bei Start 31804 meldet
die Kurzfassung `no_signal`. Start 31814 mit Restbeträgen ergibt
`carry_changed`. Die [Gegenproben](../research/sensory_model/visual_frame.md)
verwenden dasselbe Bild und dieselben Zellgruppen.

### Einzelne Kontakte nachrechnen

`--learning-audit` aktiviert die [Lernbeobachtung](src/learning.rs).
Sie schreibt je 50-ms-Fenster eine Zeile in `learning.jsonl`. Der
Sitzungsbericht nennt den Dateinamen und unter `weight_update_mode`
das Verfahren zur Gewichtsänderung. Die Beobachtung erhöht die
Laufzeit und kann bei einem laufenden Gast dadurch die Abstände der
Bildaufnahmen verändern. Sie ist standardmäßig ausgeschaltet.

| Feld | Bedeutung |
|---|---|
| `tagged` | Kontakte mit einer Lernspur am Fensterende |
| `signal_cells` | Zellen mit einem von null verschiedenen Lernsignal am Fensterende |
| `tagged_with_signal` | Markierte Kontakte, deren Zielzelle gerade ein Lernsignal hat |
| `weight_changes` | Einzelne Änderungen während des Fensters, abgeglichen mit dem normalen Schrittprotokoll |
| `delayed` | Beiträge der zeitverzögerten Regel je Kontakt innerhalb des Fensters |

Ein Kontakt kann innerhalb eines Fensters viele Änderungsbeiträge
erhalten. `requests` zählt alle Beiträge ungleich null,
`requests_without_change` jene ohne sofortige Gewichtsänderung.
`requested`, `published`, `clipped` und `rounding` enthalten jeweils
die positive und die negative Summe. `carry` enthält den Restbetrag
zu Beginn und Ende der erfassten Integrationen des Kontakts.
Die Paarregel arbeitet unmittelbar. Ihr Feld `delayed` bleibt leer.
Wenn die native Beobachtung ihr Limit von einer Million Einträgen
innerhalb eines Fensters überschreitet, bricht der Versuch mit einer
Fehlermeldung ab.

Mit `--learning-rule three-accumulated` wählt man die vorhandene
[Dreifaktorregel mit Restbeträgen](../research/PRECISION.md).
Sie speichert den noch nicht übertragenen Teil kleiner Beiträge
je Kontakt für spätere Schritte. Die automatische Auswahl verwendet
weiterhin die direkte Aktualisierung. Die Beobachtung ist von der
Regelwahl unabhängig.

Der [Vergleich am VGA-Gast](../research/sensory_model/visual_guest.md)
zeigt die Auswertung für die direkte und die akkumulierte Speicherung
mit denselben Bildern. Die Nachrechnung läuft auch ohne QEMU.

## Neuronalen Zustand direkt fortsetzen

Nach einem erfolgreich abgeschlossenen Modellfenster kann der Host den
Zustand mit der [Modell-API](src/model/checkpoint.rs) speichern. Im
folgenden Beispiel wurde die letzte Geräteaktion bereits mit
`record_executed_keys` erfasst.

```rust
use nerva_vm::model::Model;

model.save_checkpoint("session-01.nvm")?;
let mut continued = Model::load_checkpoint("session-01.nvm")?;
assert!(model.same_replay_state(&continued));
let next = continued.step(&next_frame)?;
```

Jeder Speicherstand erhält einen neuen Pfad. Das Modell schreibt in eine
private temporäre Datei und verknüpft sie nach erfolgreichem Schreiben
und Synchronisieren mit dem Ziel. Das lokale Dateisystem muss Hardlinks
unterstützen. Die Eingabehistorie wird zum Laden nicht benötigt. Der
Zustand umfasst auch die Ereigniswarteschlange, Lernspuren, chemische
Felder, Entwicklungsregeln, Zufallsströme pro Kanal, das vorherige
Sensorbild, den Motorpuffer und die ausstehende Aktionskopie. Der Host
muss den passenden VM-Snapshot, den tatsächlichen Gerätezustand und
die passiven Beobachter separat wiederherstellen.

Das Format beginnt mit `NERVA-VM`, Version (u32), Nutzdatenlänge (u64)
und CRC32 (u32), jeweils Little Endian. Es folgen die binären
Postcard-Daten. Version 2 speichert zusätzlich die Richtungsregulation.
Version 3 speichert die Helligkeitsreferenzen und gegebenenfalls die
Richtungsregulation. Version 4 enthält zusätzlich die Tastenregulation.
Die räumliche Referenz verwendet weiterhin die Versionen 1 bis 4.

Mit einer expliziten Hemisphärenaufteilung speichert Version 5
zusätzlich zum entwickelten Netz seine Anfangseinteilung. Über
`model.initial_hemispheres()` sind Größen, Brückenzahl und
Gewebeform abrufbar. Die ursprüngliche Zuordnung der Zellen ergibt
sich aus `members`, den Zellkennungen und dem gespeicherten Startwert.
Beim Laden bleiben alle tatsächlich gewachsenen und wieder abgebauten
Verbindungen berücksichtigt. Die Anfangsverschaltung wird dabei
kein zweites Mal angewandt.

Ältere Stände bleiben lesbar. Ihre Dateien enthalten keine Angabe
zur ursprünglichen Aufteilung. Eine frühere Gruppierung lässt sich
daher allein aus der Datei nicht verlässlich ermitteln. Zum Lesen
der Version 5 ist ein entsprechend neuer Beobachter nötig. Bewahre
bei laufenden Versuchen das zugehörige Programm mit auf.
Die Prüfsumme dient der Erkennung von Speicherfehlern.
Nur eigene vertrauenswürdige Dateien mit dem passenden Programm laden.
Bei inkompatiblen Änderungen an Datenlayout, Kanalbelegung oder
Dynamik muss die Versionsnummer erhöht werden.

Für kleinere Versuchsschaltungen stehen `nerva_vm::model::checkpoint::save`
und `load` mit eigener acht Byte langer Kennung und Versionsnummer zur
Verfügung. Die Schaltung muss alle ihre fortsetzungsrelevanten Felder
einschließlich der Simulation serialisieren. Nach dem Laden prüft der
Versuch die Konfiguration und ruft `Simulation::validate_checkpoint()` auf.
Ein separater Test speichert während einer laufenden Bestätigung einer
neu gebildeten Synapse und vergleicht alle anschließenden Ereignisse.

Der [Fortsetzungstest](tests/checkpoint_file.rs) übergibt den Stand
zweimal an einen neuen Prozess und vergleicht ihn nach jeweils fünf
weiteren Beobachtungen mit dem ununterbrochenen Lauf. Weitere Fälle
prüfen unter anderem verschiedene Kodierungen, neuromoduliertes Lernen
und beschädigte Dateien. Aus dem Projektordner ausführbar mit

```bash
cargo test --locked --release --manifest-path NERVA_Modell/Modell/Cargo.toml --test checkpoint_file
```

## Gemeinsames Gewebe und lokale Neuromodulation

Die Mechanismen wurden zuerst in [NERVA](../../NERVA/docs/neuromodulation.md)
implementiert und geprüft; dieser Host baut daraus ein gemeinsames Netzwerk.
Elektrische Zellprofile, Arealfeld, Rezeptorantwort, chemische Felder,
signierte Lern-Eligibility und Kurzzeitplastizität stammen aus der Library.
Der historische Cortical Core bleibt die Standardeinstellung.

```bash
./NERVA_Modell/Modell/run-demo.sh demo --architecture hippocampal
./NERVA_Modell/Modell/run-demo.sh demo --architecture hippocampal --no-neuromodulation
./NERVA_Modell/Modell/run-demo.sh demo --architecture hippocampal --area-transition-width 0
./NERVA_Modell/Modell/run-demo.sh demo --architecture cortical --neuromodulation
```

Die CLI aktiviert Chemie beim Hippocampus-Profil standardmäßig; in `ModelConfig`
wird `neuromodulation` ausdrücklich gesetzt. Width 0 ist der scharfe Vergleich,
0,16 der weiche Standard. Cortex-, DG-, CA3- und CA1-ähnliche Einflüsse mischen
geeignete lokale Eigenschaften. Alle Zellen bleiben in derselben `Network`;
Neuronen speichern keine feste kognitive Arealidentität. Lokale Verbindungen
können die Übergänge kreuzen, und neue Synapsen erhalten dieselben Library-Profile.

Die Quellzellen sind normale Zellen mit plastischen Eingängen. Ihre eigenen
Spikes setzen drei verschiedene Modulatorarten frei. Es gibt keinen externen
Belohnungs-, Neuheits- oder Sollhandlungsalgorithmus. Hippocampale Varianten
verwenden denselben Drei-Faktoren-Modus auch ohne Chemie; ohne dritten Faktor
konsolidieren die markierten Gewichte dann nicht. Die Chemie-Ablation erhält
die anfänglichen Zellen, Rezeptor-/Quellprofile und Verbindungen unverändert.
STP und neuronale Aktivität laufen dabei weiter.

`report.json` enthält `hippocampus` mit Profilverteilung, Quellenkonfiguration,
aktiven chemischen Pulsen, tatsächlich modulierten Zellen und STP-Synapsen.
Das sind technische Diagnosen. Die Profile sind synthetisch und keine validierte
biologische Kalibrierung; ein Gedächtnis- oder Kognitionsgewinn ist damit nicht
behauptet. [Fester Bildvergleich](../research/HIPPOCAMPAL.md).

Geprüft sind native Replay-/Ablations- und Wachstumsfälle sowie ein echter
12-Schritt-QEMU-Lauf mit 128 Processing-Zellen und vollständiger Tastaturprobe.
Der Lauf erzeugte 1.342 Core-Spikes, 2.036 Motorimpulse, 486 Gewichtsänderungen,
177 aktive chemische Pulse und 38 STP-Synapsen. Ein Vergleich mit gesicherten
Originalquellen bestätigt die bisherigen Zustandswerte/Schritte des Standard-
Cortical-Modells exakt: [Prüfbeleg](verification/cortical-default-compatibility.json).

| Pfad | Aufgabe |
|---|---|
| `src/main.rs` | Laufender Bild–Modell–Tastatur-Zyklus und Live-CLI |
| `src/lib.rs` | Modellbibliothek für die Live-Anwendung und externe Versuche |
| `src/model.rs` | Neuronale Ausführung, Rückführung, Freeze und Entwicklungsschritte |
| `src/model/topology.rs` | Räumliches Grundgerüst; standardmäßig 256 Processing-Zellen |
| `src/model/area.rs` | Host-Anbindung der Areal- und Zellprofile aus NERVA |
| `src/model/config.rs` | Modellkonfiguration und Dynamikparameter |
| `src/model/sensory.rs` | Optionale Pixel-/Diagnosesensoren und vorhandene deterministische/Poisson-Kodierer |
| `src/model/audit.rs` | Optionale Eingangs-/Ereignisaudits und gemeinsamer Freeze-Vergleich |
| `src/direct.rs` | Optionaler direkter Sensor→Motor-Modellaufbau |
| `src/visual_vm.rs` | Lebenszyklus der visuellen Demo-VM; auch von Versuchen verwendbar |
| `guest/visual.S` | Visuelle A/D-Umgebung im Gast |
| `tests/` | Modell-, Bildsignal- und Live-VM-Tests |
| `../../Messungen/Modell/` | Protokolle und Bildschirmaufnahmen des laufenden Modells |

Das Modell bindet `../../NERVA` und `../nerva-qemu` ein. Es hat keine Abhängigkeit
vom Research-Harness. Eigene ausgeführte Tasten werden zum Core zurückgeführt;
interner VM-Zustand, Zielkoordinaten und Auswerterlabels bleiben außerhalb des Modells.

Standardmäßig laufen 256 Processing-Neuronen mit dünner räumlicher Vernetzung,
Plastizität, Homöostase und Strukturentwicklung aus NERVA. Bei `attach` ist
`--keyboard navigation` voreingestellt. Nur ein eindeutiger Gewinner mit
mindestens drei Spikes löst einen kurzen Tastendruck aus. Zur Wahl stehen
die Pfeiltasten, Enter, Escape und die Rücktaste. Bei Gleichstand pausiert
das Modell auch bei gewähltem Timing-Decoder.

`demo` und `smoke` verwenden die 105 deutschen ISO-Tasten. Dieses Verhalten
ist bei `attach` mit `--keyboard full` verfügbar. Im vollständigen Layout
entscheidet bei Gleichstand die eindeutig früheste Spikezeit oder mit
`--motor-decoder count` die reine Zählregel. Modifier bleiben unabhängig.

`--homeostasis-scope core` begrenzt die automatische Regulierung auf
Verarbeitungszellen. Sensoren und Aktionskanäle bleiben dadurch bei ihrer
ursprünglichen Erregbarkeit. Weitere Bereiche sind `sensor`, `core_sensor`
und `all` (Voreinstellung von `nerva-vm`). Bei `--no-homeostasis` oder
`--frozen` ist die Regulierung unabhängig vom gewählten Bereich aus.
Der [A/D-Pilot](../research/dokumentation/gui-skalierungsversuch.md#lernstabilität)
setzt gezielt `core`.

Das [visuelle Modell](VISUAL_MODEL.md) und die [Tastaturbelegung](KEYBOARD_LAYOUT.md)
beschreiben den Weg zwischen Wahrnehmung und Handlung. Der aktuelle
[Sensory-Forschungsstand](../research/sensory_model/forschung.md) ordnet die Messberichte ein.
[Historische Versuchsreihen](../research/dokumentation/versuchsreihen/README.md)
beschreiben frühere Protokolle.

```bash
cargo test --offline --release --manifest-path NERVA_Modell/Modell/Cargo.toml
cargo clippy --offline --manifest-path NERVA_Modell/Modell/Cargo.toml --all-targets -- -D warnings
cargo fmt --manifest-path NERVA_Modell/Modell/Cargo.toml -- --check
```

Die eigenständigen M3–M11-Experimentprogramme einschließlich der M4–M6-Brücken
sind entfernt. Frühere Startbefehle werden nicht weitergeleitet.
[Protokolle und Ergebnisse](../research/dokumentation/versuchsreihen/README.md)
bleiben als historische Dokumentation erhalten. Neue Studien starten im Harness.


## Kausale Lerndiagnose

`LearningRule::ThreeFactorAccumulated` wählt die Library-Variante mit
synapsenlokalem f64-Restbetrag. Die [kontrollierte Präzisionsstudie](../research/PRECISION.md)
vergleicht sie mit den bisherigen Direktupdates. Freeze erhält Restbeträge;
eingefrorene Gewichtsinterventionen verändern nur das sichtbare Gewicht.

Der Harness kann über `Model::with_sensor_and_learning` ausdrücklich
`LearningRule::PairStdp` oder `LearningRule::ThreeFactor` wählen. Die
Netzkonstruktion bleibt gleich; `LearningRule::Automatic` erhält die bisherigen
Live-Standards. Das [Forschungskontrollzentrum](../research/CONTROL.md)
vergleicht beide Regeln und Chemie an/aus auf identischen initialen Netzwerken.

`Model::enable_learning_audit(max_records)` aktiviert die begrenzte Library-
Beobachtung. Nach jedem Frame liefert `take_learning_audit()` Tags, Modulatorwerte,
Gewichtseinzeländerungen und Integrationssummen; unvollständige Aufzeichnungen
werden als Fehler zurückgegeben. `disable_learning_audit()` liefert Restdaten
zurück und schaltet die Beobachtung ab. Keine neuen Modellparameter sind nötig.

Der [kausale Harness-Versuch](../research/CAUSALITY_256.md) rekonstruiert identische
trainierte Checkpoints, prüft `same_replay_state` und ändert danach ausschließlich
Gewichte auf eingefrorenen Instanzen. Die [Auswertung](../research/CAUSALITY_256.md#auswertung-und-grenzen)
trennt tatsächliche Lernwirkung und den künstlichen Diagnosekontrast.

`LearningRule::ThreeFactorConstantPositive` ist ein expliziter Diagnoseeingriff:
nur der Lernfaktor bleibt auf +1, während die natürliche Chemie und ihre
anderen Rezeptorwirkungen erhalten bleiben. `enable_learning_replay_audit()`
ergänzt genaue Integrationsgrenzen für die lokale Nachrechnung. Beides wird im
[mehrstufigen Diagnoseprotokoll](../research/MULTILEVEL_DIAGNOSIS.md) verwendet;
die Live-Standards bleiben unverändert.

Für [MLD-02](../research/MLD02.md) ergänzen `ThreeFactorGain64`,
`ThreeFactorPotentiatingOnly` und `ThreeFactorDepressingOnly` ausdrückliche
Diagnosevarianten. Nach einer gemeinsamen Entwicklungsphase erlaubt
`install_checkpoint_competition()` bei vollständig eingefrorener Plastizität
die Erfassung fester Pools. Danach kann zelluläre Homöostase auf dem festen
Graphen laufen; erneute Entwicklung wird abgewiesen. Die bisherigen
Konstruktor-Schutzregeln bleiben bestehen.
