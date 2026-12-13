# Den Satzleser nachbauen

[Messungen](RESULTS.md) · [Anwendung](README.md) · [Varianten](GROUPS.md)

Die folgenden Befehle beginnen in `NERVA_Modell/research` und verwenden
dieselbe Bash-Sitzung unter Linux. NERVA, NERVA_Modell und NERVA_Math
liegen nebeneinander. Gemessen wurde mit Rust 1.100.1, NERVA
`b4f8fff1`, Python 3.12.16 und dem lokalen Forschungsstand von
`examples/fast_memory.rs` samt Untermodulen. Der Wiederholungslauf
verwendet NERVA_Modell `9a2f34b1` als Basis. Der lokale Forschungsstand
enthält zusätzliche Dateien. Ein Checkout allein dieses Basisstands
reicht zum Nachbau nicht aus.

## Daten und Programme

Die [QA-SRL-Archive](https://github.com/uwnlp/qasrl-bank) liefern
`qasrl-v2/orig` und `qasrl-gs/test`. Für QAMR nutzen wir die
[Wiki-Sätze und gefilterten Fragen](https://github.com/uwnlp/qamr/blob/956b0eb2d5857f4aafa1af257ba06fa6cb683b99/data/README.md)
einer festen Revision. Die Leser [corpus.py](corpus.py) und
[open_data.py](open_data.py) prüfen die SHA-256-Werte vor der Nutzung.
Die Daten und Modelle bleiben im privaten Arbeitsverzeichnis. Bei
Weiterverwendung die jeweiligen Herkunfts- und Lizenzangaben beachten.

```bash
set -euo pipefail
umask 077
work="$(mktemp -d)"
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3 MKL_NUM_THREADS=3
python3.12 -m venv "$work/venv"
export PYTHON="$work/venv/bin/python"
"$PYTHON" -m pip install numpy==2.5.5 pyarrow==26.0.1
export CARGO_TARGET_DIR="$work/target"
cargo test --locked --release --example fast_memory
cargo build --locked --release --example fast_memory
export NERVA_LAB="$CARGO_TARGET_DIR/release/examples/fast_memory"
export NERVA_EVENTS="$work/results"
for name in qasrl-v2 qasrl-gs; do
    curl -fsSL --retry 3 "https://qasrl.org/data/$name.tar" -o "$work/$name.tar"
done
bank="$work/qasrl-v2.tar"
gs="$work/qasrl-gs.tar"
qamr="$work/qamr"
mkdir "$qamr"
rev=956b0eb2d5857f4aafa1af257ba06fa6cb683b99
for name in wiki-sentences filtered/train filtered/dev filtered/test; do
    curl -fsSL --retry 3 "https://raw.githubusercontent.com/uwnlp/qamr/$rev/data/$name.tsv" \
        -o "$qamr/${name##*/}.tsv"
done
```

## Lernen und prüfen

`WORKERS` steuert die Anzahl gleichzeitig laufender Varianten von
eins bis acht. Der Wiederholungslauf verwendete acht. Die
Voreinstellung ist zwei. Der Ergebnisordner muss neu sein.
Entwicklung, Test und Zusatzdiagnosen sind getrennte Aufrufe im
[Skript](run.sh). Der Durchlauf verwendet kein Sprachmodell.

```bash
WORKERS=2 bash event_memory/run.sh "$bank" "$gs" "$qamr" "$NERVA_EVENTS"
r="$NERVA_EVENTS"
(cd "$r" && sha256sum --quiet -c SHA256SUMS)
"$PYTHON" -B -m unittest -v event_memory.test_study
mkdir "$work/ranks" "$work/review"
"$PYTHON" -B -m event_memory.recall propose "$r" "$work/ranks" --binary "$NERVA_LAB"
(cd "$work/ranks" && sha256sum *_ranks.json.gz >predictions.sha256)
"$PYTHON" -B -m event_memory.recall assess "$r" "$work/ranks"
(cd "$work/ranks" && sha256sum --quiet -c predictions.sha256)
"$PYTHON" -B -m event_memory.audit "$bank" "$gs" "$qamr" "$r" "$work/review"
```

Die Entscheidungen stehen in `policy/policy.json` und
`transfer/policy.json`. Erwartet werden `grounded` und `combined`.
`scores/metrics.json`, `table/table.json`, `exchange/exchange.json`,
`bridge/extra.json`, `transfer/free.json`, `ranks/coverage.json`
und `review/audit.json` enthalten die jeweiligen Messungen. Die beiden
letzten Verzeichnisse liegen unmittelbar unter `$work`. Für einen
Inhaltsvergleich komprimierte JSON-Dateien zunächst entpacken.

## Lean

Der mathematische Zusammenhang steht in
`NERVA_Math/research/investigations/LR-0063.md`. Der Prüfer verwendet
die Tabellen des gewählten Lesers. Er setzt die Fallzahlen des
angegebenen Datenstands voraus. Die Zeilen enthalten der Reihe nach
Datenteil, Positionswahl, Größe, Fallzahl, strikte Siege, Gleichstände,
Niederlagen, freie Gesamttreffer, Siege in allen Einzeltauschen,
Gleichstände und Verluste gegen Zyklen trotz solcher Siege sowie die
robusten Siege bei 0,01, 0,05 und 0,10. Die Werte lassen sich mit
`table/table.json` vergleichen.

```bash
(
    cd ../../NERVA_Math
    lake build Research
    lake env lean -DwarningAsError=true research/lean/Research/Model/EventMemory.lean
    for part in test gs; do
        lake env lean -DwarningAsError=true --run research/validation/ReplayEventMemory.lean \
            "$r/table/${part}_tables.txt" "$part"
    done
    python3 -B research/validation/check_catalog.py
)
```

## Optionale lokale Referenz

Die Referenz nutzt ein bereits lokal vorhandenes `qwen2.5-coder:7b`
über Ollama 0.40.21 mit fester Manifestprüfung, Temperatur null, Seed 71,
vier CPU-Threads, Kontext 4.096 und höchstens 128 Ausgabetokens.
Der Prozess hört nur lokal. [reference.py](reference.py) hält
Instruktion und Einstellungen fest. Andere Laufzeitstände können
abweichende Ausgaben liefern.

```bash
models="$HOME/.ollama/models"
mkdir "$work/qbank" "$work/qfree" "$work/compare"
"$PYTHON" -B -m event_memory.reference "$r/data" "$models" "$work/qbank"
"$PYTHON" -B -m event_memory.reference "$r/free" "$models" "$work/qfree" --free
"$PYTHON" -B -m event_memory.compare "$NERVA_LAB" "$r/data" "$r/groups" \
    "$r/loc" "$r/grounded" "$r/policy" "$work/qbank" "$work/compare"
"$PYTHON" -B -m event_memory.transfer control "$r/free" "$r/transfer" \
    "$r/transfer" "$work/qfree" "$work/compare"
"$PYTHON" -B -m event_memory.audit "$bank" "$gs" "$qamr" "$r" "$work/compare" \
    --references "$work/qbank" "$work/qfree"
```

Die letzten drei Befehle prüfen vorhandene Einzelprotokolle erneut.
Erwartete Berichte sind `compare.json`, `free_control.json` und
`audit.json` im Verzeichnis `$work/compare`.
