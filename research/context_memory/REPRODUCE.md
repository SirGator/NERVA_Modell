# Gemeinsames Lesen wiederholen

Alle Befehle beginnen in `NERVA_Modell/research` in Bash. Die lokalen
Forschungsdateien sind erforderlich. Revisionsstände der beim
Bauen verwendeten Bibliotheken waren `73c3e57` in NERVA und
`94997d8` in NERVA_Modell. Die Lean-Prüfung verwendete `510cf49`
in NERVA_Math mit den zusätzlichen lokalen Modulen.
Für die Messungen wurden CPU, Python 3.12 und Rust 1.100.1 verwendet.
Daten, Vektoren, Gewichte und Einzelantworten in einem privaten
Arbeitsverzeichnis außerhalb der Git-Projekte belassen.

## Leser und Eingaben

Zuerst den [ersten Leser](../passage_memory/REPRODUCE.md) und die
[Quellensuche](../document_memory/REPRODUCE.md) bis einschließlich
des Aufrufs von `document_memory/run.sh` einrichten. Für den
Hauptversuch genügt `DOCUMENT_EXTEND=0`. Das ergibt
`$work/data`, `$work/result` und `$work/suche` einschließlich des
Textindex und der fest gewählten Absätze. Das Vergleichsmodell
ist optional. Die nachfolgenden Befehle verwenden dieselbe Umgebung.

```bash
set -euo pipefail
umask 077
export PASSAGE_WEIGHTS="$work/result"
export PASSAGE_REPRESENTATION="$work/data/representation"
export DOCUMENT_POLICY="$work/suche/dev/policy.json"
export PASSAGE_PYTHON="$work/venv/bin/python"
export CARGO_TARGET_DIR="$work/target"
export PASSAGE_BINARY="$CARGO_TARGET_DIR/release/examples/fast_memory"
export CONTEXT_BINARY="$CARGO_TARGET_DIR/release/examples/context_read"
cargo build --locked --release --example context_read -j 2
cargo test --locked --release --example context_read -j 2
"$PASSAGE_PYTHON" -B -m unittest context_memory.test_context document_memory.test_search \
    passage_memory.checks passage_memory.test_corpus
```

[MLQA von Lewis et al.](https://github.com/facebookresearch/MLQA)
wird mit dem deutschen Text und der deutschen Frage verwendet.
Das [Originalarchiv](https://dl.fbaipublicfiles.com/MLQA/MLQA_V1.zip)
enthält die Lizenz CC BY-SA 3.0. Die Archivprüfsumme ist auch bei
[TensorFlow Datasets](https://github.com/tensorflow/datasets/blob/master/tensorflow_datasets/datasets/mlqa/checksums.tsv)
verzeichnet. [external.py](external.py) verifiziert die beiden
JSON-Dateien. [score.py](score.py) überprüft vor jedem Aufruf die
Prüfsumme des [Originalskripts](https://github.com/facebookresearch/MLQA/blob/main/mlqa_evaluation_v1.py).
Dessen Warnung unter Python 3.12 zur Escape-Sequenz im arabischen
Ausdruck betraf hier keinen deutschen Fall.

```bash
curl --fail --location https://dl.fbaipublicfiles.com/MLQA/MLQA_V1.zip -o "$work/MLQA_V1.zip"
printf '%s  %s\n' 246e8089933d13007fe80684d5c5c0713d6834cf8b3b4a0ec7c66f0a0d2baac8 \
    "$work/MLQA_V1.zip" | sha256sum --check
unzip -p "$work/MLQA_V1.zip" MLQA_V1/test/test-context-de-question-de.json > "$work/de.json"
unzip -p "$work/MLQA_V1.zip" MLQA_V1/dev/dev-context-de-question-de.json > "$work/extra.json"
curl --fail --location https://raw.githubusercontent.com/facebookresearch/MLQA/main/mlqa_evaluation_v1.py \
    -o "$work/official.py"
printf '%s  %s\n' f6631cf51bf47b01e464fff6d3960dde032b5ef6142148b4ac168c3e8fdffe00 \
    "$work/official.py" | sha256sum --check
```

## Lernen, Auswahl und Prüfung

Die Zielverzeichnisse müssen neu sein. [run.sh](run.sh) baut
Fragefenster, trainiert den zweiten Leser, wählt eine Regel auf
Entwicklungsfragen aus und lässt die Leser zu allen Prüftexten
entscheiden. Die Fragefenster sind nach ihrem Inhalt adressiert.
Mehrfach auftretende identische Paare teilen sich den Vektor.
Jede einzelne Frage wird gewertet.

```bash
main="$work/kontext"
short="$work/kurz"
unset CONTEXT_LEARNED
nice -n 12 context_memory/run.sh "$work/data" "$work/suche" "$work/de.json" \
    "$work/official.py" "$main"
nice -n 12 context_memory/short.sh "$work/data" "$main" "$work/de.json" "$work/extra.json" \
    "$work/official.py" "$short"
for d in "$main" "$short"; do
    (cd "$d" && sha256sum --quiet --check SHA256SUMS inputs.sha256 frozen.sha256 blind.sha256)
done
```

* Der erste Leser ist über die Prüfsumme in
  [read.py](../document_memory/read.py) festgelegt. Bei einem
  abweichenden Training bricht die Wiederholung ab. Andere
  Rechner und Bibliotheksversionen können andere Gewichte liefern.
* [fit.py](fit.py) verwendet AdamW, Lernrate 0,0016, Gewichtszerfall
  0,01, Startwert 8301 und drei CPU-Threads. Der gewählte zweite
  Leser hatte den SHA-256-Wert
  `4ca8141bea1ef9989e5fe9dfd761e7e92b380a526ebc59de3a5912f1ac32d7b2`.
  Wer schon einen gespeicherten zweiten Leser hat, kann vor
  `run.sh` anstelle des Trainings `CONTEXT_LEARNED` auf dessen
  Verzeichnis mit `reader.pt` und `training.json` setzen. Die
  Entwicklungsauswahl und die Testeingänge werden erneut berechnet.
* `frozen.sha256` bindet die gewählten Einstellungen vor der
  Prüfung. `blind.sha256` enthält die Prüfsummen der Antworten und
  Eingänge vor dem Abgleich mit den Referenzen. [blind.py](blind.py)
  erhält Frage und Text ohne Referenzantwort. [score.py](score.py)
  führt die Ergebnisse mit den Lösungen zusammen. Die Berichte
  liegen in `$main/results/{mlqa,test,found}/report.json`.
* [short.sh](short.sh) führt den separaten [Zusatzversuch](BRIEF.md)
  mit denselben Gewichten aus. [brief.py](brief.py) verwendet
  ausschließlich Entwicklungsfragen aus GermanQuAD für die Auswahl.
  Das [Zusatzverfahren](fresh.py) prüft 512 weitere Fälle.
  Der Bericht liegt in `$short/results/report.json`. Die Kopie
  der Hauptentscheidung in `$short/style` bleibt bytegleich.
* [replay.py](replay.py) vergleicht aus den Strömen alle nativen
  Antworten mit den ursprünglichen Entscheidungen. Die Zahlen
  in `replay.log` sind Fragen und Abstimmungen. Die abschließenden
  Prüfsummen binden die jeweiligen Berichte und Nachweise.

## Anwendung und unabhängige Kontrollen

```bash
export CONTEXT_LEARNED="$main/learned"
export CONTEXT_DECISION="$short/style/decision.json"
context_memory/demo.sh --pruefen --details
context_memory/demo.sh --kurz --json
"$PASSAGE_PYTHON" -B -m context_memory.diagnostics "$work/de.json" "$main/mlqa" "$work/laengen.json"
"$PASSAGE_PYTHON" -B -m context_memory.diagnostics "$work/extra.json" "$short/blind" \
    "$work/kurz-laengen.json" --extra

verify=("$PASSAGE_PYTHON" -B -m context_memory.check_files "$PASSAGE_REPRESENTATION" \
    "$CONTEXT_BINARY" "$PASSAGE_BINARY" "$PASSAGE_WEIGHTS" "$CONTEXT_LEARNED" "$CONTEXT_DECISION")
"${verify[@]}" "$main/external/prompts.json" "$main/mlqa" --edges
"${verify[@]}" "$short/external/prompts.json" "$short/blind" --edges
"${verify[@]}" "$short/external/prompts.json" "$short/blind" --edges --brief "$short/style/brief.json"
```

[check_files.py](check_files.py) schreibt die Textabschnitte als
einzelne UTF-8-Dateien in ein temporäres Verzeichnis. Es überprüft
jeweils die 16 Fragen in der Mitte gleich großer Bereiche der
Eingabereihenfolge und mit `--edges` zusätzlich alle Fragen mit
äußerem Leerraum. [diagnostics.py](diagnostics.py) berechnet die
Längengruppen und die ergänzenden Intervalle für exakte Antworten.

Liegen beide [früheren lokalen Vergleiche](../document_memory/REPRODUCE.md)
vor, kann [shared.py](shared.py) die unveränderten Ausgaben auf
denselben 48 Artikeln abgleichen. Diese Befehle führen das
Vergleichsmodell selbst nicht erneut aus.

```bash
"$PASSAGE_PYTHON" -B -m context_memory.shared "$work/data" "$main/given.json" "$main/test" \
    "$work/reference" "$work/vergleich-absatz.json"
"$PASSAGE_PYTHON" -B -m context_memory.shared "$work/data" "$main/found.json" "$main/found" \
    "$work/suche/reference" "$work/vergleich-suche.json"
```

## Formale Prüfung

Das Nachbarprojekt enthält die Beweise samt Einordnung in
`research/investigations/ContextMemory.md`. Ab `NERVA_Modell/research`
gelten folgende Befehle.

```bash
cd ../../NERVA_Math
lake build Research.Model.ContextMemory
lake env lean -DwarningAsError=true research/lean/Research/Model/ContextMemory.lean
lake env lean -DwarningAsError=true research/validation/CheckContextAgreement.lean
bash ./check.sh
```

### Nachträgliche Gegenrechnung zur gemeinsamen ersten Wahl

Ab `NERVA_Modell/research` mit den oben definierten Variablen und
dem Array `verify` die folgenden Befehle aufrufen. Die Berichte
werden außerhalb der früheren Versuche geschrieben.

```bash
compare=("$PASSAGE_PYTHON" -B -m context_memory.agreement)
"${compare[@]}" mlqa "$work/de.json" "$main/external/prompts.json" "$main/mlqa" "$work/einig-mlqa.json"
"${compare[@]}" test "$work/data" "$main/given.json" "$main/test" "$work/einig-test.json"
"${compare[@]}" found "$work/data" "$main/found.json" "$main/found" "$work/einig-suche.json"
"${compare[@]}" extra "$work/extra.json" "$short/external/prompts.json" "$short/blind" "$work/einig-kurz.json"
"${verify[@]}" "$main/external/prompts.json" "$main/mlqa" --shared
"${verify[@]}" "$short/external/prompts.json" "$short/blind" --shared
"${verify[@]}" "$short/external/prompts.json" "$short/blind" --shared --brief "$short/style/brief.json"
```

[Messwerte](RESULTS.md) · [Lokal lesen](README.md)
