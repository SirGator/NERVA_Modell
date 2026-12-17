# LR-0090-G · Native Koinzidenz und kontextabhängige Ausgaben

[Vorabplan](PLAN.md) · [Festgelegte Auswahl](results/selection.json) ·
[Auswahlserie](results/screen/) · [Bestätigungsserie](results/confirm/)

Der Versuch nutzt die veröffentlichten Cortexspikes
der [LR-0090-F-Laufzeitdiagnose](../cortex_timing/PLAN.md).
Der bisherige [Anschluss an den dichten D-Graphen](../subsite_context/README.md)
erzielte in acht Paaren keinen beidseitigen Abruf.
In dieser Studie empfangen kurze lokale Relais
dieselben visuellen Spikefolgen. Die Ausgabe integriert
anschließend den Relaiszufluss und die gemeinsame Cue.

## Was die Architektur festlegt

Die 96 Kontextports, 120 Relaiszellen, acht Cue-Zellen
und 32 Ausgabezellen sind über 6.016 native
Synapsen verbunden. Die Zuordnung der Eingangsports,
Relaiskontakte und physischen Folgen bleibt innerhalb
eines Netz- und Reizpaars gleich. Die beiden wesentlichen
Vergleiche variieren die Relais-Membranzeitkonstante
und die Leitungslaufzeiten der 16 eingehenden
Relaiskontakte. Beide Laufzeitprofile haben pro
Relais denselben Mittelwert von 900 µs.

Der Zugriff auf beide Quellen ist eine gezielte
Eigenschaft der Schaltung. Die lokale Konkurrenz
begrenzt die Summe der erregenden Relaisgewichte
je Ausgangszelle auf 0,95. Die Cue-Kontakte
liefern höchstens weitere 0,60. Im frühen
Replayfenster kann ein Relais wegen seiner
Refraktärzeit höchstens einmal feuern. Damit
bleibt jede Quelle allein unterhalb der
Ausgabeschwelle von 1,0. Der Graph erhält
weder Kontextlabels noch Angaben, welche
Ausgabe im Test richtig wäre. Die beiden physischen
Folgegruppen werden nur während der Exposition
dargeboten. Ihr Zusammenhang mit dem Relaiscode
wird durch Pair-STDP gelernt.

## Abruf auf den zurückgehaltenen Starts

Die vorab festgelegte Auswahl bevorzugte 120 µs Membran-
Zeitkonstante mit gestaffelten Laufzeiten. Diese Variante
erreichte im Pilot 1/8 und in der Bestätigung **2/16**
strenge Konjunktionen mit Subort-Cortexspuren. Frozen,
flache Laufzeiten bei gleichem Zeitmaß und die ursprünglichen
Cortexspuren lieferten je 0/16. Die gepaarten Unterschiede
betrugen jeweils **+12,5 Prozentpunkte**, mit 95-%-Intervall
von 0 bis 50. Beide richtigen Sitzungen lagen im selben
der vier Netzstarts. Die vorab verlangten 8/16 und
eine positive Intervalluntergrenze blieben unerreicht.

| Cortexspuren | Relais | D-Lernen | Richtige Einzelantworten | Doppelabruf mit strenger Konjunktion |
| --- | --- | --- | ---: | ---: |
| Subortlaufzeiten | 120 µs, gestaffelt | Aktiv | 11/32 | **2/16** |
| Subortlaufzeiten | 120 µs, gestaffelt | Gefroren | 0/32 | 0/16 |
| Subortlaufzeiten | 120 µs, gleich | Aktiv | 0/32 | 0/16 |
| Ursprüngliche Laufzeiten | 120 µs, gestaffelt | Aktiv | 1/32 | 0/16 |

In allen 1.024 isolierten Kontext-, Cue- und
Leerproben der Bestätigung blieben die Ausgänge vollständig
stumm. Das gleiche Kontextreplay für beide Ausgabewünsche
erzeugte durchgehend 0/16 korrekte Doppelabrufe. Bei der
gewählten Regel waren 12 von 32 gemeinsamen Proben stumm.
In neun Proben feuerten alle 16 Zellen in beiden
Ausgabegruppen. Die übrigen elf Proben wählten die richtige
Gruppe. Die Fälle ohne Entscheidung lagen somit bei
fehlender Ausgabe oder vollständiger Mitaktivierung.

Mit Subort-Cortexspuren und 120 µs unterschieden
sich unter beiden Laufzeitprofilen bei 14/16 Paaren
die Relais-Codes einschließlich ihrer aktiven Trägermengen.
Über 32 Proben erzeugten gestaffelte Laufzeiten 452
Relais-Spikes, davon fünf vollständig leere Verläufe.
Gleiche Laufzeiten erzeugten 1.358 Spikes, davon vier
leere Verläufe. Diese Zahlen wurden bei denselben
408 physischen Cortexpulsen erhoben. Die Unterscheidbarkeit blieb damit oft im
Relais erhalten. Die gelernten Ausgaben nutzten
die Unterschiede in wenigen Fällen.

Das architektonisch begrenzte Zusammenspiel von
isoliertem Kontext und Cue ist damit funktionsfähig.
Die schwache Reproduzierbarkeit der Auswahl bleibt
das Hindernis für eine motorische Verwendung.
Visuelle Familien, Budgetparameter und Gewebeaufbau
sind in diesem Experiment fest. Die Architektur
enthält eine vereinfachte vorgegebene Trennung
in Relais, Cue und Ausgabe. Ihre Entstehung im Gewebe und die Anwendung in einer
geschlossenen Umgebung bleiben getrennte Fragen.

## Reproduktion

Aus `NERVA_Modell/research` ausführen.

```bash
export OPENBLAS_NUM_THREADS=1
cargo test --locked --offline --example timed_conjunction -j 3
cargo build --locked --offline --release --example timed_conjunction -j 3
python3 -B -m timed_conjunction.study verify screen
python3 -B -m timed_conjunction.study verify confirm
python3 -B -m timed_conjunction.study replay screen
python3 -B -m timed_conjunction.study replay confirm
```

Die Archive dokumentieren die genauen visuellen
Spikes, die aufgebauten Graphen und die native
Ausgabeprüfsumme jeder Historie. Aus ihnen werden
Ergebnistabellen und gepaarte Effekte berechnet.
