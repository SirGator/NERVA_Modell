# C→D · Replay visueller Ensemble-Spikes als Kontext

Der native Kontextabruf aus [LR-0090-D](../LR-0090-D.md)
erzielte mit den visuellen Ensembles aus LR-0090-C in
sämtlichen vier Armen **0/10 beidseitig richtige
Kontextwechsel**. Die Einzelantworten des lernenden
D-Graphen waren überwiegend unentschieden.

[Vorabplan](PLAN.md) · [Ergebnistabelle](results/summary.csv) ·
[Archiv der C-Spikes und D-Proben](results/observations.json.gz)

## Messung

| Quelle der visuellen Spikes | D-Plastizität | Korrekte Kontextwechsel | Einzelantworten korrekt / uneindeutig / falsch |
| --- | --- | ---: | ---: |
| C-Konkurrenz | An | **0/10** | 2 / 15 / 3 |
| C-Konkurrenz | Aus | 0/10 | 0 / 20 / 0 |
| C-Frozen | An | **0/10** | 2 / 14 / 4 |
| C-Frozen | Aus | 0/10 | 0 / 20 / 0 |

Jede Zeile fasst zwei C-Netzstarts mit fünf unabhängigen
Rasterbelegungen zusammen. D erhielt die Antwort auf
Referenzbilder zur Exposition und die Antwort auf
separat erzeugte Bildvarianten zur Probe. Alle D-Arme
besitzen 256 Zellen und 16.384 aktive Kontakte. Die
C-Arme haben jeweils 1.276 Zellen und 12.792 Kontakte.
Innerhalb jedes Paars waren alle D-Startgraphen und
Portzuordnungen gleich. Aus C wurden die ersten
3,25 ms der 24 Ensemblezellen nach jedem visuellen
Reiz übernommen. Das Replay erhält die physischen
Spikes ohne Klassifikation. Eine unabhängige Zuordnung
der C-Zellen zu D-Portadressen wird je Netz- und Reizpaar
vorbereitet.

In beiden C-Armen unterschieden sich die beiden
Zeitspuren in allen zehn Testpaaren. Die Menge der
aktiven Zellen unterschied sich lediglich in fünf Paaren
nach C-Konkurrenz und in sechs Paaren mit eingefrorenem C.
Der Median lag in beiden Armen bei 24 Reizspikes
je Testbild. Sowohl die Rundung auf 500-µs-Bins als
auch das Doppelreplay desselben C-Traces ergaben
0/10 beidseitige Erfolge. Dieser Befund betrifft die
erreichbare Übertragung durch die geprüfte temporale
Zuordnung und Exposition. Die prinzipielle Trennbarkeit
sämtlicher C-Spuren bleibt eine eigene Frage.

D verwendete weiterhin dieselbe Lernregel und denselben
Graphgenerator wie im synthetischen Versuch. Dort unterschieden sich die
Kontextreize durch disjunkte Eingangsgruppen. Der
C→D-Transfer ersetzt diese Pulse durch visuelle
Spike-Folgen. Die Veränderung betrifft dabei sowohl
Überlappung als auch Zeitverteilung und Pulszahl.
Die Beiträge der drei Faktoren wurden hier gemeinsam
gemessen. Eine gemeinsame neuronale Architektur und
der geschlossene motorische Einsatz bleiben offen.

Die [synthetische Faktordiagnose](../native_context_factors/README.md)
prüft anschließend Dosis, Trägerüberlappung und Spikezeit
im gleichen D-Graphen getrennt.

## Wiederholen

Aus `NERVA_Modell/research` ausführen.

```bash
export OPENBLAS_NUM_THREADS=1
cargo build --offline --locked --release --example link_learning -j 3
python3 -B -m native_context_bridge.study
```

Der Befehl überprüft alle 40 D-Verläufe aus den
archivierten C-Spikes anhand der nativen Ausgabehashes.
Die Ableitung der Spikes aus den privaten vollständigen
C-Ergebnissen verwendet alternativ
`python3 -B -m native_context_bridge.study --collect ../../Messungen/LR-0090-C/confirm`
in einer frischen Versuchskopie. Der Aufruf verlangt
ein freies Ergebnisziel. Jeder Datensatz enthält
die Prüfsumme seines nativen C-Originalergebnisses.
