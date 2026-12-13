# Wiederholung unter Linux auf der CPU

In `NERVA_Modell/research` mit der [vorigen Untersuchung](../revision_memory/REPRODUCE.md)
beginnen. Hauptversuch und vorsichtige Ausgabe bis einschließlich
`selective_reader assess` ausführen. Für die spätere Gegenüberstellung
auch die dortige lokale Referenz erzeugen oder denselben gesicherten
Lauf verwenden. Im selben Bash-Prozess bleiben die absoluten Pfade
`PYTHON`, `PYTHONPATH`, `NERVA_LAB`, `NERVA_EVENTS`, `NERVA_REVISION`,
`NERVA_SELECTIVE`, `work`, `raw` (SQuAD) und `other` (192 Qwen-Antworten)
erhalten. Leere Zielpfade unter `work` verwenden.

Gemessene Basis NERVA `b4f8fff1`, NERVA_Modell `2d7ac358` mit lokalen
Ergänzungen, Rust 1.100.1, Python 3.12.16, NumPy 2.5.5 und PyArrow
26.0.1. Das aktuelle Programm `fast_memory` muss auch die lokalen
Dateien [allocation.rs](../examples/fast_memory/allocation.rs),
[events.rs](../examples/fast_memory/events.rs) und
[support.rs](../examples/fast_memory/support.rs) enthalten. Allein
das Auschecken der genannten Revisionen genügt dafür nicht.

## Weitere Datensätze und Lernen

[corpus.py](corpus.py) prüft die Rohdaten anhand ihrer SHA-256-Werte.
[run.sh](run.sh) führt mehrere CPU-Aufträge parallel aus. Es erzeugt
alle neuen Leser, die Kontrollvarianten, feste Auswahlen, einzelne
Antworten und ein Manifest. Die SubjQA- und WikiQA-Testlösungen werden
erst bei der Auswertung eingelesen.

```bash
set -euo pipefail
umask 077
mkdir "$work/sources"
(
    cd "$work/sources"
    curl -fsSL --retry 3 'https://huggingface.co/datasets/megagonlabs/subjqa/resolve/cdc3bc10a3cc03aba0be758dfe226ee82050be49/data.zip' -o subjqa.zip
    for name in train validation test; do
        curl -fsSL --retry 3 "https://huggingface.co/datasets/microsoft/wiki_qa/resolve/3f104672b5de699878fe7907afc486f0de325eb5/data/$name-00000-of-00001.parquet" -o "$name.parquet"
    done
)
export NERVA_SUPPORT="$work/support"
s="$NERVA_SUPPORT"
bash support_memory/run.sh "$NERVA_REVISION" "$NERVA_SELECTIVE" "$work/sources" "$s"
(cd "$s" && sha256sum --quiet -c SHA256SUMS)
"$PYTHON" -B -m unittest -v support_memory.test_study revision_memory.test_study event_memory.test_study
```

Der [Aufruf für eigene Texte](README.md) funktioniert ab diesem
Schritt. Die Prüfläufe mit Gewichten setzen die exportierten Pfade
voraus. Die Berechnung der Antworten verwendet kein Ollama.

## Auswertung und lokale Vergleichsantworten

[score.sh](score.sh) enthält den Vergleich mit bereits erzeugten
Antworten. Für den vollständigen Lauf muss das Modell aus dem
[früheren Versuch](../revision_memory/REPRODUCE.md) lokal vorliegen.
Verwendet wurden Ollama 0.40.21 und Qwen2.5-Coder 7B auf vier
CPU-Threads. Der Aufruf prüft die Modellkennung, die Einstellungen
und die Eingaben. Temperatur 0, Startwert 71, Kontext 4.096, maximal
160 Ausgabetokens. Modellantworten und Gewichte lokal aufbewahren.

```bash
models="$HOME/.ollama/models"
mkdir "$work/qreviews" "$work/plain" "$work/examples" "$work/benchmark"
"$PYTHON" -B -m support_memory.reference "$s/data" "$models" "$work/qreviews"
bash support_memory/score.sh "$NERVA_REVISION" "$NERVA_SELECTIVE" "$work/sources" "$raw" \
    "$s" "$other" "$work/qreviews" "$work/score"
(cd "$work/score" && sha256sum --quiet -c SHA256SUMS)
"$PYTHON" -B -m support_memory.challenge "$s/data" "$models" "$work/plain"
"$PYTHON" -B -m support_memory.challenge "$s/data" "$models" "$work/examples" --examples
"$PYTHON" -B -m support_memory.benchmark "$s/data" "$s" "$work/sources" \
    "$work/qreviews" "$work/plain" "$work/examples" "$work/benchmark"
```

`score/grades/*_stats.json` enthält die festen Leser und die
Speicherwahl. `score/audit.json` enthält die gekoppelte Anwendung.
`benchmark/benchmark.json` vergleicht dieselben Rezensionen paarweise.
Die dortige Einstellung `any` ist die Hauptzählung. `majority` prüft,
was sich mit einer strikten Mehrheit der Stimmen ändert.

## Welche Auslese ist hilfreicher?

Der [Zusatzversuch](FEEDBACK.md) verwendet die gespeicherten
Vorschläge aus den drei Teilungen. Er überschreibt keine
Entscheidungen des Hauptlaufs.

```bash
f="$work/feedback"
mkdir "$f"
for action in teach switch; do
    "$PYTHON" -B -m support_memory.feedback "$action" "$NERVA_LAB" \
        "$NERVA_REVISION" "$s/data" "$s" "$f"
done
"$PYTHON" -B -m support_memory.feedback grade "$NERVA_REVISION" \
    "$s/data" "$s" "$work/sources" "$raw" "$f"
```

## Lean-Prüfung

Die beiden Projekte liegen unter demselben Elternverzeichnis.
Der Prüfer nimmt die exportierten Potenziale, Masken und Zielwerte
entgegen. Er rechnet die Reihenfolge und die Bilanz unabhängig nach.

```bash
(
    cd ../../NERVA_Math
    lake build Research
    python3 -B research/validation/check_catalog.py
    lake env lean -DwarningAsError=true research/lean/Research/Model/SupportMemory.lean
    lake env lean -DwarningAsError=true --run research/validation/ReplaySupportMemory.lean \
        "$work/score/test.txt" "$work/score/reviews.txt" "$work/score/wiki.txt" \
        "$work/score/routes.txt" >"$work/replay.csv"
    cmp "$work/score/summary.csv" "$work/replay.csv"
)
```

Die ersten drei Zeilen enthalten Umfang, beantwortbare Fälle und
jeweils viermal die Zahl der Ausgaben, richtige Ausgaben, unbelegte
Ausgaben, Gesamtwertung und Abstand an der Grenze in Einheiten von
2⁻¹⁴⁹. Die letzte Zeile beschreibt beide Speicher sowie die Anzahl
beobachteter Eingabemuster und entgegengesetzter strikter Anforderungen.

## Umfang der Wiederholung

Aus alten Gewichten und Rohdaten wurden Unterricht und Anwendung
wiederholt. 92 Dateien mit Daten, Bewertungen, Gewichten, Eingängen
und Entscheidungen sowie zwölf Dateien der Auswertung und des
Lean-Exports waren bytegleich. Die Gegenüberstellung verwendete
die gespeicherten Modellantworten. Eine erneute Generierung mit
Qwen, der zweite Vergleich mit Beispielen und der Zusatzversuch zur
Speicherwahl waren außerhalb dieses Abgleichs.
