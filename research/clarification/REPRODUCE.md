# Den Versuch wiederholen

## Ausgangsmaterial

Das Arbeitsverzeichnis ist `NERVA_Modell/research`. Daneben
liegt die Bibliothek in `../../NERVA`. Unter Linux benötigen wir
Rust, Python, NumPy und PyArrow. Der Messlauf verwendete
Rust 1.100.1, Python 3.12.16, NumPy 2.5.5 und PyArrow 26.0.1.
Der private Bau des Rust-Beispiels verwendet die Grundstände
NERVA `73c3e57c` und NERVA_Modell `89a330a3` mit dem ergänzten
[Beispiel](../examples/fast_memory.rs) und seinen Untermodulen.
Im Labor waren die Abhängigkeiten für Cargo bereits vorhanden.

Zuerst den [CPU-Lauf der deutschen Basis](../allocation/REPRODUCE.md)
ausführen. Dessen Variablen `work`, `data`, `out` und `PYTHON`
gelten in den nächsten Befehlen weiter. Der benötigte Stand
`$out/base/best.json.gz` hat lokal SHA-256
`3aac8eb3fa5f019fd63bb1a6f6eb25cb1a48661d7fb8ace342a80d3fa2240e0e`.
Die deutsche Kategorie und der Zustand des Lesers sind nur
für dieses Modell austauschbar. Bei einem älteren Programm
ohne `clarify` oder `align` die Variable `NERVA_LAB` vor dem
neuen Lauf mit `unset NERVA_LAB` entfernen.

Die Tabellen de-DE und en-US stammen aus
[MASSIVE](https://aclanthology.org/2023.acl-long.235/) von
Amazon.com Inc. oder verbundenen Unternehmen
([Datensatz](https://huggingface.co/datasets/AmazonScience/massive)).
Die zweite deutsche Fassung stammt von
[Philip May, Deutsche Telekom, 2022](https://huggingface.co/datasets/deutsche-telekom/NLU-Evaluation-Data-en-de)
und den Autoren von [NLU-Evaluation-Data](https://github.com/xliuhw/NLU-Evaluation-Data)
([Veröffentlichung](https://arxiv.org/abs/1903.05566)).
Beide Datenquellen stehen unter
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Wir normalisieren Wortfolgen, verbinden Datensätze, entfernen
Überschneidungen und erzeugen zusätzliche künstliche Paare.
Die Texte und Gewichte bleiben in privaten Messordnern.
Die Schalter für die Referenzmodelle sind optional.

```bash
set -euo pipefail
umask 077
extra="$work/zusatz"
mkdir "$extra"
english="https://huggingface.co/datasets/AmazonScience/massive/resolve/ed58ac423a2f4121720918bf5301577edce4ffd3/en-US"
for split in train validation test; do
    curl -fsSL --retry 3 "$english/$split/0000.parquet" -o "$extra/$split.parquet"
done
translations="https://huggingface.co/datasets/deutsche-telekom/NLU-Evaluation-Data-en-de/resolve/d42ae7545e6c548a566abed310cf61f85fe895ad"
curl -fsSL --retry 3 "$translations/train.csv.gz" -o "$extra/train.csv.gz"
base="$out/base"
study="$work/rueckfrage"
bash clarification/run.sh "$data" "$extra" "$base" "$study"
(cd "$study" && sha256sum --quiet -c SHA256SUMS *.sha256)
```

[corpus.py](../allocation/corpus.py) und [sources.py](sources.py)
prüfen die SHA-256-Werte der Eingaben. Die Datensatz-ID verbindet
die beiden MASSIVE-Lokalisierungen. Für A verwenden wir die
normalisierte Spalte `answer_normalised` und lesen `answer_de`.
Die [zusätzliche Kontrolle](origin.py) vergleicht auch die
englische Originalspalte `answer`. Das vom Hersteller als
`train.csv.gz` bezeichnete Archiv dient ausschließlich als
Textquelle. Seine Zielklassen und Aufteilung werden ignoriert.
Die Prüfung verwendet die offiziellen MASSIVE-Partitionen.

## Anwendung und Tests

```bash
export NERVA_LAB="${NERVA_LAB:-$study/target/release/examples/fast_memory}"
export NERVA_DIALOG="$study/application"
bash clarification/ask.sh --dialog "Morgen bitte"
bash clarification/ask.sh --liste
export NERVA_DIALOG_CLI="$PWD/clarification/ask.sh"
export NERVA_DIALOG_STUDY="$study" NERVA_INTENT="$base/best.json.gz" MASSIVE_DE="$data"
export PYTHONPATH="$PWD"
"$PYTHON" -B -m unittest -v clarification.test_study allocation.test_study
```

Der vollständige Versuch prüft die Dialoganwendung bereits über
[ask.sh](ask.sh). Der öffentliche Aufruf nutzt den im Versuch
festgeschriebenen Modellstand. Der private Starter
`Messungen/Lernspeicher/klaeren.sh` bindet zusätzlich die
Prüfsumme der gesamten lokalen Programmkopie. Die beiden älteren
Integrationstests für `allocation` benötigen separat `NERVA_ASK`
mit dem privaten Starter `absicht.sh`. Ein persönlicher
Dialogspeicher kann unter Linux nur mit privaten Verzeichnisrechten
und einer Dateisperre geöffnet werden.

## Optionale GELECTRA-Referenz

Die [Anleitung der Basis](../allocation/REPRODUCE.md) beschreibt
Gewichte, CUDA-Umgebung, die Variablen `G` und `ENCODER_PYTHON`
sowie den Trainingslauf über zwölf Epochen. Die in Epoche elf
gewählten Modellgewichte hatten lokal SHA-256
`fc4cf4af7435d80c9e81deaf17a255278cec3f01f0abac0bfa9d414255005a43`.
Die zweite Sicht muss die bereits gesicherten Antworten dieses
Modells auf allen zugehörigen deutschen MASSIVE-Zeilen treffen.

```bash
export PYTHONPATH="$PWD" CUBLAS_WORKSPACE_CONFIG=:4096:8
ge="$work/referenz"
mkdir "$ge" "$ge/erste" "$ge/zweite"
chk="$out/gelectra-12"
"$ENCODER_PYTHON" -B -m clarification.reference "$data" "$study/views" "$G" "$chk" "$ge/erste" --device cuda
sha256sum "$ge/erste/"* >"$ge/erste.sha256"
"$ENCODER_PYTHON" -B -m clarification.reference "$data" "$study/views" "$G" "$chk" "$ge/zweite" --first "$ge/erste" --device cuda
sha256sum --quiet -c "$ge/erste.sha256"
bash clarification/run.sh "$data" "$extra" "$base" "$work/vergleich" "$ge/erste" "$ge/zweite"
```

Der CPU-Vergleich liest die versiegelten Referenzantworten.
Das Ergebnis ist keine unabhängige Wiederholung des
GPU-Trainings. Der engere Vergleich berechnet die Rangfolge
der verbleibenden Fälle aus denselben Potenzialen neu.

## Prüfpunkte

| Relativer Pfad im Messordner | Inhalt |
| --- | --- |
| `views/joins.json` | Paarzahl und Ausschlüsse je Partition |
| `views/groups.json` | Verbundene Unterrichtsgruppen |
| `cross/fold-*.json.gz` | Ausgelassene Zeilen, Potenziale und Lehrereignisse |
| `train/selection.json` | Mischung, Schwellen und Auswahl anhand der Entwicklung |
| `early/first.json.gz` | Vorab festgelegte Rückfragen ohne spätere Signale |
| `later/later.json.gz` | Zweitsicht, Kopie und Vertauschung |
| `assess/report.json` | Endwahl, Fehler, Gewinne, Verluste und Intervalle |
| `develop/development.json` | Schwellen und Wahl der Zuordnungsprüfung |
| `blind/interventions.json.gz` | Vertauschte Signale vor der Bewertung |
| `challenge/alignment.json` | Treffer und Abweisungen bei Störungen |
| `context/context.json` | Kontextabruf, Transfer und laufende Anwendung |
| `capacity/capacity.json` | Platzzahl, Wiederholung, Hinweis und Obergrenzen |
| `origin/assess/report.json` | Strenger Abgleich beider englischer Spalten |
| `origin/capacity/capacity.json` | Konflikte nach zusätzlicher Quellkontrolle |
| `application/SHA256SUMS` | Prüfsummen für Leser, Auswahl und Schwellen |

Die Reihenfolge der Zusatzversuche steht in [PLAN.md](PLAN.md),
[ALIGNMENT.md](ALIGNMENT.md), [CONTEXT.md](CONTEXT.md),
[CAPACITY.md](CAPACITY.md) und [ORIGIN.md](ORIGIN.md).
Die Wiederholung bündelt diese Schritte. Sie ändert nicht,
welche ersten Ergebnisse bei einer späteren Planung schon
bekannt waren. Alle Prüfsummen mit absoluten Pfaden gelten
für den jeweiligen Messordner.

## Lean

Im benachbarten Projekt `NERVA_Math` mit Lean 4.36.0 laufen
die folgenden Prüfungen.

```bash
lake build Research
lake env lean -DwarningAsError=true research/lean/Research/Model/Clarification.lean
python3 -B research/validation/check_catalog.py
bash check.sh
```

Zu KM-650 bis KM-674 dokumentiert
`research/investigations/Clarification.md` die Voraussetzungen.
Der lokale Kontrolllauf prüfte mit `#print axioms` alle 25
Sätze zusätzlich auf unbelegte Annahmen durch `sorry`.
Die 586 Verweise über die gesamte Wissenskarte wurden mit dem
neu gebauten Forschungsbereich aufgelöst. Die Aussagen über
das mathematische Modell und die Softwaretests sind getrennt.
