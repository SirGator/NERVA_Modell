# Leser, Belegprüfung und Gegenproben wiederholen

Stand des ersten Versuchs mit CPython 3.12.16 auf Linux, CPU,
Rust 1.100.1, NERVA `73c3e57`, Modellbibliothek `fd28c80` und dem
Quelltext dieses Forschungsbeispiels. Das Beispiel ist zusammen mit
den zugehörigen lokalen Änderungen zu verwenden. Die Revisionen
der beiden Bibliotheken allein enthalten den Versuch nicht.
Alle Befehle ab `NERVA_Modell/research` in Bash ausführen. Die
Arbeitsverzeichnisse liegen außerhalb der Repositories.

## Umgebung

```bash
set -euo pipefail
umask 077
mkdir -p ../../Messungen/Lernspeicher
work="$(mktemp -d "$PWD/../../Messungen/Lernspeicher/Lesen-XXXXXXXX")"
export CARGO_TARGET_DIR="$work/target"
cargo build --locked --release --example fast_memory -j 2
cargo test --locked --release --example fast_memory -j 2
export PASSAGE_BINARY="$CARGO_TARGET_DIR/release/examples/fast_memory"
uv venv --python 3.12 "$work/venv"
export PASSAGE_PYTHON="$work/venv/bin/python"
uv pip install --python "$PASSAGE_PYTHON" -r passage_memory/requirements.txt
uv pip install --python "$PASSAGE_PYTHON" --index https://download.pytorch.org/whl/cpu torch==2.10.0+cpu
"$PASSAGE_PYTHON" -B -m unittest passage_memory.test_corpus passage_memory.checks
```

## Eingaben und Nachweise

[`sources.py`](sources.py) enthält unveränderliche Revisionen und prüft
die Dateien mit SHA-256. Der Download benötigt `curl`. Bei vorhandenen
Quellen ist auch eine Offline-Prüfung mit `--check-only` möglich.
Die drei Eingaben stammen von den folgenden Anbietern.

* [GermanQuAD von deepset](https://huggingface.co/datasets/deepset/germanquad/tree/a2f3a59f0be843fc305d0417d7292ef0b1a66884/plain_text),
  [Möller et al.](https://aclanthology.org/2021.mrqa-1.4/), deutsche
  Wikipedia-Passagen und Fragen. Annotationen unter CC BY 4.0.
  Es wird eine eigene Aufteilung der Trainingsdaten gebildet.
* [Integreat QA, Digitalfabrik](https://huggingface.co/datasets/digitalfabrik/integreat-qa/tree/40eda6ebbbcc3fe344b5bc0c38ce03b1e895109b),
  [Kleinle, Prange und Friedrich](https://aclanthology.org/2024.konvens-main.25/),
  CC BY 4.0. Nur die deutschsprachigen Fälle werden verwendet.
  Die binäre Zielgröße und die fünf Gruppen werden daraus abgeleitet.
* [paraphrase-multilingual-MiniLM-L12-v2](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/tree/e8f8c211226b894fcb81acc59f3b34ba3efd5f42).
  Die quantisierte ONNX-Variante und ihr Tokenizer werden unverändert
  für getrennte Wortdarstellungen eingesetzt.

Die Rohtexte, Gewichtedateien, Einzelantworten und Zwischenspeicher
bleiben lokal. Der vollständige Lauf benötigt mehrere Gigabyte.

```bash
"$PASSAGE_PYTHON" -B -m passage_memory.sources "$work/data"
nice -n 12 passage_memory/run.sh "$work/data" "$work/result"
export PASSAGE_WEIGHTS="$work/result"
export PASSAGE_REPRESENTATION="$work/data/representation"
passage_memory/demo.sh
passage_memory/demo.sh --eigen
```

[`run.sh`](run.sh) ruft die einzelnen Schritte in der Reihenfolge
der Abhängigkeiten auf. Die Ergebnisse stehen unter `reader/report.json`,
`gate/report.json` und `locations/report.json`. Das Programm bricht
bei einem bestehenden Ziel ab. Bei abweichenden CPU-Kernen oder
Bibliotheksversionen können sich Rundungen und damit Lernpfade ändern.
Für die Prüfung einer neuen nativen Implementierung mit vorhandenen
Signalen genügt der folgende Aufruf.

```bash
"$PASSAGE_PYTHON" -B -m passage_memory.replay "$PASSAGE_BINARY" \
  "$work/data" "$work/result/reader" "$work/result/gate"
```

## Optionaler lokaler Modellvergleich

Die [Stichprobe](COMPARISON.md) benötigt eine vorhandene lokale
Ollama-Installation mit dem Modell `qwen2.5-coder:7b`. Im Erstversuch
lief Ollama 0.40.21 mit dem Digest
`dae161e27b0e90dd1856c8bb3209201fd6736d8eb66298e75ed87571486f4364`.
Die Manifest- und Schichtprüfungen laufen vor der ersten Frage. Ein
eigener CPU-Prozess verwendet einen freien lokalen Port und deaktiviert
Cloudzugriff. Er wird beim Verlassen des Aufrufs beendet. Gespeicherte
Antworten können mit unveränderten Optionen und Modellgewichten nach
einer Unterbrechung weiterverwendet werden.

```bash
mkdir "$work/reference"
"$PASSAGE_PYTHON" -B -m passage_memory.reference "$work/data" "$work/reference"
"$PASSAGE_PYTHON" -B -m passage_memory.compare_reference "$work/data" \
  "$work/result/reader" "$work/reference" "$work/comparison.json"
```

Für den Erstversuch liegen die lokalen Prüfsummen in den Messordnern,
die in der Agentenabstimmung unter Lernspeicher aufgeführt sind.
