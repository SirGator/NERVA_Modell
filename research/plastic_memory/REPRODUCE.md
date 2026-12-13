# Die sechs Versuche lokal wiederholen

Die Erstläufe nutzten Rust 1.100.1, CPython 3.12.16 mit NumPy
2.5.5 und die CPU. Die Bibliotheksstände waren NERVA `73c3e57`
und NERVA_Modell `fd28c80`, ergänzt um das Forschungsbeispiel
mit den hier vorliegenden Quellen. Die Versuchsdaten werden
lokal erzeugt. Es gibt keine externen Modelle oder Datensätze.

## Ausführung

Alle Befehle in Bash ab `NERVA_Modell/research`. Das Programm
benötigt ein neues Zielverzeichnis für die Messung. Die folgenden
Befehle legen es neben den Repositories an.

```bash
set -euo pipefail
umask 077
mkdir -p ../../Messungen/Lernspeicher
work="$(mktemp -d "$PWD/../../Messungen/Lernspeicher/Plastik-XXXXXXXX")"
export CARGO_TARGET_DIR="$work/target"
cargo build --locked --release --example fast_memory -j 2
cargo test --locked --release --example fast_memory -j 2
export PASSAGE_BINARY="$CARGO_TARGET_DIR/release/examples/fast_memory"
uv venv --python 3.12 "$work/venv"
export NERVA_PYTHON="$work/venv/bin/python"
uv pip install --python "$NERVA_PYTHON" numpy==2.5.5
"$NERVA_PYTHON" -B -m plastic_memory.demo --binary "$PASSAGE_BINARY" AAAABBBBBB
"$NERVA_PYTHON" -B -m plastic_memory.look --binary "$PASSAGE_BINARY" --stoerung 25
"$NERVA_PYTHON" -B -m plastic_memory.look --binary "$PASSAGE_BINARY" --erkunden
nice -n 12 plastic_memory/run.sh "$PASSAGE_BINARY" "$work/study"
(cd "$work/study" && sha256sum --quiet -c SHA256SUMS *.sha256)
```

Mit vorhandenem Cargo-Zwischenspeicher kann der Bau zusätzlich mit
`--offline` ausgeführt werden. Der [Sammellauf](run.sh) prüft
die Python-Tests und die Eingabedateien, verwendet unveränderte
Gewichte innerhalb jeder Abfrage und erzeugt folgende Ordner.

| Ordner | Startwerte | Messgegenstand | Dateien mit Beobachtungen und Messwerten |
|---|---|---|---:|
| `experiment` | 6231–6262 | Schutz und Koinzidenzen | 416 |
| `specialization` | 6311–6342 | Lernfaktoren nach Eingangstyp | 224 |
| `transfer` | 6481–6512 | Neue Kombinationen | 384 |
| `focus` | 6531–6562 | Wahl des sichtbaren Feldes | 704 |
| `noise` | 6581–6612 | Widersprüchliche Beobachtungen | 512 |
| `exploration` | 6631–6662 | Wahl des Feldes bereits beim Lernen | 1 824 |

Pro Messreihe stehen die einzelnen Eingaben und Antworten unter
`raw`, je Folge ausgewertete Ergebnisse in `report/seeds.json`
und die zusammengefassten Vergleiche in `report/report.json`.
Die Skripte prüfen vor dem Auswerten die Anzahl der Darbietungen
und berechnen die erwarteten Aktivierungen der sichtbaren Kontakte
noch einmal unabhängig von der Ereignissimulation. Bei der
Blickwahl wird jede aktive Antwort mit der passenden Einzelansicht
verglichen. Die Steuerung erhält die möglichen Werte eines Feldes
als festes Alphabet und den Kontext. Der tatsächlich vorliegende
Wert wird erst im zweiten Aufruf für das gewählte Feld übergeben.

## Formale Prüfung

Ab `NERVA_Math` mit der im Repository angegebenen Lean-Version.
Das Forschungsmodul und der Katalog sind Teil von `check.sh`.
Die vier zusätzlichen Dateien in `research/validation` werden
separat geprüft. Sie enthalten auch die verwendeten Axiomausgaben.

```bash
set -euo pipefail
export LEAN_NUM_THREADS=2
./check.sh
for part in Rates Transfer Focus Exploration; do
    lake env lean -DwarningAsError=true "research/validation/CheckPlastic${part}.lean"
done
```

Die [Ergebnisse](RESULTS.md) sind Messungen der festen Versuchspläne.
Rationale Gleichungen über Verstärkungsfaktoren und den Wettbewerb
zwischen Ausgängen ersetzen keine Laufzeitmessung.
