# Den Schreiber nachbauen

[Messungen](RESULTS.md) · [Anwendung](README.md) · [Versuchsplan](PLAN.md) ·
[Rückprüfung](RETURN.md) · [Zusatzunterricht](LESSON.md)

Alle Befehle beginnen in `NERVA_Modell/research` und verwenden dieselbe
Bash-Sitzung. NERVA, NERVA_Modell und NERVA_Math liegen nebeneinander.
Der Versuch lief auf der CPU mit Rust 1.100.1, NERVA `947480fc`,
NERVA_Modell `756d0e17` und dem lokalen Forschungsbeispiel
`examples/fast_memory.rs` mit seinen Untermodulen. Die Archive, Gewichte,
Textausgaben und Referenzmodelle bleiben außerhalb der Repositories.

## Daten und Programme

Die englischen Antworten stammen aus
[GEM-SGD](https://gem-benchmark.com/data_cards/schema_guided_dialog),
die Aufträge aus [MTOP von Li et al.](https://aclanthology.org/2021.eacl-main.257/),
Facebook. Beide Datensätze stehen unter
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
Wir filtern, ordnen Rollen neu und gewinnen Textbausteine aus den
Trainingsdaten. Bei Weitergabe abgeleiteter Daten die jeweilige
Attribution und Lizenz beibehalten. Die Zuordnung der GEM-Nummern zu
Dialoghandlungen folgt dem [GEM-Ladeskript](https://huggingface.co/datasets/GEM/schema_guided_dialog/blob/f272b927123ba5c2ead8db0b4437c2f8316b4704/schema_guided_dialog.py).

```bash
set -euo pipefail
umask 077
work="$(mktemp -d)"
export PYTHONPATH="$PWD" PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
python3.12 -m venv "$work/venv"
export PYTHON="$work/venv/bin/python"
"$PYTHON" -m pip install numpy==2.5.5 pyarrow==26.0.1 sacrebleu==2.6.0 \
    portalocker==3.2.0 regex==2025.11.3 tabulate==0.9.0 colorama==0.4.6 lxml==6.0.2
export CARGO_TARGET_DIR="$work/target"
cargo test --locked --release --example fast_memory
cargo build --locked --release --example fast_memory
export NERVA_LAB="$CARGO_TARGET_DIR/release/examples/fast_memory"
gem="$work/sgd.zip"
mtop="$work/mtop.zip"
curl -fsSL --retry 3 https://storage.googleapis.com/huggingface-nlp/datasets/gem/gem_sgd_context.zip -o "$gem"
curl -fsSL --retry 3 https://dl.fbaipublicfiles.com/mtop/mtop.zip -o "$mtop"
printf '%s  %s\n' abb2af00031152dbead4a75275dc195a576005529cc19b7f942669f5d257ef30 "$gem" \
    0c086500aed2ed48d3df383c91664b152e4a46e2adef6a635fa16d508ebaec0b "$mtop" | sha256sum -c -
```

## Hauptlauf ohne Vergleichsmodell

```bash
export NERVA_WRITER="$work/writer"
bash response_memory/run.sh "$gem" "$mtop" - "$NERVA_WRITER"
(cd "$NERVA_WRITER" && sha256sum --quiet -c SHA256SUMS ./*.sha256)
"$PYTHON" -B -m response_memory.ask --dienst Hotels_4 --feld 'inform.price_per_night=$420'
"$PYTHON" -B -m unittest -v response_memory.test_study
```

Der letzte Ordner muss neu sein. Die Manifeste verweisen auf die
Eingaben an ihrem ursprünglichen Ort. Das Skript sichert die Aufträge,
beide Reihenfolgemodelle, die Vorhersagen für Entwicklung und Test,
die Formensammlung und die Auswahl der Verfahren. `scores/evaluation.json`
enthält die Auswertung. Der Vergleich mit den Referenzen liest den
eingefrorenen Antwortstand. Bei MTOP muss die Aufbereitung schon
zuvor die äußeren Rollen aus den Annotationen lesen, um die
strukturierten Eingaben zu erzeugen. Die ursprüngliche Äußerung
wird dem Schreiber vorenthalten.

## Lean und erneute Auswertung

```bash
(
    cd ../../NERVA_Math
    lake build Research
    lake env lean -DwarningAsError=true --run research/validation/ReplayResponseMemory.lean \
        "$NERVA_WRITER/scores/turns.txt"
    python3 -B research/validation/check_catalog.py
    python3 -B research/knowledge/render_map.py --check
    bash check.sh
)
```

Der Prüfer druckt die Zeilen `0,12626,3001,8021,18296` und
`1,12626,3001,8021,18296`. Sie geben Modus, Fälle, Schritte,
Kandidaten und aufgerundete Millionstel des maximalen Abstands an.
Die Beweise verwenden die gewöhnlichen Lean-Axiome. Ein separates
`#print axioms` über alle 30 Sätze ergab keine Beweislücken. Die
Negativtests verfälschten je eine Moduskennung und einen Endwert.
Die Nachrechnung lehnte beide Dateien ab.

## Zusatzunterricht

```bash
w="$NERVA_WRITER"
mkdir "$work/lesson"
run_writer_module() {
    local module="$1"
    shift
    "$PYTHON" -B -m "response_memory.$module" "$@"
}
run_writer_module lesson teach "$gem" "$w/data" "$w/study" "$work/lesson"
sha256sum "$work/lesson/lesson.json.gz" >"$work/lesson.sha256"
run_writer_module lesson assess "$gem" "$work/lesson" "$work/lesson"
run_writer_module audit "$gem" "$work/lesson" "$work/lesson"
sha256sum --quiet -c "$work/lesson.sha256"
```

Der Hash von „lesson1901“ und der Dialogkennung trennt Unterricht
und erneute Prüfung über den Rest bei Division durch drei. Der Rest
null kennzeichnet die Lehrdialoge. `audit_sample.json` enthält die
20 ersten verschiedenen Dialoge nach Sortierung der zusätzlichen
Antworten über den Hash von „audit1901“ und Fallkennung.

## Freie Eingabe und Rückprüfung

Den [zweisprachigen Leser](../continual_reader/REPRODUCE.md) in
einer eigenen Sitzung aufbauen. `NERVA_CONTINUAL` in dieser Sitzung
auf den absoluten Pfad zu `from-de/model` mit `boundaries.json.gz`,
`selection.json` und `after` setzen. Ohne diesen Leser lassen sich
Strukturen direkt verarbeiten. Die Tests für freie Eingabe werden
dann übersprungen.

```bash
test -f "$NERVA_CONTINUAL/boundaries.json.gz"
"$PYTHON" -B -m response_memory.ask --ruecklesen 'Wie ist das Wetter morgen in Bremen'
mkdir "$work/cycle"
run_writer_module cycle predict "$NERVA_LAB" "$NERVA_CONTINUAL" "$w/study" \
    "$w/static" "$w/history" "$mtop" "$work/cycle"
sha256sum "$work/cycle/"*_cycle.json.gz >"$work/cycle.sha256"
run_writer_module cycle assess "$mtop" "$work/cycle" "$work/cycle"
sha256sum --quiet -c "$work/cycle.sha256"
"$PYTHON" -B -m unittest -v response_memory.test_study
```

## Optionaler lokaler Modellvergleich

Der Vergleich verwendet ein bereits vorhandenes `qwen2.5-coder:7b`
mit Digest `dae161e27b0e90dd1856c8bb3209201fd6736d8eb66298e75ed87571486f4364`.
Getestet mit Ollama 0.40.21, CPU, fünf Threads, Temperatur null,
Seed 71, Kontext 4 096 und bis zu 192 Ausgabetoken. Das Skript
startet einen eigenen lokalen Dienst und beendet ihn anschließend.
Die Gewichte werden nicht heruntergeladen.

```bash
mkdir "$work/qwen" "$work/compare" "$work/cards"
run_writer_module reference "$w/data" "$HOME/.ollama/models" "$work/qwen"
run_writer_module assessment "$gem" "$mtop" "$w/data" "$w/static" "$w/history" \
    "$w/study" "$work/qwen" "$work/compare"
run_writer_module surface "$w/data" "$w/study" "$work/qwen" "$work/compare"
run_writer_module review mix "$w/data" "$w/study" "$work/qwen" "$work/cards"
run_writer_module review reveal "$work/cards" response_memory/review.json "$work/compare"
```

Der letzte Aufruf prüft die [gespeicherten Urteile](review.json)
nur für exakt dieselben verdeckten Paare. Bei anderer Modellantwort
muss eine neue Beurteilung anhand der [Kriterien](RUBRIC.md) erfolgen.
Die Hauptmessung wurde mit eingefrorenen Qwen-Ausgaben erneut gebaut.
Alle 18 geprüften Dateien stimmten byteweise überein. Das betrifft
drei Eingabedateien, zweimal vier Dateien je Reihenfolgeverfahren,
fünf Dateien der Formulierung sowie Aktivierungsprotokoll und Bewertung.
Eine zusätzliche Auswertung ohne Qwen lieferte identische NERVA-Werte.

Mit NERVA `b4f8fff1` und NERVA_Modell `7bbe4d83` wurden beide
Reihenfolgemodelle nochmals von Grund auf trainiert. Gewichte,
Trainingsberichte und Vorhersagen für Entwicklung und Test waren
in allen acht Dateien bytegleich. Die 86 Rust-Tests des Beispiels und
die 16 Python-Tests des Schreibers bestanden auch auf diesem Stand.
