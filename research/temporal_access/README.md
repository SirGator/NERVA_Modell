# LR-0075 · Zeitliche Verarbeitung und Erwerb

Längerer Vorlauf allein öffnet im rekurrenten 512-Zellen-Gewebe keinen
Zugang zu den 64 Eingangsstellen. Die Kopie verändert dennoch, welche
Zellen beim späteren Bild feuern. Diese Wirkung tritt auch ohne Lernen auf.

Im gesonderten Vier-Zellen-Versuch lernt die lokale Paarregel dagegen
zwei Antworten nacheinander. Beide sind über die Identität der aktiven
Ausgangszelle im gesamten Fenster erkennbar. Unterschiedliche
Leitungsverzögerungen und ein gemeinsamer, zeitlich passender
Zusatzpuls beim Lernen sind hier vorgegeben.
Das reduzierte Modell trifft bei frischen Endgewichten **128 von 128
Prognosen**. In 22 Fällen werden beide Richtungen korrekt getrennt, in
106 Fällen sagt das Modell den Ausfall voraus.

[Bericht und Grenzen](REPORT.md) · [E09b](PLAN.md) ·
[E09c](PAIRING.md) · [E09d](TRANSFER.md) ·
[Tabellen und Einheiten](results/README.md)

## Wiederholen

Ab `NERVA_Modell/research`, gemeinsam mit den Nachbarrepositories
`NERVA` und `NERVA_Math` im selben Stammverzeichnis. Benötigt werden
das vorhandene Cargo-Paketarchiv, Linux, Bash und die Python-Umgebung
von LR-0074 mit NumPy. Die Kurzprüfung baut die nativen Programme,
testet Zeit- und Identitätsgrenzen, berechnet aus den Sitzungstabellen
die Unsicherheitsintervalle und wiederholt einzelne Sitzungen.

```bash
PYTHON=python3 bash temporal_access/verify.sh
PYTHON=python3 WORKERS=6 bash temporal_access/verify.sh --full /tmp/nerva-lr0075-neu
```

Der zweite Befehl erzeugt alle Daten in einem neuen Verzeichnis. Ein
bestehendes Ziel wird abgewiesen. Die Kontrolle vergleicht SHA-256 der
Versuchsaufträge und der vollständigen nativen Antworten. Laufzeiten,
Speicherbedarf und Build-Hash werden gesondert protokolliert. Keine
VM, OCR oder Onlinequelle wird für diese synthetischen Kontrollen benötigt.

## Aufbau

* [E09b](../examples/neural_scaling/temporal_access.rs) nutzt dieselbe
  Graphfamilie, retinale Projektion, Kalibrierung und lokalen Regeln wie
  [LR-0074](../neural_scaling/README.md). Der neue Auftrag `temporal`
  variiert die Zeitpunkte und erlaubt gekoppelte Eingriffe. Der alte
  Auftrag `run` behält seine festen Zeitfenster.
* [E09c und E09d](../examples/temporal_pairing.rs) nutzen
  `GraphBuilder`, `Simulation<PairStdp>` und native Diagnosekopien.
  Die Rust-Schnittstelle erhält physische Pulse, Kontaktwerte und
  Zeitpunkte. Zielidentitäten und Auswertung bleiben im Messprogramm.
* [Versuchssteuerung](study.py), [Auswertung](analysis.py),
  [Koinzidenzkontrolle](pairing.py), [Verlaufsanalyse](trajectory.py)
  und [Vorhersageprüfung](transfer.py) verändern keine neuronale Regel.
  Der lokale Rohdatenbestand liegt unter
  `Messungen/Beobachtung/20261212/DebianEntwicklung/Temporal-01`.
  Die kompakten Tabellen und Laufmanifeste liegen unter [results](results/README.md).
* Mathematische Annahmen und Gegenbeispiele sind im Nachbarrepository
  unter `NERVA_Math/research/investigations/LR-0075.md` dokumentiert.
  Der Übergang vom reduzierten Modell zu den nativen Messungen ist
  eine empirische Prüfung.
