# Zweite Auswahl nachbauen

[Messungen](RESULTS.md) · [Anwendung](README.md) · [Plan](PLAN.md)

## Umgebung und frühere Gewichte

In `NERVA_Modell/research` unter Linux mit Bash beginnen. Zuerst
[den früheren Versuch](../event_memory/REPRODUCE.md) bis einschließlich
`event_memory/run.sh` mit dem aktuellen Forschungsstand ausführen.
Die späteren Zusatzanalysen des Satzversuchs sind optional. Benötigt
werden die dort gesetzten absoluten Pfade `work`, `PYTHON`, `PYTHONPATH`,
`NERVA_LAB` und `NERVA_EVENTS`. Das letzte Verzeichnis muss die
vollständigen Ergebnisse einschließlich `SHA256SUMS` enthalten.

Der gemessene Stand verwendet NERVA `b4f8fff1`, NERVA_Modell auf Basis
von `8c64aec8` mit lokalem Forschungscode, Rust 1.100.1, Python 3.12.16,
NumPy 2.5.5 und PyArrow 26.0.1. Die native Anwendung enthält die lokalen
Module [allocation.rs](../examples/fast_memory/allocation.rs),
[events.rs](../examples/fast_memory/events.rs) und
[review.rs](../examples/fast_memory/review.rs). Die genannten Git-Stände
allein enthalten nicht alle lokalen Ergänzungen. Gewichte, Rohdaten und
Modellantworten bleiben im privaten Arbeitsverzeichnis.

## Hauptversuch

Die [offiziellen SQuAD-Archive](https://rajpurkar.github.io/SQuAD-explorer/)
werden von [passages.py](passages.py) vor der Aufteilung über ihre
SHA-256-Werte geprüft. Alle neuen Ordner müssen frei sein.
[run.sh](run.sh) führt Bank, QAMR und Absätze gleichzeitig auf der CPU aus.

```bash
set -euo pipefail
umask 077
raw="$work/squad"
mkdir "$raw"
for part in train dev; do
    curl -fsSL --retry 3 "https://rajpurkar.github.io/SQuAD-explorer/dataset/$part-v2.0.json" \
        -o "$raw/$part.json"
done
export NERVA_REVISION="$work/second"
bash revision_memory/run.sh "$NERVA_EVENTS" "$raw" "$NERVA_REVISION"
r="$NERVA_REVISION"
(cd "$r" && sha256sum --quiet -c SHA256SUMS passages.sha256 */inputs.sha256)
```

Die drei Entscheidungen in `{bank,free,paragraph}/use/policy.json`
sollen jeweils `full` wählen. Die Messwerte stehen unter `bank/results`
für Test und GS, unter `free/results` für QAMR und in
`paragraph/results/passage.json` für die Absatzaufgabe.
Die Zahlen unter `selected` betreffen die zweite Auswahl vor der
Enthaltung. Die Standardausgabe bei Absätzen steht unter `evidence`.

## Getrennte Zusatzversuche und Tests

Die [vorsichtige Ausgabe](SELECTIVE.md) und die
[gemeinsame Prüfung](JOINT.md) lassen die Hauptmessung unverändert.

```bash
export NERVA_SELECTIVE="$work/extra"
extra="$NERVA_SELECTIVE"
joint="$work/joint"
mkdir "$extra" "$joint"
data="$r/data"
tips="$r/paragraph/tips"
net="$r/paragraph/net"
policy="$r/paragraph/use"
selective_reader() {
    "$PYTHON" -B -m revision_memory.selective "$@"
}
selective_reader train "$NERVA_LAB" "$data" "$tips" "$extra"
for part in cal test; do
    selective_reader propose "$NERVA_LAB" "$data" "$tips" "$net" "$extra" "$part" "$extra"
done
selective_reader calibrate "$data" "$tips" "$net" "$policy" "$extra"
selective_reader decide "$data" "$tips" "$policy" "$extra"
(cd "$extra" && sha256sum *.gz strategy.json useful.json >inputs.sha256)
selective_reader assess "$data" "$tips" "$policy" "$raw" "$extra"
(cd "$extra" && sha256sum --quiet -c inputs.sha256)
"$PYTHON" -B -m revision_memory.joint apply "$NERVA_EVENTS" "$r" "$joint"
(cd "$joint" && sha256sum *.gz >inputs.sha256)
"$PYTHON" -B -m revision_memory.joint assess "$NERVA_EVENTS" "$r" "$joint"
(cd "$joint" && sha256sum --quiet -c inputs.sha256)
"$PYTHON" -B -m unittest -v revision_memory.test_study event_memory.test_study
```

Der Zusatzversuch wählt `useful`. Die Ergebnisse stehen in
`extra/selective.json` und `joint/joint.json`. Die beiden letzten
Anwendungstests in [test_study.py](test_study.py) verwenden echte
Gewichte einschließlich der bekannten Fehler im Museumsbeispiel.
Ohne die vier Modellvariablen werden sie übersprungen.

## Mathematische Nachrechnung

Die Projekte liegen als Geschwister unter demselben Ordner. Der Export
liest die schon bewerteten Ergebnisse. Der Prüfer berechnet Entscheidungen,
Grenzen und Anzahl der Änderungen unabhängig aus den exportierten Listen.
Er prüft weder die NERVA-Lerndynamik noch die Zuordnung von Text und
richtiger Antwort. Die ganzzahlige Einheit ist 2⁻¹⁴⁹.

```bash
trace="$work/trace"
mkdir "$trace"
"$PYTHON" -B -m revision_memory.trace "$NERVA_EVENTS" "$r" "$raw" "$trace"
(
    cd ../../NERVA_Math
    lake build Research
    python3 -B research/validation/check_catalog.py
    lake env lean -DwarningAsError=true research/lean/Research/Model/RevisionMemory.lean
    lake env lean -DwarningAsError=true --run research/validation/ReplayRevisionMemory.lean \
        "$trace/switches.txt" "$trace/cal_accept.txt" "$trace/test_accept.txt" >"$trace/replay.csv"
    cmp "$trace/summary.csv" "$trace/replay.csv"
)
```

Jede CSV-Zeile enthält Datensatz (0 Bank, 1 QAMR, 2 SQuAD), Teil,
Variante, Umfang, Treffer, Wechsel, Reparaturen, Schäden, stabile
Entscheidungen bei Störung um höchstens 0,05 und die nachträgliche
Obergrenze schadensfreier Reparaturen. Die SQuAD-Zeile enthält alle
Fragen. Reparaturen und Schäden betreffen dort nur beantwortbare Fälle.
Die 156.804 Listen enthalten auch mehrere Kalibrierungsvarianten derselben
Frage. Eine absichtlich geänderte erste Fallnummer muss den Prüfer stoppen.

## Optionale lokale Referenz

Die [Referenz](reference.py) erwartet ein installiertes Ollama mit dem
lokalen Modell Qwen2.5-Coder 7B. Verwendet wurden Ollama 0.40.21 und
die Modellkennung `dae161e27b0e90dd1856c8bb3209201fd6736d8eb66298e75ed87571486f4364`.
Der Versuch prüft die Kennung und betreibt eine eigene CPU-Instanz mit
vier Threads, Kontext 4.096, höchstens 160 Ausgabetokens, Temperatur
null und Zufallsstart 71. Ein passender vorhandener Lauf kann mit
denselben Eingaben weiterverwendet werden.

```bash
other="$work/qwen"
control="$work/control"
mkdir -p "$other" "$control"
"$PYTHON" -B -m revision_memory.reference "$data" "$HOME/.ollama/models" "$other"
"$PYTHON" -B -m revision_memory.compare "$data" "$tips" "$policy" "$extra" "$other" "$raw" "$control"
```

Die Gegenüberstellung steht in `control/control.json`. Bei der Wiederholung
wurden 68 Ausgaben des Hauptlaufs ausgehend vom früheren Satzleser und
den SQuAD-Archiven verglichen. Weitere zehn Dateien aus Zusatzversuch
und Gegenüberstellung stimmten ebenfalls überein. Dabei wurden die
aufgezeichneten Referenzantworten wiederverwendet. Komprimierte Dateien
wurden anhand ihres entpackten Inhalts verglichen. Die gemeinsame Prüfung
wurde separat wiederholt. Ein zweiter Abruf der Referenz war kein Teil
dieses Vergleichs.
