# Die gelernte Vorhersage im gespeicherten RGB-Modell

Auf denselben 24 neuen Starts lösen beide Schaltungen sämtliche
**432 Zeichenpaare** mit allen 64 Varianten. Bei angeforderter
leerer Bildposition steigt die Zahl der vollständig stillen
Reaktionen von **668 auf 1.152 von 1.152**. Der Vorteil zeigt
sich auf jedem der 24 Starts. Je Start kommen 4 bis 36 korrekte
Ruheentscheidungen hinzu.

[Vorabfestlegung][plan] · [Messung](regulation_reload.py) ·
[Archiv](results/reg-rgb.json.gz) · [Auswertung](results/reg-rgb-estimates.json.gz) ·
[Nachrechnung](audit_validation.py) · [Lokales Modell](README.md)

## Technische Übereinstimmung

Die Starts 30640 bis 30663 durchlaufen die beiden Schaltungen mit
und ohne [Vorhersage](regulation.md). Jede sieht die drei beim
Training der Auswahl zurückgehaltenen Ansichten mit jeweils beiden
Bedeutungen des Fragebildes. Pro Modell gehen 96 Übungen und eine
unbeschriftete Eingewöhnung an das Bild h voraus. Bei den Paaren
werden die drei Einzelbilder innerhalb der Folge in verschiedene
Richtungen verschoben. Jedes Bild kann eine Cursorbewegung enthalten.
Die Prüfungen folgen dem [ursprünglichen Versuchsaufbau](validation.md).
Die zusätzliche Begrenzung beim Weiterlernen ist hier ausgeschaltet.

Für jede der 288 gespeicherten Schaltungen gibt es einen getrennten
Vergleich ohne Unterbrechung auf den ruhigen Elektroden. In
**69.408 von 69.408 Prüfungen** stimmen sämtliche Stimmenzahlen,
die Wahl des Ausgangs, der Zustand der Motorik und der vollständige
innere Mustercode überein. In dieser Zahl sind auch je eine leere
Folge und die ungeübten Zeichen enthalten. Die unabhängige
Nachrechnung rekonstruiert 21.798.748 aufgezeichnete Impulse,
10.700.496 Gewichtsänderungen und 2.949.120 Endgewichte der
Vergleichsschaltungen.

## Welche Leistung sich verändert

| Messung | Ohne Vorhersage | Mit Vorhersage |
|---|---:|---:|
| Ziel leer, zweifacher Zoom | 268/384 | 384/384 |
| Ziel leer, Schrift und Zoom | 280/384 | 384/384 |
| Ziel leer, Fettdruck | 120/384 | 384/384 |
| Ziel besetzt, ein Zeichen richtig | 1.152/1.152 | 1.152/1.152 |
| Bewegung bei zwei Zeichen richtig | 27.648/27.648 | 27.648/27.648 |
| Bei zwei Zeichen innen exakt | 27.456/27.648 | 27.648/27.648 |
| Ungeübte r und y innen exakt | 4.576/4.608 | 4.608/4.608 |
| Eindeutige Bewegung bei r und y | 2.504/4.608 | 2.496/4.608 |

Für r und y gibt es kein Bewegungsziel. Obwohl die Weitergabe
der angeforderten Zeichen mit Vorhersage vollständig gelingt,
erzeugt die Motorik in 2.496 Fällen eine eindeutige Wahl und in
2.112 Fällen einen Gleichstand. **Keine** dieser 4.608 Folgen
lässt die Motorzellen vollständig still. Das Modell unterscheidet
damit eine leere Position zuverlässig von einer besetzten, hat
aber keine verlässliche Zurückhaltung bei einem ungeübten Inhalt.

Die Starts paaren zwei Architekturen auf demselben kleinen
Bildbestand. Weder die 64 Varianten eines Paars noch die 24
Initialisierungen liefern unabhängige neue Schriftbilder. Auch der
Vergleich mit der [früheren Stichprobe](validation.md), in der die
Grundschaltung drei Paare verfehlte, zeigt die Bedeutung des
gemeinsamen Ausgangsnetzes für jede Gegenüberstellung.

## Prüfen und wiederholen

In `research` mit NumPy sind folgende Aufrufe möglich.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/reg-rgb
python3 -B -m sensory_model.regulation_reload "$p.json.gz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_validation "$p.json.gz" "$p-estimates.json.gz" --paired
~~~

Die Simulation mit dem [verwendeten nativen Stand][native] lief
mit drei gleichzeitigen Aufnahmen in 1.856 Sekunden. Zur Wiederholung
ein leeres Ziel verwenden.

~~~sh
d=$(mktemp -d)
python3 -B -m sensory_model.regulation_reload "$d/data.json.gz" --estimates "$d/totals.json.gz" \
    --binary target/release/examples/sensory_organization --folder "$d/cases" --jobs 3
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/ac61c43e9ecdfae1eedf9d919ff11554d5d69558/research/sensory_model/RELOAD_PLAN.md
[native]: https://github.com/SirGator/NERVA_Modell/tree/6dc6c9e186b3a056d28fe1d6c81faa91e3bf1686/research/examples/sensory_organization
