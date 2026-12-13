# LR-0066 · Zahlen aus Texten

Der experimentelle Leser arbeitet auf englischen Absätzen.
Zwei eingefrorene Textleser schlagen Stellen vor. Außerdem erzeugt
[die Kandidatensuche](candidates.py) die im Text vorhandenen Zahlen,
Anzahlen, Gruppensummen, Paarsummen, absolute Differenzen, Ergänzungen
zu 100 und die Konstanten 0 bis 10. Das [native Programm](../examples/fast_memory/quantity.rs)
bewertet ganze Wege anhand der Frage und der beteiligten Stellen.
Beim Unterricht konkurriert ein zur Endantwort passender Weg mit der
besten falschen Antwort. Die Kontrolle bindet den ersten passenden
Weg. Die zusätzliche Auslese für kurze Textaufgaben ist optional.

[Ergebnisse und Grenzen](RESULTS.md) · [Plan](PLAN.md) ·
[Zahlenpaare](PROBE.md) · [Zusatz](EXTENSION.md)

## Ausprobieren

Mit vorbereiteten Gewichten aus dem nächsten Abschnitt im Ordner
`NERVA_Modell/research` ausführen. Die Antwort enthält Quellenzweig,
Weg und die beteiligten Textstellen. Sie ist ungeprüft.

```bash
"$PYTHON" -B -m quantity_memory.ask \
  "The library in Bristol received 172 books. The library in York received 458 books." \
  "How many books were received in Bristol and York combined?" \
  "How many books were received in Bristol?"
```

Dieser Stand liefert zuerst 630 und dann fälschlich 286. Das zweite
Beispiel zeigt den Verlust einer einfachen Leseleistung. Das Verfahren
sollte keine Entscheidungen über reale Zahlen treffen.

## Vollständiger Versuch

Voraussetzung ist der [bisherige Leser](../revision_memory/REPRODUCE.md)
einschließlich `NERVA_REVISION` mit dessen `SHA256SUMS`. Die Shell
verwendet die dort gesetzten absoluten Pfade und einen neuen Unterordner.
Python 3.12.16 mit NumPy 2.5.5 und SciPy 1.18.1. Die Skripte prüfen
die verwendeten Quelldateien und Zwischenergebnisse per SHA-256.
Die Hauptreihe wurde mit frischen Gewichten zweimal gerechnet.
24 Dateien der beiden Durchgänge waren bytegleich.

```bash
set -euo pipefail
export PYTHONPATH="$PWD" PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2
cargo build --locked --release --example fast_memory
export NERVA_LAB="${CARGO_TARGET_DIR:-$PWD/target}/release/examples/fast_memory"
q=$(mktemp -d)
mkdir "$q/raw"
curl -fsSL 'https://s3-us-west-2.amazonaws.com/allennlp/datasets/drop/drop_dataset.zip' -o "$q/raw/drop.zip"
curl -fsSL 'https://raw.githubusercontent.com/allenai/contrast-sets/main/DROP/drop_contrast_sets_test.json' -o "$q/raw/contrast.json"
curl -fsSL 'https://raw.githubusercontent.com/allenai/allennlp-models/main/allennlp_models/rc/tools/drop.py' -o "$q/raw/external.py"
export PYTHON
"$PYTHON" -B -m unittest quantity_memory.test_quantity
FOLD_WORKERS=3 bash quantity_memory/propose.sh "$NERVA_REVISION" "$q/raw" "$q/proposals"
bash quantity_memory/fit.sh "$q/proposals" "$q/study"
bash quantity_memory/score.sh "$q/raw" "$q/proposals" "$q/study" "$q/judge"
export NERVA_READER="$q/proposals" NERVA_QUANTITIES="$q/study"
mkdir "$q/pairs"
"$PYTHON" -B -m quantity_memory.probe apply "$NERVA_LAB" "$NERVA_REVISION" "$NERVA_READER/spans" "$NERVA_QUANTITIES/net" "$q/pairs"
```

Die beiden vollständigen Hauptbewertungen benötigen kein Sprachmodell.
Für den folgenden Stichprobenvergleich muss die in
[der Referenz](../revision_memory/reference.py) geprüfte lokale
Qwen2.5-Coder-7B-Fassung verfügbar sein. Keine entfernte Modellanfrage.

```bash
models="$HOME/.ollama/models"
mkdir "$q"/{ref,other,control,sv,svref,extra,comparison,export}
"$PYTHON" -B -m quantity_memory.reference "$q/proposals/data" "$models" "$q/ref"
"$PYTHON" -B -m quantity_memory.assess controls "$q/raw" "$q/proposals/data" "$q/judge" "$q/ref" "$q/control"
"$PYTHON" -B -m quantity_memory.probe external "$models" "$q/other"
"$PYTHON" -B -m quantity_memory.probe measure "$q/pairs" "$q/other"
curl -fsSL 'https://raw.githubusercontent.com/arkilpatel/SVAMP/main/SVAMP.json' -o "$q/sv/SVAMP.json"
curl -fsSL 'https://raw.githubusercontent.com/arkilpatel/SVAMP/main/data/mawps-asdiv-a_svamp/train.csv' -o "$q/sv/train.csv"
"$PYTHON" -B -m quantity_memory.school "$q/sv" "$models" "$q/svref"
"$PYTHON" -B -m quantity_memory.arithmetic "$NERVA_LAB" "$q/sv" "$q/proposals/data" "$q/extra"
"$PYTHON" -B -m quantity_memory.extension "$NERVA_LAB" "$NERVA_REVISION" "$q/proposals" "$q/study" "$q/extra" "$q/sv" "$q/raw" "$q/svref" "$q/pairs" "$q/judge" "$q/comparison"
"$PYTHON" -B -m quantity_memory.audit "$q/judge" "$q/pairs" "$q/export"
(
  cd ../../NERVA_Math
  lake build Research
  lake env lean -DwarningAsError=true --run research/validation/ReplayQuantityMemory.lean "$q/export"/{dev,contrast,quantity}.txt
)
```

Über `--arithmetic "$q/extra"` lässt sich der Zusatzleser im
Frageprogramm aktivieren. Er berücksichtigt bis zu sechs Ziffernausdrücke.
Die fest vorgegebenen Berechnungen umfassen auch Produkt, Quotient,
Rest und Dreierausdrücke. Wechsel und Verluste auf älteren Aufgaben
stehen in `comparison/combined.json`. Die Lean-Nachrechnung bezieht
sich auf die ursprüngliche Auswahl und die unveränderten Zahlenpaare.
