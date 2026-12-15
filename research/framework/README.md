# Framework-Migration und Regression

[LR-0079 · Entwicklung an festen Zellorten](../STABLE_ORGANIZATION.md) ·
[Mustertrennung und Gedächtnis](../separation/REPORT.md) ·
[Archiv und Checkpoints](../stationary/README.md) ·
[Sensorik und Rückwege](../fixed_vision/README.md) ·
[Reifung](../maturation/README.md) ·
[Regionale Größen](../relay_scaling/README.md)

Stand 15. Dezember 2026. Der erste Umbau betrifft die Konstruktion und
die Beobachtung. Die Ereigniswarteschlange, Zellphysik, lokalen Regeln,
Zufallsfolgen und Zeitgrenzen bleiben bei den bisherigen Rust-Typen.
Das Framework führt keine funktionalen Regionsrollen ein.

[Architekturaudit](https://github.com/SirGator/NERVA/blob/main/docs/framework-audit.md) ·
[Öffentliche Schnittstellen](https://github.com/SirGator/NERVA/blob/main/docs/framework.md) ·
[Referenzwerte und Prüfsummen](migration.json) ·
[Zeitliche Verarbeitung](../temporal_access/REPORT.md) ·
[Räumliche Skalierung](../spatial_scaling/REPORT.md)

## Was der Umbau umfasst

| Pfad | Zuständigkeit nach dem Umbau | Prüfgrundlage |
|---|---|---|
| [LR-0072](../examples/morphogenesis.rs) | `TissuePlan` setzt Wachstumsbedingungen, Quellen und eine gemeinsame Geburtskohorte. Die laufende Erweiterung bleibt nativ. | 11 identische CSV-Dateien einschließlich beider Gedächtnisreihen |
| [LR-0073](../examples/sensory_field.rs) | Ein gemeinsamer Aufbau aller vier Felder erhält die anfängliche Mischung. Die Registry installiert die optionale Verstärkung anschließend. | 13 identische CSV-Dateien einschließlich Debian-Episode, Rückwegkontrollen und Doppelreizen |
| [LR-0074](../examples/neural_scaling.rs) | Der vorhandene Generator übergibt seinen Graphen und die lokale Paarregel an `GraphBuilder`. Die Retina verbleibt beim Versuch. | Alle 4.068 nativen Läufe mit identischen erwarteten Hashes. Darunter vier technische Prüfungen und 4.064 Messläufe mit 73.152 Prüfentscheidungen in 218 Bedingungen |
| [VM-Modell](../../Modell/src/model.rs) | Expliziter Graph, optionale lokale Nutzenregel und chemische Modulation. Der Host verwaltet Bildphase, Tastatur, Entwicklung und Modellzustand. | Drei Konfigurationen, je ein Checkpoint nach drei und nach sechs Bildern. Alle sechs Dateien und das Ereignisprotokoll bytegleich |
| [Minimalmodell](../examples/framework_plan.rs) | Der Host liest einen versionierten Plan, physische Eingaben und eine Liste externer Beziehungen. | Rundlauf durch JSON, absichtliche Größenänderung, zu kleines Budget und unveränderter Referenzarm |

Die Prüfungen gelten für die angegebenen CPU-Pfade und Eingaben. Sie
prüfen weder die CUDA-Numerik noch alle früheren Forschungsprogramme.
LR-0072 bis LR-0074 verwenden archivierte Debian-Reize. Die Prüfungen
liefern keine unabhängigen neuen Aufnahmen und keine neuen Erfolge des
Organismus. Die zusätzlichen Untersuchungen LR-0075 und LR-0076 haben
eigene Protokolle und verwenden synthetische Reize.

## Optionale Entwicklung am expliziten Graphen

[LR-0077](../aesm/REPORT.md) ergänzt `GraphBuilder<PairStdp>::build_aesm`.
Der Host bestimmt die physikalischen Eingaben und Fenster. Das Framework
verwaltet die native Simulation, örtliche Vorräte, Aktivitätsspuren
und die Kennungen neu angelegter Zellen und Kontakte. Die versionierte
Konfiguration lässt sich als JSON austauschen. Der vollständige
Zustand enthält zusätzlich die unterwegs befindlichen Impulse.
Die [Hosttests](../tests/aesm_checkpoint.rs) prüfen den Wiederanlauf
über mehrere Fenster mit Geburt an einem festen Ort. Seit LR-0079
bleiben die räumlichen Positionen aller lebenden Zellen erhalten.
Frühere Checkpoints mit aktiver Bewegung erfordern den
[archivierten Stand](../stationary/README.md).

```bash
cargo test --locked --offline --test aesm_checkpoint
PYTHON=python3 bash aesm/verify.sh
PYTHON=python3 bash aesm_paths/verify.sh
```

Der [Hauptversuch](../aesm/README.md) und die
[Kontrollen für Fernverbindungen und Startkontakte](../aesm_paths/README.md)
umfassten im historischen Stand zusammen 3696 native Aufträge.
Die Debian-Bilder stammen aus LR-0074. Die Entwicklungsregeln bleiben
bei allen älteren Aufrufen von `build` inaktiv.

## Entwicklung mit lokalen Alternativen

[LR-0078](../selectivity/REPORT.md) ergänzt eine versionierte
`DevelopmentPlan`-Konfiguration am ungestarteten AESM-Graphen.
`with_development` liefert den vollständigen Besitzer `DevelopingTissue`.
`run_controlled_window` kann die Freigabe von Bildung und Abbau für ein
Fenster trennen, während lokale Evidenz weiter entsteht. Zeitwahl und
radial kontrollierte Zufallsauswahl erlauben jeweils einen bezahlten
Kontakttausch pro Ziel. Gewichtsbegrenzung und [mehrere Startkontakte
bei Geburt](../child_integration/README.md) sind getrennt konfigurierbar.
Die [Hosttests](../tests/selectivity_checkpoint.rs) prüfen JSON,
Postcard und die Fortsetzung mit laufenden Impulsen. Alle 3.696
LR-0077-Aufträge ergaben im damaligen Stand von LR-0078 identische Ergebnisse.

```bash
cargo test --locked --offline --test selectivity_checkpoint
PYTHON=python3 bash selectivity/verify.sh
PYTHON=python3 bash child_integration/verify.sh
PYTHON=python3 bash selective_vm/verify.sh
```

## Plan ausprobieren

Befehle aus `NERVA_Modell/research` mit benachbarten Arbeitsbäumen
`NERVA` und `NERVA_Math`. Die Vorlage ist ein vollständiges JSON-Dokument
für die vorhandene lokale Konfiguration mit `development` und `checkpoint`.
Nur vertrauenswürdige lokale Pläne verwenden. Sie können große Graphen
anfordern.

```bash
work=$(mktemp -d)
cargo run --locked --offline --example framework_plan -- --template > "$work/plan.json"
target/debug/examples/framework_plan --observe < "$work/plan.json"
target/debug/examples/framework_plan --experiment 34 < "$work/plan.json"
```

Der Referenzlauf erzeugt 16 + 16 Zellen, 96 Kontakte und einen Spike
innerhalb von 2.000 µs. Die erste Regel enthält die **beispielhaft
gewählte** Beziehung B = 2 · A^0,8 mit Toleranz ±0,5 Zellen.
Bei A = 16 liegt der Zielwert bei rund 18,38. Nur die Zahl 18 liegt
ganzzahlig im zugelassenen Intervall. Der erste Aufruf zur Beobachtung
belässt B bei 16. Der explizite Versuchsaufruf erzeugt zusätzlich einen
zweiten Plan mit 16 + 18 Zellen und 102 Kontakten. Die weiche Masse von B
beträgt dann rund 17,20 Zelläquivalente. Das Beispiel prüft die Bedeutung
der Größen, die konkrete Potenzfunktion hat keinen empirischen Anspruch.

Die Eingaben referenzieren Kohorte und lokalen Index. Dadurch bleibt
der Anker bei einer Änderung früherer Kohortengrößen auffindbar. Die
Änderung kann die räumliche Verteilung und spätere Zufallsziehungen
beeinflussen. Bei der Bewertung von Größenwirkungen sind zusätzliche
gepaarte Kontrollen erforderlich.

Ohne `mode` gilt `Reference`. Im Beispiel ist die erste Regel ausdrücklich
als `Experiment` markiert. Erst `--experiment` fordert einen getrennten
Neubau an. Die Obergrenze gilt für die Summe der deklarierten Geburten
im neuen Plan. Ein Budget von 33 schlägt fehl. Eine benutzerdefinierte
Funktion erhält nur die Zeit und die benannten Messwerte und muss im
Host registriert sein. Der Beispielhost enthält keine fremden Funktionen.
Die Kontrollen prüfen pro Ziel die Schnittmenge der zulässigen ganzen
Zahlen im eingefrorenen Ausgangszustand. Eine neue Messung zeigt, ob
die Beziehungen nach dem Neubau noch gelten. Wechselseitige Bedingungen
werden weder iteriert noch direkt an Zellen weitergegeben.

## Reproduktion

Vorausgesetzt sind die gesperrten Cargo-Pakete, Bash, Python mit NumPy
und die drei Git-Arbeitsbäume. Für den Vergleich mit früheren Revisionen
müssen die beiden Git-Objekte lokal vorhanden sein. Das Skript arbeitet
mit `git archive` und lässt die Arbeitsbäume auf ihren aktuellen Zweigen.

```bash
# Kleiner Vergleich mit festen Journalen und zwei LR-0074-Zuständen
PYTHON=python3 bash framework/verify.sh

# Optional nur die Prüfung alter und neuer VM-Zustände
work=$(mktemp -d)
bash framework/cross_revision.sh "$work/compatibility"

# Alle drei Referenzreihen mit den aktuellen Programmen und VM-Modelltests
PYTHON=python3 WORKERS=6 bash framework/verify.sh --full "$work/migration"

# Unabhängig davon die neuen Versuchsprogramme
PYTHON=python3 WORKERS=6 bash temporal_access/verify.sh --full "$work/time"
PYTHON=python3 WORKERS=4 bash spatial_scaling/verify.sh --full "$work/space"
```

[Der Kurztest](smoke.py) vergleicht vollständige JSON-Antwortfolgen,
einschließlich der Zustände vor und nach Erweiterung oder Unterbrechung.
Die Sollwerte wurden mit den vor dem Umbau gesicherten Programmen
erzeugt. Die beiden LR-0074-Proben prüfen zusätzlich die nativen
Checkpoint-Bytes samt afferenten Spuren. Das bisherige
`neural_scaling/verify.sh --full` behält seine historische LR-0073-Basis.
Die neue [Vollprüfung](verify.sh) baut für alle drei Reihen die jeweils
aktuellen Quellen.

[Die VM-Probe](../examples/framework_checkpoint.rs) erzeugt sechs
deterministische RGB-Bilder lokal. Das alte Programm speichert nach dem
dritten Bild einen Zustand. Der neue Host lädt diesen Zustand und
vergleicht nach jedem weiteren Bild die Fortsetzung mit einem parallel
durchgehend ausgeführten Modell. `cmp` und [SHA-256](checkpoints.sha256)
prüfen zusätzlich die alten und neuen Dateien für direkte, rekurrente
und neuromodulierte Verdrahtung. Es gibt keine Tastatureingabe an einen
Gast. Checkpoints enthalten weiterhin keine VM-Daten oder beliebigen
externen Geräte.

## Referenzstände und Grenzen

* NERVA `33cc6086212a30bb68d8ae4c9fd242e72dd69b1e`
* NERVA_Modell `91c54cfbcd88d6eb1c68bd3432c0904b7059d8a0`
* NERVA_Math `ac4b7145dd964c83d463822b5ec967b61c7b1ae9`

Die IDs bezeichnen den Ausgangspunkt des Umbaus. Das Manifest enthält
für den ersten Vergleich die tatsächlichen Binärprüfsummen, die
Prüfsumme der Framework-Quelle und die Referenzausgaben. Die
LR-0074-Prüfsummen bündeln die nach Versuchs-ID geordneten Hashes für
Reiz, Zeitplan, Ausgabe, Spikes und gegebenenfalls Checkpoint. Andere
Compiler oder sogar andere Quellpfade können abweichende Binärhashes
ergeben. Entscheidend für die Regression sind die deterministischen
Ausgaben und gespeicherten Zustände. Laufzeit und RAM werden getrennt
erfasst. Die ursprünglichen Ergebnisarchive bleiben unverändert.

Der erste vollständige Vergleich lief vor Einführung von
`RegionalRelations`. Nach der Erweiterung wurde die gesamte Reihe erneut
ausgeführt. Der [Abgleich beider Stände](validate.py) bestätigte alle
24 Tabellen und alle 4.068 Läufe. Der Eintrag `after_relations` enthält
die endgültigen Quell- und Binärhashes. Im letzten Stand bestanden auch
die Wiederholungen von LR-0075 mit 2.688 nativen Aufträgen und LR-0076
mit 264 Graphen und 3.168 Fenstern. Bereits erzeugte Verzeichnisse aus
der Framework-Vollprüfung lassen sich ohne erneute Simulation prüfen.

```bash
python3 -m framework.validate "$work/migration"
```

Der letzte Aufruf prüft die Tabellen und die von LR-0074 nach dem
Einzelvergleich gespeicherten Serienhashes. Für die erneute Kontrolle
der einzelnen nativen Antworten ist die Vollprüfung vorgesehen.

## Zusätzliche Systemprüfung

Der gesondert aktivierte Test `visual_qemu` bestand mit QEMU 11.1.4
und einem temporären VGA-Gast. Er prüft die visuelle Schleife über 40
Schritte, die Rückwirkung der Tastatur auf das Bild und das vollständige
Layout mit 105 Tasten. Der Test berührt die dauerhafte Debian-VM nicht.
Er wertet keine neuen Lernaufgaben aus. Bei lokal installiertem QEMU
mit Firmware und GNU Binutils genügt aus dem Forschungspfad der Aufruf

```bash
cargo test --manifest-path ../Modell/Cargo.toml --offline --locked --test visual_qemu -- --ignored
```

Der vorhandene Adapter akzeptiert `QEMU_SYSTEM_X86_64`,
`QEMU_FIRMWARE_DIR` und `QEMU_VGA_ROM` für abweichende Installationspfade.
Die Sitzung verwendete die Werkzeuge aus `VM/debian13/tools/usr`.
Für die vier optionalen GPU-Tests lag keine funktionsfähige Kombination
von NVIDIA-Treiber und Bibliothek vor. Die CPU-Vergleiche sind davon
unabhängig.
