# Neue Programme nach einem Widerspruch

Das Labor beginnt mit Konstanten und Eingaben. Wenn die Auslese keinen
überlebenden Vorschlag meldet, erzeugt die Grammatik längere Ausdrücke.
Alle neuen Vorschläge durchlaufen auch die alten Beobachtungen. Die Welt
wird für diese Wiederholung nicht erneut befragt.

Für Anzahlen gibt es Addition und eine begrenzte Iteration mit Index und
Zustand. Bei Listen sind auch Vergleiche erlaubt. Die Grammatik hat ein
Kostenlimit von drei Operationen bei Anzahlen und zwei bei Listen. Sie
lässt keine verschachtelten Schleifen zu. Die Reihenfolge der Operatoren
und die Zellschwelle gehören zur Versuchsanordnung. Der Symbolgenerator
läuft in Python, die lokale Speicherung und der Abruf in NERVA.

## Zwei Sitzungen

Aus dem Ordner `NERVA_Modell/research` ausführen

```bash
cargo build --offline --locked --release --example coincidence
out=$(mktemp -d)
python3 -m discovery.lab.session "$out/initial.json"
python3 -m discovery.lab.session "$out/revised.json" --resume "$out/initial.json"
python3 -m unittest discovery.lab.test_revision
```

Die erste Sitzung kennt nur einzelne Reihen und Listen mit einem
Element. Beide Umgebungsvarianten liefern in dieser Phase dieselben
Beobachtungen. Die zweite Sitzung liest das gespeicherte Gedächtnis
und erhält weitere Möglichkeiten zum Experimentieren. Bei den Listen
kann sie bekannte Folgen verlängern oder deren Werte verschieben.
Die Auswahl bevorzugt Fragen mit unterschiedlichen Vorhersagen.

Jede Hypothese hat eine lokale STDP-Synapse. Beim Abruf wird nur die
präsynaptische Zelle angeregt. Die postsynaptische Schwelle liegt
zwischen den beiden letzten Referenzgewichten. Eine Kontrollzelle für
vollständige Übereinstimmung muss feuern, eine mit einer fehlenden
Übereinstimmung muss stumm bleiben. Die [Lean-Bedingung](https://github.com/SirGator/NERVA_Math/blob/main/research/validation/CheckRevision.lean)
für diese Auslese setzt getrennte Gewichtsbereiche voraus. Ein
Rust-Test prüft die Trennung für alle 64 möglichen Positionen eines
Fehlers. Die Beobachtungen müssen deterministisch sein.

## Welche Beobachtungen die Programme geändert haben

Eine einzelne Reihe enthält so viele Objekte wie Plätze. Beide Welten
speichern deshalb zunächst nur die Breite `y`. Bei null Reihen und
einem Platz sagt diese Regel 1 vorher, gezählt wird 0. Die Suche muss
die verfügbaren Ausdrücke erweitern. Ein besonders aufschlussreiches
Experiment sind zwei Reihen mit je null Plätzen. Im Rechteck bleibt
der Tisch leer. Die Treppe enthält bereits das zusätzliche Objekt der
zweiten Reihe. Das führt aus demselben [Ausgangszustand](frozen/initial.json)
zu zwei [verschiedenen Schleifen](frozen/revised.json).

* Das Rechteck beginnt bei null und addiert pro Reihe die Breite.
  Bei drei Reihen und vier Plätzen entstehen 0, 4, 8, 12. Die Breite
  vier kam beim Lernen nicht vor.
* Bei der Treppe kommt pro Reihe zusätzlich die Zahl der vorherigen
  Reihen hinzu. Für dieselben Eingaben entstehen 0, 4, 9, 15.
  Die erste Ausbaustufe mit 38 und die zweite mit 294 Ausdrücken
  reichten nicht aus. Die dritte erzeugte 2.571 Vorschläge, von
  denen drei äquivalente Anordnungen der Summanden übrig blieben.

In der Listenwelt beobachtet der Sensor die erste besetzte Markierung
beim Abtasten einer Skala von oben bzw. von unten. Aus Einzellisten
lernt er zunächst nur das erste Element. Bei der umgekehrten Richtung
passen nach allen Zweierlisten noch 20 Programme. Für die spätere
Anfrage `[4, -7, 9]` antworten zwölf davon mit 4, acht mit −7.
Die Auslese `infer` meldet diesen Widerspruch. Das Labor konstruiert
Fragen aus den bisherigen Listen. Die konkreten Prüfwerte 4, −7 und 9
sind dabei unbekannt.

| Selbst gewählte Liste | Vorhersage des ersten Programms | Beobachtung | Verbleibende Programme |
|---|---:|---:|---:|
| `[1, -2, 0]` | 1 | −2 | 4 |
| `[2]` | 1 | 2 | 2 |

Die erste Frage widerlegt die Bevorzugung des ersten Werts, die
zweite den festen Startwert 1. Beide verbleibenden Programme wählen
nun das Minimum mit unterschiedlicher Reihenfolge des Vergleichs.
Die umgekehrte Scanrichtung war eine Kontrolle gegen eine feste
Vorgabe des Maximums.

## Schlüsse, Vermutungen und Wiederverwendung

Die [Logikwelt](relations.py) enthält 64 kleine Objektmengen mit je
drei binären Eigenschaften. Aus der Inklusion der Eigenschaftsmengen
ergeben sich 29 unterschiedliche Beziehungsmuster. Jede der sechs
möglichen gerichteten Beziehungen wird nacheinander als Schluss
untersucht. Eine Regel wird verworfen, sobald ihre Voraussetzungen
auftreten, der Schluss aber fehlt. Die Voraussetzungen müssen zudem
mindestens einmal erfüllt gewesen sein. Unter diesen Bedingungen
findet die Schaltung unter anderem A → B und B → C als hinreichende
Bedingungen für A → C. Bei Gleichheit der Mengen folgt stattdessen
die Symmetrie aus einer einzigen Voraussetzung.

Die [Vermutungssuche](conjectures.py) verwendet Addition, die beiden
erlernten Mengenoperationen, Variablen und die Zahlen 0 und 1. Von
1.225 möglichen rechten Seiten passen 24 zu den 16 Beobachtungen.
Der erste Vorschlag ist `Treppe(x,y) = Rechteck(x,y) + Treppe(x,0)`.
Viele Varianten sind bloße Umstellungen oder verwenden Eins als
neutralen Faktor. Die Zahl 24 misst daher keine eigenständigen
mathematischen Entdeckungen.

In der [Stapelaufgabe](combine.py) hat jede Gruppe drei Eingaben für
Reihen, Breite und Lagen. Die Umgebung füllt die Objekte in einzelne
Messsäulen. Die Suche darf auf die Spalten gespeicherte binäre
Programme anwenden und die Ergebnisse zusammenfassen. Die gefundene
Lösung verwendet die Treppenregel je Lage, die Rechteckregel für die
Zahl der Lagen und das Maximum für die höchste Säule. Unter demselben
Suchlimit verhindert das Entfernen jeder dieser drei Regeln eine
passende Lösung. Das Entfernen des ungenutzten Minimums ändert das
Programm nicht. [Kontrollmessungen](controls.json)

## Unabhängige Prüfung und Grenzen

Die [vier Speicherdateien](frozen/) wurden vor der Transferauswertung
in [da6967b](https://github.com/SirGator/NERVA_Modell/commit/da6967b)
festgeschrieben. Ihr gemeinsamer Fingerabdruck bestimmt die neuen
Zufallsfälle. [Lean](https://github.com/SirGator/NERVA_Math/blob/main/research/validation/CheckLab.lean)
beweist die in der [Übersetzung](export.py) enthaltenen Aussagen.
Das Lernsystem liest weder die Beweisdatei noch das Resultat von Lean.
Die [externe Auswertung](transfer.py) lädt die gespeicherten Gewichte
und verwendet davon getrennte Referenzrechnungen.

| [Transferprüfung](scores.json) | Richtig | Umfang |
|---|---:|---|
| Rechteck und Treppe | je 1.008/1.008 | Paare bis 31 außerhalb des Trainings |
| Beide Scanrichtungen | je 512/512 | Listen mit 4 bis 36 Werten |
| Logische Folgerungen | 4.096/4.096 | Alle gerichteten Graphen auf vier Knoten ohne Selbstkanten |
| Stapel | 512/512 | 5 bis 12 Gruppen mit Abmessungen von 4 bis 15 |
| 24 Gleichungsvarianten | 24.192/24.192 | dieselben 1.008 neuen Zahlenpaare |

Die Prüfungen gelten für diese kontrollierten Welten. Die Grammatik,
die Art der Sensoren, die gerichtete Mengeninklusion als Grundrelation
und die Möglichkeiten zur Kombination sind vorgegeben. Bei mehreren
passenden Ausdrücken exportiert die Sitzung den ersten Vertreter.
Die direkte Einzelanfrage `infer` kann bei widersprüchlichen
Vorhersagen auf eine Antwort verzichten. Die [Lean-Prüfung](https://github.com/SirGator/NERVA_Math/blob/main/research/validation/CheckRevision.lean)
setzt voraus, dass die Gewichtsbereiche getrennt bleiben. Sie beweist
weder die Übersetzung noch den Lernalgorithmus als Ganzes.

## Reproduktion der Prüfungen

Aus `NERVA_Modell/research` nach dem Bau der Schaltung, mit separat
ausgechecktem `NERVA_Math` für den letzten Vergleich und den Beweis

```bash
python3 -m unittest discover -s discovery -t .
python3 -m discovery.lab.transfer discovery/lab/frozen
python3 -m discovery.lab.controls discovery/lab/frozen
python3 -m discovery.lab.export discovery/lab/frozen | cmp - ../../NERVA_Math/research/lean/Research/Model/FrozenLab.lean
(cd ../../NERVA_Math && bash check.sh)
```
