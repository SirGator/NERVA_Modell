# Den Versuch wiederholen

[Anwendung](README.md) · [Ergebnisse](RESULTS.md)

Die Befehle beginnen in `NERVA_Modell/research` auf Linux.
Alle Daten, Modelle und Anfragen bleiben in einem privaten Ordner
außerhalb der Repositories. Verwendet wurden Rust 1.100.1, Python
3.12.16, NumPy 2.5.5 und PyArrow 26.0.1. Die neuen Versuche laufen
auf der CPU. Die [bereits erzeugten Vergleichsausgaben](../role_feedback/REPRODUCE.md)
von GELECTRA können optional eingelesen werden. Sie liefern keine
Signale an die primären Leser.

## Voraussetzungen

1. Den ersten und dritten Schritt der [Anleitung zu role_feedback](../role_feedback/REPRODUCE.md)
   für den deutschen MTOP-Lauf verwenden. Benötigt werden das
   geprüfte Archiv `zip`, das Verzeichnis `mtop` nach
   `role_feedback/run.sh`, der private Arbeitsordner `work` und die
   absoluten Pfade `PYTHON` und `NERVA_LAB`. Der zusätzliche Lauf
   `followup.sh` kann entfallen. `ref=-` überspringt GELECTRA,
   andernfalls enthält `ref` die Datei `reference.json.gz` aus
   Schritt zwei. Für die Reproduktion der Vergleichszahlen dieselbe
   Referenz verwenden. Die Wahl der Leser funktioniert ohne sie.
2. Für den zweiten Korpus zusätzlich Schritt vier derselben
   Anleitung und den dort genannten [MASSIVE-Lauf](../role_memory/REPRODUCE.md)
   durchführen. `data` enthält die drei deutschen Tabellen, `study`
   die früheren Kontextvorhersagen, `massive` den späteren
   Rückwegversuch, `mref` die separate Referenz oder `-`.
3. Alle Verzeichnisse mit Eingabeprüfsummen am ursprünglichen Ort
   lassen. Der neue Versuch prüft die alten Prüfsummen und die
   Entscheidungen auf Entwicklung. Er erwartet die festgehaltenen
   Varianten für beide Korpora und den vollständigen inneren Leser
   bei MTOP. Eine abweichende Auswahl bricht den Aufbau sichtbar ab.

[MTOP](https://aclanthology.org/2021.eacl-main.257/) stammt von
Facebook, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
Das [Archiv](https://dl.fbaipublicfiles.com/mtop/mtop.zip) enthält
die Lizenz. Hier werden deutsche Wortpositionen umgerechnet und
die Bäume in sortierte Geschwister mit normalisierten Blattwerten
überführt. [MASSIVE](https://huggingface.co/datasets/AmazonScience/massive/tree/ff6bd8e4b27c3543e4f8fe2108f32bb95a6f8740)
stammt von Amazon.com Inc. oder verbundenen Unternehmen,
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Die deutschen Texte werden in Wörter und markierte Bereiche zerlegt.
Die Hashprüfungen stehen in [role_feedback/corpus.py](../role_feedback/corpus.py)
und [allocation/corpus.py](../allocation/corpus.py).

## Lernen und Anwenden

```bash
set -euo pipefail
umask 077
export PYTHON NERVA_LAB PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD" PYTHONSAFEPATH=1
spans="$work/segments-mtop"
bash segment_memory/run.sh "$zip" "$mtop" "$spans" "$ref"
(cd "$spans" && sha256sum --quiet -c SHA256SUMS ./*.sha256)
export NERVA_SEGMENTS="$spans/model"
./segment_memory/ask.sh --erklaeren 'Erinnere mich daran, Oma morgen anzurufen'
./segment_memory/ask.sh --json 'Erinnere mich morgen daran, meine Mutter anzurufen'
```

Der zweite Lauf ist optional und verwendet eine eigene Auswahl.

```bash
other="$work/segments-massive"
bash segment_memory/run.sh "$data" "$massive" "$other" "$mref" "$study/contexts"
(cd "$other" && sha256sum --quiet -c SHA256SUMS ./*.sha256)
export NERVA_SEGMENTS_MASSIVE="$other/model"
./segment_memory/ask.sh --massive --json 'Spiele Musik von Adele'
```

[run.sh](run.sh) verwendet für jedes Training einen neuen Zielordner.
Es speichert nacheinander Lernzustände, Einstellungen, Vorhersagen
und Ergebnisse. Es liest die Testziele zur Bewertung auch dann,
wenn keine externe Referenz vorliegt. Für die Anwendung genügen
das jeweilige Unterverzeichnis `model`, das Rust-Programm, die
Python-Module und ihre Laufzeitumgebung.

| Unterordner | Inhalt |
|---|---|
| `readers`, `development`, `blind` | Äußere Leser, Entwicklungswahl, feste Vorhersagen |
| `inner`, `policy`, `trees` | Teilaufträge, Wahl der Auslösung, erste Bäume |
| `links`, `decision`, `joined` | Getrennte Wortstücke, Verbindungswahl und Bäume |
| `results` | Äußere Treffer, Baumvergleich und Kopiergrenzen |
| `model` | Kontaktindex und die ausgewählten inneren Leser |
| `application` | Prüfung der öffentlichen Ausgabe und der freien Worttrennung |

Die drei Schritte für innere Bäume und Verbindungen entfallen
bei MASSIVE. Die folgenden Analysen werden getrennt ausgeführt,
damit die zusätzliche Auswertung mit vorgegebenen äußeren Antworten
eindeutig von den gesicherten Anwendungsergebnissen getrennt bleibt.

## Diagnose und mathematische Prüfung

```bash
diag="$work/segments-diagnosis"
mkdir "$diag"
"$PYTHON" -B -m segment_memory.diagnosis "$NERVA_LAB" "$zip" "$spans" "$diag"
(cd "$diag" && sha256sum intervention.json.gz diagnosis.json >SHA256SUMS)
math="$(cd ../../NERVA_Math && pwd)"
(cd "$math" && lake build Research && python3 -B research/validation/check_catalog.py)
mkdir "$work/segments-check"
"$PYTHON" -B -m segment_memory.verify "$math" "$zip" "$spans/joined" \
    "$spans/results" "$work/segments-check"
"$PYTHON" -B -m segment_memory.verify_tree "$math" "$zip" "$diag" "$work/segments-check"
(cd "$diag" && sha256sum --quiet -c SHA256SUMS)
(cd "$spans" && sha256sum --quiet -c SHA256SUMS ./*.sha256)
```

[SegmentMemory](../../../NERVA_Math/research/lean/Research/Model/SegmentMemory.lean)
beweist unter anderem das Kriterium für beliebig viele geordnete
Wortstücke. Die erste Nachrechnung verwendet extrahierte Wortnummern
und übergebene Trefferbits. Sie erwartet 3 549, 3 429, 3 519,
2 440 und 2 468. Zwei fehlerhafte Eingaben müssen abgewiesen werden.

[TreeAssembly](../../../NERVA_Math/research/lean/Research/Model/TreeAssembly.lean)
formalisiert den Abruf intakter Teilbäume und den begrenzten Aufbau
aus lokalen Regeln. Die zweite Nachrechnung bekommt Baum-, Form- und
Regelnummern einschließlich der Vorhersagen, rekonstruiert die
Kinderlisten und zählt ab den Trainingsbeispielen selbst. Sie erwartet
3 549, 264, 64, 129, 161, 54, 19, 4, 14 und 5. Drei negative
Kontrollen müssen scheitern. Die Verarbeitung des Rohtexts,
die Gleichheit der zugeteilten Identitäten und die
Fließkommaberechnungen bleiben außerhalb der Beweise.

## Tests und Vergleich der Laufzeiten

```bash
if [[ -n "${NERVA_SEGMENTS_MASSIVE:-}" ]]; then
    export NERVA_SEGMENT_CLI="$PWD/segment_memory/ask.sh"
fi
"$PYTHON" -B -m unittest -v segment_memory.test_study
```

Die drei Anwendungstests benötigen beide Modelle und das ausführbare
Werkzeug. Die übrigen Tests verwenden kleine unabhängige Beispiele.
Die gemeinsame Pfadsuche wird in 60 Konfigurationen mit vollständiger
Aufzählung verglichen, die minimale Stückzahl für alle Paare von
Binärfolgen bis Länge fünf mit sämtlichen Auswahlmasken.

Für die Beispielanfrage mit „Oma morgen anzurufen“ wurden im
selben Python-Prozess dreimal `task.outer`, `index.outer` und
`ask.infer` aufgerufen, beim zweiten Mal in umgekehrter Reihenfolge.
Vor jedem Aufruf lief `gc.collect()`, gemessen wurde mit
`time.perf_counter()`. Die äußeren Markierungen mussten übereinstimmen.
Die Mediane lagen lokal bei 11,047 Sekunden mit vollständigem Laden,
0,107 Sekunden mit Kontaktindex und 0,620 Sekunden für den Index
einschließlich der inneren Aufträge und der aufbereiteten Ausgabe.
Programmstart, lokale Prüfung der Dateien und Textausgabe liegen
außerhalb der Messung. Die Werte hängen vom Rechner und Dateicache ab.
