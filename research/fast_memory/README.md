# Schneller synaptischer Speicher in NERVA

**Forschungsstand vom 12. Dezember 2026.** Wie kann ein System nach
wenigen Beobachtungen Verknüpfungen ändern, ohne bei jedem neuen
Beispiel sein gesamtes Wissen neu zu trainieren? Vier getrennte
Versuche untersuchen Abruf, mehrteilige Ausgaben, Vorhersage und
das Lesen kleiner Geschichten. Die Versuche lassen sich offline
ausführen. Sie sind bisher kein gemeinsamer Dialogagent.

Im [anschließenden Versuch](../sequence_memory/README.md) lernt ein
rekurrenter Leser die Wahl der Speicheradressen und die Wortfolge der
Antwort aus vollständigen Beispielen. Das lokale Programm
`Messungen/Lernspeicher/sprache.sh` führt diesen Leser vor.

**Direkter Einstieg** über die [deutsche Lesedemo](DEUTSCH.md).
Im gemeinsamen Projektordner startet
`NERVA_Modell/research/fast_memory/demo.sh` den Unterricht mit
zwölf Beispielantworten und beantwortet anschließend vier neue Fragen.

| Frage | Beobachtung | Grenze |
|---|---|---|
| Können neu gerenderte Schriftformen zur richtigen Handlung führen? | 28/28 neue Bilder aus einer späteren Aufzeichnung | Drei bereits bekannte räumliche Muster |
| [Wie wirkt sich eine geänderte Zuordnung auf eine ganze Antwort aus?](PATHS.md) | 128/128 vollständige Folgen mit Korrektur, 96/128 mit Addition | Die Eingabe hat eine feste Syntax. Eine Tabelle erreicht ebenfalls 128/128 |
| [Kann das System Text fortsetzen?](LANGUAGE.md) | 2,299 Bit pro Byte auf 111 540 Testbytes | Kurzer Kontext und begrenzte sprachliche Kohärenz |
| [Wo befindet sich ein Gegenstand nach mehreren Ereignissen?](READING.md) | 3 000/3 000 Antworten in den ersten drei englischen bAbI-Aufgaben | Gemeinsames Training, synthetische Sätze und vorgegebene Speicheroperationen |

Der [Vergleich mit einem kleinen Transformer](COMPARISON.md) verwendet
denselben Text. Ein [kompakter Index](INDEX.md) erhält die gemessenen
Vorhersagen bei rund 3,10 MB geladenem Zustand. Er erlaubt, den
ursprünglichen Trainingstext zu rekonstruieren.

## Welcher Teil lernt?

In den Versuchen mit eindeutigen Zielen speichert jeder aktive Eingang
einen Anteil der Abweichung zwischen dem gemessenen Potenzial und
dem beobachteten Ziel. Für einen aktiven Kanal i, Ausgang p und
die aktive Menge S lautet die Änderung

```text
v[p]    = Summe der Gewichte w[p,i] für i in S
Δw[p,i] = (Ziel[p] − v[p]) / |S|
```

Die Idee, neue Informationen durch Korrektur bisheriger Vorhersagen
zu schreiben, ist in der Forschung zu schnellen Gewichten etabliert.
Siehe [Schlag, Irie und Schmidhuber, ICML 2021](https://proceedings.mlr.press/v139/schlag21a.html)
und [Yang et al., ICLR 2025](https://proceedings.iclr.cc/paper_files/paper/2025/hash/4904fad153f6434a7bcf04465d4be2cc-Abstract-Conference.html).
Wir untersuchen eine binäre, dünn besetzte Variante mit normierten
Eingängen in NERVA. Der gesamte Aufbau der veröffentlichten Modelle
wurde nicht übernommen.

[Die Rust-Schaltung](../examples/fast_memory.rs) verwendet die reguläre
NERVA-Simulation mit erregenden und hemmenden Synapsen. Pro Eingang
werden zwei Zellen mit unveränderlichen Vorzeichen angeregt. Zehn
Mikrosekunden nach dem Impuls liest das Versuchsprogramm die Potenziale
unterhalb der Auslöseschwelle aus. Der Abstand von 50 Millisekunden
unterdrückt Restladungen. Koinzidenzzellen erhalten pro ankommendem
Impuls eine Einheit und benötigen 1,5 Einheiten zum Feuern.

Das Versuchsprogramm setzt die Gewichte über `set_synapse_weights`.
Die eingebaute Plastizität ist dabei deaktiviert. Auswahl des stärksten
positiven Potenzials, zeitliche Steuerung und Kopplung der Schichten
liegen außerhalb der Simulation. Bei praktisch gleichen Maxima bleibt
die Ausgabe still. Die Toleranz beträgt 10⁻⁶ mal den größeren Wert aus
eins und dem Betrag des Maximums. Für die Textvorhersage mit mehreren
möglichen Fortsetzungen wird die Korrektur mit wachsender Anzahl von
Beobachtungen abgeschwächt. Kontextsuche und Zähler liegen explizit
im Speicher des Versuchsprogramms.

Im getrennten Repository **NERVA_Math** behandelt
`research/lean/Research/Model/FastMemory.lean` diese Rechenmodelle
mit 21 Sätzen. Die mathematische Wissenskarte enthält die Einträge
KM-389 bis KM-401. Die Beweise betreffen die beschriebenen Annahmen,
keine vollständige Verifikation des Rust-Programms.

## Ausführen

Aus `NERVA_Modell/research` mit dem benachbarten NERVA-Repository.
Für die Bildprüfungen werden zusätzlich NumPy, Pillow und die
lokalen Aufzeichnungen benötigt. Text und Leseversuch laufen ohne VM.

```bash
export CARGO_TARGET_DIR="$PWD/../../Messungen/Lernspeicher/target"
cargo build --offline --locked --release --example fast_memory
MODEL="$CARGO_TARGET_DIR/release/examples/fast_memory"
cargo test --offline --locked --release --example fast_memory
python3 -B -m unittest -q fast_memory/test*.py
(cd ../../NERVA_Math && ./check.sh)
```

Für eigene Aufgaben eignen sich die [Lesedemo](READING.md) und die
[Fortsetzung einer Zeile](INDEX.md). Für den [Vergleich mit Qwen](PATHS.md)
sind lokale Modellgewichte erforderlich. Die Tests starten keinen
Modellserver.

## M1 · Von einer Bildänderung zur Handlung

Die beiden E9a-Gäste haben entgegengesetzte Tastaturbelegungen.
Für jeden Ausgang liegen in E8 visuelle Folgen eigener Handlungen
vor. Ihre jeweils 80 stärksten Sensoren haben 59 gemeinsame Kanäle.
Bei einer Vorführung bestimmt nur die größte Übereinstimmung mit den
kalibrierten Wirkungen die zu lernende Ausgabe. Die Schaltung erhält
keine Buchstaben, Bildschirmtexte, erwarteten Antworten oder
Zeitmarken. Die Versuchssteuerung kennt Anfang und Ende einer
Bildänderung.

Die folgenden Werte trennen 28 neue und 24 frühere Anzeigen. Sie gelten
für beide Belegungen. Die frühen Lernfolgen enthalten neun bzw. zehn
Vorführungen, die späten jeweils 24. Gleiche Anzeigen werden wiederholt
verwendet. E9a ist Entwicklungsmaterial.

| Darstellung und Regel | Früh x | Früh y | Spät x | Spät y |
|---|---|---|---|---|
| Archiviertes Verhalten mit anderer Vorgeschichte | 23 / 24 | 23 / 24 | 12 / 19 | 12 / 19 |
| 80 Sensoren, Addition | 17 / 17 | 21 / 16 | 21 / 13 | 21 / 13 |
| 80 Sensoren, Korrektur | 15 / 15 | 17 / 17 | 22 / 17 | 22 / 17 |
| Ortsfelder mit konstantem Eingang, Korrektur | 12 / 18 | 12 / 18 | 28 / 24 | 28 / 24 |
| Ortsfelder und Koinzidenz, Addition | 12 / 18 | 12 / 18 | 12 / 18 | 12 / 18 |
| Ortsfelder und Koinzidenz, Korrektur | 28 / 24 | 28 / 24 | 28 / 24 | 28 / 24 |

Die räumliche Darstellung misst die Verschiebung der Schreibmarke
bei der Kalibrierung. Sie meldet pro Feld eine räumlich ungleichmäßige
Bildänderung. Damit werden die 52 Aufgaben auf drei Muster reduziert.
Zwei reine Leerzeichen bleiben unbewertet. Die beiden eigenen Wirkungen
sind ein separater Test. Hier ging Forminformation verloren und nur
eine von zwei Antworten blieb richtig. Auch die gemeinsame Aktivierung
von Ort und wiedererkanntem Muster behob den Fehler nicht.

Ein getrennter Kanal je exakt wiedererkannter eigener Sensorfolge
und je eine Selbstvorführung erhalten 2/2 eigene und 52/52 übrige
Antworten. Ohne Selbstvorführung bleiben beide eigenen Antworten aus.
Vertauschte Kalibrierung und gesperrtes Lernen ergeben jeweils 0/54.
Diese Trennung wurde nach Sichtung der E9a-Resultate entworfen.

### Spätere Blindprüfung

Vor den weiteren Aufnahmen aus E9f wurden Binärdatei, Kalibrierung
und Darstellung mit Ortsfeldern und Koinzidenz festgehalten. Sämtliche
Lernpotenziale beim erneuten E9a-Unterricht mussten erhalten bleiben.
Die 28 zusätzlichen Anzeigen mit h, j, r und t waren in Unterricht und
Kalibrierung nicht als Pixelbilder enthalten. Alle 12 Einzelformen,
4 Wiederholungen und 12 gemischten Paare führten zur erwarteten Taste.
Es entstanden 8, 4 und 16 Exemplare der drei bekannten Aktivitätsmuster.
Das belegt eine Übertragung der räumlichen Darstellung auf neue
Schriftformen. Diese Messung prüft keine Buchstabenerkennung und kein
laufendes Verhalten im Gast.

```bash
LAB="$PWD/../../Messungen/Symbolerwerb"
python3 -B -m fast_memory.visual "$LAB" "$MODEL"
python3 -B -m fast_memory.fields "$LAB" "$MODEL"
python3 -B -m fast_memory.identity "$LAB" "$MODEL"
python3 -B -m fast_memory.holdout "$LAB" "$PWD/../../Messungen/Lernspeicher/Sehfelder-boff23ik"
```

Für die letzte Prüfung ist die vorab gesicherte Binärdatei einschließlich
des ursprünglichen Berichts und der Prüfsummen erforderlich. Die
Messdaten bleiben außerhalb des Repositorys.
