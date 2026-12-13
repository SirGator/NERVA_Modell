# Versuche wiederholen

[Ergebnisse](RESULTS.md) · [Lernlabor](../capability_lab/REPRODUCE.md) ·
[Satzschreiber](../answer_memory/REPRODUCE.md)

Ausgangspunkt ist `NERVA_Modell/research`. In den Messungen lief
Rust 1.100.1, NERVA auf Stand `73c3e57`, NERVA_Modell auf
`89a330a3` mit dem zusätzlichen Beispiel `fast_memory.rs` und seinen
Untermodulen. Der vollständige Quellstand des Beispiels gehört
zum Versuch. Ein alleiniger Checkout dieser Basisstände enthält
die neuen Versuche nicht. Die lokalen Messordner enthalten
Quellkopien und SHA-256-Prüflisten. Eingabedaten, Modelle und
Ausgaben befinden sich außerhalb der Git-Repositories.

## Künstliche Aufgaben

Bash mit Cargo und bereits verfügbaren Rust-Abhängigkeiten.
`GP` bezeichnet einen absoluten Python-Pfad. Für die ersten
Aufgaben genügen Python 3.12.16 und NumPy 2.5.5. Die Tests laden
zusätzlich PyYAML 6.0.4 über das Modul zur Wiederholung. Ein frischer
Ausgabeordner verhindert das Vermischen von Läufen.

```bash
set -euo pipefail
umask 077
GP="${GP:-$(command -v python3)}"
O="$(mktemp -d "${TMPDIR:-/tmp}/nerva-rueckfrage-XXXXXXXX")"
export PYTHONNOUSERSITE=1 PYTHONSAFEPATH=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3 MKL_NUM_THREADS=3
export CARGO_TARGET_DIR="$O/build"
cargo test --release --example fast_memory --locked --offline
cargo build --release --example fast_memory --locked --offline
B="$CARGO_TARGET_DIR/release/examples/fast_memory"
export NERVA_LAB="$B"
mkdir "$O"/{active,drift,writeback,pressure,rectangles,ceiling,check}
"$GP" -B -m unittest -v corroboration.test_study capability_lab.test_lab
"$GP" -B -m corroboration.active "$B" "$O/active"
"$GP" -B -m corroboration.drift "$B" "$O/drift"
"$GP" -B -m corroboration.writeback "$B" "$O/writeback"
"$GP" -B -m corroboration.pressure "$B" "$O/writeback" "$O/pressure"
"$GP" -B -m corroboration.rectangles "$O/pressure" "$O/rectangles"
"$GP" -B -m corroboration.ceiling "$O/pressure" "$O/ceiling"
"$GP" -B -m corroboration.verify_ceiling "$O/pressure" "$O/ceiling" "$O/check"
"$GP" -B -m corroboration.demo --reiz 4 --ohne-satz --json
```

Die Auswertungen stehen in `active/active.json`, `drift/drift.json`,
`writeback/return.json`, `pressure/pressure.json`,
`rectangles/rectangles.json`, `ceiling/ceiling.json` und
`check/independent.json`. Letztere muss für die verfügbare
Kapazität 128, 192, 256 die minimalen Fehlerzahlen 692, 161, 0
ergeben. Die Logdatei der Druckprüfung enthält wegen der
Parallelisierung keine feste Reihenfolge. Die sortierten Ergebnisse
und die komprimierten Zustände sind deterministisch.

## Zwei veröffentlichte Urteilstabellen

* `INPUT` ist der Ordner mit `rte1.tsv` und `rte.standardized.tsv`
  aus [der RTE-Sammlung von Wright und Augenstein](https://github.com/copenlu/aggregating-crowd-annotations-ood/tree/main/data/RTE).
  [pairs.py](pairs.py) prüft beide SHA-256-Werte und liest Texte,
  Stimmen und Referenzen getrennt. Das Training ohne Referenz
  verwendet die Stimmen der anderen Personen als späteres Signal.
* `BLUE` enthält `gt.yaml` und `labels.yaml` von
  [Welinder et al.](https://github.com/welinder/cubam/tree/public/demo/bluebirds).
  [transfer.py](transfer.py) prüft Prüfsummen und Abdeckung.
  Die Messung verwendet PyYAML 6.0.4. Nur archivierte Urteile
  werden eingelesen. Die Kennungen werden lokal durchnummeriert.

Die Git-Objektkennungen der geprüften Dateien stimmen mit den
lokalen Kopien überein.

| Datei | Git-Objekt |
|---|---|
| rte1.tsv | `6869ae35aefe41759731739acd3e310bc8584748` |
| rte.standardized.tsv | `9befe560e3a6b2147a470249072aae2e0cf52131` |
| gt.yaml | `6791189f35bf9823b4fffaf4b656817ecb1a7048` |
| labels.yaml | `b4db48e832797ff151ded434d970f7bd9d3130c2` |

```bash
mkdir "$O"/{panel,transfer,cost,cold,replay}
"$GP" -B -m corroboration.panel "$B" "$INPUT" "$O/panel"
"$GP" -B -m corroboration.transfer "$B" "$INPUT" "$BLUE" "$O/panel" "$O/transfer"
"$GP" -B -m corroboration.cost "$B" "$INPUT" "$BLUE" "$O/cost"
"$GP" -B -m corroboration.cold "$B" "$INPUT" "$BLUE" "$O/cold"
"$GP" -B -m corroboration.replay "$B" "$INPUT" "$BLUE" "$O/replay"
```

`panel/panel.json` enthält die Hauptauswertung, `transfer/birds.json`
und `transfer/text.json` die Kontrollen. `cost/costs.json`
enthält den Aufwand einschließlich der Lernmeldungen,
`cold/cold.json` die zwölf weiteren Auswahlen.
`replay/replay.json` erfasst die Zeitverläufe und
`replay/panel.json` die nachträgliche Übertragung auf reale Urteile.

## Sprachmodelle

Die früheren Satzdaten und die Bewertungen für deutsche Aussagen
stammen aus dem [Satzversuch](../answer_memory/REPRODUCE.md).
Dessen Verzeichnisse heißen im Folgenden `RAW`, `D` und `Z`.
`JOINT` verweist auf den Ausgabeordner des
[gemeinsamen Versuchs](../capability_lab/REPRODUCE.md) mit
`sentences.json` und `case.json`. Der Ordner `NERVA_WRITER`
ist das Paket des Satzschreibers für die interaktive Demo.
Bei einer abweichenden Satzstichprobe ist eine neue verdeckte
Bewertung nötig. Das Programm prüft die Bindung der Bewertung
an die Stichprobe.

`MODELS` ist der lokale Ollama-Modellordner. Die englische
Referenz ruft Qwen2.5-Coder 7B über eine eigene lokale Instanz
von Ollama 0.40.21 auf. Der [feste Auftrag](reference.py)
gibt Temperatur null, Start 71, fünf CPU-Threads, Kontext 2 048
und höchstens acht Ausgabetoken vor. Der Digest ist
`dae161e27b0e90dd1856c8bb3209201fd6736d8eb66298e75ed87571486f4364`.
Die Auswertung lehnt geänderte Aufträge oder Modellstände ab.

```bash
mkdir "$O"/{utterances,qwen,english,field,dialogue,german}
"$GP" -B -m corroboration.utterances "$JOINT" "$O/writeback" "$O/utterances"
"$GP" -B -m corroboration.reference "$INPUT" "$MODELS" "$O/qwen"
(cd "$O/qwen" && sha256sum settings.json answers/*.json >blind.sha256)
```

Für den externen Textleser wurde zusätzlich ein eigenes
Python-Paketverzeichnis mit Transformers 4.53.3 und tokenizers
0.21.4 vor die Satzumgebung gesetzt. Die Basis verwendet
PyTorch 2.10.0+cu128 und safetensors 0.7.0. Die Dateien in
`NERVA_NLI` stammen aus dem
[festen Stand von mDeBERTa](https://huggingface.co/MoritzLaurer/mDeBERTa-v3-base-mnli-xnli/tree/8adb042d524ecd5c26d3e3ba0e3fbcf7e2d0864c).
Es werden `model.safetensors`, `config.json` und `tokenizer.json`
verwendet. [text_model.py](text_model.py) prüft den Digest
der Gewichte und die Klassenzuordnung. Die Programme laden lokal,
ohne fremden Modellcode auszuführen. `DEPS` ist das Paketverzeichnis.

```bash
export PYTHONPATH="$DEPS:$PWD" TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1
"$GP" -B -m corroboration.text_model "$INPUT" "$NERVA_NLI" "$O/english"
(cd "$O/qwen" && sha256sum --quiet -c blind.sha256)
"$GP" -B -m corroboration.field "$B" "$INPUT" "$O/panel" "$O/qwen" "$O/english" "$O/field"
"$GP" -B -m corroboration.dialogue "$B" "$INPUT" "$O/english" "$O/field" "$O/panel" "$O/dialogue"
"$GP" -B -m corroboration.german "$B" "$INPUT" "$O/english" "$NERVA_NLI" \
    "$RAW" "$D" "$Z/blind" "$Z/reference" answer_memory/assessment.json "$O/german" --device cuda
export NERVA_KONTAKTE="$O/german/calibration.json"
"$GP" -B -m corroboration.judge --json
```

Der englische Leser lief auf der CPU. Bei der deutschen Reihe
ist `--device cpu` ebenfalls möglich. Gleitkommawerte hängen
von Gerät und Bibliotheken ab. Die lokale Mehrquellenprüfung
in [judge.py](judge.py) ist eine eigene Anwendung mit Enthaltung,
kein erneuter Lauf der binären RTE-Wertung. Sie liest alle
Belege bis zur Entscheidung in der angegebenen Reihenfolge.

## Prüfungen und Reproduzierbarkeit

Die vollständige mathematische Prüfung läuft im separaten
`NERVA_Math` mit `lake build Research` und `bash check.sh`.
Das Modul `Research.Model.Corroboration` ist in `Research.lean`
eingebunden. 25 Ausgaben von `#print axioms` wurden separat
auf zusätzliche Axiome geprüft. Der geprüfte Gesamtstand
umfasste 541 aufgelöste Lean-Verweise.

Der letzte Nachlauf mit derselben Rust-Datei hat die Ergebnisse
von 12 Versuchen in 159 JSON- und gzip-Dateien byteweise geprüft.
Die englische Referenz von Qwen und die zuvor erzeugten deutschen
Sätze waren dabei eingefrorene Eingaben. Ein weiterer Lauf hat
die englischen und deutschen Signale des externen Lesers erneut
berechnet und acht Dateien einschließlich der beiden
Kapazitätsauswertungen byteweise reproduziert.
54 Rust-Tests des Beispiels bestanden. Die 32 Python-Tests
schließen `answer_memory.test_answer` mit `ANSWER_BINARY` aus
der Satzumgebung ein. Clippy meldete 15 Warnungen in der
gemeinsamen Forschungsbibliothek und keine am Beispiel.
