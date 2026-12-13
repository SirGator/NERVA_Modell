# Wiederholung des Seitenversuchs

Die Versuchsdaten, Modellzustände, Bilder und Antworten bleiben in
privaten Arbeitsverzeichnissen außerhalb der drei Repositories.
Die lokale Verknüpfung `Messungen/Lernspeicher/sehen.sh` im
gemeinsamen Projektverzeichnis startet bereits den gespeicherten
Hauptleser. Für eine neue Messung sind die folgenden Schritte gedacht.

## Voraussetzungen

Ausgangspunkt ist die [Einrichtung der zwei Fragenleser](../context_memory/REPRODUCE.md)
einschließlich `context_memory/short.sh`. Verwendet werden die dortigen
Verzeichnisse `work`, `main`, `short` und Binärpfade. Für das reine
Zeichentraining genügen dessen Python-Umgebung, die beiden
GermanQuAD-Parquet-Dateien und der Code dieses Forschungsbereichs.
Der gemessene Rust-Bau verwendete NERVA `73c3e57`, NERVA_Modell
`4f98aae` und die zusätzliche [Beispieldatei](../examples/visual_read.rs).
Die eingefrorenen Fragenleser sind unverändert aus dem vorigen Versuch.

Verwendet wurden Linux, CPU, Python 3.12.16, Torch 2.10.0+cpu,
NumPy 2.5.5, Pillow 12.1.1 mit RAQM, RapidFuzz 3.14.3 und die
[in der Prüfliste](fonts.sha256) festgelegten Schriftdateien unter
`/usr/share/fonts`. Für die Kontrollabschrift braucht man
Tesseract 5.5.5 und [deu.traineddata aus tessdata_fast 4.1.0](https://github.com/tesseract-ocr/tessdata_fast/tree/4.1.0).
[reference.py](reference.py) prüft den SHA-256-Wert. Für eigene
PDFs ist `pdftoppm` aus Poppler erforderlich. Die Befehle beginnen
in `NERVA_Modell/research` in Bash mit absoluten Pfaden.

```bash
set -euo pipefail
umask 077
export VISUAL_DATA="$work/data"
export VISUAL_WORK="$(mktemp -d "$work/sehen-XXXXXXXX")"
export VISUAL_DEPS="$VISUAL_WORK/deps"
export VISUAL_READER="$VISUAL_WORK/leser"
export VISUAL_TESSDATA="$VISUAL_WORK/tessdata"
export VISUAL_BINARY="$CARGO_TARGET_DIR/release/examples/visual_read"
mkdir "$VISUAL_READER" "$VISUAL_TESSDATA"
uv pip install --python "$PASSAGE_PYTHON" --no-deps --only-binary=:all: \
    --target "$VISUAL_DEPS" Pillow==12.1.1 rapidfuzz==3.14.3
curl --fail --location https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/4.1.0/deu.traineddata \
    --output "$VISUAL_TESSDATA/deu.traineddata"
cargo test --locked --release --example visual_read -j 2
cargo build --locked --release --example visual_read -j 2
cp "$PASSAGE_BINARY" "$CONTEXT_BINARY" "$DOCUMENT_POLICY" "$short/style/decision.json" "$VISUAL_READER/"
cp -r "$PASSAGE_WEIGHTS/semantic" "$main/learned" "$VISUAL_READER/"
PYTHONPATH="$VISUAL_DEPS" "$PASSAGE_PYTHON" -B -m unittest -v visual_reader.test_visual
```

Der gespeicherte Fragenleser benutzt `join-2-15` als Standard.
`policy.json` liegt im Suchversuch unter `dev`. Der Encoder und
Tokenizer liegen unter `$VISUAL_DATA/representation`. Wird bereits
ein eigener Ordner mit den Fragegewichten verwendet, muss er
`fast_memory`, `context_read`, `semantic`, `learned`, `decision.json`
und `policy.json` enthalten.

## Vom Raster zur Ausgabe

```bash
nice -n 13 visual_reader/run.sh lernen
export VISUAL_MODEL="$VISUAL_WORK/lernen"
export VISUAL_PROJECTION="$VISUAL_MODEL/projection.json"
export PASSAGE_REPRESENTATION="$VISUAL_DATA/representation"
visual_reader/demo.sh --json
nice -n 13 visual_reader/run.sh seiten
nice -n 13 visual_reader/run.sh fragen
```

Jede Stufe legt ein neues Verzeichnis an. Bei einer Wiederholung
ein frisches Ziel verwenden. Die Hauptmessung verteilte die langen
Abschriften und Antwortläufe auf getrennte Prozesse. Das Skript
berechnet dieselben Bedingungen nacheinander. Es kann deshalb
erheblich länger laufen. Der Trainingslauf braucht 32 Blöcke
mit je 2 048 Zeilen und einen Entwicklungsblock. `train.py` setzt
den Startwert 10103, acht Epochen, Stapelgröße 64, AdamW und fünf
CPU-Threads. Der kleinste Editierabstand auf Entwicklungszeilen
entscheidet, bei Gleichstand die frühere Epoche. Die Dateinamen
0, 4 und 11 beziehen sich auf die nullbasierten Zeilen der Schriftliste.
Die Prüfung der ganzzahligen Ausgabe erfolgt für alle drei
unveränderten Abschriften.

## Optionale Zusatzmessungen vor der Auswertung

```bash
nice -n 13 visual_reader/run.sh kanaele
```

`kanaele` trainiert die [beiden Kontrollen](CHANNELS.md) und liest alle
Testseiten neu. Für `zusatz` werden die [Suche](SEARCH.md) und der
[Textmodellvergleich](COMPARISON.md) gemeinsam ausgeführt. Dazu ist
eine lokale Ollama-Installation mit dem festgelegten
`qwen2.5-coder:7b` und dem Pfad zu dessen Verzeichnissen `blobs` und
`manifests` nötig. Das Modell wird auf der CPU in einem eigenen
lokalen Prozess aufgerufen. Es wird kein Modell nachgeladen.

```bash
export VISUAL_QWEN="$HOME/.ollama/models"
nice -n 13 visual_reader/run.sh zusatz
```

Die [Übertragungsprüfung](TRANSFER.md) benötigt `kanaele`, die
deutsche Entwicklungsdatei aus dem MLQA-Archiv und die
zusätzliche Schrift Inter Variable. Die Datei ist dieselbe,
die beim [Kurzmodus](../context_memory/REPRODUCE.md) unter
`$work/extra.json` verwendet wird. `transfer` prüft die
bereits trainierte Stufenvariante zusätzlich auf GermanQuAD.

```bash
export VISUAL_MLQA="$work/extra.json"
nice -n 13 visual_reader/run.sh transfer
```

Zum Ausprobieren der Stufenvariante lässt sich das Modell für
einen einzelnen Demo-Aufruf wechseln.

```bash
VISUAL_MODEL="$VISUAL_WORK/kanaele/level" \
VISUAL_PROJECTION="$VISUAL_WORK/kanaele/level/projection.json" \
    visual_reader/demo.sh --json
```

## Werten und prüfen

```bash
nice -n 13 visual_reader/run.sh werten
(cd "$VISUAL_WORK/werten" && sha256sum --quiet -c SHA256SUMS inputs.sha256)
(cd ../../NERVA_Math && bash check.sh)
```

`report.json` enthält die Hauptbedingungen. Bei vorhandenen
Zusatzmessungen kommen `channels.json`, `followup.json`,
`level/report.json`, `inter/report.json` und `diagnostics.json` hinzu.
`cases.json` und `details.json` enthalten einzelne Antworten und
bleiben lokal. Die Ausgabeprüfung vergleicht Seitenprüfsummen,
Fragen, Antwortgrenzen und die Zuordnung der Bildzeilen. Erst bei
der Bewertung werden die Antwortetiketten mit den Vorhersagen
zusammengeführt. Zur [Lean-Datei](../../../NERVA_Math/research/lean/Research/Model/VisualReader.lean)
gehört die [Erklärung der Voraussetzungen](../../../NERVA_Math/research/investigations/VisualReader.md).
