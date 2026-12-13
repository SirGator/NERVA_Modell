# Den Lernspeicher und die Prüfungen wiederholen

Der Startordner für die Befehle ist `NERVA_Modell/research`.
Benötigt werden die lokalen Forschungsdateien und die Nachbarprojekte
`NERVA` und `NERVA_Math`. Die kompilierten Stände verwendeten
`73c3e57` in NERVA und `73549c9` in NERVA_Modell mit den zusätzlichen
lokalen Beispielen, Rust 1.100.1, Python 3.12 und CPU. Der letzte
isolierte Lean-Lauf verwendete `18d181a` mit den lokalen Modulen.
Für jede Messung ein neues Ziel außerhalb der Git-Projekte verwenden.

## Vorbereitungen

Die [Anleitung für den gemeinsamen Leser](../context_memory/REPRODUCE.md)
einschließlich der dort verlinkten Vorgänger bis einschließlich
`context_memory/run.sh` durchführen. Weder der Kurzmodus noch das
Vergleichsmodell sind dafür erforderlich. Die folgenden Befehle
verwenden dieselbe Variable `work` mit absolutem Pfad. Der
[erste Leser](../passage_memory/REPRODUCE.md) liefert auch die
Python-Umgebung, den eingefrorenen Encoder und die Belegprüfung.
Das Training der beiden Leser ist hier nicht Teil der schnellen
Anpassung.

```bash
set -euo pipefail
umask 077
export PASSAGE_PYTHON="$work/venv/bin/python" PASSAGE_REPRESENTATION="$work/data/representation"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false
export CARGO_TARGET_DIR="$work/target"
export PASSAGE_BINARY="$CARGO_TARGET_DIR/release/examples/fast_memory"
export CONTEXT_BINARY="$CARGO_TARGET_DIR/release/examples/context_read"
export PASSAGE_WEIGHTS="$work/result" DOCUMENT_POLICY="$work/suche/dev/policy.json"
export CONTEXT_LEARNED="$work/kontext/learned" CONTEXT_DECISION="$work/kontext/dev/decision.json"
export EDIT_BINARY="$CARGO_TARGET_DIR/release/examples/edit_read"
export EDIT_TRACE="$CARGO_TARGET_DIR/release/examples/edit_trace"
for example in edit_read edit_trace; do
    nice -n 12 cargo test --offline --locked --release --example "$example" -j 2
    nice -n 12 cargo clippy --offline --locked --release --example "$example" -j 2 --no-deps
done
nice -n 12 cargo build --offline --locked --release --example edit_read --example edit_trace -j 2
```

Die beiden zusätzlichen Dateien stammen aus dem
[ReMaKE-Repository](https://github.com/weixuan-wang123/ReMaKE/tree/f0db8725c75742f8f113d8483f8b791ce6c329e1/data).
Der Abruf dient der lokalen Untersuchung. Für eine Weitergabe
die Nutzungsbedingungen der jeweiligen Quellen prüfen. Eingaben,
abgeleitete Vektoren, Gewichte und Einzelantworten bleiben im
privaten Arbeitsverzeichnis.

```bash
rev=f0db8725c75742f8f113d8483f8b791ce6c329e1
base="https://raw.githubusercontent.com/weixuan-wang123/ReMaKE/$rev/data"
curl --fail --location "$base/MzsRE/mzsre_test_duplicate_ende.json" -o "$work/mzsre.json"
curl --fail --location "$base/zsre_mend_train_de_10000.txt" -o "$work/extra.txt"
printf '%s  %s\n' 8dd490b2f562254c7d1a576652402ee07ba8bb12c0749907560ebd1c04500fe5 \
    "$work/mzsre.json" c5e5a9f6286f6682798cb26495cf60218bef373b21d122e93e35ee0f64f0ed44 \
    "$work/extra.txt" | sha256sum --check
```

## Lernen und Prüfen

[run.sh](run.sh) trennt die Daten, erzeugt die Vektoren und
lernt die Adresswahl. Es schreibt die Entscheidungen vor dem
Abgleich mit den Prüfzielen. Es folgen der Vergleich der
Zählregeln, der Filterbank, die Prüfung von Störungen des
Quellenlesers und der Test mit ausgetauschten Subjekten.
[dynamics.sh](dynamics.sh) prüft die beiden weiterführenden
Versuche mit neuen Zufallsfolgen. Für dieses zweite Skript
genügen der gebaute `edit_trace`, die Python-Umgebung und
die lokalen Module. Es benötigt keine Sprachdaten.

```bash
study="$work/korrekturen"
nice -n 12 edit_memory/run.sh "$work/data" "$work/mzsre.json" "$work/extra.txt" \
    "$work/kontext/test" "$study"
nice -n 12 edit_memory/dynamics.sh "$work/wechsel"
nice -n 12 edit_memory/compare.sh "$work/data" "$work/mzsre.json" "$work/kontext/test" \
    "$study" "$work/regression"
(cd "$study" && sha256sum --quiet -c SHA256SUMS *.sha256 {change,regime,german}/*.sha256)
(cd "$work/wechsel" && sha256sum --quiet -c SHA256SUMS inputs.sha256 blind.sha256)
(cd "$work/regression" && sha256sum --quiet -c SHA256SUMS *.sha256)
```

| Inhalt | Pfad relativ zu `study` |
|---|---|
| Eingaben, Schlüssel, Vektoren | `data/` |
| Lernverlauf und gewählte Schwellen | `gate/`, `model/care.json` |
| Vor der Auswertung geschriebene Entscheidungen | `blind/` |
| Vergleich der Adresswahl | `results/large.json`, `results/small.json` |
| Zählregeln und gemeinsame Filterbank | `change/report.json`, `regime/report.json` |
| Eingriffe in vorhandene Antworten | `german/german.json`, `german/recall.json` |
| Konkurrenz, kleine Speicher, Namenswechsel | `results/competition.json`, `results/sizes.json`, `german/identity.json` |
| Schaltungen und Regel für die Anwendung | `model/` |

Die weiteren Berichte stehen in `$work/wechsel/shift/report.json`
und `$work/wechsel/adapt/report.json`. Die Schreibrechte an den
Prüfsummendateien liegen bei der ausführenden Person. Sie dienen
der Kontrolle der Wiederholung und sind keine unabhängigen
Zeitstempel.

[compare.sh](compare.sh) erzeugt unter `$work/regression` die
[Kontrollen](CONTROLS.md) mit und ohne Encoder sowie die
[rekursive Regression](ONLINE.md). Die Ergebnisse stehen in
`controls.json`, `report.json`, `identity.json` und
`model/checks.json`. Zum Ausprobieren der zusätzlichen Regel
einmalig `EDIT_MODEL="$work/regression/model" edit_memory/demo.sh`
in der unten vorbereiteten Umgebung ausführen.

## Programm mit vorhandenem Quellenleser

```bash
export EDIT_MODEL="$study/model" EDIT_READER="$work/leser"
mkdir "$EDIT_READER"
cp "$PASSAGE_BINARY" "$CONTEXT_BINARY" "$DOCUMENT_POLICY" "$CONTEXT_DECISION" \
    "$PASSAGE_WEIGHTS/gate.json" "$EDIT_READER/"
cp -r "$PASSAGE_WEIGHTS/semantic" "$CONTEXT_LEARNED" "$EDIT_READER/"
nice -n 12 "$PASSAGE_PYTHON" -B -m unittest -v edit_memory.test_edit edit_memory.test_diagnostics \
    context_memory.test_context document_memory.test_search passage_memory.checks passage_memory.test_corpus
nice -n 12 edit_memory/demo.sh
nice -n 12 "$PASSAGE_PYTHON" -B -m edit_memory.live "$work/data" "$work/kontext/test" \
    "$EDIT_READER" "$study" "$work/betrieb.json"
```

[Die Betriebsprüfung](live.py) legt zwei temporäre SQLite-Dateien
an. Sie vergleicht jeden Abruf beider Modi mit der eingefrorenen
Auswahl und die Antworten auf 1 024 Beobachtungen mit der
Stapelverarbeitung. Danach werden 474 Absätze einzeln als Datei
geöffnet. Bei den übrigen Fragen müssen der gefundene Wortlaut
und seine Grenzen mit den Antworten des vorigen Lesers
übereinstimmen. Rückhaltungen durch die Belegprüfung kommen
getrennt in den Bericht.

## Optionaler lokaler Modellvergleich

Vorausgesetzt wird ein lokal installiertes Ollama mit dem
[Vergleichsmodell](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct)
unter `$HOME/.ollama/models`. Die Messung verwendete Ollama
0.40.21 und das Modell `qwen2.5-coder:7b` in Q4_K_M mit
Manifest `dae161e27b0e90dd1856c8bb3209201fd6736d8eb66298e75ed87571486f4364`.
Ein eigener Prozess auf der lokalen Schleife wird jeweils nach
dem Vergleich beendet. Bei einem Abbruch können mit identischen
Einstellungen und Eingaben schon vorhandene Antwortdateien
wiederverwendet werden.

```bash
vergleich=(nice -n 13 "$PASSAGE_PYTHON" -B -m edit_memory.comparison)
for teil in erste weitere; do
    ziel="$work/$teil"
    mkdir -p "$ziel/answers"
    skip=0
    gruppen=64
    details=()
    if [[ "$teil" == weitere ]]; then
        skip=64
        gruppen=315
        details=(--detailed)
    fi
    "${vergleich[@]}" prepare "$study/data" "$study/blind" "$EDIT_MODEL/gate.json" \
        "$EDIT_MODEL/care.json" "$ziel" --skip "$skip" --groups "$gruppen"
    (cd "$ziel" && sha256sum prompts.json key.json >inputs.sha256)
    "${vergleich[@]}" run "$HOME/.ollama/models" "$ziel/prompts.json" "$ziel/answers"
    (cd "$ziel" && sha256sum answers/*.json >blind.sha256 && sha256sum --quiet -c inputs.sha256 blind.sha256)
    "${vergleich[@]}" evaluate "$ziel/prompts.json" "$ziel/key.json" "$ziel/answers" \
        "$ziel/report.json" --groups "$gruppen" "${details[@]}"
    "$PASSAGE_PYTHON" -B -m edit_memory.secondary "$study" "$work/regression" \
        "$ziel" "$ziel/zusaetzlich.json"
done
```

[Erster Vergleich](COMPARISON.md) und [Wiederholung](REPLICATION.md)
haben getrennte Gruppen. Die Aufteilung und Auswertung sind
reproduzierbar. Andere Modellstände oder Ausführungsumgebungen
können trotz Startwert und Temperatur null andere Antworten liefern.

## Formale Prüfung

```bash
cd ../../NERVA_Math
nice -n 12 lake build Research
nice -n 12 lake env lean -DwarningAsError=true research/lean/Research/Model/EditMemory.lean
nice -n 12 bash check.sh
```

Die Einordnung steht in `research/investigations/EditMemory.md`,
die Aussagen KM-445 bis KM-461 in `research/KNOWLEDGE_MAP.md`.
