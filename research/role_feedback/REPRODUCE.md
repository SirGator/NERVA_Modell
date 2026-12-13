# Wiederholung der Versuche

[Werkzeug](README.md) · [Ergebnisse](RESULTS.md) ·
[Hauptplan](PLAN.md) · [Stabilität](STABILITY.md) ·
[Sequenzregel](PATHS.md) · [Angebote](OFFERS.md) · [Rollenwahl](CHOICE.md)

Die folgenden Befehle beginnen in `NERVA_Modell/research`.
Benötigt werden die Bibliothek in `../../NERVA` und für die
Beweisprüfung das Schwesterprojekt `../../NERVA_Math`.
Gemessen unter Linux x86-64 mit Rust 1.100.1, Python 3.12.16,
NumPy 2.5.5 und PyArrow 26.0.1. Die isolierte ausführbare Datei
entstand mit NERVA `73c3e57c`, Modellbasis `89a330a3` und den lokalen
Erweiterungen in `examples/fast_memory.rs` samt Untermodulen.
Private Messungen, Gewichte und Ausgaben getrennt von Git aufbewahren.

## 1. MTOP vorbereiten

Die deutsche Teilmenge stammt aus [MTOP von Li et al.](https://aclanthology.org/2021.eacl-main.257/),
Facebook, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
Das [Archiv](https://dl.fbaipublicfiles.com/mtop/mtop.zip) enthält
`mtop/LICENSE.txt` und `mtop/mtop-README.txt`. Die Verarbeitung
konvertiert UTF-8-Bytepositionen in Wort- und Zeichenpositionen,
normalisiert Token und sortiert die flachen Spannen. Exakt doppelte
Spannen werden einmal gezählt. Anfragen bleiben erhalten.
[corpus.py](corpus.py) prüft den Hash des Archivs.

```bash
set -euo pipefail
umask 077
work="$(mktemp -d)"
zip="$work/mtop.zip"
curl -fsSL --retry 3 https://dl.fbaipublicfiles.com/mtop/mtop.zip -o "$zip"
printf '%s  %s\n' 0c086500aed2ed48d3df383c91664b152e4a46e2adef6a635fa16d508ebaec0b "$zip" | sha256sum -c -
python3.12 -m venv "$work/python"
export PYTHON="$work/python/bin/python"
"$PYTHON" -m pip install numpy==2.5.5 pyarrow==26.0.1
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3 MKL_NUM_THREADS=3
export CARGO_TARGET_DIR="$work/target"
cargo test --release --example fast_memory --locked
cargo build --release --example fast_memory --locked
export NERVA_LAB="$CARGO_TARGET_DIR/release/examples/fast_memory"
ref=-
```

Der oben angelegte Ordner ist temporär. Für dauerhafte Ergebnisse
ein eigenes privates Verzeichnis als `work` wählen. Wenn
`NERVA_LAB` fehlt, baut `run.sh` das Beispiel im Zielverzeichnis
selbst. Ein vorhandener absoluter Pfad muss auf eine Version mit
`feedback` und `trajectory` zeigen.

## 2. Optional die Vergleichsausgaben erzeugen

Mit `ref=-` entfällt der Encoder. Das Training und der Abruf der
NERVA-Modelle sind davon unabhängig. Die beiden Auswertungen gegen
die Referenz sowie die zugehörigen Dateien für Lean benötigen einen
Ordner mit `reference.json.gz`.

Verglichen wird mit einem separat angepassten
[deutschen GELECTRA-Encoder](https://huggingface.co/deepset/gelectra-base/tree/bda804fa52cf5c8205159fb622a436291f88b38f).
Die Variable `ENCODER_PYTHON` zeigt auf einen zweiten Interpreter
mit den CPU-Abhängigkeiten sowie PyTorch 2.10.0+cu128,
Transformers 4.53.3, Tokenizers 0.21.4 und Safetensors.
Der gemessene Lauf verwendete eine RTX 3060 mit bfloat16 im Training.
`--device cpu` ist möglich, kann aber die Ergebnisse verändern.

```bash
G="$work/gelectra"
mkdir "$G"
revision=bda804fa52cf5c8205159fb622a436291f88b38f
printf '%s\n' "$revision" >"$G/revision"
for file in config.json vocab.txt model.safetensors; do
    curl -fsSL --retry 3 "https://huggingface.co/deepset/gelectra-base/resolve/$revision/$file" -o "$G/$file"
done
printf '%s  %s\n' a09ebb3c73601ebcd66fcfc165d32fd00ae2d32a9b3a1da6b8ff6fcd502135a5 "$G/model.safetensors" | sha256sum -c -
export CUBLAS_WORKSPACE_CONFIG=:4096:8 TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1
export DEVICE=cuda
trained="$work/gelectra-trained"
ref="$work/gelectra-predictions"
mkdir "$trained" "$ref" "$work/reload"
"$ENCODER_PYTHON" -B -m role_feedback.reference "$zip" "$G" "$trained" --device "$DEVICE"
for dest in "$ref" "$work/reload"; do
    "$ENCODER_PYTHON" -B -m role_feedback.reference "$zip" "$G" "$dest" --device "$DEVICE" --trained "$trained"
done
cmp "$ref/reference.json.gz" "$work/reload/reference.json.gz"
```

Die Referenz umfasst 109 538 566 Parameter mit zwei neuen Ausgängen.
Startwert 15003, zwölf Durchgänge, Stapelgröße 32, maximale
Lernraten 0,00003 und 0,0003 für Encoder und Ausgänge.
Epoche zwölf erreicht lokal 1 287 vollständige Entwicklungstreffer.
Die gemeinsame Grammatik ohne Verschiebung erhöht das auf 1 303
und wird gewählt. Ein erneutes Laden liefert dieselben Testantworten.
Das Vortraining und der Rechenaufwand unterscheiden sich zwischen
den Modellen. Die Referenz liefert keine Eingänge an NERVA.

## 3. MTOP lernen, anwenden und nachprüfen

```bash
mtop="$work/mtop"
bash role_feedback/run.sh "$zip" "$ref" "$mtop"
export NERVA_FEEDBACK="$mtop"
bash role_feedback/ask.sh --erklaeren 'Wo in Berlin arbeitet Jana?'
bash role_feedback/followup.sh "$zip" "$mtop" "$work/mtop-extra"
for dest in "$mtop" "$work/mtop-extra"; do
    (cd "$dest" && sha256sum --quiet -c SHA256SUMS ./*.sha256)
done
```

Die Zielordner werden neu angelegt. Im Hauptversuch sichern
Prüfsummen zuerst die Wahl auf Entwicklung, dann beide
Vorhersagen und die Rückmeldungen vor der Auswertung. Der
anschließende Vergleich ganzer Pfade entstand nach der ersten
Bewertung. Die weiteren Prüfungen verwenden dieselben Gewichte.
Die Prüfsummen der Eingaben beziehen sich auf die absoluten Pfade
des Laufs. Zum Wiederholen stets frische Zielordner verwenden.

## 4. Optional MASSIVE mit dem bisherigen Ausgangspunkt

Quelle ist [Amazon MASSIVE](https://huggingface.co/datasets/AmazonScience/massive/tree/ff6bd8e4b27c3543e4f8fe2108f32bb95a6f8740),
Amazon.com Inc. oder verbundene Unternehmen, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Die deutschen Texte werden in normalisierte Wörter und markierte
Wortspannen überführt. Die Prüfsummen stehen in
[allocation/corpus.py](../allocation/corpus.py).

Die [Anleitung zum früheren Rollenversuch](../role_memory/REPRODUCE.md)
liefert `data` mit drei deutschen Parquet-Tabellen, `study` mit
den alten Gewichten, den acht Schätzungen und den gemischten
Antworten sowie optional `control` mit der auf Entwicklung gewählten
GELECTRA-Ausgabe aus zwei Läufen und der Decoderkontrolle. Diese
Schritte können in einer anderen Shell laufen. Für die folgenden
Befehle die absoluten Pfade übernehmen und das **neue** Rust-Programm
aus Schritt 1 verwenden.

```bash
mref=-
if [[ -n "${control:-}" && -f "$control/answers/reference.json.gz" ]]; then
    mref="$control/answers"
fi
massive="$work/massive"
bash role_feedback/run.sh "$data" "$mref" "$massive" "$study"
export NERVA_FEEDBACK_MASSIVE="$massive"
bash role_feedback/ask.sh --massive --json 'Spiele Musik von Adele'
bash role_feedback/followup.sh "$data" "$massive" "$work/massive-extra"
for dest in "$massive" "$work/massive-extra"; do
    (cd "$dest" && sha256sum --quiet -c SHA256SUMS ./*.sha256)
done
```

## 5. Prüfungen und Dateien

```bash
export NERVA_FEEDBACK_CLI="$PWD/role_feedback/ask.sh"
if [[ -z "${NERVA_FEEDBACK_MASSIVE:-}" ]]; then unset NERVA_FEEDBACK_CLI; fi
"$PYTHON" -B -m unittest -v role_feedback.test_study
math="$(cd ../../NERVA_Math && pwd)"
(cd "$math" && lake build Research && python3 -B research/validation/check_catalog.py)
for name in mtop massive; do
    run="$work/$name"
    if [[ -f "$run/results/trials.csv" ]]; then
        mkdir "$run-lean"
        "$PYTHON" -B -m role_feedback.verify "$math" "$run/results" "$run-lean"
    fi
done
```

Die zwei Terminaltests benötigen beide gelernten Modelle.
Die Abdeckung der Ausgabekanäle lässt sich nach der Bewertung
an den Markierungen der jeweiligen Testmenge nachprüfen.

```bash
"$PYTHON" -B - "$zip" "$mtop" <<'PY'
import json, sys
from pathlib import Path
from role_feedback.corpus import sample
info = json.loads((Path(sys.argv[2]) / "models/readers.json").read_text())
_, truth, _ = sample(Path(sys.argv[1]), "test", True)
print([intent for intent, _ in truth.values() if intent not in info["intents"]])
print([r for _, spans in truth.values() for _, _, r in spans if r not in info["roles"]])
PY
```

Der vollständige isolierte Mathematiklauf verwendet zusätzlich
`bash check.sh` im Schwesterprojekt. Die ausführbare Nachrechnung
in [ReplayRoleFeedback.lean](../../../NERVA_Math/research/validation/ReplayRoleFeedback.lean)
prüft alle gemessenen Hauptentscheidungen und die Schutzschwellen.
Der Gegenversuch kippt das erste Wechselbit und verlangt eine
Ablehnung. Die Ausgabe des unveränderten Laufs steht in `replay.csv`.

| Datei oder Verzeichnis | Inhalt |
| --- | --- |
| `contexts` | Acht Vorhersagesätze mit ausgeschlossener eigener Wortgruppe, auf MASSIVE aus dem früheren Lauf |
| `models/readers.json` | Kategorien, Kanäle, Kontaktzahlen und Signaturen |
| `development/policy.json` | Schwellen, Wechsel und Wahl des Rückwegs |
| `blind` | Erste Angebote, Differenzen und Antworten ohne Prüfziele |
| `results/report.json`, `results/trials.csv` | Hauptauswertung mit Referenz, Eingabe für die Lean-Nachrechnung |
| `trajectory/training.json` | Belegung und Änderungen je Lerndurchgang |
| `tuning/choice.json` | Beide Gitter mit je 25 Kombinationen und Anwendungswahl |
| `predictions/paths.json.gz` | Antworten mit unveränderter oder aktualisierter Rollenfolge |
| `assessment/paths.json` | Paarweise Vergleiche der Sequenzregeln mit Referenz |
| Zusatzordner `application.json` | Abruf mit vorgegebenen Wörtern und freier Trennung |
| Zusatzordner `offers.json` | Obergrenzen bei vier Angeboten und Zerlegung der Fehler |
| Zusatzordner `second.json`, `evaluation.json` | Wahl und Prüfung der zweiten Rollenfolge |
