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
