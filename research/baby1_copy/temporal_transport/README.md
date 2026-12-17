# LR-0090-H · Welche Zeitunterschiede erreichen Baby-1?

**Nur einer von drei Netzstarts leitete beide frühen Impulse weiter.**
Bei gleicher Anregung und unabhängigen Zeitstörungen von bis zu 8 µs
gelang die vorab festgelegte externe Zuordnung in **96/288** Fällen.
In den übrigen 192 fehlte mindestens ein Kanal. Das
[Primärkriterium](results/gate.csv) verlangte 75 % über alle Entscheidungen
und je mindestens 75 % in zwölf der 18 Ausgangszustände. Sechs bestanden,
alle mit Netzstart 92043.

[Vorabplan](PLAN.md) · [Rust-Probe](../../examples/baby1_transport.rs) ·
[Ablauf](capture.py) · [Auswertung](analysis.py) · [Ereignisse](results/observations.json.gz)

## Prüfung des Versuchsaufbaus

Die [sechs Debian-Tripel](../paired_debian/PLAN.md) umfassen je ein
identisches Vorbild für A, B und Warten. In jeder Szene lieferte der
[verstärkte lokale Zeitrest](../sensory_effect/README.md) dieselben
zwei frühen Adressen und Zeiten. B hatte zusätzlich einen späten Impuls.
Die Zeitangaben beziehen sich auf den Beginn des zweiten Bildes.

Für jedes Vorbild und jeden Netzstart erzeugt der bisherige
Baby-1-Copy-Host den [historischen Zustand](../paired_debian/RELAY_PLAN.md)
nach dem ersten Bild mit räumlichem Kontrast. Die 18 Zustandsprüfsummen
stimmten. Mit den ursprünglichen Kontrastimpulsen reproduzierten alle
54 Kontrollen die regionalen Spikezahlen, Zeitfolgen laut Hash und
motorischen Quorumzeiten.

Der neue Rust-Host verzweigt für jede Probe erneut von diesem Zustand
mit 1.951 Zellen und 38.372 Synapsen. Er ersetzt im zweiten Bild nur
die Eingangspakete der Sensorzellen. Der Host erhält Zeiten, Adressen
und Amplituden. Er kennt weder Tasten noch Bewertung. Die Simulation
läuft 24 ms mit eingefrorenen Gewichten, ohne Quittung oder
Aktionskopie. Alle 18 Kontrollen ohne Zeitimpulse blieben still.
Damit ist der Wechsel des Signals auf einem einzelnen Bild untersucht.
Der Dauerbetrieb mit anderer Rezeptorvorgeschichte bleibt offen.

## Engpass bei den ersten beiden Impulsen

A reizte die Sensoren 342 und 344 nach 1.175 und 1.248 µs, B nach
1.129 und 1.217 µs. Beide Impulse hatten Amplitude 1,125. Die
[Integration am Relay](results/relay.csv) erfolgte je 630 µs später.
Die Tabelle zeigt dort die ankommende Anregung und die aktuelle
Schwelle sowie die Zeiten der ersten [Empfängerantwort](results/decisions.csv).
Die Werte der ungestörten Proben wiederholten sich über alle sechs
Szenen, — bezeichnet einen fehlenden Spike.

| Netz | Relay 726, Eingang / Schwelle | Relay 728, Eingang / Schwelle | Empfänger 1110, A / B in µs | Empfänger 1112, A / B in µs |
| --- | ---: | ---: | ---: | ---: |
| 92041 | 1,030 / 1,050 | 1,011 / 1,023 | — / — | — / — |
| 92042 | 0,993 / 1,047 | 0,996 / 0,966 | — / — | 2.668 / 2.637 |
| 92043 | 1,003 / 0,964 | 1,046 / 0,974 | 2.595 / 2.549 | 2.668 / 2.637 |

Beide Relais waren beim ersten Eingang jeweils außerhalb der
Refraktärzeit. Ihre Vorpotentiale lagen betragsmäßig unter 0,001.
Bei den ausgelösten Spikes erreichte der Zeitunterschied den
zugehörigen Empfänger mit 1.420 µs Gesamtverzögerung. Ein einziger
erhaltener Kanal reicht für unterschiedliche exakte Zeitfolgen.
Der primäre Zwei-Kanal-Test wertet diesen Fall als Fehler.

## Störungen

Die [externe Auslese](results/jitter.csv) vergleicht den Vektor der
ersten Latenzen mit beiden ungestörten Vorlagen desselben Zustands.
Sie verlangt strikt kleineren Summenabstand zur richtigen Vorlage.
Die zweite Auslese nutzt nur den zeitlichen Abstand zwischen beiden
Kanälen. Stille, unvollständige Vorlagen und Gleichstände zählen als
Fehler. Die Tabelle gilt für den Arm mit zwei frühen Impulsen.

| Zeitstörung | Absolute Latenzen richtig | Relativer Abstand richtig | Fehlend |
| --- | ---: | ---: | ---: |
| unabhängig bis ±8 µs | 96/288 | 75/288 | 192/288 |
| unabhängig bis ±40 µs | 84/288 | 60/288 | 192/288 |
| gemeinsam −40 oder +40 µs | 12/72 | 24/72 | 48/72 |

Unter den vollständigen Antworten blieben die Abstände von 73 bzw.
88 µs bei gemeinsamer Verschiebung in 24/24 Fällen unterscheidbar.
Bei unabhängiger Störung um bis zu 8 µs kann sich ein einzelner
Abstand um 16 µs verschieben. Hier scheiterten 21/96 vollständige
relative Vergleiche. Die 288 Entscheidungen kombinieren 18 Zustände,
zwei Tasteneffekte und acht Störungen. Die [Aufteilung je Zustand](results/primary.csv)
zeigt die Abhängigkeit vom Netzstart. Alle sechs Szenen hatten genau
eine gemeinsame Zeitpaarform. Die Störungen erzeugen keine neuen
unabhängigen Bildstichproben.

## Gleiche Zusatzladung, andere zeitliche Verteilung

* Verdoppeln der ersten Amplitude an Sensor 342 auf 2,25 ließ bei
  allen 684 gepaarten Vergleichen die gesamte Spikefolge unverändert.
  Die Sensorzelle gab weiterhin einen einzelnen Spike ab.
* Aufteilen derselben Amplitude auf zwei Impulse zu je 1,125 mit
  dem zweiten bei 2.329 µs vor Störung änderte alle 684 Spikefolgen
  bereits am Sensor. Bei Netz 92041 und 92042 löste der zweite
  Eingang im Relay 726 nach dem unterschwelligen ersten Eingang
  einen Spike aus. Empfänger 1110 antwortete dann ungestört bei
  3.749 µs für **beide** Tasten. Bei 92043 blieb die bisherige
  erste Empfängerantwort erhalten.
* Bei ±8 µs stieg die absolute Zuordnung auf 192/288. Der neue
  gemeinsame Kanal erfüllte bei Netz 92042 die Vollständigkeitsregel.
  Dort enthielt weiterhin nur Kanal 344 den frühen Zeitunterschied.
  Der Zuwachs belegt keine zusätzliche Information über die Taste.

Die [ungefilterten Vergleiche](results/pairs.csv) und deren
[Summen](results/stages.csv) trennen Zeit, Anzahl und Zellmenge.
Bei zwei frühen Impulsen waren die ungestörten Empfängerfolgen und
die Folgen der Effektzellen in je 12/18 Zuständen exakt verschieden,
nach Einteilung in 250-µs-Bins in 0/18. Beim ursprünglichen A/B-Paar
mit zwei gegenüber drei Impulsen stiegen diese Werte auf 18/18 und
12/18. Hier unterschieden sich in 12/18 Fällen auch die aktiven
Zellmengen. Der Vergleich enthält zusätzlich den Unterschied der
Gesamtdosen 2,25 und 3,375.

Keine der 2.052 Zeitproben erreichte ein Motorquorum. Die Auslese
prüft sensorischen Transport. Interne Nutzung, Erwerb und Erhalt
einer Handlungserwartung bleiben offen. Ein Folgeversuch könnte
mit identischen Vorzuständen die Schwellenstreuung der Relais gegen
eine gleich große Änderung an Kontrollzellen prüfen und die Antworten
auf Warten sowie zusätzliche unspezifische Aktivität mitmessen.

## Wiederholung

Ab `NERVA_Modell/research` prüfen vier Kleintests und der vollständige
Vergleich aller sieben CSV-Tabellen das öffentliche Ereignisarchiv.

```bash
bash baby1_copy/temporal_transport/verify.sh
```

Der zweite Aufruf benötigt zusätzlich die privaten Vorbilder
des gepaarten Debian-Versuchs. Er prüft die Rust-Probe, rekonstruiert
alle Zustände und vergleicht die Ereignisse aus einem temporären
Verzeichnis. Das vollständige Replay stimmte einschließlich der
Integrationsereignisse überein. Das öffentliche Archiv enthält keine
Rohbilder oder Modellzustände.

```bash
bash baby1_copy/temporal_transport/verify.sh ../../Messungen/LR-0090-H-paired-effects
```
