# Wortgruppen und Rollen reproduzieren

[Anwendung](README.md) · [Ergebnisse](RESULTS.md)

Die Befehle beginnen in `NERVA_Modell/research` unter Linux.
Voraussetzung ist der [Versuch zu Teilaufträgen](../segment_memory/REPRODUCE.md)
einschließlich der beiden Abschnitte zu Voraussetzungen und Anwendung.
Die vollständigen vorherigen Läufe wegen der Prüfsummen an Ort und
Stelle lassen. `PYTHON`, `NERVA_LAB` und die Verzeichnisse im Folgenden
sind absolute Pfade. Getestet mit Python 3.12.16, NumPy 2.5.5,
PyArrow 26.0.1 und dem bisherigen Rust-Programm `fast_memory`.
Für die neuen Modelle genügt die CPU.

* [MTOP](https://aclanthology.org/2021.eacl-main.257/) von Facebook
  unter [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
  liefert das deutsche Archiv `zip`. Die Wortgrenzen und die
  normalisierten Teilaufträge werden wie zuvor umgerechnet.
  `mtop` enthält den Rückwegversuch, `spans` die Teilaufträge,
  `ref` die frühere externe Vorhersage oder `-`.
* [MASSIVE](https://huggingface.co/datasets/AmazonScience/massive/tree/ff6bd8e4b27c3543e4f8fe2108f32bb95a6f8740)
  von Amazon.com Inc. oder verbundenen Unternehmen unter
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) liefert
  die deutschen Tabellen in `data`. Die Texte werden wie zuvor in
  Wörter und Rollenbereiche aufgeteilt. `study` enthält den früheren
  Rollenversuch, `other` den späteren Lauf mit zwei Leserichtungen,
  `mref` die externe Vorhersage oder `-`.
* Alle neuen Ausgaben in einem privaten Ordner `work` außerhalb
  der Repositories erzeugen. Das Skript [run.sh](run.sh) erwartet
  jeweils einen frischen Zielpfad. `-` lässt nur den externen
  Vergleich weg. Für die spätere Gegenüberstellung ganzer Bäume muss
  auch der vorherige Versuch die MTOP-Referenz enthalten.

## 1. Hauptvergleich und Nachversuch mit unbekannten Wörtern

```bash
set -euo pipefail
umask 077
export PYTHON NERVA_LAB PYTHONPATH="$PWD" PYTHONNOUSERSITE=1
export PYTHONDONTWRITEBYTECODE=1 PYTHONSAFEPATH=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3 MKL_NUM_THREADS=3
groups="$work/groups-mtop"
second="$work/groups-massive"
bash category_memory/run.sh "$zip" "$spans" "$mtop/contexts" "$groups" "$ref"
bash category_memory/run.sh "$data" "$other" "$study/contexts" "$second" "$mref"
for dir in "$groups" "$second"; do
    (cd "$dir" && sha256sum --quiet -c SHA256SUMS ./*.sha256)
done
export NERVA_SEGMENTS="$spans/model" NERVA_SEGMENTS_MASSIVE="$other/model"
export NERVA_CATEGORIES="$groups/model" NERVA_CATEGORIES_MASSIVE="$second/model"
./category_memory/ask.sh --massive --sicht gruppen --erklaeren 'Wie wird das Wetter am Freitag in Berlin?'
```

| Unterordner | Inhalt |
|---|---|
| `words` | Profile, Startwörter, Zuteilungen bis Schritt 16 und eingefrorenes Wörterbuch |
| `readers` | Fünf Zusatzleser mit Lernstatistik |
| `meter`, `development` | Bisherige Ströme und Auswahl auf Entwicklung |
| `baseline`, `blind`, `grade` | Bisherige Testströme, gesicherte Ausgaben und nachträgliche Auswertung |
| `stable` | Fortsetzung der Gruppierung bis zum Stillstand und Export für Lean |
| `model` | Kontaktindex, Gruppenzentren und Konfiguration für Abfragen |
| `local`, `temporary`, `contrast` | Wahl, Ausgabe und Bewertung des situationsabhängigen Abrufs |

Für eine Abfrage genügen die passenden beiden Modellordner,
Python-Module, Laufzeitumgebung und `NERVA_LAB`. Der Versuchsablauf
verwendet die Testziele erst nach Sicherung der jeweiligen Vorhersagen.
Für einen zweiten Lauf beide Zielpfade ändern. Bei identischen
Voraussetzungen die je 27 Nutzdateien in den Unterordnern mit
`cmp` vergleichen. Die Eingangslisten enthalten absolute Pfade.

## 2. Mathematik, Übertragungsgrenzen und Abfrageprogramm

```bash
math="$(cd ../../NERVA_Math && pwd)"
(cd "$math" && lake build Research && python3 -B research/validation/check_catalog.py)
run_category() {
    local module="$1"
    shift
    "$PYTHON" -B -m "category_memory.$module" "$@"
}
for dir in "$groups" "$second"; do
    if [[ "$dir" == "$groups" ]]; then
        source_data="$zip"
        previous="$spans"
    else
        source_data="$data"
        previous="$other"
    fi
    extra="$dir-check"
    mkdir "$extra" "$extra/lean" "$extra/bound" "$extra/app"
    run_category verify "$math" "$dir/stable" "$extra/lean"
    run_category bound predict "$source_data" "$dir/words" "$dir/stable" "$extra/bound"
    run_category application predict "$NERVA_LAB" "$source_data" "$previous" "$dir/model" \
        "$dir/blind" "$dir/temporary" "$extra/app"
    (cd "$extra" && sha256sum bound/*.gz app/*.gz >answers.sha256)
    run_category bound assess "$source_data" "$dir/words" "$dir/stable" "$extra/bound" "$extra/bound"
    if [[ -f "$source_data" ]]; then
        run_category application assess "$source_data" "$extra/app" "$extra/app"
    fi
    (cd "$extra" && sha256sum --quiet -c answers.sha256 && sha256sum */* >SHA256SUMS)
done
export NERVA_CATEGORY_CLI="$PWD/category_memory/ask.sh"
"$PYTHON" -B -m unittest -v category_memory.test_study
```

Die Lean-Umgebung des Schwesterprojekts muss eingerichtet sein.
[verify.py](verify.py) startet `research/validation/ReplayCategoryMemory.lean`
mit den aktiven Eingängen, Massen, Startindizes und Siegerfolgen.
Es fordert die Ablehnung eines falschen Siegers und einer falschen
Adresse. Die Übersetzung der Rohtexte, die nativen Ströme und das
Rollenlernen bleiben außerhalb des Beweises. `bash check.sh` in
`NERVA_Math` prüft das übrige Projekt zusätzlich. Zwei der
16 Python-Tests brauchen das Rust-Programm bzw. beide Anwendungen.

## 3. Schreibung und Lernzeit

Die folgenden Zusatzkontrollen nutzen die Variablen und die Funktion
`run_category` aus den vorigen Abschnitten. Sie ändern das verfügbare
Abfrageprogramm nicht.

```bash
case_dir="$work/groups-case"
mkdir "$case_dir" "$case_dir/reader" "$case_dir/blind"
run_category train "$NERVA_LAB" "$zip" "$mtop/contexts" "$groups/words" \
    "$case_dir/reader" --lowercase-forms
run_category case predict "$NERVA_LAB" "$zip" "$spans" "$groups/baseline" \
    "$groups/words" "$groups/readers" "$case_dir/reader" "$case_dir/blind"
(cd "$case_dir" && sha256sum reader/* blind/* >answers.sha256)
run_category case assess "$zip" "$data" "$groups/words" "$groups/blind" "$case_dir/blind" "$case_dir"
(cd "$case_dir" && sha256sum --quiet -c answers.sha256 && sha256sum answers.sha256 results.json >SHA256SUMS)

for dir in "$groups" "$second"; do
    if [[ "$dir" == "$groups" ]]; then
        source_data="$zip"
        previous="$spans"
        context="$mtop/contexts"
    else
        source_data="$data"
        previous="$other"
        context="$study/contexts"
    fi
    series="$dir-stages"
    mkdir "$series"
    run_category stages fit "$NERVA_LAB" "$source_data" "$context" "$dir/words" \
        "$dir/stable" "$dir/readers" "$series"
    run_category stages predict "$NERVA_LAB" "$source_data" "$previous" "$dir/baseline" \
        "$series" "$dir/blind" "$series"
    (cd "$series" && sha256sum */* stages.json stages.json.gz >answers.sha256)
    run_category stages assess "$source_data" "$series" "$series"
    (cd "$series" && sha256sum --quiet -c answers.sha256 && sha256sum answers.sha256 results.json >SHA256SUMS)
done
```

Die Überschneidungen in Abschnitt 8 der [Ergebnisse](RESULTS.md)
lassen sich direkt aus den gesicherten Ausgaben nachzählen. Pro
Korpus werden die Anzahl geänderter Antworten, die Zahl ohne
einzeln ausreichenden Teil und die Zahl ohne ausreichende
Teilmenge von einem oder zwei Teilen ausgegeben.

```bash
"$PYTHON" -B - "$groups-change" "$second-change" <<'PY'
import gzip, json, pathlib, sys
for root in sys.argv[1:]:
    with gzip.open(pathlib.Path(root) / "contacts/contacts.json.gz") as stream:
        doc = json.load(stream)
    a = doc["answers"]
    ids = [i for i,n in enumerate(doc["counts"]) if n == 0 and a["000"][i] != a["111"][i]]
    def missing(keys):
        return sum(all(a[k][i] != a["111"][i] for k in keys) for i in ids)
    one = ["100","010","001"]
    print(len(ids), missing(one), missing(one + ["110","101","011"]))
PY
```

[case.py](case.py) verändert ausschließlich die Formmerkmale des
zusätzlichen Lesers. [stages.py](stages.py) vergleicht den Leser
nach 16 Aktualisierungen einschließlich aller Kontakte byteweise
mit dem Hauptversuch. Derselbe Stand muss bei der erneuten Abfrage
dieselben äußeren Antworten und auf MTOP dieselben Bäume liefern.

## 4. Einflüsse von Gruppenzuordnung und Kontakten

[drift.py](drift.py) tauscht die Wörterbücher zur Abfrage,
[contacts.py](contacts.py) drei Gruppen von Eingängen mit ihren
Kontakten. Für die Mischungen gilt die Reihenfolge Wortmerkmale,
Gruppenmerkmale, Übergänge. Null steht jeweils für Schritt 16,
eins für den stabilen Stand. Der zweite Versuch wertet nur Sätze
mit unveränderten Gruppenpaaren aus.

```bash
for dir in "$groups" "$second"; do
    if [[ "$dir" == "$groups" ]]; then source_data="$zip"; else source_data="$data"; fi
    series="$dir-stages"
    change="$dir-change"
    mkdir "$change" "$change/drift" "$change/contacts"
    run_category drift predict "$NERVA_LAB" "$source_data" "$dir/baseline" "$series" "$change/drift"
    run_category contacts predict "$NERVA_LAB" "$source_data" "$dir/baseline" "$series" \
        "$change/drift" "$change/contacts"
    (cd "$change" && sha256sum */*.gz >answers.sha256)
    for check_part in drift contacts; do
        run_category "$check_part" assess "$source_data" "$change/$check_part" "$change/$check_part"
    done
    (cd "$change" && sha256sum --quiet -c answers.sha256 && sha256sum answers.sha256 */results.json >SHA256SUMS)
done
```
