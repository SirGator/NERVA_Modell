# Quellensuche und Kontrollversuche wiederholen

Die Befehle laufen in Bash ab NERVA_Modell/research. Sie schreiben
Gewichte, abgeleitete Texte und die Auswertung in einen privaten
Ordner außerhalb der Repositories. Die Rohdaten, die fremden
Modellgewichte und die Antworten auf die Tests bleiben lokal.
Mehrere Gigabyte freien Platz einplanen.

## Leser und Umgebung

Zuerst die Abschnitte „Umgebung“ sowie „Eingaben und Nachweise“ der
[Anleitung zum Leser](../passage_memory/REPRODUCE.md) durchführen.
Der optionale Modellvergleich ist für diesen Versuch entbehrlich.
Benötigt werden die Variablen `work`, `PASSAGE_BINARY`,
`PASSAGE_PYTHON`, `PASSAGE_WEIGHTS` und `PASSAGE_REPRESENTATION`.
Das ausführbare Rust-Beispiel und der Leser stammen aus dem
vorliegenden Quellstand. Python 3.12, CPU-PyTorch 2.10.0, NumPy
2.5.5, PyArrow 26.0.1, ONNX Runtime 1.32.0 und Tokenizers 0.23.3.
Zusätzliche Bibliotheken für den Zeichenindex und die Statistik
werden in derselben Umgebung installiert.

```bash
set -euo pipefail
umask 077
uv pip install --python "$PASSAGE_PYTHON" scikit-learn==1.10.0 scipy==1.18.1 \
    joblib==1.6.0 threadpoolctl==3.8.0
"$PASSAGE_PYTHON" -B -m unittest document_memory.test_search passage_memory.checks passage_memory.test_corpus
```

[read.py](read.py) gleicht die beiden gespeicherten Leser mit den
Prüfsummen des Versuchs ab. [run.py](run.py) prüft zusätzlich die
Identität des nativen Programms, mit dem die Auswahl auf den
Entwicklungsfragen durchgeführt wurde. Die Prüfung soll Änderungen
klar erkennbar machen. Ein anderes Training ist ein neuer Versuch.
Auf abweichenden CPUs und Bibliotheksversionen können sich Rundungen
und damit die gelernten Gewichte unterscheiden.

## Deutsche XQuAD-Fragen

Die [deutsche Fassung](https://github.com/google-deepmind/xquad/blob/7d30520c717524000f0d9d2f9c10a069acd9d285/xquad.de.json)
stammt aus der Sammlung von [Artetxe, Ruder und Yogatama](https://arxiv.org/abs/1910.11856).
Die deutsche Datei bleibt unverändert. Für die Kombination mit den
[GermanQuAD-Daten](https://aclanthology.org/2021.mrqa-1.4/)
gelten die getrennten Aufteilungen im [Plan](PLAN.md).

```bash
rev=7d30520c717524000f0d9d2f9c10a069acd9d285
curl --fail --location "https://raw.githubusercontent.com/google-deepmind/xquad/$rev/xquad.de.json" \
    --output "$work/xquad.de.json"
printf '%s  %s\n' 990b5d746746ed65ed4702ea5f35f99ffa4e2f1c390c07d003642acd937916f9 \
    "$work/xquad.de.json" | sha256sum --check
```

## Untersuchung und lokale Nutzung

```bash
out="$work/suche"
export DOCUMENT_EXTEND=1
nice -n 12 document_memory/run.sh "$work/data" "$work/xquad.de.json" "$out"
export DOCUMENT_POLICY="$out/dev/policy.json"
document_memory/demo.sh --details
document_memory/demo.sh --json --pruefen
document_memory/demo.sh document_memory/beispiele --frage "Wer entwarf die Wetterstation am Lindensteg?"
```

Mit `DOCUMENT_EXTEND=0` entfällt der spätere Zusatzversuch.
Das Zielverzeichnis muss neu sein. Die Skripte laden bei der Abfrage
keine Daten aus dem Netz. Die lokale Demo benötigt lediglich das
native Programm, die eingefrorene Regel, den Leser mit MiniLM,
den Sprachencoder und bei `--pruefen` die Datei `gate.json`.

1. [corpus.py](corpus.py) trennt Fragen und Quellen und prüft auf
   identische Texte über die Aufteilungen hinweg. Liegt der frühere
   Vektorspeicher vor, verwendet der Lauf identische Textvektoren
   erneut. [index.py](index.py) erstellt die Ranglisten ohne
   Antwortzuordnungen. Die Suche rundet jede Ähnlichkeit vor der
   Rangbildung auf Millionstel. Bei BM25 zählt jeder unterschiedliche
   Fragebegriff einmal.
2. [fit.py](fit.py) lernt aus 8 192 Frage-Text-Paaren mit
   [zwei NERVA-Ausgängen](../examples/fast_memory/evidence.rs).
   [develop.py](develop.py) speichert die Entwicklungsentscheidungen
   und wählt den maximalen Abzug. `frozen.sha256` fixiert diese
   Ergebnisse vor den Testläufen.
3. [run.py](run.py) benötigt keine Lösungsdatei. Pro Teilmenge
   schreibt es die tatsächlich gelesenen Kandidaten, die unabhängige
   Rechnung mit acht Kandidaten und die jeweiligen Kontrollantworten.
   Erst nach `blind.sha256` verwendet [score.py](score.py) die
   ursprünglichen Testzuordnungen. Die Zahlen des Hauptversuchs
   stehen in `results/xquad.json` und `results/test.json`.
4. [extend.py](extend.py) setzt die offenen Entscheidungen auf der
   gesamten Sammlung fort. [compare.py](compare.py) prüft den
   maximal noch möglichen Wertzuwachs und vergleicht die Antworten.
   Die Resultate stehen unter `more/results`.

### Zusätzliche Vollprüfung

Die folgende Prüfung ist nach dem Zusatzversuch möglich. Sie liest
zu den fünf geänderten Entscheidungen und je einem Fall mit der
größten Restunsicherheit alle Absätze erneut. Die Auswahl der Fälle
verwendet keine Zielantworten.

```bash
mkdir "$out/audit"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3 MKL_NUM_THREADS=3 TOKENIZERS_PARALLELISM=false
nice -n 12 "$PASSAGE_PYTHON" -B -m document_memory.audit \
    "$PASSAGE_BINARY" "$PASSAGE_WEIGHTS" "$out/data" "$out/index" "$DOCUMENT_POLICY" \
    "$out" "$out/more" "$out/audit"
(cd "$out" && sha256sum --quiet --check inputs.sha256 frozen.sha256 blind.sha256 SHA256SUMS \
     more/blind.sha256 more/SHA256SUMS)
```

### Gleiche Quellen für das lokale Vergleichsmodell

Für den [ergänzenden Vergleich](COMPARISON.md) muss der
[frühere Referenzlauf](../passage_memory/REPRODUCE.md) mit
`qwen2.5-coder:7b` in `$work/reference` vorliegen. Der Aufruf
verwendet dessen vollständige, geprüfte Antworten nur dann
erneut, wenn Anweisung, Text, Frage, Modell und Einstellungen
übereinstimmen. Andere Texte werden mit einem separaten, lokalen
Ollama-Prozess für die CPU bearbeitet. Es werden ausschließlich
die ausgewählten Benchmarkfragen und ihre Absätze übergeben.

```bash
mkdir "$out/reference"
nice -n 13 "$PASSAGE_PYTHON" -B -m document_memory.compare_local \
    "$work/data" "$out/data" "$out" "$work/reference" "$out/reference" "$out/paired.json"
```

### Lean und Wiederholbarkeit

Im benachbarten Projekt NERVA_Math gehören die 16 Sätze zum Modul
`Research.Model.DocumentMemory`. Für die Einzelprüfung und den
Projektlauf gelten die folgenden Befehle.

```bash
cd ../../NERVA_Math
lake build Research.Model.DocumentMemory
lake env lean -DwarningAsError=true research/lean/Research/Model/DocumentMemory.lean
bash ./check.sh
```

Der zweite vollständige Hauptlauf verwendete die eingefrorenen
Wortvektoren, beide früheren Leser und dasselbe native Programm.
Ab den Frage- und Quellendateien wurden Index, Quellenlernen,
Entwicklungsauswahl, beide Tests und die Auswertung wiederholt.
Alle 35 verglichenen JSON-Dateien waren bytegleich. Die Skripte
für die Fortsetzung und die Vollprüfung liefen separat. Die
Wiederholung ist kein unabhängiges Neutraining des Sprachencoders
oder der beiden Leser.
