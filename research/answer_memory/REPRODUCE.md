# Den Satzversuch wiederholen

Ausgangspunkt ist `NERVA_Modell/research`. Rohdaten, Gewichte
und Antworten bleiben außerhalb der Repositories. Verwendet wurden
NERVA `73c3e57`, NERVA_Modell `89a330a3` mit dem zusätzlichen
Beispiel `answer_write.rs`, Rust 1.100.1, Python 3.12.16,
PyTorch 2.10.0+cu128, NumPy 2.5.5, tokenizers 0.23.3,
safetensors 0.7.0 und die Umgebung des
[zeitlichen Lesers](../binding_reader/REPRODUCE.md).
Die Modelle wurden auf einer GPU gelernt. Ein CPU-Lauf ist
möglich, kann aber andere Gewichte liefern.

## Daten, Herkunft und Trennung

* [DiscoResearch, GermanRAG](https://huggingface.co/datasets/DiscoResearch/germanrag/tree/dcaafc4bf5b44c96a1ced56c0a7d42da5a3a2c45)
  von Daniel Auras mit Unterstützung von JP Harries und Björn
  Pluster. `germanrag.jsonl` hat SHA-256
  `b6703cd91cceaeda0babbc3ff56d3ec0d2f96e95cf929601989544803c865891`.
  Die Metadaten nennen CC BY 4.0, der Begleittext übernimmt
  CC BY-SA 4.0 aus dem Ursprungsdatensatz. Hier werden keine
  Texte oder Gewichte veröffentlicht.
* Die Kurzbelege stammen aus [GermanQuAD](https://arxiv.org/abs/2104.12741)
  von Möller, Risch und Pietsch. [corpus.py](corpus.py)
  ordnet nach normalisierter Frage und Kontext zu. Bei mehreren
  passenden Kennungen gewinnt die kleinste ID. Die Referenz
  des ganzen Satzes ist an der Auswahl unbeteiligt.
* [GELECTRA-base](https://huggingface.co/deepset/gelectra-base/tree/bda804fa52cf5c8205159fb622a436291f88b38f),
  [XQuAD](https://github.com/google-deepmind/xquad/blob/7d30520c717524000f0d9d2f9c10a069acd9d285/xquad.de.json)
  und die vorigen Antwortströme sind in der Anleitung zum Leser
  beschrieben. Die deutsche XQuAD-Datei enthält 1 190 Fragen.
* Die lokale Qwen-Referenz verwendet `qwen2.5-coder:7b`,
  Modellprüfsumme
  `dae161e27b0e90dd1856c8bb3209201fd6736d8eb66298e75ed87571486f4364`,
  Ollama 0.40.21 auf der CPU, sechs Threads, Temperatur null,
  Start 71, Kontext 8 192 und maximal 256 Ausgabetoken. Der
  Vergleichsprozess startet eine eigene lokale Instanz und
  beendet sie mit dem Lauf.

## Hauptmessung

`GP` verweist auf den absoluten Python-Pfad. `RAW` enthält
GermanRAG, `D` den GermanQuAD-Stand, `J` die GELECTRA-Basis,
`X` die deutsche XQuAD-Datei als Dateipfad. `PRIOR` ist der
Ordner der gepaarten Vorhersagen mit `xquad/answers.json`.
Das Paket `READER` enthält das davor trainierte gepaarte
`reader.safetensors`, `fit.json`, `vocab.txt` und das Programm
`binding_read`. `MODELS` bezeichnet den lokalen Ollama-Modellordner.

```bash
set -euo pipefail
umask 077
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 PYTHONSAFEPATH=1
export PYTHONPATH="$PWD" TOKENIZERS_PARALLELISM=false
export CUBLAS_WORKSPACE_CONFIG=:4096:8 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
DEVICE=cuda
Z="$(mktemp -d "${TMPDIR:-/tmp}/nerva-satz-XXXXXXXX")"
export CARGO_TARGET_DIR="$Z/build"
cargo test --release --example answer_write --locked
cargo build --release --example answer_write --locked
export ANSWER_BINARY="$CARGO_TARGET_DIR/release/examples/answer_write"
"$GP" -B -m unittest -v answer_memory.test_answer
mkdir "$Z"/{features,train,sources,blind,reference,score}
"$GP" -B -m answer_memory.encode "$RAW" "$D" "$J" "$Z/features" --device "$DEVICE"
for seed in 11701 11702 11703
do
  for mode in both short
  do
    target="$Z/train/$mode-$seed"
    mkdir "$target"
    "$GP" -B -m answer_memory.learn "$RAW" "$D" "$Z/features" "$target" "$mode" "$seed" --device "$DEVICE"
  done
done
"$GP" -B -m answer_memory.sources "$RAW" "$D" "$J" "$READER" "$READER/binding_read" "$Z/sources" --device "$DEVICE"
"$GP" -B -m answer_memory.experiment "$RAW" "$D" "$X" "$PRIOR" "$Z/sources" "$J" "$Z/train" "$ANSWER_BINARY" "$Z/blind" --device "$DEVICE"
(cd "$Z/blind" && sha256sum */*.json >blind.sha256)
"$GP" -B -m answer_memory.compare "$RAW" "$D" "$MODELS" "$Z/reference"
for g in real xquad
do
  "$GP" -B -m answer_memory.review "$g" "$RAW" "$D" "$X" "$PRIOR" "$Z/blind" "$Z/reference" "$Z/$g.jsonl"
done
```

[assessment.json](assessment.json) bindet jede Markierung an
die vollständige Stichprobe. Bei veränderter Ausgabe, etwa nach
Training auf anderer Hardware, zuerst eine neue verdeckte
Bewertung in einem eigenen Ordner erstellen. Das Format und die
Bedeutung der Markierungen sind in [RESULTS.md](RESULTS.md)
beschrieben. Jede Fragezeile wird genau einmal beurteilt.
Der Prüfer gibt jede neue Paketprüfsumme auf der Konsole aus.
Die ursprünglichen Bewertungen dürfen nur zu denselben Paketen
verwendet werden.

```bash
(cd "$Z/blind" && sha256sum --quiet -c blind.sha256)
"$GP" -B -m answer_memory.score "$RAW" "$D" "$X" "$PRIOR" "$Z/sources" \
    "$READER" "$Z/train" "$ANSWER_BINARY" "$Z/blind" "$Z/reference" \
    answer_memory/assessment.json "$Z/score"
```

`report.json` enthält den Hauptvergleich und die Kontrollen.
`detail.json` enthält Zahlen pro Frage. [audit.py](audit.py)
spielt alle 1 788 Leserentscheidungen aus den gespeicherten
Strömen nach und prüft 13 396 Folgen von Schreibaktionen.
Die vollständige unabhängige Neuerzeugung aller 38 Ausgabedateien
aus denselben Gewichten war in dieser Umgebung bytegleich.

## Optionale Zusatzmessungen

Für die nachträgliche Belegprüfung benötigt `READER` auch
`threshold.json` aus der Quellenauswahl des Lesers.
`PANELS` bezeichnet die zugehörige Messung mit den drei
ablenkenden XQuAD-Absätzen in `xquad/answers.json`.

```bash
mkdir "$Z/filter"
"$GP" -B -m answer_memory.gate "$RAW" "$D" "$Z/sources" "$READER" "$Z/filter/word.json"
"$GP" -B -m answer_memory.sensitivity "$RAW" "$D" "$Z/sources" "$X" "$PRIOR" "$PANELS" "$READER" "$Z/filter"
```

Die [Kopplung](../capability_lab/REPRODUCE.md) erzeugt auch
`case.json` aus den Lernplänen. Zur lokalen Verwendung benötigt
`demo.sh` ein Paket mit dem Ordner `answer_memory`, den
importierten Python-Paketen des Lesers und dessen genannten Dateien,
`vision/` für Bilder, `model.safetensors` aus der gefrorenen
Basis, `writer/` aus `both-11701/`, `answer_write`, `case.json`
und `form.json` aus dem Filterlauf. Der geprüfte lokale Start
`Messungen/Lernspeicher/schreiben.sh` setzt die Variablen und
kontrolliert beim Start die Paketprüfsummen.
