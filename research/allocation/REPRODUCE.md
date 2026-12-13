# Den Versuch wiederholen

## CPU-Lauf

Arbeitsverzeichnis ist `NERVA_Modell/research`, daneben wird das
Bibliotheksprojekt `../../NERVA` benötigt. Getestet unter Linux
x86-64 mit Rust 1.100.1, Python 3.12.16, NumPy 2.5.5 und PyArrow
26.0.1. Die optionale Anwendung verwendet eine Dateisperre über
`fcntl`. Alle generierten Dateien gehören in private Messordner
außerhalb der Repositories. Für jede Wiederholung einen neuen
Ordner verwenden.

Die benutzte deutsche Fassung von
[MASSIVE](https://huggingface.co/datasets/AmazonScience/massive)
stammt von Amazon.com Inc. oder verbundenen Unternehmen
([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/),
[Originaldaten](https://huggingface.co/datasets/AmazonScience/massive/tree/ff6bd8e4b27c3543e4f8fe2108f32bb95a6f8740)).
Die folgenden Befehle holen die drei konvertierten Tabellen.
Die Prüfsummen in [corpus.py](corpus.py) binden Inhalt und
Aufteilung. Aus den Äußerungen werden normalisierte Wortfolgen
und lokale Eingangsmerkmale abgeleitet. Die Quelldaten und die
trainierten Gewichte werden nicht mit den Quellen verteilt.

```bash
set -euo pipefail
umask 077
work="$(mktemp -d)"
data="$work/de-DE"
mkdir "$data"
url="https://huggingface.co/datasets/AmazonScience/massive/resolve/ed58ac423a2f4121720918bf5301577edce4ffd3/de-DE"
for split in train validation test; do
    curl -fsSL --retry 3 "$url/$split/0000.parquet" -o "$data/$split.parquet"
done
python3.12 -m venv "$work/python"
export PYTHON="$work/python/bin/python"
"$PYTHON" -m pip install numpy==2.5.5 pyarrow==26.0.1
out="$work/trial"
bash allocation/run.sh "$data" "$out"
```

Der Messordner ist für das Beispiel vorübergehend. Für die
Aufbewahrung eine eigene dauerhafte Basis für `work` wählen.
Die Ausführung baut das Rust-Beispiel und prüft seine Tests.
Mit `NERVA_LAB` als absolutem Pfad zu einem bereits geprüften
Programm überspringt sie den Neubau. Der vollständige lokale
Kontrolllauf verwendete diese Möglichkeit. Das ausführbare
Programm entstand mit folgenden Aufrufen und einem privaten
`CARGO_TARGET_DIR` aus NERVA `73c3e57`, dem Modellstand
`89a330a3` und dem ergänzten Beispiel `fast_memory`. Die
betroffenen Bibliotheksquellen sind bis `baa6904` unverändert.

```bash
cargo test --release --example fast_memory --locked --offline
cargo build --release --example fast_memory --locked --offline
cargo clippy --release --example fast_memory --locked --offline
```

Anschließend kann das neu gebaute Modell direkt abgefragt werden.
Im Fall einer vorhandenen Programmdatei den gesetzten Pfad
beibehalten.

```bash
export NERVA_LAB="${NERVA_LAB:-$out/target/release/examples/fast_memory}"
export NERVA_INTENT="$out/base/best.json.gz"
export PYTHONPATH="$PWD"
"$PYTHON" -B -m allocation.ask "Wie wird das Wetter morgen in Berlin?"
"$PYTHON" -B -m allocation.ask --liste
(cd "$out" && sha256sum --quiet -c SHA256SUMS *.sha256)
```

Die beiden Integrationstests des lokalen Startskripts laufen
zusätzlich bei gesetztem `NERVA_ASK` mit dessen absolutem Pfad.
Die eigentliche Simulation läuft in `fast_memory allocate`
über JSON-Zeilen. Die Anfragen `fit`, `probe` und `stream`
sind in [allocation.rs](../examples/fast_memory/allocation.rs)
und [slots.rs](../examples/fast_memory/slots.rs) definiert.
Nur die Lektionen enthalten Zielkanäle. Der Zustand `image`
beschreibt die schnelle Stufe. Die Wiederaufnahme daraus ist
für eine eingefrorene erste Stufe vorgesehen. Die Experimente
mit veränderlichen Basisgewichten exportieren keinen vollständigen
Fortsetzungszustand.

## Ausgaben unter dem neuen Messordner

| Pfad | Inhalt |
| --- | --- |
| `dev/selection.json` | 48 Bedingungen und Modellwahl |
| `base/predictions.json` | Offizielle und strenge Fälle, Teilmenge und versiegelte Entscheidungen |
| `base/best.json.gz` | Eingänge, Kategorien, Gewichtspaare und Signatur des Kurses |
| `score/report.json` | Treffer, Klassenmittel, paarweise Intervalle, ohne externe Modelle |
| `worlds/worlds.json` | 32 künstliche Welten und Auswertung aller Belegungsregeln |
| `worlds/trials/*.json.gz` | Zustände und Einzelantworten einschließlich umgekehrter C-Folge |
| `peaks/peaks.json` | Alle vier Reihenfolgen, neun Kapazitäten und kombinatorische Zählung |
| `peaks/histories.json.gz` | Ideale und gemessene Belegung nach jedem Schritt von C |
| `german/german.json` | Geübte und ungeübte Fragen nach 1 937 Rückmeldungen |
| `regulation/regulation.json` | Verlust, Erwerb und Übertragung bei acht Bedingungen |
| `folds/folds.json` | Acht neu gelernte Grundmodelle, Ergebnisse je Aufteilung und Summe |
| `ambiguity/ambiguity.json` | Widersprüche bei identischem Text und gleicher Kodierung |

Beim ursprünglichen Lauf wurden die Vorhersagen des Grundmodells
mit SHA-256 `73a7b0d13bea221ed1456b1529880d9b15732e3549e9415e41cd555b7fc6d607`
vor der Auswertung gesichert. Die Datei `best.json.gz` hatte
`3aac8eb3fa5f019fd63bb1a6f6eb25cb1a48661d7fb8ace342a80d3fa2240e0e`.
Kompressionsbibliothek, Plattform und Rechenreihenfolge können
bei einer anderen Umgebung zu anderen Dateihashes führen.

## Optionale Vergleiche

Qwen benötigt eine lokale Ollama-Installation und
`qwen2.5-coder:7b` mit der in `corroboration/reference.py`
festgehaltenen Modellkennung. Verwendet wurde Ollama 0.40.21.
Der Vergleich startet einen eigenen lokalen Prozess. Die
abgeleiteten Antworten gehen erst in die Bewertung ein.

```bash
mkdir "$out/qwen" "$out/with-qwen"
"$PYTHON" -B -m allocation.reference "$data" "$HOME/.ollama/models" "$out/qwen"
"$PYTHON" -B -m allocation.assessment "$data" "$out/base" "$out/qwen" "$out/with-qwen"
```

[GELECTRA](https://huggingface.co/deepset/gelectra-base/tree/bda804fa52cf5c8205159fb622a436291f88b38f)
wird getrennt geladen. In einem lokalen Modellordner `G` liegen
`config.json`, `vocab.txt` und `model.safetensors` dieser
Revision. Die Textdatei `revision` enthält den vollständigen
Stand `bda804fa52cf5c8205159fb622a436291f88b38f`.
SHA-256 der Ausgangsgewichte ist
`a09ebb3c73601ebcd66fcfc165d32fd00ae2d32a9b3a1da6b8ff6fcd502135a5`.
Die zusätzliche Umgebung `ENCODER_PYTHON` enthält die obigen
Python-Abhängigkeiten sowie PyTorch 2.10.0+cu128, Transformers
4.53.3, Tokenizers 0.21.4 und Safetensors. Verwendet wurde
eine RTX 3060 mit bfloat16 für den Lernlauf. Auf der CPU kann
`--device cpu` verwendet werden, dabei ändert sich die Arithmetik.

```bash
export CUBLAS_WORKSPACE_CONFIG=:4096:8
for epochs in 4 12; do
    model="$out/gelectra-$epochs"
    mkdir "$model" "$model/restore" "$model/results"
    "$ENCODER_PYTHON" -B -m allocation.encoder "$data" "$G" "$model" --device cuda --epochs "$epochs"
    "$ENCODER_PYTHON" -B -m allocation.encoder "$data" "$G" "$model/restore" --device cuda --restore "$model"
    cmp "$model/classification.json" "$model/restore/classification.json"
    "$PYTHON" -B -m allocation.encoder_score "$data" "$out/base" "$model/restore" "$model/results"
done
```

Für den gemeinsamen Vergleich auf 512 Fällen bei `encoder_score`
das Argument `"$out/with-qwen"` direkt nach `"$out/base"`
ergänzen. Vier und zwölf Epochen sind getrennte Trainingsläufe.
Der zweite beginnt erneut mit dem vortrainierten Zustand.

## Mathematische Prüfung

In `NERVA_Math` mit Lean 4.36.0 laufen `lake build Research`,
`lake env lean -DwarningAsError=true research/lean/Research/Model/Allocation.lean`
und `bash check.sh`. Für die Einzelprüfung der Abhängigkeiten
aller 20 Sätze wurde eine eigene Datei mit dem Import
`Research.Model.Allocation` und je einem `#print axioms`
erstellt. Die Ausgabe enthält keine angenommene Beweislücke.
Die Beweise betreffen idealisierte mathematische Modelle. Die
Vergleiche von Zuständen und die Prüfung auf gleichbleibende
Antworten nach Neustart sind zusätzliche ausführbare Tests.
