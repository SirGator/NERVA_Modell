# Native Replay-Schnittstelle

`nerva-debian-recall` liest pro Prozess genau einen JSON-Auftrag von stdin und schreibt ein JSON-Ergebnis nach stdout. Ein Start erzeugt einen neuen deterministischen Graphen. Der Auftrag akzeptiert einen `u64`-Netzseed, `learning` als booleschen Schalter sowie die Listen `episodes` und `probes`. Der Host kennt keine Tastenlabels. Die folgende Eingabe illustriert eine einzelne Erwerbs- und Probeepisode.

```json
{
  "seed": 91511,
  "learning": true,
  "episodes": [
    {"motor_ports": [0, 1, 2, 3, 4, 5, 6, 7], "pulses": [[1175, 342], [1248, 344]], "feedback_us": 25000}
  ],
  "probes": [
    {"motor_ports": [0, 1, 2, 3, 4, 5, 6, 7], "pulses": [], "feedback_us": 25000},
    {"motor_ports": [], "pulses": [[1175, 342], [1248, 344]], "feedback_us": 25000}
  ]
}
```

- `motor_ports` enthält streng sortierte, verschiedene Indizes 0–15. Der physische Pilot nutzt je acht Ports für quittierte Aktionen und eine leere Liste für Warten. Alle Motorimpulse liegen bei 22.000 µs, die Kopien bei 22.400 µs. Bei untrainiertem Graphen bleiben acht Kopiespikes zusammen unterschwellig. Für eine neue Aktion empfiehlt sich im Rahmen dieses Versuchs eine weitere passend definierte, vorab festgelegte Portgruppe. Die Kapazität für überlappende Gruppen blieb ungeprüft.
- `pulses` enthält strikt lexikografisch sortierte Paare `[Zeit_ab_Bildbeginn_in_µs, Adresse]`. Adressen sind 0–383 und Zeiten 0–3.000 µs. Alle Pulse haben 1,125 Modelleinheiten. Das verwendete Rezeptormodell unterdrückt Wiederholungen derselben Adresse im 200-µs-Refraktärfenster. Der physische Treiber validiert, dass seine Pulsfolgen vollständig wiedergegeben werden.
- `feedback_us` verschiebt den Bildbeginn relativ zum Episodenanfang und liegt zwischen 0 und 54.000 µs. Mit leerer Pulsliste bleibt der Sensor stumm. Jede Episode dauert 64.000 µs. Die native Simulation setzt ihre Zeit über alle Trainingsepisoden fort. Das Intervall zwischen Bildaufnahmen in der VM wird hier durch das explizite Replay-Intervall ersetzt.
- `interrupt_copy` ist optional und standardmäßig `false`. Nur im Probe-Fork erlaubt `true` den Eingriff in die Motor-zu-Kopie-Synapsen. Die Kopie verschiebt sich auf 42.400 µs. Den Zeitgrenzwert für korrekte frühe Ausgabe legt die jeweilige externe Auswertung fest.
- Der Auftrag ist ein Batch. Alle `episodes` verändern denselben nativen Zustand. Der Host wendet jede Probe vor und nach Erwerb auf einen jeweils separaten eingefrorenen Fork an. Der Host exportiert keine persistenten Checkpoints und verwendet das Vorbild nicht als zusätzlichen Kontextinput. Abweichende Textpositionen können sensorisch abweichende Effekte erzeugen, die ein einzelner bedingungsloser Motorhinweis nicht auseinanderhalten kann.

Das Ergebnis enthält `cells`, `contacts`, einen deterministischen `graph`-Inventarhash sowie die Raster `before`, `acquisition` und `after` in Auftragsreihenfolge. Jedes Raster enthält relative `[µs, Index]`-Spikes aus `motors`, `copy`, `receptors`, `features`, `predictor` und `output` sowie die Anzahl `changes` der beobachteten Gewichtsänderungen. Reizindizes bleiben in den Rezeptoren erhalten. Auf den drei tieferen Ebenen stehen `2 × Adresse` und `2 × Adresse + 1` für Erstimpuls und das native Koinzidenzereignis einer Wiederholung. Der Graph verwendet 2.720 Zellen und 14.992 Kontakte. Der deklarierte Seed verändert Positionen und anfängliche plastische Gewichte. Die behauptete externe Zuordnung einer Motorportgruppe zu einer quittierten Taste bleibt im Aufrufer.
