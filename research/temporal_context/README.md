# LR-0090-F · Visuelle Zeitfolgen im nativen Kontextabruf

[Vorabplan](PLAN.md) · [Festgelegte Auswahl](results/selection.json) ·
[Auswahlserie](results/screen/) · [Bestätigungsserie](results/confirm/)

Der Versuch setzt den [frühen Cortex→D-Anschluss](../capacity_context/README.md)
auf den veröffentlichten [Spikeantworten aus LR-0090-E](../representation_capacity/results/confirm/observations.json.gz)
fort. Er variiert das visuelle Zeitfenster, dessen zeitliche
Lage zur Cue und entweder die lokale Membran-Zeitkonstante
oder das Pair-STDP-Fenster. Der neue Rust-Einstieg verwendet
denselben deterministischen Graphgenerator wie LR-0090-D.
Die 256 Zellen, 16.384 Kontakte, Leitungsverzögerungen,
Polaritäten, Startgewichte, festen Portzuordnungen und
physischen Ausgaben bleiben in allen Vergleichsarmen
eines Netz- und Reizpaars gleich.

## Abruf aus visuellen Cortexspikes

Die unveränderte Referenz mit 4-ms-Membranzeitkonstante,
frühem 4-ms-Fenster und 250 µs Pause erreichte auf den
zurückgehaltenen F-plastischen Antworten **5/8 beidseitig
richtige Sitzungen**. Ihr eingefrorener D-Vergleich
erreichte 0/8. Die gepaarte Differenz betrug +62,5
Prozentpunkte mit einem 95-%-Intervall von 25 bis 100.
Damit war der Abruf dieser Kombination unter dem zuerst
festgelegten Kriterium bestätigt.

Die strengere Konjunktionsprüfung verlangte zusätzlich,
dass isolierter Kontext, isolierte Cue und Leerlauf zu
keiner eindeutigen Ausgabe führen. In dieser Prüfung
gelang der Referenz **0/8**. Die Cue allein und der
Kontext allein konnten also bereits eine Ausgabe auslösen.
Daraus ergibt sich ein begrenzter Nachweis für visuell
ausgelösten Abruf erlernter Folgen. Eine zuverlässige
Auswahl, die auf beide Eingangskomponenten angewiesen
ist, bleibt offen.

## Lokale Zeitvarianten

In der Auswahlserie wurden 576 native Historien
gemessen. Der vorab festgelegte Auswahlalgorithmus
wählte die 12-ms-Membranzeitkonstante. Das frühe
4-ms-Fenster mit 250 µs Pause lieferte in diesem Arm
bei F-plastischer Quelle 2/8 korrekte Doppelabrufe
und 1/8 vollständige Konjunktionen. Die vergrößerte
Membranzeit holte im Hauptvergleich auf den
zurückgehaltenen Starts 3/8 Doppelabrufe und 1/8
Konjunktionen. Der gepaarte Unterschied zur 4-ms-
Referenz lag bei −25 Prozentpunkten [−75 bis 0].
Die ausgewählte Regel verfehlte das Transferkriterium
und die strengere Konjunktionsschwelle.

| Visuelle Quelle | 4-ms-Referenz, beide richtig | 12-ms-Membran, beide richtig | Konjunktion 4 ms / 12 ms |
| --- | ---: | ---: | ---: |
| E/F eingefroren | 4/8 | 4/8 | 0/8 / 0/8 |
| E plastisch | 3/8 | 2/8 | 0/8 / 0/8 |
| F plastisch | **5/8** | 3/8 | 0/8 / 1/8 |

Die eingefrorenen D-Arme und die Proben mit
kopierter Kontextspur erreichten durchgehend 0/8
beidseitig richtige Sitzungen. Die Cortexantworten
E/F unter eingefrorenen Gewichten sind bytegleich und
werden als eine gemeinsame visuelle Quelle behandelt.
Die Reizbelegungen sind in Auswahl und Bestätigung
dieselben vier Rasterfamilien. Die zwei zurückgehaltenen
Cortex- und D-Netzstarts liefern die unabhängige
Netzvariation.

Im Screening erreichten das vollständige 24-ms-Fenster
und die Bedingungen mit 1.250 µs Pause jeweils
höchstens 1/8 beidseitig richtige Sitzungen je visuelle
Quelle. Das breitere STDP-Zeitfenster lieferte bei F
dieselben besten 2/8 wie die Referenz und 0/8 strenge
Konjunktionen. Längere Integration, spätere visuelle
Pulse und ein längeres lokales STDP-Fenster erreichten in der
untersuchten Familie keinen gesicherten Vorteil.

Alle acht Kontextpaare waren im gewählten
Bestätigungsfenster als Spikezeitlisten und als
Trägermengen unterscheidbar. Keine Probe war stumm.
Der Sprung vom kurzen zum langen Fenster erhöhte
zudem die Zahl wiedergegebener Pulse. Bei F im
Screening waren es 230 gegenüber 599 Spikes über
die 16 visuellen Proben. Der Vergleich untersucht
damit die zusätzliche Zeitfolge mitsamt ihrer Dosis.
Die individuelle Wirkung der zusätzlichen Pulszahl
und die Nutzbarkeit über andere Stimuli, gekoppelte
Gewebe und geschlossene Handlungen in Debian sind
eigene Folgefragen.

## Reproduktion

Aus `NERVA_Modell/research` ausführen.

```bash
export OPENBLAS_NUM_THREADS=1
cargo test --locked --offline --example temporal_context -j 3
cargo build --locked --offline --release --example temporal_context -j 3
python3 -B -m temporal_context.study verify screen
python3 -B -m temporal_context.study verify confirm
python3 -B -m temporal_context.study replay screen
python3 -B -m temporal_context.study replay confirm
```

Die Archive enthalten die extrahierten visuellen Pulse,
die gebauten nativen Hashes und alle einzelnen
Probeantworten. Die ursprünglichen LR-0090-E-Quellhashes,
das Startnetz, die feste Portzuordnung und alle
Versuchspulse werden paarweise geprüft. Die Kostendaten
des Hosts gehen in den Vergleich der exakten nativen
Antworten nicht ein.
