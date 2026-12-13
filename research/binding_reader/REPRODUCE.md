# Den Versuch wiederholen

Die Befehle beginnen in `NERVA_Modell/research`. Daten, Protokolle,
Trainingsstände und einzelne Antworten bleiben in privaten
Verzeichnissen außerhalb der Repositories. Für die Versuche gilt
der [vorab festgelegte Plan](PLAN.md) mit den dort referenzierten
Zusatzkontrollen.

## Eingänge und Werkzeuge

* Beim Bau der beiden Rust-Beispiele wurden NERVA `73c3e57` und
  NERVA_Modell `2ef5071b58` sowie die neuen Beispieldateien verwendet.
  Der Lean-Nachlauf verwendet NERVA_Math `63efe03` mit den lokalen
  Forschungsmodulen. Für die Zellmodelle genügt der normale
  Research-Harness. Ein laufender Gast ist nicht erforderlich.
* Die Messungen liefen unter Linux mit Rust 1.100.1, Python 3.12.16,
  PyTorch 2.10.0+cu128, NumPy 2.5.5, tokenizers 0.23.3,
  safetensors 0.7.0, pyarrow 26.0.1, Pillow 12.1.1 und rapidfuzz
  3.14.3. GPU-Training auf RTX 3060 mit BF16 im Encoder und
  FP32 im Antwortkopf. CPU ist für die Anwendung ausreichend.
  Ein CPU-Training verwendet FP32 und kann andere Gewichte liefern.
* [GELECTRA-base](https://huggingface.co/deepset/gelectra-base/tree/bda804fa52cf5c8205159fb622a436291f88b38f)
  liefert `model.safetensors` und `vocab.txt`. Die optionale
  Referenzprüfung benötigt auch die zugehörigen Konfigurationsdateien.
  Die Prüfsummen sind in [data.py](data.py) festgeschrieben.
* [GermanQuAD](https://huggingface.co/datasets/deepset/germanquad)
  braucht die beiden Parquet-Dateien aus der
  [Vorbereitung des ersten Lesers](../passage_memory/REPRODUCE.md).
  Für [MLQA](https://aclanthology.org/2020.acl-main.653/) ist
  `test-context-de-question-de.json` aus dem offiziellen Archiv
  unter dem Namen `de.json` erforderlich. Die Prüfsummen stehen in
  [external.py](../context_memory/external.py).
* [XQuAD](https://github.com/google-deepmind/xquad/blob/7d30520c717524000f0d9d2f9c10a069acd9d285/xquad.de.json)
  wird im Originalformat verwendet. Das optionale
  [GermanDPR](https://huggingface.co/datasets/deepset/germandpr)
  stammt aus der Parquet-Konvertierung
  `d0b867a49c45a44d172041351b5df73a87714372`, jeweils
  `plain_text/{train,test}/0000.parquet`, gespeichert als
  `train.parquet` und `test.parquet`. [panels.py](panels.py)
  prüft beide Dateien beim Einlesen.

## Kernvergleich

`work` bezeichnet einen absoluten privaten Pfad. Das Programm
erwartet vorhandene lokale Eingaben. Die Startumgebung muss
zur verwendeten Hardware passen. Es gibt keine automatische
Installation und keine Kommunikation mit Modellservern.

```bash
set -euo pipefail
umask 077
export BINDING_PYTHON="$work/venv/bin/python"
export BINDING_MODEL="$work/gelectra-base"
export BINDING_GERMAN="$work/data"
export BINDING_XQUAD="$work/xquad.de.json"
export BINDING_MLQA="$work/de.json"
export BINDING_WORK="$(mktemp -d "$work/antwort-XXXXXXXX")"
export CARGO_TARGET_DIR="$(mktemp -d "$work/bau-XXXXXXXX")"
for name in binding_read binding_gate
do
  cargo test --release --example "$name" --locked
  cargo build --release --example "$name" --locked
done
export BINDING_BINARY="$CARGO_TARGET_DIR/release/examples/binding_read"
export BINDING_DEVICE=cuda
bash binding_reader/run.sh
```

[run.sh](run.sh) kopiert den lokalen Programmstand, prüft die
Eingaben, führt die 16 Python-Tests aus, trainiert die drei
Bedingungen und prüft die Ausgaben unabhängig. Die dritte
Bedingung kann mit `BINDING_WITH_HELD=0` entfallen.
Die ersten beiden tatsächlichen Läufe waren getrennte
[Trainings](learn.py) und [Vorhersagen](infer.py) mit je eigenem
Zielordner. Die dritte Bedingung kam nach der ersten Auswertung
hinzu. Das gemeinsame Skript verwendet dieselben Module.

Im Ergebnisordner enthält `core/report.json` den Hauptvergleich,
`core/metrics.json` die zusätzlichen Maße, `result/report.json`
die Umkehrungen und `full/report.json` die gesondert trainierte
konstante Kopplung. Rohströme und Trainingsstände benötigen
mehrere Gigabyte. Die Zahlen sind durch den Startwert und die
Softwarekonfiguration bestimmt. Gleiche Werte bei anderen
Treibern oder Rechengeräten sind keine Voraussetzung der Methode.

## Quellenauswahl und Hemmung

```bash
cd "$BINDING_WORK"
export PYTHONPATH="$PWD"
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
export CUBLAS_WORKSPACE_CONFIG=:4096:8 TOKENIZERS_PARALLELISM=false
run_binding_stage() { "$BINDING_PYTHON" -B -m "binding_reader.$1" "${@:2}"; }
D="$BINDING_GERMAN"
X="$BINDING_XQUAD"
M="$BINDING_MLQA"
J="$BINDING_MODEL"
N="$BINDING_BINARY"
DDR="$work/germandpr"
mkdir panels rivals comparison inhibition
run_binding_stage panels "$D" "$DDR" "$X" "$J" paired "$N" panels --device "$BINDING_DEVICE"
run_binding_stage panel_score "$D" "$DDR" "$X" "$J" paired "$N" panels paired/xquad/answers.json panels/report.json
run_binding_stage competition "$D" "$DDR" panels "$M" "$J" paired "$N" rivals --device "$BINDING_DEVICE"
run_binding_stage competition_score "$D" "$DDR" "$X" "$M" "$J" "$N" panels paired rivals comparison
run_binding_stage history "$M" paired rivals comparison "$CARGO_TARGET_DIR/release/examples/binding_gate" inhibition
```

Der [Nachlauf](panel_score.py) kontrolliert den Schwellenwert,
die Prüfsummen der Zellprogramme und Gewichte, die Frage-Text-Paare
und sämtliche Rust-Antworten aus den gespeicherten Strömen.
[competition_score.py](competition_score.py) berechnet die
XQuAD-Ablenkungen außerdem mit einem zweiten BM25-Programm.
Die [Hemmungsprüfung](history.py) kontrolliert alle Impulse gegen
die analytische Vorhersage. Sie schreibt die beiden binären
Eingänge und die drei Ausgänge je Versuch in eine eigene Datei.

## Bilder und externe Modelle

Die erweiterten Eingaben entstehen aus dem
[gemeinsamen Leser](../context_memory/REPRODUCE.md) und dem
[Seitenversuch](../visual_reader/REPRODUCE.md). `image` bezeichnet
den Ordner der Adwaita-Abschriften mit `text.json` und den früheren
Antworten, `selection` den Ordner mit `selected.json` und den
früheren Suchantworten. Beide Ordner sind von den neuen
Antwortordnern verschieden.

```bash
for mode in paired additive
do
  mkdir "$mode/image" "$mode/search"
  run_binding_stage infer "$J" "$mode" "$N" "$D" image "$mode/image" \
      --documents "$image/text.json" --device "$BINDING_DEVICE"
  run_binding_stage source "$J" "$mode" "$N" "$D" "$image/text.json" "$selection/selected.json" \
      "$mode/image/answers.json" "$mode/search" --device "$BINDING_DEVICE"
  run_binding_stage audit "$J" "$N" "$D" image "$mode/image" "$mode/image/audit.json" \
      --documents "$image/text.json"
  run_binding_stage audit "$J" "$N" "$D" search "$mode/search" "$mode/search/audit.json" \
      --documents "$image/text.json" --selection "$selection/selected.json"
done
```

Der frühere Leser erhält für XQuAD mit `visual_reader.parts`
eine Liste `questions.json` mit `id`, `question`, `page` aus
`binding_reader.data.examples(X, "xquad")`. Die Seitenkennung ist
`corpus.digest(context)` wie bei [compare.py](compare.py).
`text.json` ordnet jeder Kennung den zugehörigen Text zu.

Das veröffentlichte [GELECTRA-GermanQuAD-Modell](https://huggingface.co/deepset/gelectra-base-germanquad/tree/b2c4057739c802027af43f59a44bcd1beb9666d1)
wird nur für die Referenz verwendet. Es benötigt einen separaten
Python mit transformers 4.57.6 und tokenizers 0.22.2.
`binding_reader.reference` vergleicht den hier implementierten
Basismodell-Encoder mit der Referenzbibliothek. Die 13 Fenster
von zwölf Trainingsfragen hatten gleiche Token und eine maximale
absolute Abweichung der verborgenen Werte von 0,0000757.

```bash
mkdir external qwen
"$reference_python" -B -m binding_reader.reference "$D" "$J"
"$reference_python" -B -m binding_reader.external "$X" "$published" external
run_binding_stage compare "$X" "$HOME/.ollama/models" qwen
```

Für den letzten Befehl muss das lokale Vergleichsmodell mit dem
Hash aus [visual_reader.compare](../visual_reader/compare.py)
vorhanden sein. Der dort beschriebene Server läuft nur für den
Versuch. Die 48 Bildfragen verwenden die bereits existierenden
Antworten zu exakt denselben Abschriften.

Für die Gesamtwertung `config.json` in eine neue JSON-Datei
kopieren und die folgenden Felder als absolute Pfade ergänzen.

| Schlüssel | Inhalt |
| --- | --- |
| `image`, `selection` | Eingabeordner der beiden oben beschriebenen Bildbedingungen |
| `pages` | Ursprünglicher Testseitenordner mit `questions.json` |
| `old_text` | Ordner des gemeinsamen Lesers mit `test/decisions.json` und `mlqa/decisions.json` |
| `old_xquad` | XQuAD-Ordner des früheren Lesers mit Fragen, Seiten und Antworten |
| `external`, `qwen` | Ausgaben der beiden externen Vergleiche |
| `image_reference` | Verzeichnis des Vergleichs auf den 48 Abschriften |

```bash
mkdir overall
run_binding_stage score extended.json overall
```

## Benutzung eigener Gewichte und Lean

In `NERVA_Modell/research` mit der beschriebenen Umgebung die
Variable `BINDING_WEIGHTS` auf `$BINDING_WORK/paired` und für
`--vorsichtig` zusätzlich `BINDING_THRESHOLD` auf
`$BINDING_WORK/panels/threshold.json` setzen. `BINDING_VISION`
bezeichnet für Bildquellen den Ordner mit `visual_read`, `best.pt`,
`fit.json` und `projection.json` aus dem Seitenversuch.
`bash binding_reader/demo.sh --text 'Die Feier begann 1994.' --frage 'Wann begann die Feier?'`
liest auch ohne visuelle Gewichte.

In `NERVA_Math` prüfen `lake build Research`,
`python3 -B research/validation/check_catalog.py` und
`bash check.sh` das formale Modul mit der Wissenskarte.
Zusätzlich wurden die Axiome aller 27 neuen Sätze einzeln
abgefragt. Die Zahlen in den Messberichten sind empirische
Ergebnisse und gehören nicht zu den Lean-Beweisen.

## Zusätzliche Längenkontrolle

Nach dem Kernvergleich mit drei abgeschlossenen Trainings
gelten dieselben Variablen und die Funktion `run_binding_stage`
aus dem Abschnitt zur Quellenauswahl. Der Nachlauf verwendet
die bereits gespeicherten Ströme und benötigt keine GPU.

```bash
cd "$BINDING_WORK"
for mode in paired held
do
  mkdir "length-$mode"
  run_binding_stage length "$J" "$mode" config.json full/report.json "$mode" "length-$mode"
done
```
