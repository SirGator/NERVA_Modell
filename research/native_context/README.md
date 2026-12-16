# Nativer kontextabhängiger Abruf · Daten und Wiederholung

[Versuchsbericht LR-0090-D](../LR-0090-D.md) · [Vorabplan](PLAN.md)

Aus `NERVA_Modell/research` ausführen.

```bash
bash native_context/verify.sh
```

Der [unveränderte Rust-Host](../examples/link_learning.rs)
verarbeitet die Pulse ohne Kontextkennung. Die feste
Gruppe in `schedule.py` dient der physischen Reizbelegung
und der Messung. `study.py` liefert die Werte je Sitzung
und prüft die gekreuzten Stichproben.

| Datei | Inhalt |
| --- | --- |
| [pilot.csv](results/pilot.csv) | Explorative Wahl auf getrennten Netz- und Reizstarts |
| [observations.json.gz](results/observations.json.gz) | Versuchspulse über deren Hash, Budget, Laufzeit, native Prüfsumme und Ergebnis jeder Probe |
| [summary.csv](results/summary.csv) | Zählungen der vollständig erfolgreichen Sitzungen, Enthaltungen und Fehler |
| [gates.csv](results/gates.csv) | Gepaarte Effekte und Auswertung der vorab festgelegten Anforderungen |

`joint`, `partial` und `early_context` zählen Sitzungen mit der
richtigen Antwort auf beide Kontexte. `context_only`,
`cue_only` und `empty` zählen Sitzungen ohne eindeutige
Ausgabe der isolierten Reize. `abstain` zählt einzelne
Entscheidungen unter Mindestaktivität oder mit zu kleiner
Differenz. `output_silent` bezeichnet einzelne Proben ohne
Spikes in beiden Folgegruppen. Bei beiden Zählungen gilt
die Zahl der Proben als Nenner, also 48 je Zeile der Tabelle.

## Rohdaten neu rechnen

```bash
export OPENBLAS_NUM_THREADS=1
python3 -B -m native_context.study replay
pilot_copy=$(mktemp)
python3 -B -m native_context.pilot --out "$pilot_copy"
cmp "$pilot_copy" native_context/results/pilot.csv
```

Die Wiederholung prüft in allen 192 Haupthistorien die
vollständigen nativen Ausgabeprüfsummen, die Eingangspulse
und die abgeleiteten Probeausgaben. Die Kostenmessung
erfasst den jeweiligen Host und kann zwischen Läufen variieren.
