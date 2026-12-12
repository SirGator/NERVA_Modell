# NERVA erzeugt und repariert Python-Code

Der [Lerner](agent.py) schreibt eine ausführbare Funktion, führt sie mit
selbst gewählten Eingaben aus und korrigiert sie nach Widersprüchen.
Das [Reparaturwerkzeug](repair.py) kann diese Programme in vorhandene
Python-Dateien einsetzen. Zwei Beispielanwendungen mit fehlerhaften
Funktionen und unveränderten Tests sind enthalten.

## Zwei echte Dateiänderungen

| Aufgabe | Öffentliche Beispiele vorher → nachher | 512 neue längere Eingaben vorher → nachher | Ausgangsdatei und Ergebnis |
|---|---:|---:|---|
| Gesamtabweichung im stärksten Zeitfenster | 6 → 12 von 12 | 83 → 512 | [Vorher](fixture/telemetry.py) · [nachher](repaired/project/telemetry.py) · [Prüfung](patch_scores.json) |
| Größter Pegelabfall in zeitlicher Reihenfolge | 15 → 24 von 24 | 259 → 512 | [Vorher](level/fixture/gauge.py) · [nachher](level/repaired/project/gauge.py) · [Prüfung](level/scores.json) |

Beide Anwendungen bestehen nach der Änderung auch je 3.279 kurze
Eingaben und zwölf Grenzfälle über ihre JSON-Schnittstelle. Die
Eingabemengen der beiden Versuche sind getrennt dokumentiert.
Die Anwendungen sind kleine, eigens für den Versuch angelegte Projekte.
Beide Reparaturen verwenden denselben [festgeschriebenen Lerner](https://github.com/SirGator/NERVA_Modell/commit/c35c08b).
Der zweite [Fehlerfall](level/PLAN.md) wurde erst danach angelegt.

Bei den Messwerten `[5, 8, 7, 1, 6]` liegt die höchste Einzelabweichung
bei 3. Im besten Zeitfenster ergeben die Abweichungen 3 und 2 zusammen 5.
Der Lerner erzeugte vier Versionen. Die letzte zieht von jedem Messwert
den ersten Messwert ab und führt die zuvor erlernte Fenstersuche auf
diesem Datenstrom aus. [Entwürfe und Lernprotokoll](repaired/evidence/)

Beim Pegel ist die Reihenfolge entscheidend. In `[1, -3, 0, 3, 0, 2]`
liegt der Tiefstwert vor dem Höchstwert. Der frühere Code meldete
die Spannweite 6. Der größte tatsächlich beobachtete Abfall beträgt 4.
Die fünfte Version merkt sich den bisher höchsten Stand und den
größten bisherigen Rückgang. Sie verarbeitet die Folge in einem
Durchlauf. [Entwürfe und Lernprotokoll](level/repaired/evidence/)

## Selbst ausprobieren

Aus `NERVA_Modell/research` mit Python ab 3.11, Rust und dem benachbarten
NERVA-Repository. Alle Ausgaben gehen in ein neues Arbeitsverzeichnis.

```bash
cargo build --offline --locked --release --example coincidence --example motor
out=$(mktemp -d)
cp -r discovery/coding/fixture "$out/project"
python3 -m discovery.coding.repair "$out/project/telemetry.py" peak_surplus \
  "$out/project/examples.json" "$out/evidence" --check check_telemetry.py --apply
echo '{"sensor":"line-17","values":[5,8,7,1,6]}' | python3 "$out/project/telemetry.py"
```

Der letzte Aufruf gibt `{"sensor": "line-17", "readings": 5, "peak": 5}` aus.
Ohne `--apply` bleibt die Datei unverändert. `evidence/candidate.py`
enthält den vorgeschlagenen Stand des gesamten Moduls. Im selben
Verzeichnis stehen das Original, die Zwischenschritte, die
eigenständige Funktion und die synaptischen Gewichte.

Für ein eigenes kleines Projekt erwartet das Werkzeug den Dateipfad,
den Namen einer Funktion, eine JSON-Datei nach dem [Beispiel](fixture/examples.json)
und ein neues Ausgabeverzeichnis. Jeder Eintrag enthält eine Liste
ganzer Zahlen und den erwarteten ganzzahligen Rückgabewert.
`--check` startet eine ausdrücklich ausgewählte lokale unittest-Datei
in einer temporären Kopie des Modulverzeichnisses. Nur für vertraute
Projekte verwenden. Der Prozess läuft mit den Rechten des Benutzers.
Der Testlauf vor der Änderung muss einen Fehler zeigen. Wenn die neue
Version die Tests besteht, die Datei noch unverändert ist und
`--apply` gesetzt wurde, ersetzt das Werkzeug die Datei atomar.

## Ein neues Programm lernen

Eine Sitzung kann auch eine lokale Messumgebung befragen. Das
Messprogramm erhält je Zeile eine JSON-Liste und sendet je Zeile eine
ganze Zahl zurück. Die Lernsoftware sieht keine interne Zustandsfolge
und keinen Quelltext der Umgebung. Die Kennung im Beispiel wird nur
dem Messprogramm übergeben.

```bash
out=$(mktemp -d)
for i in 0 1 2 3 4; do
  python3 -m discovery.coding "$out" -- python3 -m discovery.coding.world "$i"
done
cat "$out/task_002/solution.py"
python3 -m unittest discovery.coding.test_coding -v
```

Jeder Aufruf lädt die vorherigen Sitzungen aus dem gewählten Verzeichnis.
Die erzeugten Dateien mit `solve(values)` benötigen anschließend nur
Python. Leere Listen liefern `None`. Ein Beispiel für eine direkte
Verwendung aus dem Forschungsordner ist

```python
from discovery.coding.frozen.task_002.solution import solve

assert solve([3, 1, 3, -3, 0]) == 7
assert solve([-8, -3, -6]) == -3
```

## Woraus die Programme entstanden

Die [Sprache](program.py) enthält Variablen, die Zahlen 0 und 1,
Addition, Subtraktion, Zustandsübergänge und die zuvor im [Labor](../lab/README.md)
erlernten Vergleichsprogramme. Ein Programm kann die Zwischenwerte
eines anderen Programms verarbeiten oder die Werte zweier Programme
verknüpfen. Die Suche beginnt mit den bereits gespeicherten Funktionen
und einfachen Rückgaben. Erst nach einem Widerspruch erzeugt sie weitere
Ausdrücke und spielt alle bisherigen Beobachtungen erneut ab.

Bei jeder Messung führt der [Compiler](compiler.py) den aktuellen
Entwurf und konkurrierende Entwürfe mit sechs möglichen Eingaben in
einem separaten Python-Prozess aus. Die [Motorzellen](../motor/README.md)
reagieren auf unterschiedliche Vorhersagen. Die erste feuernde Zelle
bestimmt die Frage. Zeitliche Übereinstimmung von vorhergesagtem
und beobachtetem Wert verändert die Gewichte durch Paar-STDP.
Ein separater Abruf liefert die weiterhin möglichen Programme.
Der Lerner schreibt geänderte Entwürfe als Dateien und führt sie erneut
mit den bisher beobachteten Fällen aus.

| Sitzung | Beobachtete Größe | Korrigierte Fehlvorhersagen |
|---|---|---:|
| [0](frozen/task_000/solution.py) | Größte Summe eines am letzten Wert endenden Fensters | 3 |
| [1](frozen/task_001/solution.py) | Kleinste Summe eines am letzten Wert endenden Fensters | 3 |
| [2](frozen/task_002/solution.py) | Größte Summe eines beliebigen nichtleeren Fensters | 5 |
| [3](frozen/task_003/solution.py) | Kleinste Summe eines beliebigen nichtleeren Fensters | 6 |
| [4](frozen/task_004/solution.py) | Differenz der beiden Extremwerte | 3 |

Jede Sitzung benutzte zwölf Messungen. Die unabhängigen [Tests](scores.json)
prüfen je Modul 3.279 Folgen über drei Zahlen, 512 längere ungesehene
Folgen und zwölf Grenzfälle. Alle fünf Module bestehen alle Prüfungen.
Bei [Entzug der neu erworbenen Programme](controls.json) blieb für die
letzten drei Aufgaben unter derselben Suchgrenze kein passendes Programm
übrig. Ohne Plastizität blieb die synaptische Antwort aus.

## Grenzen und Überprüfung

Die Architektur ist hybrid. Python erzeugt Ausdrücke, verwaltet Dateien
und führt die Programme aus. NERVA speichert die Evidenz und wählt
Experimente aus. Die Programmbausteine und Suchgrenzen sind vorgegeben.
Die Schnittstelle ist auf einzelne, mehrzeilig definierte Funktionen
mit einer Liste ganzer Zahlen als Eingabe und einem Zahlenwert als
Ausgabe begrenzt. Der Agent ersetzt den Funktionskörper. Die bestehende
Implementierung dient ihm nicht als semantischer Hinweis. Der
Reparaturmodus verwendet bis zu 32 verschiedene Beispiele. Die
Lernschaltung verarbeitet vorzeichenbehaftete 16-Bit-Messwerte.
Mehrere Programme können auf den Beispielen übereinstimmen und
anderweitig divergieren. Wenn die interne Suche einen solchen
Widerspruch findet, wird keine Reparatur übernommen.

[Lean](https://github.com/SirGator/NERVA_Math/blob/main/research/validation/CheckCoding.lean)
beweist die mathematische Wirkung der fünf gespeicherten Programme
und beider Reparaturen für beliebige ganzzahlige Listen. Die
[Übersetzung](export.py) liest die Gewichte nach dem Einfrieren.
Quelltext, Python-Laufzeit und Dateiaustausch sind Gegenstand der
[separaten Tests](test_coding.py). Lean und die externen Vergleichsrechnungen
geben keine Informationen an die Lernschaltung zurück.

```bash
python3 -m discovery.coding.export discovery/coding/frozen | cmp - ../../NERVA_Math/research/lean/Research/Model/FrozenCode.lean
(cd ../../NERVA_Math && bash check.sh)
```
