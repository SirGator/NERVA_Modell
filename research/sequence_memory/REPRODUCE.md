# Reproduktion

Die Kommandos beginnen in `NERVA_Modell/research`. Benötigt werden
das benachbarte NERVA-Repository, der Rust-Build des Forschungsbereichs
und Python. Die Ausführung eines trainierten Lesers nutzt die
Standardbibliothek. Die Lern- und Vergleichsprogramme wurden mit
Python 3.14 und PyTorch 2.10.0+cpu auf der CPU ausgeführt. Die
formalen Prüfungen liegen in der benachbarten Arbeitskopie
`NERVA_Math` mit der dort festgelegten Lean-Version.

## Aktuellen Leser selbst trainieren

Ein leerer Messordner trennt alle erzeugten Dateien vom Quellcode.
Die Installation von PyTorch lässt sich über `TORCH_PYTHON` wählen.
Im gemeinsamen Arbeitsbereich steht sie bereits unter
`../../Messungen/Lernspeicher/Text-psofSkxM/comparison/venv/bin/python`
zur Verfügung.

```bash
set -euo pipefail
umask 077
mkdir -p ../../Messungen/Lernspeicher
out=$(mktemp -d "$PWD/../../Messungen/Lernspeicher/Leser-XXXXXXXX")
export CARGO_TARGET_DIR="$out/target"
export TORCH_PYTHON="${TORCH_PYTHON:-python3}"
cargo build --offline --locked --example fast_memory --release -j 3
export MODEL="$CARGO_TARGET_DIR/release/examples/fast_memory"
mkdir "$out/prefix"
"$TORCH_PYTHON" -B -m sequence_memory.prefix "$out/prefix"
export LESER="$out/prefix/model.json"
./sequence_memory/demo.sh
./sequence_memory/demo.sh lesen < sequence_memory/pronouns.txt
```

Der Umgang mit unbekannten Wörtern und das Vokabular werden für jeden
Lauf neu aus dem jeweiligen Trainingskorpus bestimmt. Die Originaldaten
sind in [data.py](data.py), [discourse.py](discourse.py) und
[prefix.py](prefix.py) vollständig durch die Generatoren festgelegt.
Die Grammatiken sind Programmteile der Erzeugung und Auswertung.
Das native Programm erhält ausschließlich die gelernten Gewichte,
die zerlegten Aussagen und die Frage. Der optionale Modus dient
zum gezielten Abschalten einzelner Funktionen.

## Kontrollen und frühere Fassungen

Die folgenden Befehle setzen die Variablen aus dem vorigen Abschnitt
voraus. Sie verwenden für jede Messung ein neues Verzeichnis.
Die Auswahl der Leser erfolgt in [train.py](train.py) auf der
Entwicklungsmenge. `log.json` enthält alle 20 Epochen, den Startwert
entnimmt man der Gewichtsdatei. Pro Epoche werden die Treffer der
sechs Aufgabengruppen für beide Ausführungsarten gespeichert.
Die erste Untersuchung vor Einführung des zusätzlichen Zugriffs auf
die Frage ist als historischer Entwicklungsstand gesondert archiviert.

```bash
mkdir -p "$out"/{base,first,words,refs/reference,refs/local,links,many}
"$TORCH_PYTHON" -B -m sequence_memory.train "$out/base"
"$TORCH_PYTHON" -B -m sequence_memory.evaluate "$MODEL" "$out/base/model.json" "$out/first"
cp "$out/base/model.json" "$out/words/"
"$TORCH_PYTHON" -B -m sequence_memory.lexical_test "$MODEL" "$out/base/model.json" "$out/words"
"$TORCH_PYTHON" -B -m sequence_memory.discourse "$out/refs/reference"
"$TORCH_PYTHON" -B -m sequence_memory.discourse "$out/refs/local" --local
"$TORCH_PYTHON" -B -m sequence_memory.references_test "$MODEL" "$out/refs" "$out/links"
"$TORCH_PYTHON" -B -m sequence_memory.prefix_test "$MODEL" "$out/refs/reference/model.json" \
    "$LESER" "$out/links/traces.jsonl.gz" "$out/many"
```

Für die Wiederholungen mit veränderter Initialisierung gibt es zwei
getrennte Aufrufe für Unterricht und Messung. Die erste Runde erzeugt
alle Gewichtsdateien. Die zweite verwendet diese unverändert.

```bash
for seed in 3492 3493; do
    for side in before after; do
        directory="$out/$seed-$side"
        mkdir "$directory"
        "$TORCH_PYTHON" -B -m sequence_memory.repeats "$directory" "$seed" "$side"
    done
done
for seed in 3492 3493; do
    for side in before after; do
        "$TORCH_PYTHON" -B -m sequence_memory.repeats "$out/$seed-$side" "$seed" "$side" --score "$MODEL"
    done
done
```

## Lokaler Vergleich mit einem Sprachmodell

Diese zusätzlichen Messungen verwenden die bereits vorhandenen
Gewichte von `qwen2.5-coder:7b` und einen vorübergehenden lokalen
Ollama-Prozess mit deaktiviertem Cloudzugriff. Kein automatischer
Download. Der Modellpfad ist standardmäßig `~/.ollama/models`.
Die Abfragen enthalten nur festgeschriebene Testtexte und die
Formaterklärung. Der Test verwendet Temperatur 0, Startwert 71,
vier CPU-Threads und höchstens 80 generierte Tokens. Die Antworten
werden einzeln gesichert. Die Gewichte und Ergebnisdateien bleiben
aus dem Repository ausgeschlossen.

```bash
mkdir "$out/transfer" "$out/second"
python3 -B -m sequence_memory.transfer "$MODEL" "$out/words" "$out/transfer"
python3 -B -m sequence_memory.second "$MODEL" "$out/refs/reference/model.json" "$LESER" "$out/second"
python3 -B -m sequence_memory.cross "$MODEL" "$LESER" "$out/second/report.json" "$out/cross.json"
```

## Programm- und Beweisprüfungen

```bash
cargo test --release --example fast_memory --offline --locked -j 3
cargo clippy --release --example fast_memory --offline --locked --no-deps -j 3
python3 -B -m unittest -q sequence_memory.test_reader
"$TORCH_PYTHON" -B -m unittest -q sequence_memory.torch_checks
(cd ../../NERVA_Math && ./check.sh)
```

Für jede Messung prüft [evaluate.py](evaluate.py) mit einer
unabhängigen Tabelle die Entscheidungen der Synapsen. Die Reihenfolge
der Adressen, der mögliche frühere Bezug, der direkte und der zweite
Abruf sowie die Ausgabe bis zum Endsymbol müssen zur Spur passen.
Diese Prüfung setzt die gewählten lokalen Wörter und Tore voraus.
Die zusätzliche diskrete Tensorrechnung erzeugt diese Entscheidungen
aus denselben Gewichten unabhängig vom Rust-Code. Verglichen werden
die fertigen Wortfolgen einschließlich eines fehlenden Abschlusses.
Die kontinuierliche Rechnung bleibt eine eigene Messgröße.
