# Feste Tokenports in Sensory

Der gemeinsame Architekturplan für Sensory und Token hat eine eigene Nummerierung. Die Bezeichnungen aus diesem Plan ändern die früheren Versuche unter `research/intrinsic` nicht.

Sensory bindet je Symbol genau eine Eingangs- und eine davon verschiedene Ausgangszelle im bestehenden Verarbeitungskern. Die geordneten ID-Listen liegen beim Besitzer des Vokabulars. Auch NERVA Token validiert sie mit [TokenPorts aus dem Framework](https://github.com/SirGator/NERVA/blob/383506b/src/ports/tokens.rs). Die Modelle teilen keine Gewichte oder laufenden Zustände. Für den Checkout das Framework mindestens in diesem Stand neben das Modell legen.

* `Model::bind_token_ports` prüft Existenz, Region, gleiche Breite und Eindeutigkeit. Die visuelle Netzhaut, Motorik und Aktionskopien bleiben erhalten.
* `schedule_token` plant einen einzelnen positiven Reiz relativ zum Beginn der nächsten Beobachtung. Die Ereigniswarteschlange des Modells ordnet ihn zusammen mit den anderen Eingaben ein. Ein kürzerer Simulationsabschnitt lässt spätere Ereignisse anhängig.
* `token_activities` liest die Spike-Spuren der Ausgangszellen zum **Ende des Beobachtungsfensters**. Zwischen letztem Ereignis und Fensterende kann die Spur weiter abfallen. Ein erster Test hat hier eine Abweichung von rund 0,00068 gefunden. Die Messzeit ist jetzt unabhängig vom letzten Ereignis. Wiederholte Beobachtung ändert den Zustand nicht.

Ein Checkpoint enthält die anhängigen Ereignisse und den Graphen. Beim Laden sind dieselben Portlisten in derselben Vokabularreihenfolge erneut zu binden. Das Speicherformat bleibt kompatibel. Ein bestandenes Portexperiment zeigt noch keine gelernte Assoziation.

## Reproduktion

```sh
cd Modell
cargo test --locked --release --test token_ports
```

Drei Tests mit synthetischen 8×8-Bildern prüfen Fehler ohne Nebeneffekte, gemeinsame Zeitachse mit zwei Symbolen und identische Fortsetzung nach einem Checkpoint. Es ist keine virtuelle Maschine erforderlich.

## Erste Zuordnung zwischen Bild und Symbol

Der [vorab festgelegte Versuch](protocol.md) verwendet vier feste Portzellen im bereits existierenden Sensory-Kern. Wir lernen zwei entgegengesetzte Wörterbücher in getrennten Kopien desselben Ausgangsgraphen. Eine Bildantwort zählt als erfolgreiche Umkehr, wenn unter beiden Wörterbüchern jeweils das richtige Neuron strikt gewinnt. Das Netz sieht zur Prüfung ausschließlich ein Bild. Zehn Graphen mit je 24 neuen Bildern ergeben 240 solche Vergleiche. Die Bilder eines Graphen sind keine unabhängigen Wiederholungen des Trainings.

| Bedingung | Neue Synapsen gesamt | Richtiger Ausgang /480 | Beide Ausgänge still /480 | Richtige Umkehr am Ausgang /240 | Richtige Umkehr am Eingang /240 |
|---|---:|---:|---:|---:|---:|
| Unverändert | 0 | 8 | 464 | 0 | 0 |
| Bild gefolgt von zugehörigem Symbol | 156 | 191 | 264 | 57 | 55 |
| Zufällige Quellen bei gleichen Empfängern | 156 | 68 | 359 | 3 | 8 |
| Je Bild abwechselnd beide Symbole | 76 | 85 | 300 | 0 | 0 |
| Bild allein im Training | 0 | 8 | 464 | 0 | 0 |

**Das Kriterium ist verfehlt.** Es waren mindestens 168 richtige Umkehrungen und ein Vorteil vor der Zufallskontrolle auf acht Graphen verlangt. An beiden Ports gab es nur auf fünf Graphen einen Vorteil. H110 und H111 des gemeinsamen Plans bleiben offen.

Eine nachträgliche Aufteilung liefert eine Spur für den nächsten Versuch. Bei 192 Einzelabfragen hatte das erwartete Ausgangsneuron keine einzige neue Verbindung. Es gewann dabei nie. Mit vier neuen Kontakten gewann es in 165 von ebenfalls 192 Fällen. Die Kontakthäufigkeit hängt von der anfänglichen Lage und Erregbarkeit ab. Diese Aufteilung isoliert ihre kausale Wirkung noch nicht.

Der Aufruf des kompilierten Programms dauerte 6,54 s mit 11.760 KiB Spitzen-RSS auf einem CPU-Kern. Es gab 960 unabhängige Trainingsepisoden aus einem gemeinsamen Ausgangszustand pro Seed und insgesamt 2.400 Bildantworten einschließlich Kontrollen. Die Zufallskontrolle übernimmt die Empfänger der gelernten Version. Sie erhält damit auch die Information, welche Zellen überhaupt neue Kontakte bekommen.

```sh
cd Modell
cargo build --locked --release --example token_binding
target/release/examples/token_binding > /tmp/answers.tsv 2> /tmp/edges.tsv
cmp /tmp/answers.tsv ../research/token_ports/results.tsv
cmp /tmp/edges.tsv ../research/token_ports/edges.tsv
python3 -B ../research/token_ports/audit.py
```

[Quellcode](../../Modell/examples/token_binding.rs) · [Antworten](results.tsv) · [Zell-IDs und alle Wachstumsrunden](edges.tsv) · [Unabhängige Auszählung](audit.py). Benötigt [NERVA 0303d90](https://github.com/SirGator/NERVA/commit/0303d90) oder einen kompatiblen Folgestand.

## Einfluss der Lage und Übertragungsstärke

Mit [zwei anatomischen Kriterien](placement-protocol.md) kommen auf zehn **neuen** Graphen **155 von 240** richtige Umkehrungen zustande. Die Referenz erreicht dort **27 von 240**. Der Vorsprung beträgt 53,3 Prozentpunkte. Alle zehn Graphen schlagen die Kontrolle mit zufälligen Quellen. Das Kriterium von 168 Umkehrungen am Ausgang bleibt verfehlt. An den Eingängen gelingt die Umkehr 185-mal und erfüllt dort alle drei Kriterien. Die reaktivierten Eingangszellen und die getrennten Ausgangszellen sind unterschiedlich zuverlässig.

| Entwicklungsgraphen | Zahl neuer Kanten | Richtige Umkehr am Ausgang /240 | Beide Ausgänge still /480 |
|---|---:|---:|---:|
| Erste geeignete Kanten | 156 | 57 | 264 |
| Viele erreichbare visuell innervierte Nachbarn | 238 | 44 | 256 |
| Vorhandene Portkante mit Gewicht ≥0,25 | 208 | 123 | 149 |
| Beide Kriterien | 293 | 136 | 85 |

Die reine Nachbarschaftswahl verschlechtert das Ergebnis. Die stärkere Portkante wirkt sich in beiden Gruppen günstig aus. Die Zahl neuer Kontakte verändert sich mit, daher schätzt der Versuch den Gesamteffekt der Platzierung. Im gemeinsamen Modell braucht die Zuordnung keine bildspezifische Portwahl.

| Neue Graphen, beide Kriterien | Richtige Umkehr am Ausgang /240 | Richtige Einzelantworten /480 | Stille /480 |
|---|---:|---:|---:|
| Gepaart | 155 | 390 | 66 |
| Zufällige Quellen, gleiche 310 neue Kanten nach Empfänger und Runde | 0 | 111 | 263 |
| Abwechselnd beide Symbole | 0 | 104 | 270 |
| Nur Bild | 0 | 22 | 436 |
| Keine Entwicklung | 0 | 22 | 436 |

Das gemeinsame Kriterium verbessert die Aktivität erheblich. Es bleiben 24 Einzelabfragen ohne neue Synapse am erwarteten Ausgang. Selbst bei vier neuen Synapsen sind nur 390 von 456 Antworten richtig. Die separat gewählte Mindeststärke der Portkante beeinflusst, ob beim Hören ein Ausgang mit aktiv wird. Als Nächstes lohnt die Prüfung einer längeren und gleichmäßiger verteilten **sensorischen Erfahrung** bei unverändertem Modell.

Die drei neuen Entwicklungs- und zwei Bestätigungsläufe dauerten summiert 29,51 s bei höchstens 17.852 KiB RSS je CPU-Prozess. Die wiederholte Ausgangsbedingung auf den Entwicklungsgraphen reproduzierte beide alten Tabellen bytegenau. [Neue Daten](placement) · [Auswahl und Prüfung](placement.py)

```sh
python3 -B research/token_ports/placement.py
python3 -B research/token_ports/placement.py --run /tmp/new-placement
```

## Bestätigung der Bild-Symbol-Assoziation

**474 von 480 richtigen Umkehrungen am Ausgang** auf 20 neuen Graphen. Dafür muss bei demselben Testbild in beiden getrennt gelernten Wörterbüchern die jeweils richtige der beiden Ausgangszellen strikter Sieger sein. Bei zufällig gewählten Quellen gelingt das 33-mal. Das gewählte Verfahren liegt auf allen 20 Graphen vor dieser Kontrolle und erfüllt die [vorab gesetzten Kriterien](exposure-protocol.md). 18 der 20 Graphen lösen alle 24 Bildpaare. Die beiden übrigen lösen 22 und 20.

| Dauer Bild | Symbolimpulse | Bis zu 4 Kontakte | Bis zu 8 Kontakte |
|---|---:|---:|---:|
| 24 ms | 6 | 136 | 186 |
| 24 ms | 9 | 163 | 223 |
| 48 ms | 6 | 136 | 174 |
| 48 ms | 9 | 171 | **225** |

Die Tabelle zeigt richtige Umkehrungen von 240 auf den zehn Entwicklungsgraphen. Mehr mögliche Kontakte helfen in allen vier Vergleichen. Die längere Bildphase bringt bei neun Impulsen und acht Kontakten nur zwei zusätzliche Fälle. Die längere Symbolphase erhöht auch die Zahl der Impulse. Ihre beiden Wirkungen lassen sich hier nicht trennen.

| Neue Graphen 15021–15040 | Neue Kanten | Richtige Umkehr /480 | Richtige Einzelantworten /960 | Stille /960 |
|---|---:|---:|---:|---:|
| Bisherige Referenz mit anatomischer Portwahl | 606 | 348 | 816 | 138 |
| Gewählte Variante 48 ms, 9 Impulse, 8 Kontakte | 1.066 | **474** | **954** | **6** |
| Gleiche Empfänger je Runde, zufällige Quellen | 1.066 | 33 | 345 | 309 |
| Abwechselnd beide Symbole | 332 | 0 | 260 | 428 |
| Bild allein im Training | 20 | 0 | 24 | 912 |
| Unverändert | 0 | 0 | 16 | 928 |

Mit der gewählten Variante sind auch an den **Eingängen** 469 Umkehrungen richtig. Die sechs Fehler der Ausgänge sind stille Antworten. Gegenüber der vorherigen Konfiguration steigt der Anteil korrekter Umkehrungen um 26,25 Prozentpunkte. Auf diesen neuen Seeds übertrifft auch die frühere Referenz mit 348 Umkehrungen die Schwelle 336. Ihre frühere Unterschreitung bleibt dokumentiert. Die Gruppierung nach Netzwerkstart ist für eine Einschätzung der Unsicherheit wichtig.

Der lokale Zusammenhang zwischen Bild und folgendem Symbol reicht in diesem Aufbau für das spätere Feuern separater Ausgangszellen. Die Kontakte sind bleibend, die einzelnen Episoden starten aus Ruhe und die Netze für die beiden Wörterbücher sind getrennt. Dies prüft eine eng begrenzte Form von H111 des gemeinsamen Plans. Neue Bildklassen, längere Ereignisfolgen, Umlernen, freie Sprache und ein allgemeiner Vorteil der Regel in NERVA Token bleiben offen. Die Anzahl unterschiedlicher Trainingsbilder, die Paare und die Beobachtungszeit im Test sind unverändert. Das Simulationsbudget pro Paarung steigt von 59 auf 98 ms. Die Laufzeit aller neun zusätzlichen Messungen auf einem CPU-Kern betrug zusammen 79,59 s bei höchstens 20.084 KiB RSS.

[Entwicklung](exposure/development) · [Bestätigung](exposure/exposure) · [Auswahl und Prüfung](exposure.py)

```sh
python3 -B research/token_ports/exposure.py
python3 -B research/token_ports/exposure.py --run /tmp/new-exposure
```

## Mathematische Kontrolle der einzelnen Kontakte

Wir prüfen die [in Lean hergeleitete Identität](https://github.com/SirGator/NERVA_Math/blob/f0e67fa/src/NERVA/Development/PairedEvidence.lean) auf den 20 Bestätigungsgraphen mit der gewählten Reizdauer. Für jede der acht unterschiedlichen Präsentationen eines Graphen lesen wir die frühe Spur einer Quelle als \(x_i\). Aus diesem Zustand verzweigt das Modell in die zwei möglichen Symbolreize. Die gemessene Differenz der späteren Empfängerspuren ist \(d_i\). Das Vorzeichen bleibt erhalten.

Die beiden festen Zuordnungen wiederholen ihre jeweils acht Präsentationen zweimal. Die neutrale Zuordnung enthält beide Antworten einmal pro Bild. Ihre zentrierten Produktsummen seien \(P,R,B\). Dann gilt

\[
P-B = B-R = \sum_{i=1}^{8}(x_i-\bar x)d_i.
\]

Eine bildunabhängige Antwortdifferenz liefert rechts null. Auch die neutrale Summe kann eine positive Kovarianz aufweisen, wenn das Bild selbst den Empfänger beeinflusst. Das erklärt, warum unter abwechselnden Symbolen Kontakte entstehen können. Die Gleichung garantiert keinen bestimmten Gewinner am Ausgang.

Der [passive Framework-Zugriff](https://github.com/SirGator/NERVA/commit/74895b0) liefert die Produktsummen vor der Rangfolge. Ein getrennter Durchgang berechnet die rechte Seite aus den Spike-Spuren. Die größte absolute Differenz der beiden Identitäten beträgt **7,11 × 10⁻¹⁵** über alle **1.715 Kandidaten**. 547 erreichen die Schwelle nur unter der ersten Zuordnung, 591 nur unter der umgekehrten und 577 unter keiner. Nach Rangfolge und Kontaktgrenze reproduziert die unabhängige Auszählung die Quellen aller 517 und 549 gebildeten Kontakte sowie 166 des neutralen Durchgangs. Die zweite neutrale Wiederholung aus der vollständigen Tabelle wird hier nicht nochmals gezählt.

Der zusätzliche CPU-Lauf dauerte 2,81 s bei 11.976 KiB Spitzen-RSS. Die formale Herleitung gilt in reeller Arithmetik. Die numerische Übereinstimmung betrifft diese Beobachtungen und setzt identische frühe Zustände voraus.

[Messdaten](evidence.tsv) · [Prüfung der Rangfolge](evidence.py) · [Gegenüberstellung der beiden Zweige](../../Modell/examples/token_binding/evidence.rs)

```sh
cd Modell
cargo run --locked --release --example token_binding -- --evidence > /tmp/paired.tsv
python3 -B ../research/token_ports/evidence.py /tmp/paired.tsv
```
