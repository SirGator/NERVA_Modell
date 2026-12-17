# Baby-1 · Aktionskopie im isolierten Debian-Gast

[Vorabplan](PLAN.md) · [Rust-Protokoll](../baby1_copy/README.md) ·
[LR-0090-H](../LR-0090-H.md) · [Messdaten](results/observations.json.gz)

## Ergebnisse

36 frische Gäste absolvierten insgesamt **1.728** geschlossene
Schritte. Drei Netzstarts wurden mit zwei Ausgangszuständen und sechs
Armen gekreuzt. Alle Modellzustände wurden nach Schritt 24 bytegenau
fortgesetzt. Das Replay reproduzierte sämtliche Antworten, Quittungen,
Checkpoint-Prüfsummen und 36 gepaarte Bildforks.

| Arm | Sichtbar wirksame Tasten und Klicks | Unwirksame unmittelbare Wiederholungen | Warten | Alle sieben Motorquoren |
| --- | ---: | ---: | ---: | ---: |
| G-Referenz | 28 | 24 | 78 | 262 |
| Kopie aus | 39 | 17 | 72 | 270 |
| Frühe Kopie | 39 | 17 | 72 | 270 |
| Späte Kopie | 39 | 17 | 72 | 270 |
| Eingefroren mit früher Kopie | 25 | 6 | 127 | 18 |
| Zufall mit früher Kopie | 92 | 0 | 36 | 9 |

Jeder Nenner beträgt 288 Schritte aus sechs Sitzungen. Die frühe Kopie
lag in 4/6 Sitzungen vor der eingefrorenen Kontrolle, in 1/6 vor der
Zufallskontrolle und in 0/6 vor der späten oder abgeschalteten Kopie.
Der Wartevergleich bestand. Wirksame Eingaben und weniger wirkungslose
Wiederholungen verfehlten die vorab festgelegten Ziele. Der Vergleich
mit G enthält zusätzlich die Wirkung des erweiterten Gewebes.
[Sitzungen](results/sessions.csv) · [Paarvergleiche](results/effects.csv) ·
[Entscheidung](results/decision.json)

## Wie weit die Kopie wirkte

Frühe und späte Quittungen erzeugten jeweils **852** Kopie-Spikes in
213 Fenstern. Nur die frühe Kopie erzeugte Änderungen an den
Kopiesynapsen, insgesamt **1.676 Gewichtsereignisse**. Gegenüber dem
Arm mit abgeschalteter Kopie änderte sich der Spikehash der
Effektpopulation in **21/288** Fenstern. Die Anzahl ihrer Spikes
sowie die Anzahl zugestellter Rückkopplungspakete blieb gleich. Der
Assoziationshash änderte sich in **3/288** Fenstern. Die Hashes der
Motorantwort und sämtliche Quorumzeiten blieben gleich.

Damit blieben die ausgeführten Aktionen und nachfolgenden RGB-Bilder
in allen 288 gepaarten Schritten der drei plastischen Kopiearme
identisch. Die Auswertung weist zeitliche oder räumliche Veränderungen
der Effektspikes nach. Der isolierte Abruf ohne visuelle Folge und der
Erhalt einer erlernten Erwartung bei weiterer Erfahrung werden in
eigenen Proben geprüft. Der 48-Schritte-Vergleich deckt zwei bekannte
Desktopzustände mit frischen Aufnahmen ab. Die Langlaufstufe setzt
einen Funktionsgewinn gegenüber den Kontrollen voraus.

## Messaufbau

Ein gemeinsames natives Gewebe verarbeitet echte Bildschirmbilder und
Motor-Spikes. Im erweiterten Graphen quittiert der Versuchsleiter ein
physisch ausgegebenes Kommando am Aktuator. Beim nächsten Bild treibt
die Quittung vier zugehörige Kopiezellen entweder nach 250 µs, nach
10.250 µs oder im deaktivierten Arm gar nicht. Das Folgebild läuft
davon unabhängig über Rezeptoren, Relay und Empfängerzellen. Es enthält
alle Informationen über mögliche Wirkungen der Handlung.

Der erweiterte Graph hat 1.951 Zellen und 38.372 Kontakte. Jede der
384 Effektzellen erhält einen festen Eingang vom zugehörigen Empfänger.
Pair-STDP passt ihre Verbindungen aus den Kopiezellen lokal an. Die
Effektzelle projiziert schwach zur räumlich nächsten Assoziationszelle
mit Gewicht 0,04 und 950 µs Laufzeit. Zwischen Aktionsquittung und
Motorgruppen liegt damit die neuronale Verarbeitung der Effekt- und
Assoziationsaktivität. Alle fünf erweiterten Arme verwenden denselben
initialen Graphen je Netzstart. Der zusätzliche G-Vergleich verwendet
die ursprünglichen 1.539 Zellen und 26.852 Kontakte.

Der Gast läuft ohne Netzwerkinterface. Für Bildforks werden Checkpoints
des Gewebes mit gleichem Quittungszustand und entweder echtem Folgebild
oder vorherigem Bild fortgesetzt. Die kontinuierlichen Gastverläufe
bleiben davon unabhängig. Die Hauptmessung vergleicht sichtbare Folgen
quittierter Tasten- und Kacheleingaben, wirkungslose Wiederholungen und
Warten. Die Herkunft der Quittung und ihre Zustellung an Kopiezellen
werden separat verifiziert.

## Reproduktion

Aus `NERVA_Modell/research` ausführen. Für einen frischen Gastlauf
werden das Debian-Labor aus [Baby-0](../baby0/README.md), der zugehörige
ISO-Hash und der im Versuchsmanifest festgehaltene Framework-Stand
benötigt.

```bash
cargo build --locked --offline --release --example baby1_native --example baby1_copy -j 3
python3 -B -m unittest baby1_copy.test_stream
python3 -B -m baby1_action_copy.study run ../../Messungen/neu-baby1-action-copy --workers 3
python3 -B -m baby1_action_copy.study export ../../Messungen/neu-baby1-action-copy /tmp/baby1-copy-results
python3 -B -m baby1_action_copy.study verify /tmp/baby1-copy-results --private ../../Messungen/neu-baby1-action-copy
```

Das exakte Replay nutzt die ursprünglichen privaten RGB-Aufnahmen und
die Binärdateien mit den protokollierten Prüfsummen. Das öffentliche
Archiv enthält die abgeleiteten Beobachtungen und Hashes. Die
Tabellenprüfung kann ohne Gast und Originalaufnahmen ausgeführt werden.
Im Manifest steht der lokale Erfassungscommit `d78ff1c`. Der
[veröffentlichte Commit mit demselben Git-Baum](https://github.com/SirGator/NERVA_Modell/commit/45b73716758bc9dc134f22ff2283c47377fc8b39)
hat die ID `45b7371`.

```bash
python3 -B -m baby1_action_copy.study verify baby1_action_copy/results
```
