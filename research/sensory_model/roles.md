# Ändert sich der Vorteil, wenn andere Zeichen geübt werden?

Ja. **Höhere Motorschwellen erreichen im Mittel 87,33 %**,
die Ausgangsgrenze aus `--selective` erreicht 83,22 %. Mit
den bisherigen vier Übungszeichen i, m, c und x war die
[Reihenfolge umgekehrt](selectivity.md). Genau diese
Vierergruppe liefert in der neuen Serie den größten Vorteil
zugunsten der Ausgangsgrenze.

[Vorab veröffentlichter Plan][plan] · [Versuchsablauf](selectivity_rotation.py) ·
[Archiv](results/visual-rotation.json.gz) · [Auswertung](results/visual-rotation-estimates.json.gz) ·
[Nachrechnung](audit_selectivity_confirmation.py)

![Richtige Bewegungen und Stille je Zeichen sowie Unterschiede aller 35 Gruppen](../sensory_organization/figures/roles.svg)

## Was zwischen den Netzen wechselt

Aus den sieben Zeichen i, m, c, x, h, r und y wählen wir alle
35 möglichen Vierergruppen. Pro Gruppe üben zwei neue Netzstarts
je 96 Folgen in beiden Fragebedeutungen. Jedes Zeichen kommt
auf 40 Starts mit und auf 30 Starts ohne geübte Bewegung vor.
Die beiden Bilder für die Frage bleiben unverändert.

Die Prüfung umfasst jede geordnete Paarung unterschiedlicher
Zeichen sowie ein leeres Bild. Beide Fragen erscheinen in
den drei ungeübten Ansichten zoom2, joint und bold. Die vier
Schaltungen beginnen je Start und Bedeutung mit derselben
Übung. Die Unterschiede an der Motorik betreffen nur den Abruf.

| Motorik | Geübt richtig / 23.520 | Ungeübt still / 17.640 | Mittel beider Raten | Vollständige Fälle / 1.260 |
|---|---:|---:|---:|---:|
| Bisheriges Modell | 21.581 | 0 | 45,88 % | 1.055 |
| Höhere Schwellen | 22.337 | 14.056 | **87,33 %** | 1.131 |
| Engere Eingangsgrenze und kleinere Schwellen | 22.253 | 2.380 | 54,05 % | 1.126 |
| Ausgangsgrenze und kleinere Schwellen | 21.077 | 13.552 | 83,22 % | 1.009 |

Die Spalte rechts verwendet nur geübte Zeichen und leere
Positionen. Jeder Fall verlangt 24 richtige Entscheidungen.
In allen vier Varianten sind die inneren Muster 23.513-mal
bei geübten und 17.640-mal bei ungeübten Zeichen exakt.
Alle sieben inneren Abweichungen liegen bei Start 30853
mit der Gruppe i, c, h und r. Die 5.880 leeren Ziele bleiben
je Schaltung vollständig still.

## Welche Zeichen den Unterschied ausmachen

Bei höheren Schwellen bleiben alle 2.520 ungeübten
Anforderungen von x still. Bei der Ausgangsgrenze sind es
672. Umgekehrt bleibt ein ungeübtes c mit Ausgangsgrenze
in allen 2.520 Prüfungen still, bei höheren Schwellen in
1.456. Wenn m eine demonstrierte Bewegung hat, gewinnt es
mit Ausgangsgrenze 2.744 von 3.360 Entscheidungen, bei
höheren Schwellen 2.240. Für y sind es 2.016 und 3.332.

Über beide Rollen gewinnt die Ausgangsgrenze gegenüber höheren
Schwellen in zehn Gruppen, verliert in 23 und erzielt zweimal
denselben Wert. Die mittlere Differenz beträgt −4,11 Punkte.
Sie reicht von −23,61 Punkten bei i, c, x, r bis +9,72 Punkten
bei i, m, c, x. Gegenüber dem bisherigen Modell und gegenüber
der Eingangsgrenze gewinnt die Ausgangsgrenze in allen 35 Gruppen
mit durchschnittlich +37,34 und +29,17 Punkten.

Die meisten Fehler wiederholen sich bei jedem Auftreten derselben
Ansicht. Von 1.470 Kombinationen aus Start, Zeichen und Ansicht
je Schaltung sind 1.469 entweder bei allen 28 Anforderungen
richtig oder bei allen 28 falsch. Die 28 Anforderungen sind
daher keine unabhängigen Wiederholungen. Die Auswertung ist
beschreibend. Zwei Starts je Gruppe und die Wiederverwendung
derselben Aufnahmen begrenzen die Übertragbarkeit.

## Nachrechnung

Die zweite Rechnung überprüft 560 Simulationen mit 242.480
Episoden, 54.903.700 protokollierten Impulsen, 25.804.800
plastischen Änderungen und 280 Eingriffen auf Kopien.
Für alle 140 Kombinationen aus Start und Bedeutung sind die
Übungsspuren, Gewichtsgrenzen und ursprünglichen Endgewichte
der vier Bedingungen identisch.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/visual-rotation
python3 -B -m sensory_model.selectivity_rotation "$p.json.gz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_selectivity_confirmation "$p.json.gz" "$p-estimates.json.gz" --rotate
python3 -B -m sensory_organization.roles_figure
~~~

Die Simulation lässt sich mit dem [verwendeten Rust-Stand][native] wiederholen.

~~~sh
d=$(mktemp -d)
python3 -B -m sensory_model.selectivity_rotation "$d/data.json.gz" --estimates "$d/totals.json.gz" \
    --binary target/release/examples/sensory_organization --folder "$d/cases" --jobs 3
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/0a641b9faaf8f44d6424e0aa51e69f17ec75c4df/research/sensory_model/SELECTIVITY_PLAN.md
[native]: https://github.com/SirGator/NERVA_Modell/tree/869997f9eeafddf4bad818996c2de1d24d7a542f/research/examples/sensory_organization
