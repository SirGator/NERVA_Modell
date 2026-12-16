# Feine Cortexlaufzeiten im nativen D-Kontextabruf

Die im Cortex neu sichtbaren Unterschiede reichten
in diesem Replay für **0/8 beidseitig richtige
Kontextwechsel**. Das galt bei unveränderten Laufzeiten
und nach der Variation um ±80 µs je physischem Subort.
Es galt für beide Zeitfenster und beide D-Plastizitäten.

[Vorabplan](PLAN.md) · [Daten](results/observations.json.gz) ·
[Auswertung](results/summary.csv) · [Gepaarte Effekte](results/effects.csv)

## Messung

| Cortexlaufzeiten | Replayfenster | Originalspuren unterscheidbar | Trägermengen verschieden | Schwache Spuren mit 1–3 Trägern | Richtige Einzelantworten in lernendem D |
| --- | ---: | ---: | ---: | ---: | ---: |
| Referenz | 4 ms | 1/8 | 1/8 | 2/16 | 5/16 |
| Nach Subort versetzt | 4 ms | 8/8 | 6/8 | 2/16 | 7/16 |
| Referenz | 24 ms | 2/8 | 2/8 | 0/16 | 6/16 |
| Nach Subort versetzt | 24 ms | 8/8 | 7/8 | 0/16 | 4/16 |

Jede Zeile fasst acht Netz- und Reizpaare zusammen.
Gemessen wurden in jeder Sitzung zwei Szenen mit
derselben Cue. Alle Kontextspuren lieferten Spikes.
In den 4-ms-Replays wurden 148 Pulse aus dem
unveränderten und 151 aus dem geänderten Cortex
wiedergegeben.
Im 24-ms-Replay waren es 448 bzw. 430 Pulse.
Ähnliche Gesamtzahlen begleiten in der kurzen
Probe deutlich mehr beobachtbare Unterschiede.
Die Unterschiede verbessern das vorab gesetzte
beidseitige Abrufkriterium in diesem D-Gewebe nicht.
Eingefrorene D-Arme, kopierte Kontexte und die
strengere Konjunktionsprüfung ergaben ebenfalls 0/8.

Die [größere Cortex-Zeitdiagnose](../cortex_timing/results/confirm/groups.csv)
misst auf 96 visuellen Einzelproben einen Anstieg
der externen zeitbasierten Zuordnung von 0/96
auf 93/96. Der vorab gewählte Teilversuch hier
misst mit acht Paaren, einer festen 96→96-
Portzuordnung und einem unveränderten D-Graphen
den Abruf einer erlebten Folge. Der Abstand zur
Cue, die konkrete lokale Regel und die
Schnittstelle zwischen den beiden Geweben
begrenzen die Übertragung dieses Befunds.

## Reproduktion

Aus `NERVA_Modell/research` ausführen.

```bash
export OPENBLAS_NUM_THREADS=1
cargo build --offline --locked --release --example temporal_context -j 3
python3 -B -m subsite_context.study
```

Der Befehl überprüft die unveränderten Quellen,
alle 64 nativen Verläufe und die daraus erzeugten
Tabellen. In einer frischen Versuchskopie liest
`python3 -B -m subsite_context.study --collect`
die publizierten Cortexantworten erneut ein.
