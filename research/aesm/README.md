# LR-0077 · Zeitlernen bei lokaler Ressourcenknappheit
> **Archivstand vor LR-0079.** Die ursprünglichen Messdaten bleiben hier
> erhalten. Für die damalige Simulation mit Bewegung die
> [archivierten Revisionen](../stationary/README.md) verwenden.
> Auf dem aktuellen Arbeitsstand prüfen die folgenden Skripte die
> stationären Fälle und gegebenenfalls die neuen Geburtstabellen.

Wie verändern sich zeitlich selektive Antworten, wenn Neuronen neben
Gewichten auch Kontakte, Laufzeiten und räumliche Strukturen anpassen?
**Im untersuchten Bereich verfehlte der gemeinsame Umbau das Ziel.**
In den beiden Hauptserien blieben in keiner der je 18 Sitzungen zugleich
robuste Antworten für A und B erhalten. Bei festen Kontakten und
Laufzeiten mit aktiver STDP waren es acht und sechs Sitzungen.

[Bericht und Grenzen](REPORT.md) · [Hauptplan](PLAN.md) ·
[Zellwachstum und Quellen](DEVELOPMENT.md) · [Zusatzprüfung](RECALL.md) ·
[Ergebnistabellen](results/README.md)

Die [Folgeversuche](../aesm_paths/README.md) untersuchen neue Fernkontakte
mit paarweisen Eingriffen und die Erregbarkeit neuer Zellen bei
unterschiedlicher Stärke des Startkontakts.

## Reproduktion

Ab `NERVA_Modell/research` auf Linux mit benachbartem `NERVA`,
vorhandenem Cargo-Cache und Python mit NumPy wie bei LR-0074.
Die Kurzprüfung baut den Simulator, testet native Diagnosezweige,
berechnet aus den aufgezeichneten Zellmengen und Sitzungszahlen die
Identitätsschnitte, Ressourcenbilanzen und Intervalle und wiederholt
zehn native Aufträge. Die Vollprüfung legt ein neues Verzeichnis an.
Darin liegen sämtliche rohen Sitzungen und die neu berechneten Tabellen.

```bash
PYTHON=python3 bash aesm/verify.sh
PYTHON=python3 WORKERS=6 bash aesm/verify.sh --full /tmp/nerva-aesm-neu
```

Der [Rust-Versuch](../examples/aesm.rs) verwendet den nativen
`GraphBuilder`, `Simulation<PairStdp>` und `framework::aesm`.
Die [Startgeometrie](../examples/aesm/graph.rs) hat getrennte
Zufallsströme für Platzierung, lokale und entfernte Kontakte und
Laufzeiten. Die Rolle einer Zelle wird durch keine Gebietskennung
festgelegt. [Ablauf](study.py) und [Beobachter](analysis.py) sind
getrennt. Messwerte und Zielidentitäten kommen in keiner lokalen
Regel vor. Die [Kontrolle mit neu aufgebautem Gewebe](recall.py)
wiederholt das unveränderte Lernprogramm.

Der Debian-Teil spielt [archivierte RGB-Änderungen](../neural_scaling/results/bank.json.gz)
aus LR-0074 ab. Er benötigt keine laufende VM und liefert keine neuen
unabhängigen VM-Aufnahmen. Der lokale Rohdatenbestand liegt unter
`Messungen/Beobachtung/20261212/DebianEntwicklung/AESM-01`.
Der mathematische Bezug steht im Nachbarrepository
`NERVA_Math/research/investigations/LR-0077.md`.
