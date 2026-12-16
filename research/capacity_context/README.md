# LR-0090-E/F → D · Frühe Cortexspikes als Kontext

Frühe Cortexspikes aus LR-0090-E/F genügten im Replay
in einigen Fällen zur Wahl der gelernten Folge für beide
Kontexte. Der beste Arm erreichte **3/8** Sitzungen.
Die vorab verlangten 4/8 wurden in keiner Variante erreicht.
In allen eingefrorenen D-Armen erreichte der beidseitige
Abruf 0/8.

[Vorabplan](PLAN.md) · [Ergebnistabelle](results/summary.csv) ·
[Archiv der Pulse und Probeantworten](results/observations.json.gz)

## Gepaarte Ergebnisse

| Cortex und Vorbereitung | D mit Lernen, beide richtig | D eingefroren, beide richtig | Einzelantworten in D mit Lernen richtig / uneindeutig / falsch |
| --- | ---: | ---: | ---: |
| E eingefroren | 3/8 | 0/8 | 10 / 4 / 2 |
| F eingefroren | 3/8 | 0/8 | 10 / 4 / 2 |
| E plastisch | 1/8 | 0/8 | 8 / 6 / 2 |
| F plastisch | 2/8 | 0/8 | 10 / 4 / 2 |

Die eingefrorenen E- und F-Antworten waren bytegleich.
Die zwei entsprechenden Zeilen messen deshalb denselben
Eingang am selben D-Graphen. Ein eigener Vorsprung von
plastischem F gegenüber plastischem E ist mit diesen
acht gepaarten Fällen und den abweichenden realisierten
Spikezahlen offen.

Jede der vier Quellen lieferte in 8/8 Paaren
unterschiedliche Spikezeitspuren und verschiedene
Trägermengen. Unter den jeweils 16 zur Prüfung verwendeten
Bildantworten war keine leer oder auf weniger als vier
Träger beschränkt. Der frühe Ausschnitt enthielt 221 von
567 Cortexspikes der eingefrorenen Quelle, 246 von 668
bei plastischem E und 230 von 599 bei plastischem F.
Die übrigen Pulse lagen außerhalb des ausgewählten
Ausschnitts. Bei gleichem Replaykontext für beide
Ausgabeerwartungen ergaben sich durchgehend 0/8
beidseitig richtige Sitzungen.

Isolierte Cue-Pulse konnten in den lernenden D-Armen
bereits Ausgaben auslösen. In je vier von acht
Sitzungen blieb die Wahl ohne Kontext uneindeutig,
in den vier übrigen gab es eine eindeutige Ausgabe.
Leere Proben ergaben in allen Armen Enthaltung.

## Aussagebereich

Die [Cortex-Studie](../representation_capacity/PLAN.md)
prüft visuelle Auflösung und Verarbeitung auf 96
Ausgabezellen in den geometrisch identischen Armen E
und F. Der hier ergänzte Test verwendet nur die ersten
4 ms der Cortexantwort auf die ersten zwei Zustände der
vorab gewählten Rasterfamilien. Über eine feste,
zufällige 96→96-Portzuordnung gelangen sämtliche Pulse
dieses Ausschnitts als Anregung in den unveränderten
256-Zellen-D-Graphen. Das Replay speist die frühen
Spikes mit erhaltener Reihenfolge und zeitlicher
Auflösung ein. Derselbe Controllergraph, derselbe Cue
und dasselbe Ausgangsmapping werden bei allen
Vergleichen beibehalten. Das gesamte Cortexsignal,
eine interne Kopplung der Gewebe und Handlungen mit
sensorischer Rückmeldung sind separate Prüfungen.

## Wiederholung

Aus `NERVA_Modell/research` ausführen.

```bash
export OPENBLAS_NUM_THREADS=1
cargo build --offline --locked --release --example link_learning -j 3
python3 -B -m capacity_context.study
```

Der Befehl überprüft alle 64 D-Verläufe anhand der
archivierten nativen Hashes und reproduziert alle
Probeauswertungen. Als Ursprung sind die SHA-Prüfsummen
der privaten vollständigen LR-0090-E/F-Ergebnisse
erfasst. In einer frischen Versuchskopie liest
`python3 -B -m capacity_context.study --collect ../../Messungen/LR-0090-E/confirm`
die Originalspuren erneut ein.
