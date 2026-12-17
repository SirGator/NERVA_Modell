# LR-0090-H · Nativer Abruf realer Debian-Tasteneffekte

Nach chronologischem Erwerb riefen **24/24 gepaarte Fälle** aus der quittierten Motoraktivität die passenden zwei unterschiedlichen nativen Ausgabemuster ab. Das gelang im eingefrorenen Erwerb und vor Lernen in **0/24** Fällen. In der vertauschten Bedingung kehrten sich **24/24** Abrufsätze um. Alle Vergleichsarme hatten 2.720 Zellen und 14.992 Kontakte.

[Vorabplan](PLAN.md) · [Native Schnittstelle](PROTOCOL.md) · [Primärentscheidung](results/decision.json) · [Gepaarte Fälle](results/pairs.csv) · [Signalstufen](results/summary.csv) · [Archiv](results/observations.json.gz)

| Erwerbsarm | Vollständiger Abruf gemäß realer Zuordnung | Vollständiger Abruf gemäß vertauschter Zuordnung | Rezeptorimpulse je Erwerbsverlauf |
| --- | ---: | ---: | ---: |
| Chronologisch | 24/24 | 0/24 | 120 |
| Eingefroren | 0/24 | 0/24 | 120 |
| Zuordnung vertauscht | 0/24 | 24/24 | 120 |
| Identische Impulse 20 ms früher | 0/24 | 0/24 | 120 |
| Identische Impulse 20 ms später | 0/24 | 0/24 | 120 |
| Je Adresse nur der erste Impuls zur realen Zeit | 0/24 | 0/24 | 96 |

Ein kompletter Abruf reproduziert die **Zellmengen** beider sensorischer Referenzen. Beide Mengen müssen aktiv und verschieden sein. Direkte Rezeptorpulse bleiben in diesen Probe-Forks aus. Die Vorhersagezellen feuerten bei 22.850 µs, die getrennten Ausgabezellen bei 23.100 µs. Der erste reguläre Rezeptorimpuls wäre bei 26.129 µs angekommen. Warten blieb stumm. Eine Verschiebung der Kopie um 20 ms verschob auch die native Ausgabe um 20 ms und ließ das vorher festgelegte frühe Auswertefenster stumm. Die zeitversetzten **Erwerbsarme** änderten dagegen keine Gewichte und erzeugten auch nach dem Erwerb keinen Abruf. Der Graph erhielt im Experiment keine Tastenlabels oder Klassifikationswerte.

## Welche Information überlebte?

| Stufe | Sensorische Referenz A | Sensorische Referenz B | Abruf aus der Aktionskopie |
| --- | --- | --- | --- |
| Rezeptoren | 342 und 344 je einmal | 342 zweimal, 344 einmal | Stumm |
| Native Merkmalzellen | 684, 688 | 684, 685 und 688 | Stumm |
| Native Vorhersagezellen | 684, 688 | 684, 685 und 688 | Dieselbe Zellmenge für die jeweilige Taste |
| Native Ausgabezellen | 684, 688 | 684, 685 und 688 | Dieselbe Zellmenge für die jeweilige Taste |

Die zusätzliche Zelle 685 entstand durch Koinzidenz zweier Pulse mit 1,2 ms Abstand an Adresse 342. Die lokale Detektorschaltung ist über alle 384 Adressen identisch vorgegeben. Lernen verknüpfte die Aktionskopien mit diesen bereits trennbaren nativen Antworten. Die früheren, leicht unterschiedlichen Erstimpulszeiten blieben bei gleichem Impulsbudget in sensorischen Rastern unterscheidbar. Sie erzeugten aber sowohl in der nativen sensorischen Referenz als auch im Abruf dieselben Ausgabeträger. In der gleich dosierten Kontrolle feuerten pro Aktion zwei Ausgabezellen, bei beiden Aktionen dieselben. Die abgerufenen Zellmengen hatten außerdem synchrone Spikezeiten. Der Versuch zeigt einen Abruf des Effekts als Zellmuster, keine Rekonstruktion des ursprünglichen Bildes oder seiner exakten Zeitfolge.

Die [physischen Tripel](../../baby1_copy/paired_debian/README.md) verwenden sechs Debian-Ausgangslagen mit je drei unabhängig aufgenommenen Effekten. Die gewählte Differenzspur hatte in allen sechs Ausgangslagen dieselben A-, B- und Warten-Codes. Die gepaarten 24 Fälle zählen vier neuronale Starts pro Ausgangslage. Der Versuch prüft folglich die Wiederholbarkeit des nativen Mechanismus bei einem Paar sensorischer Codes. Generalisierung auf unterschiedliche Textpositionen, neue sichtbare Effekte und Auswahl eigener Handlungen erfordern eigene Versuche. Die 72 Reize pro Erwerbsverlauf sind physischer Sensorreplay. Die laufende VM und der trainierte Graph bildeten dabei keinen geschlossenen Kreis.

## Reproduktion

Im Verzeichnis `research`:

```sh
CARGO_TARGET_DIR="$PWD/target" cargo test --offline --locked --manifest-path action_effect/debian_recall/Cargo.toml
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/debian_recall/Cargo.toml
PYTHONPATH=. python3 action_effect/debian_recall/study.py verify
PYTHONPATH=. python3 action_effect/debian_recall/study.py replay
```

Der Reproduktionslauf verwendet ausschließlich die veröffentlichten Rezeptorimpulse samt Prüfsummen. Eine neue VM oder private Bildschirmdaten sind dafür nicht erforderlich.
