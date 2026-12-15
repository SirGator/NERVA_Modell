# NSCRD · Neuronale Dimensionierung und regionale Abhängigkeiten

**LR-0074 · Arbeitsfassung 0.1 vom 15.12.2026**

Für einen eng bestimmten synthetischen Versuch blieb in der zeitlichen
Abfolge der Entladungen viel Information lesbar. Zwei neue Serien
bestätigen diesen Effekt bei derselben Auslesedauer. Auch eingefrorene
Netze zeigen ihn. Die Größenprognose verfehlte den vorab bestimmten
Fehlerbereich. Keine der 218 ausgewerteten Bedingungen genügte allen
Anforderungen einschließlich Gedächtnis.

![Treffer, Stille und Sättigung bei drei Eingangsgraden und vier Zellzahlen sowie gepaarte Zeitvorteile](results/capacity.png)

[Bericht](REPORT.md) · [Daten und Einheiten](schemas/README.md) ·
[Negativbefunde](results/negative_results.md) · [Abhängigkeiten](DEPENDENCIES.md) ·
[Plan](PLAN.md) · [Folgeversuch](prereg/next.md)

## Umsetzung

[Native Simulation](../examples/neural_scaling.rs),
[Reizgenerator](../examples/neural_scaling/source.rs) und
[Messungen und Eingriffe](../examples/neural_scaling/measure.rs) verwenden
NERVAs CPU-Laufzeit. Der Organismus sieht Ströme und Zeit. Das Python-Labor
plant Reize und Eingriffe, archiviert und bewertet nach Ende des Prozesses.
Die fünf Ortsgewichte gehen nur in die Bilanz ein. Die alte Verdichtung
läuft als Kontrollarm. Es gibt keine OCR, Klassenziele im neuronalen
Update, globale Verlustfunktion im Lernpfad oder gelernte externe Auslese.

Die mathematische Untersuchung liegt im Nachbarrepository
`NERVA_Math/research/investigations/LR-0074.md`, der gemeinsame Lean-Import
in `research/lean/Research/Scaling.lean`. Die Ergänzungen am Kern
sind in `NERVA/docs/retinal-field.md` beschrieben.

## Reproduktion unter Linux

Ausführung in `NERVA_Modell/research`. Drei benachbarte Git-Arbeitskopien,
Rust einschließlich der lokal verfügbaren gesperrten Cargo-Abhängigkeiten,
Python mit NumPy und den vorhandenen Debian-Laborpaketen werden benötigt.
Die Messung verwendete Python 3.14 und NumPy 2.5.5. Matplotlib wird
nur für die Abbildung benötigt. Bei Bedarf `PYTHON` auf den Interpreter
der Laborumgebung setzen.

```bash
export PYTHON="${PYTHON:-python3}" OPENBLAS_NUM_THREADS=1
bash neural_scaling/verify.sh
WORKERS=8 bash neural_scaling/verify.sh --full "$PWD/results/nscrd-replay-01"
```

Der kurze Test prüft die Datentabellen, das Design, den Fit, die
Checkpoint-Fortsetzungen und die Rust-Kleinstmodelle. Die vollständige
Version benötigt einen **neuen** Ausgabeordner. Sie entpackt die beiden
alten Quellbäume mit `git archive`, prüft auch den Lean-Berichtsstand,
reproduziert die 13 Referenztabellen und vergleicht alle 4.068 nativen
Ausgaben mit den archivierten Prüfsummen und den vollständigen
Zustandsfingerabdrücken des zweiten Durchgangs. CPU-Zeit, RAM und
Wandzeit bleiben pro Durchführung separat. Kein laufender Gast nötig.

Zum eigenständigen Neuerzeugen der Tabellen und des Fits in der
ursprünglichen Versuchsreihenfolge dient folgender Ablauf. Er ist eine
Alternative zum obigen Komplett-Replay. Die vorliegende Validierung ist
bereits geöffnet. Eine erneute Rechnung mit denselben Bildern ist eine
Reproduktion.

```bash
export PYTHON="${PYTHON:-python3}" OPENBLAS_NUM_THREADS=1 WORKERS=8
d="$PWD/results/nscrd-new-01"
bank="$PWD/neural_scaling/results/bank.json.gz"
bash neural_scaling/reference.sh "$d"
cargo build --offline --locked --release --example neural_scaling --example sensory_field --jobs 4
"$PYTHON" -m neural_scaling.run_small "$d" --workers "$WORKERS"
"$PYTHON" -m neural_scaling.metrics "$d/pilot"
"$PYTHON" -m neural_scaling.run_screening "$d" --workers "$WORKERS"
"$PYTHON" -m neural_scaling.fit_models "$d"
"$PYTHON" -m neural_scaling.run_confirm "$d" --workers "$WORKERS"
"$PYTHON" -m neural_scaling.run_regions "$d" --workers "$WORKERS"
"$PYTHON" -m neural_scaling.run_regions "$d" --workers "$WORKERS" --bank "$bank"
"$PYTHON" -m neural_scaling.diagnose "$d" "$bank" --workers "$WORKERS"
"$PYTHON" -m neural_scaling.archive "$d" "$d/tables"
```

Der zweite Lauf im Voll-Replay speichert zusätzlich die Eingriffszeitpunkte,
Zustandsfingerabdrücke und Verteilungen. Für die portable Fassung dient
`python3 -m neural_scaling.archive --audit LAUF/audit AUSGABE`.
Die Abbildung wird mit `python3 -m neural_scaling.plot` aus den
veröffentlichten Tabellen erzeugt.

### Frische Aufnahme oder Dateireplay

Das [Debian-Labor](../generalization/debian.py) benötigt einen eigenen
laufenden Offline-Zweig `generalisation-*` des Zustands
`beobachtung-h277-ready`. Der dauerhafte Lerngast bleibt unangetastet.
Die Aufnahme lädt mehrere Male den Labor-Snapshot. Die Routine lehnt
einen Zweig mit fortgesetztem NERVA-Zustand ab.

```bash
"$PYTHON" -m neural_scaling.debian "$d/guest" --capture "$GUEST_BRANCH"
"$PYTHON" -m neural_scaling.debian "$d/guest"
```

Die zweite Zeile benötigt nur die lokal gespeicherten vollständigen
Aufnahmen. Sie kontrolliert die Journale und kodiert die Bildpaare neu.
Für ein Dateireplay genügt die archivierte Bank, die alle Änderungen
vor beiden Projektionen enthält. Messreihen mit einer neuen Bank in
einem eigenen Laufordner ablegen. Die im Bericht genannte E10-Serie ist
die erste Auswertung der vier neuen Aufnahmen. Die Breitenkontrolle
verwendet exakt dieselbe Bank.

### Lean

```bash
cd ../../NERVA_Math
bash check.sh
```
