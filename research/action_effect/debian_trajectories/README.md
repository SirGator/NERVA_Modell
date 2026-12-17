# Wiederholte Handlungswirkungen und ihre Übertragung

Vier neue netzlose Debian-Gäste lieferten **160** Zwei-Schritt-Sequenzen aus 32 Anfangszuständen. Nach jeder Sequenz stellte die vorhandene Löschkachel das Ausgangsbild bytegenau wieder her. Beide ersten Tastenwirkungen waren bei ihrer Wiederholung innerhalb eines Tripels gleich und untereinander verschieden. Warten ließ das Bild unverändert. Damit stehen physisch erzeugte Folgen nach A, B und Warten sowie nach Doppelaktionen für getrennten Erwerb und Transfer bereit.

Beim ersten Start erreichte ein wiederholter Löschklick die Anwendung nicht zuverlässig. Die erfolgreiche zweite Aufnahme verwendet einzeln gehaltene und zeitlich getrennte Klicks. Gastsoftware, Textzustände und Aktionsreihen der gültigen Runde blieben beim vorgesehenen Aufbau. Die Messdaten binden die Quittungen an die gemessenen vollständigen RGB-Frames. Die Rohbilder bleiben beim privaten Labor.
[Vorabplan](PLAN.md) · [Quittungen und Bildhashes](results/physical.json)

## Weiterleitung ohne Aktionslabel

Der bisherige native Sensor erhielt jeweils den vollständigen RGB-Verlauf. Die **160** Sensorantworten mit **192** gepaarten Vergleichen waren exakt wiederholbar. Auch bei den 16 neuen Anfangszuständen unterschieden sich A und B mit `difference_8` in der exakten Rezeptorzeit bei gleicher Impulszahl. In allen diesen Fällen fielen die Trägermengen zusammen. Dasselbe galt an beiden Schritttiefen der neuen Sequenzen. Warten blieb im zeitlichen Differenzkanal ohne Impulse.
[Sensorimpulse](results/pulses.json.gz) · [Vergleiche](results/comparisons.csv) · [Summen](results/summary.csv)

## Native Vorwegnahme bei wechselnder Textposition

Der [native Wirkungshost](../debian_recall/README.md) erhielt einen festen oder breiten Erwerb aus echten Vorläufen der Farb- und Formzustände. Beim festen Erwerb galt jeweils die leere Textzeile. Das bewahrte den erfolgreichen Vorababruf bei unveränderter Schreibposition auch in den neuen Muster- und Lichtkontexten. **8/8** gehaltene Paare waren vollständig richtig. Vor Erwerb, mit eingefrorenen Gewichten und bei ausbalanciert vertauschter Kopie waren es jeweils **0/8**. An dieser Position hatten die neuen Bilder auf dem gewählten Rezeptorpfad bereits die bekannten Pulsfolgen.

Bei breitem Erwerb und anschließendem Wechsel auf neue Textpräfixe gelangen **0/64** vollständige Paare. Die exakten Rohfolgen der beiden Tasten unterschieden sich weiter, entsprachen aber für jede Taste den Folgen bekannter nichtleerer Präfixe. Die nativen visuellen Referenzträger fielen für A und B in allen 64 Fällen zusammen. Der breitere Erwerb trennte auch an der leeren Schreibposition beide Wirkungen nicht mehr. Die Befunde grenzen den unbedingten Abruf ein. Für den gewählten Wirkungspfad fehlen in den neuen Positionen unterschiedliche native Träger, und der Kopiepfad erhält keine Information über das Ausgangsbild.
[Vorabplan](TRANSFER_PLAN.md) · [Stimulus- und Antwortarchive](transfer_results/observations.json.gz) · [Entscheidung](transfer_results/decision.json)

## Reproduktion

Aus `NERVA_Modell/research` ausführen. Für native Builds gelten die Offline-Anweisungen in den Berichten zum [Sensorhost](../../baby1_copy/sensory_effect/README.md) und [Wirkungshost](../debian_recall/README.md). Die öffentlichen Prüfbefehle benötigen keine Gastbilder. Für ein exaktes Sensorreplay wird die private Aufnahmerunde benötigt. Der native Transfer vergleicht alle 24 Erwerbsverläufe und Probeantworten anhand der öffentlich archivierten Sensorfolgen.

```bash
python3 -B -m action_effect.debian_trajectories.sensor verify
python3 -B -m action_effect.debian_trajectories.sensor replay --private ../../Messungen/LR-0090-I-debian-trajectories-r2
python3 -B -m action_effect.debian_trajectories.transfer replay
```
