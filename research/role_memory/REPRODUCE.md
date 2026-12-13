# Den Versuch wiederholen

[Ergebnisse](RESULTS.md) · [Werkzeug](README.md) ·
[ursprünglicher Plan](PLAN.md) · [Ergänzung](REFERENCE.md) ·
[Korrekturversuch](UPDATE.md) · [spätere Mischung](INTEGRATION.md) ·
[Kontrolle der Ausgaberegel](DECODER.md) · [Anwendung](APPLICATION.md)

## Umgebung und Eingaben

Arbeitsverzeichnis ist `NERVA_Modell/research`. Das Bibliotheksprojekt
steht in `../../NERVA`. Die geprüfte native Version verwendet
NERVA `73c3e57c`, Modellbasis `89a330a3` und das erweiterte Beispiel
`examples/fast_memory.rs` mit seinen Untermodulen, insbesondere
`allocation.rs` und `roles.rs`. Linux x86-64, Rust 1.100.1, Python
3.12.16, NumPy 2.5.5 und PyArrow 26.0.1. Die persönliche Ablage
nutzt `fcntl`. Rohe Daten, Gewichte und Ausgaben getrennt von den
Quellen unter privaten Rechten aufbewahren.

Zuerst den [CPU-Lauf zur Absichtserkennung](../allocation/REPRODUCE.md)
einschließlich `bash allocation/run.sh "$data" "$out"` durchführen
oder seine vorhandenen Ergebnisse verwenden. Die dort angegebenen
Variablen `work`, `data`, `out` und `PYTHON` gelten hier weiter.
Benötigt werden `$out/base/best.json.gz` und die drei deutschen
Parquet-Tabellen. Quelle ist [Amazon MASSIVE](https://huggingface.co/datasets/AmazonScience/massive/tree/ff6bd8e4b27c3543e4f8fe2108f32bb95a6f8740),
Amazon.com Inc. oder verbundene Unternehmen, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Die deutschen Wortfolgen werden normalisiert, annotierte Textspannen
in Wortpositionen umgerechnet und zu Unterrichtsereignissen verarbeitet.
[Prüfsummen und Aufteilung](../allocation/corpus.py) sind fest.

## Optional die Referenz erzeugen

Die folgende Stufe ist nur für Vergleiche nötig. Wie in der
[Anleitung zur Referenz](../allocation/REPRODUCE.md) enthält
`G` die Dateien `config.json`, `vocab.txt`, `model.safetensors`
und eine Datei `revision` mit dem Stand
[`bda804fa52cf5c8205159fb622a436291f88b38f`](https://huggingface.co/deepset/gelectra-base/tree/bda804fa52cf5c8205159fb622a436291f88b38f).
Das Gewicht hat SHA-256
`a09ebb3c73601ebcd66fcfc165d32fd00ae2d32a9b3a1da6b8ff6fcd502135a5`.
Der Interpreter `ENCODER_PYTHON` benötigt zusätzlich PyTorch
2.10.0+cu128, Transformers 4.53.3, Tokenizers 0.21.4 und Safetensors.
Die beiden Läufe nutzten eine RTX 3060 mit bfloat16 im Training.
Bei CPU-Ausführung eine andere Numerik erwarten. Die Modelle dürfen
für die Kontrolle der Ausgaberegel nur mit derselben Rechenart wie
bei ihrer ersten Prüfung geladen werden.

```bash
set -euo pipefail
umask 077
export CUBLAS_WORKSPACE_CONFIG=:4096:8 TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1
export DEVICE=cuda
for rate in 1 10; do
    dest="$work/joint-$rate"
    mkdir "$dest" "$dest/reload"
    "$ENCODER_PYTHON" -B -m role_memory.reference "$data" "$G" "$dest" \
        --device "$DEVICE" --head-rate "$rate"
    "$ENCODER_PYTHON" -B -m role_memory.reference "$data" "$G" "$dest/reload" \
        --device "$DEVICE" --restore "$dest"
    cmp "$dest/reference.json.gz" "$dest/reload/reference.json.gz"
done
```

Beide Ausgänge sind neu initialisiert. Startwert 14003,
12 Durchgänge, Stapelgröße 32. Die zweite Variante erhöht die
maximale Lernrate der Ausgänge von 0,00003 auf 0,0003.
Die Wahl der Epoche und des Laufs richtet sich nach vollständigen
Entwicklungstreffern. Die ursprüngliche Metadatendatei des ersten
Laufs entstand vor Ergänzung des Felds `head_rate`. Beide
gespeicherten Zustände ergaben nach Neustart wieder exakt dieselben
Testantworten wie zuvor.

## Vollständiger CPU-Lauf

Wenn `NERVA_LAB` als absoluter Pfad zum getesteten Rust-Programm
gesetzt ist, entfällt der Neubau. Andernfalls baut das Skript
das Beispiel in einem eigenen Ordner und führt die Rust-Tests aus.
Eine ältere Programmdatei ohne die Operation `roles` muss zuvor
aus der Umgebungsvariable entfernt werden. Bei vorhandenen
Referenzen die beiden Ordner in der Reihenfolge 1 und 10 übergeben.

```bash
set -euo pipefail
umask 077
study="$work/roles"
refs=()
if [[ -d "$work/joint-1" && -d "$work/joint-10" ]]; then
    refs=("$work/joint-1" "$work/joint-10")
fi
bash role_memory/run.sh "$data" "$out/base" "$study" "${refs[@]}"
export NERVA_LAB="${NERVA_LAB:-$study/target/release/examples/fast_memory}"
export NERVA_TASK="$study/application"
bash role_memory/ask.sh --tokens 'Wie wird das Wetter morgen in Berlin?'
(cd "$study" && sha256sum --quiet -c SHA256SUMS ./*.sha256)
```

Vor der ersten Auswertung werden Unterricht, Auswahl,
Vorhersagen und Korrekturen mit Prüfsummen gesichert. Die
Nachversuche sind als solche zu lesen, auch wenn sie hier
im selben Skript ablaufen. Die Eingangslisten der Prüfsummen
beziehen sich auf die absoluten Pfade des Laufs.

Mit beiden Referenzen anschließend die Ausgaberegel prüfen.

```bash
export ENCODER_PYTHON DEVICE
control="$work/decoder"
bash role_memory/compare.sh "$data" "$G" "$work/joint-1" "$work/joint-10" "$study" "$control"
(cd "$control" && sha256sum --quiet -c SHA256SUMS ./*.sha256)
```

## Wichtige Dateien

| Unterordner | Inhalt |
| --- | --- |
| `contexts` | Acht Schätzungen außerhalb der jeweiligen Trainingsgruppe |
| `trained` | Fünf Rollenmodelle, Wahl und Kontakte in `selection.json` |
| `blind` | Antworten vor der ersten gemeinsamen Bewertung |
| `revision` | Kontrollierte Welten, Verlauf und Platzbedarf |
| `transfer` | Unterricht aus Entwicklungsfehlern, Ausgabe vor Bewertung |
| `primary` | Hauptvergleich mit den ursprünglich gewählten Ausgängen |
| `calibration` | Auswahl aus 25 Mischungen und drei Korrekturfolgen |
| `mixed` | Nachträgliche Kombination und paarweise Vergleiche |
| `application` | Benötigte Zustände und Einstellungen für den Abruf |
| `personal` | Satz- und Wortkorrekturen am kombinierten Modell |
| `$control/choice` | Auswahl der Ausgaberegel für GELECTRA |
| `$control/answers` | Gesicherte Antworten der Zusatzkontrolle |
| `$control/results` | Vollständige Treffer, F1-Differenzen und Zerlegung nach Absicht |

In `primary/report.json` und `mixed/report.json` stehen
`gelectra1` und `gelectra2` für die beiden ursprünglichen Läufe.
In der separaten Zusatzkontrolle gibt es nur **eine** übergebene
Referenz, dort heißt die ausgewählte Ausgabe `gelectra1`.
`grammar` ist die Variante ohne Verschiebung. `single_bias` und
`dual_bias` fallen bei der beobachteten Wahl zusammen.

## Tests und Integrität

```bash
export NERVA_TASK_CLI="$PWD/role_memory/ask.sh" NERVA_TASK_STUDY="$study" MASSIVE_DE="$data"
"$PYTHON" -B -m unittest -v role_memory.test_study
(cd ../../NERVA_Math && lake build Research && python3 -B research/validation/check_catalog.py)
(cd ../../NERVA_Math && bash check.sh)
```

Die Prüfsummen der versiegelten Dateien dienen dem lokalen
Vergleich. Eine abweichende Plattform oder Kompressionsbibliothek
kann die Dateihashes ändern.

| Inhalt | SHA-256 |
| --- | --- |
| Erste NERVA-Antworten | `f3acab6c5bc56b7de3c88b873b56394e5b0fece827ca8f8750a740a168bd44fe` |
| Kombination und Adressversuche | `e9e0e988f3f7ff5563517ce8ce92af66b511f8aa30b4f68e45c63cb77429149c` |
| Zweite lokale Referenz | `3259f6cffdcb6fc614581f88d035aa72ecdb2a57be2d7d0435f68094e614c528` |
| Referenz mit neuer Ausgaberegel | `56ec57bc65fea855040d7411c7bc3d4fd8250131c468e60430f15c36ec4069fe` |
