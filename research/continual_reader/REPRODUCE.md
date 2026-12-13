# Den Sprachwechsel wiederholen

[Ergebnisse](RESULTS.md) · [Anwendung](README.md) ·
[Hauptplan](PLAN.md) · [Paarbildung](PAIRS.md) ·
[Zusatz zur Worttrennung](BOUNDARIES.md)

## Eingaben und Umgebung

Die Befehle beginnen in `NERVA_Modell/research`. In der gleichen
Verzeichnisebene wie NERVA_Modell liegen NERVA und NERVA_Math.
Getestet unter Linux mit Rust 1.100.1, Python 3.12.16, NumPy 2.5.5
und PyArrow 26.0.1. Die Hauptmessung verwendet den Stand 73c3e57c
des Kerns und 89a330a3 von NERVA_Modell, jeweils mit dem lokalen
Forschungsbeispiel `examples/fast_memory.rs` samt Untermodulen.
Die Messung benötigt nur die CPU. Die Ausgabeordner müssen neu sein.
Verzeichnisse wegen der Prüfsummen nach dem Aufbau an ihrem Ort lassen.

Die Aufträge stammen aus [MTOP](https://aclanthology.org/2021.eacl-main.257/),
Facebook, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
Im [Originalarchiv](https://dl.fbaipublicfiles.com/mtop/mtop.zip) stehen
Lizenz und Erläuterungen in `mtop/LICENSE.txt` und `mtop/mtop-README.txt`.
Wir lesen Deutsch und Englisch, rechnen UTF-8-Bytepositionen in
Zeichenpositionen und Wortindizes um, vereinheitlichen die Schreibung
der Token und sortieren die äußeren Spannen. Exakt doppelte Markierungen
werden pro Auftrag einmal gewertet. Gewichte und Einzelantworten bleiben
privat. Das Archiv wird weder verändert noch ins Repository übernommen.

```bash
set -euo pipefail
umask 077
work="$(mktemp -d)"
export PYTHONPATH="$PWD" PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
python3.12 -m venv "$work/venv"
export PYTHON="$work/venv/bin/python"
"$PYTHON" -m pip install numpy==2.5.5 pyarrow==26.0.1
export CARGO_TARGET_DIR="$work/target"
cargo test --locked --release --example fast_memory
cargo build --locked --release --example fast_memory
export NERVA_LAB="$CARGO_TARGET_DIR/release/examples/fast_memory"
zip="$work/mtop.zip"
curl -fL https://dl.fbaipublicfiles.com/mtop/mtop.zip -o "$zip"
printf '%s  %s\n' 0c086500aed2ed48d3df383c91664b152e4a46e2adef6a635fa16d508ebaec0b "$zip" | sha256sum -c -
```

## Aufbau aus Trainingsdaten

```bash
for lang in de en; do
    ./continual_reader/monolingual.sh "$zip" "$lang" "$work/$lang"
done
gc="$work/de/contexts"
de="$work/de"
en="$work/en"
```

Alternativ sind `gc="$mtop/contexts"` und `de="$groups"` aus dem
[bisherigen deutschen Versuch](../category_memory/REPRODUCE.md)
verwendbar. Diese Stände waren die Quelle der Hauptmessung.
Der erste Schritt ermittelt Wortgruppen aus Trainingssätzen,
acht nach Wortfolge getrennte Vorhersagen für den Unterricht,
einen vollständigen Absichtsleser und einen Rollenleser je Sprache.
Die jeweils andere Sprache liefert nur den zusätzlichen Wortbestand
und die Vorschläge für ihren eigenen Rollenunterricht. Ihr fertig
trainierter Leser wird als separate Referenz ausgewertet.

## Beide Richtungen

```bash
export WORKERS=1
for lang in de en; do
    ./continual_reader/run.sh "$zip" "$gc" "$de" "$en" "$lang" "$work/from-$lang"
done
export NERVA_CONTINUAL="$work/from-de/model"
export NERVA_CONTINUAL_REVERSE="$work/from-en/model"
export NERVA_CONTINUAL_CLI="$PWD/continual_reader/ask.sh"
"$NERVA_CONTINUAL_CLI" --vergleich --erklaeren "What's the weather in London at 7am?"
"$PYTHON" -B -m unittest -v continual_reader.test_study
```

`WORKERS` steuert die Anzahl paralleler Varianten von eins bis sechs.
Für die Wiederholung wurden drei je Richtung verwendet. Die Zahl der
Prozesse verändert weder Lernreihenfolge noch Startzustand. Die
Trainingsschritte stehen im jeweiligen `steps.log`. Alle
Vorhersagen liegen vor der Auswahl in der Datei `blind.sha256`
fest. `scores/policy.json` enthält die Entwicklungswahl,
`scores/results.json` die Tests. Die Indizes lesen beim Abruf nur
die aktiven Kontakte aus SQLite. `app/app.json` vergleicht freie
Eingabe über einen regulären Ausdruck mit den vorgegebenen
Wortgrenzen. `app/words_test.json` prüft den nachträglich ergänzten
Zeichenleser. Für die freien Eingaben zählen identische Rollen
mit exakten Positionen im NFC-Text.

## Nachzählung in Lean

```bash
(
  cd ../../NERVA_Math
  lake build Research
  lake env lean -DwarningAsError=true research/lean/Research/Model/ContinualReader.lean
  python3 -B research/knowledge/render_map.py --check
  python3 -B research/validation/check_catalog.py
  for lang in de en; do
      input="$work/from-$lang/check"
      lake env lean -DwarningAsError=true --run research/validation/ReplayContinualReader.lean \
          "$input/observations.txt" >"$work/count-$lang.csv"
      cmp "$input/reference.csv" "$work/count-$lang.csv"
  done
  bash check.sh
)
```

Pro Testauftrag führt `verify.py` gleiche vollständige Antworten zu
einer Klasse zusammen. Die Klassennummer gilt nur innerhalb der Zeile.
Die erste Spalte kennzeichnet die Sprache, die zweite die Paarung,
die dritte gleiche aktive Eingänge. Es folgen das Ziel und neun
Antwortklassen in der Reihenfolge von `assessment.BASES` und
`fit.METHODS`. Der Lean-Prüfer verwirft doppelte Kennungen und
Änderungen unter vollständigem Schutz. Dies überprüft die Zählung
nach dem Export. Die Ermittlung der Eingänge und Klassen verbleibt
in Python.

## Diagnose beider Stufen und Stärke des Schutzes

Diese separaten Auswertungen entstanden nach dem Haupttest.
[Lesertausch](CROSS.md) und [Zählregel](TIMESCALE.md) verändern
den Hauptstand nicht.

```bash
for lang in de en; do
    s="$work/from-$lang"
    if [[ "$lang" == de ]]; then old="$de/readers"; else old="$en/readers"; fi
    d="$work/diagnosis-$lang"
    mkdir "$d"
    cross=("$PYTHON" -B -m continual_reader.cross)
    "${cross[@]}" predict "$NERVA_LAB" "$zip" "$s/course" "$s/direct/fit" "$s/local/fit" "$d"
    sha256sum "$d/hybrids.json.gz" >"$d/cross.sha256"
    "${cross[@]}" assess "$zip" "$lang" "$s/original" "$s/other" "$s/direct/blind" "$s/local/blind" "$d"
    scale=("$PYTHON" -B -m continual_reader.timescale)
    "${scale[@]}" train "$NERVA_LAB" "$s/course" "$old" "$s/local/fit" "$d"
    "${scale[@]}" predict "$NERVA_LAB" "$zip" "$s/course" "$d"
    sha256sum "$d/answers.json.gz" >"$d/answers.sha256"
    "${scale[@]}" measure "$zip" "$s/scores" "$s/original" "$s/local/blind" "$d" eval
    sha256sum "$d/decision.json" >>"$d/answers.sha256"
    "${scale[@]}" measure "$zip" "$s/scores" "$s/original" "$s/local/blind" "$d" test
    sha256sum --quiet -c "$d/"*.sha256
done
```

## Optionalen Vergleich in der Anwendung aktivieren

Die beiden neuen Verzeichnisse enthalten auch die bisherigen Stände.
Die Prüfsummen der Hauptmessung bleiben gültig.

```bash
for lang in de en; do
    s="$work/from-$lang"
    d="$work/diagnosis-$lang"
    bundle="$work/tool-$lang"
    variant=("$PYTHON" -B -m continual_reader.variant)
    "${variant[@]}" package "$s/course" "$s/model" "$s/model" "$d" "$bundle"
    "${variant[@]}" replay "$NERVA_LAB" "$zip" "$bundle" "$d" "$d"
    sha256sum "$d/coarse_text.json.gz" >"$d/text.sha256"
    "${variant[@]}" score "$zip" "$d"
    sha256sum --quiet -c "$d/text.sha256"
done
export NERVA_CONTINUAL="$work/tool-de"
export NERVA_CONTINUAL_REVERSE="$work/tool-en"
"$NERVA_CONTINUAL_CLI" --schwaecher --vergleich "What's the weather in London at 7am?"
"$PYTHON" -B -m unittest -v continual_reader.test_study
```
