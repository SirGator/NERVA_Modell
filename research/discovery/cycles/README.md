# Wie viele Beobachtungen braucht eine unbekannte Maschine?

Eine Maschine hält eine Anzahl von Objekten und wendet bei jeder Eingabe
die nächste Operation eines verborgenen Zyklus an. Jede Anfrage beginnt
wieder mit zwei Objekten. Der Sensor meldet **nur den Endstand**. Aus
diesem einen Wert muss das System entscheiden, welche seiner bisherigen
Vermutungen noch möglich sind.

**Ergebnis vom 12. Dezember 2026.** In zwei Gruppen zu je 30 Maschinen
genügten je sechs bis dreizehn Messungen, im Median neun. Die einmalige
Abfrage des Startwerts je Maschine kommt bei allen Verfahren hinzu.
Alle 60 Ausgaben stimmten mit der verdeckten Instruktionsfolge überein.
Vier Einzelschritte kamen in beiden Gruppen vor. Von den 26 zusätzlichen
Folgen gelangen 25 innerhalb von zwölf Messungen, die letzte mit der
dreizehnten. Die zweite Gruppe ist eine neue Ziehung aus derselben
Aufgabenklasse.

## Eine Korrektur aus dem echten Messprotokoll

Bei [Maschine 24](challenges/original.jsonl) der ersten Gruppe blieb
zunächst als kürzestes eindeutiges Programm die Schleife »Wert laden,
größeren Wert behalten« übrig. Längere Programme waren noch möglich.
Als siebte Frage wählte das System die Folge **0, 0, 3, 2**.

| Schritt | Eingabe | Kurze Vermutung | Später gespeichertes Programm |
|---:|---:|---:|---:|
| Start | | 2 | 2 |
| 1 | 0 | 0 | 0 |
| 2 | 0 | 0 | 0 |
| 3 | 3 | 3 | 3 |
| 4 | 2 | **3** | **2** |

Alle noch möglichen Programme erwarteten nach drei Schritten 3. Gemessen
wurde einzig der Endwert 2. Die Schaltung aktualisierte die vierte Zeile
und verwarf dadurch die Zweierschleife. Die Zahl der möglichen Folgen
sank von 586 auf 147. Nach insgesamt 13 Fragen blieb »laden, größeren
Wert behalten, laden, laden«. Die vorläufigen Programme sind Vorschläge
während des Lernens. Nur bei Einigkeit über das Verhalten gibt das
System ein endgültiges Programm aus.

## Was vorgegeben ist und was gelernt wird

Die [Welt](world.py) zieht für jede Grundperiode von eins bis sechs
fünf Maschinen. Der Sensor und der Speicher sättigen bei 15 Objekten.
Die [Operationen](operations.py) haben feste Plätze. 0 bis 2 sind
Behalten, Laden und Addieren. 3 bis 7 sind das Rechteck, die Treppe in
zwei Anordnungen, Maximum und Minimum. Dafür lädt das System die
synaptischen Speicher aus dem [vorigen Labor](../lab/README.md).
Die Zahl der Operationen, die Obergrenze der Periode und das Eingabeformat
sind bekannt. Welche Operation an welcher Stelle steht, muss aus
Beobachtungen hervorgehen. Die Zielwörter bleiben im getrennten Prozess.

Die [NERVA-Schaltung](../../examples/cycle_memory.rs) umfasst zwölf
Positionszellen, acht Operationszellen und eine Referenzzelle. Alle
Positionen teilen sich dieselben Ausgänge. Die 108 plastischen Synapsen
speichern zeitliche Übereinstimmungen zwischen gemessenem Stand und
den acht Vorhersagen. Die Eingabezelle feuert zum Zeitpunkt des Messwerts,
die Ausgabezellen zehn Mikrosekunden nach dem Zeitpunkt ihrer Vorhersage.
Bei 100 Mikrosekunden Abstand zwischen Werten und einem 30-Mikrosekunden-
Lernfenster verstärkt Paar-STDP genau die übereinstimmenden Verbindungen.
Zwischen Messungen bleiben nur die Gewichte erhalten.

Beim Abruf erregen wir gleichzeitig alle Positionen derselben Phase.
Bei Periode drei sind das für die erste Phase die Positionen 1, 4, 7
und 10. Eine gemeinsame Stromrampe macht die Unterschiede in den
Gewichten als unterschiedliche Feuerzeitpunkte sichtbar. Es zählen
die Operationszellen, die zeitgleich mit der Referenz feuern. Aus allen
sechs Perioden ergeben sich 21 solche Gruppen pro Abruf. Die Auslese
ist auf maximal zwölf Beobachtungen je Position ausgelegt.

## Erster Versuch mit festen Reihen

[Versuchsplan](PLAN.md) · [eingefrorene Rohdaten](https://github.com/SirGator/NERVA_Modell/commit/3353e27) ·
[Einzelergebnisse](results/outcomes.csv) · [Zusammenfassung](results/summary.csv)

Eine Reihe umfasst zwölf getrennte Messungen der immer längeren
Anfangsstücke einer Folge. Die [aktive Auswahl](train.py) bevorzugt
Eingaben, bei denen die noch möglichen Operationen einer Position
unterschiedliche Ausgaben erwarten. Der erste Decoder verwendet die
kürzeste passende Periode, sofern jede ihrer Phasen eindeutig ist.

| Endstände je Maschine | Aktiv richtig | Aktiv falsch | Aktiv offen | Zufall richtig | Zeilen vertauscht richtig | Plastizität aus richtig |
|---:|---:|---:|---:|---:|---:|---:|
| 12 | 11 | 1 | 18 | 13 | 4 | 0 |
| 24 | 22 | 0 | 8 | 18 | 5 | 0 |
| 48 | 29 | 0 | 1 | 25 | 5 | 0 |
| 96 | 30 | 0 | 0 | 27 | 5 | 0 |
| 144 | 30 | 0 | 0 | 28 | 5 | 0 |

Anfangs lag der Zufall vorn. Nach 144 Messungen enthielt er sich zweimal.
Das Vertauschen der Zeilen ließ am Ende die fünf Einzelschrittmaschinen
intakt. Eine weitere Ausgabe war falsch. Ohne Plastizität blieben alle
Aufgaben offen.

Für dieselben Beobachtungen bildete eine symbolische Kontrolle die
Schnittmengen aller passenden Operationen. Die 300 Entscheidungen
aus aktiver und zufälliger Auswahl einschließlich der Enthaltungen
und alle 6.300 zugehörigen Gruppen stimmten mit der neuronalen Auslese
überein. Das belegt die Funktion dieser Schaltung im Experiment.
Ein Leistungsvorsprung gegenüber der symbolischen Berechnung ist damit
nicht belegt.

## Folgeversuch mit selbst gewählten Einzelfragen

[Versuchsplan](PLAN_CHALLENGE.md) · [eingefrorene Rohdaten](https://github.com/SirGator/NERVA_Modell/commit/54114c2) ·
[Einzelergebnisse](challenges/outcomes.csv) · [Vergleich](challenges/budgets.csv) ·
[Kontrollläufe](challenges/baseline.csv)

Die [neue Suche](challenge.py) berücksichtigt alle noch möglichen
Perioden. Vor der ersten Frage gibt es 299.592 mögliche Wörter,
einschließlich Wiederholungen. Ihre Darstellung benötigt nur die
feuernden Operationen jeder Phase. Ein Programm entsteht durch die Wahl
je einer Operation pro Phase. Der Lerner erzeugt keine Liste aller Wörter.

1. Der Planer sucht die kürzeste Folge, für die die möglichen Programme
   verschiedene Endstände erwarten. Bei gleicher Länge bevorzugt er eine
   möglichst gleichmäßige Aufteilung der Vorhersagen.
2. Bis zum letzten Schritt stimmen alle Vorhersagen überein. Daher genügt
   eine Anfrage an die Welt. Die Gewichte der anderen Positionen bleiben
   unverändert. Eine neue Messung muss die Zahl möglicher Wörter senken.
3. Sind mit den erlaubten Eingaben 0 bis 5 und bis zu zwölf Positionen
   keine Unterschiede mehr feststellbar, vergleicht der Planer intern
   die Vorhersagen für 0 bis 15. Dabei wird die Welt nicht befragt.
   Der aktuelle Stand und die Zeit modulo dem kleinsten gemeinsamen
   Vielfachen der zulässigen Perioden bestimmen alle Folgezustände.
   Sobald keine neuen Zustände auftreten, ist die Suche abgeschlossen.
4. Bei vollständiger Einigkeit wird ein Vertreter der kürzesten Periode
   gespeichert. Bei verbleibender Unsicherheit oder widersprüchlichen
   Daten gibt es keine Antwort.

| Maximal erlaubte Endstände pro Maschine | Erste Gruppe, Einzelfragen | Erste Gruppe, Reihen | Zweite Gruppe, Einzelfragen | Zweite Gruppe, Reihen |
|---:|---:|---:|---:|---:|
| 12 | 29 | 11 | 29 | 8 |
| 24 | 30 | 22 | 30 | 23 |
| 48 | 30 | 29 | 30 | 26 |
| 96 | 30 | 30 | 30 | 28 |
| 144 | 30 | 30 | 30 | 29 |

Die Zeilen zeigen pro Gruppe die Zahl vollständig gelöster Maschinen.
Die Einzelfragen enden mit Einigkeit. Das Reihenverfahren gibt an jedem
Messpunkt eine neue Einschätzung ab. In Gruppe zwei blieb dabei nach
144 Messungen die Maschine 2 offen.

| Aufwand und Korrekturen bei Einzelfragen | Erste Gruppe | Zweite Gruppe |
|---|---:|---:|
| Gemessene Endstände, alle 30 Maschinen | 274 | 282 |
| Einzelwerte in den übermittelten Eingabefolgen | 995 | 1.029 |
| Intern untersuchte Zustandsübergänge | 149.574 | 139.770 |
| Höchste Zahl von Lernreizen je Position | 2 | 2 |
| Widerlegungen einer eindeutigen kürzesten Vermutung | 64 | 69 |
| Maschinen mit mindestens einer solchen Widerlegung | 25 | 25 |

Einzelmessungen sparen Interaktionen mit der Welt, benötigen dafür eine
interne Suche. Die Messung belegt keine kürzere Rechenzeit. Bei gleichem
Limit von zwölf Beobachtungen pro Maschine umfassten die Fragen der
zweiten Gruppe 1.022 einzelne Eingabewerte gegenüber 2.340 beim
Reihenverfahren. Die Kosten der simulierten Übergänge sind getrennt
von denen der Sensorabfragen aufgeführt.

## Was unabhängig geprüft wurde

Der [externe Vergleich](evaluate.py) untersucht alle erreichbaren
Paare von Maschinenzuständen ab Startwert zwei. Jede der 16 möglichen
Eingaben führt entweder zu einem neuen Paar, zu einem bereits geprüften
Paar oder zu unterschiedlichen Ergebnissen. Im letzten Fall liefert die
Breitensuche eine kürzeste Gegenfolge. Für den frühen Fehler der alten
Reihenmethode bei Maschine 24 ist das 0, 0, 1, 0. Die neue Methode hat
ihre andere Frage selbst erzeugt. Die [Auswertung](assess.py) prüft
auch die prognostizierten Zwischenstände und nach erneutem Laden alle
noch möglichen Varianten der endgültigen Programme.

[Lean](https://github.com/SirGator/NERVA_Math/blob/main/research/validation/CheckCycles.lean)
beweist unter anderem die Bedingung für das Aktualisieren einer einzigen
Position. Ein [separater Beweis](https://github.com/SirGator/NERVA_Math/blob/main/research/validation/CheckLab.lean)
prüft die exportierten Laboroperationen, alle 60 endgültigen Programme
für beliebig lange Eingaben und die konkrete Korrektur von Maschine 24.
Lean läuft erst nach dem Einfrieren auf diesen Daten. Weder ein Fehlerwert
noch ein Beweisergebnis geht in die Gewichte oder Fragen ein.

Die Aussagen gelten für deterministische Maschinen in der festgelegten
Klasse. Der Planer in Python nutzt die bekannte zyklische Struktur
und interpretiert die Programme. Die neuronale Schaltung speichert die
Beobachtungsevidenz und liefert die zulässigen Operationen. Wenn die
wirkliche Regel außerhalb der Klasse liegt, kann interne Einigkeit
täuschen. Die Versuche zeigen keinen allgemeinen Intelligenzsprung
durch höhere Neuronenzahl. Die 21 Zellen betreffen die neue Schaltung
für Reihenfolgen, zusätzlich werden die gespeicherten Laborprogramme
geladen.

## Reproduktion aus NERVA_Modell/research

Vorausgesetzt sind Python ab 3.11 und das benachbarte NERVA-Repository.
Der Wiederholungslauf arbeitet in einem neuen temporären Verzeichnis
und vergleicht drei Rohdatendateien und fünf Tabellen byteweise.

```bash
cargo build --offline --locked --release --example coincidence --example cycle_memory
cargo test --offline --locked --release --example cycle_memory
python3 -m unittest discover -s discovery -t . -v
python3 -m discovery.cycles.reproduce
```

Der Abgleich mit dem getrennten NERVA_Math-Repository verwendet die
eingefrorenen Daten und die dortige Lean-Umgebung.

```bash
python3 -m discovery.lab.export discovery/lab/frozen | cmp - ../../NERVA_Math/research/lean/Research/Model/FrozenLab.lean
python3 -m discovery.cycles.export discovery/cycles | cmp - ../../NERVA_Math/research/lean/Research/Model/FrozenCycles.lean
(cd ../../NERVA_Math && bash check.sh)
```
