# Gelerntes ausführen und ungeübte Zeichen still weiterleiten

Auf 24 neuen Starts liefert die Schaltung mit begrenzten Ausgängen
sämtliche **8.064 geforderten Bewegungen** und bleibt bei **5.376
von 6.048 Anforderungen ohne gelernte Bewegung** vollständig still.
Die 672 Fehlreaktionen betreffen in jedem Netz das y in der
Ansicht joint. Die Zahl der Wiederholungen verdeckt hier einen
systematischen Fehler auf einem einzelnen Bild.

[Vorab veröffentlichter Plan][plan] · [Vorserie](selectivity_pilot.md) ·
[Versuchsablauf](selectivity_confirmation.py) · [Daten](results/visual-code-held.json.gz) ·
[Auswertung](results/visual-code-held-estimates.json.gz) · [Lokal ausprobieren](README.md)

## Bewegung und Ruhe einzeln messen

Jedes Netz hat die Bewegungen für i, m, c und x geübt. Es erhält
h, r und y erstmals im Entscheidungstest. In der Prüfung trifft
jede der sieben Eingaben auf jede andere sowie auf ein leeres
Bild. Beide Reihenfolgen, beide Fragen und beide gelernten
Bedeutungen zählen. Die neuen Ansichten sind zoom2, joint und
bold. Gemessen wird ab den ruhigen Elektroden der bisherigen
Aufnahmen. Die 24 Starts reichen von 30816 bis 30839.

| Eingriff an der Motorik | Bewegung richtig / 8.064 | Ungeübt still / 6.048 | Ungeübt unentschieden / 6.048 | Mittel der Erfolgsanteile |
|---|---:|---:|---:|---:|
| Bisheriges Modell | 8.064 | 0 | 2.520 | 50,00 % |
| Höhere Schwellen | 7.392 | 4.732 | 308 | 84,95 % |
| Engere Eingangsgrenze und kleinere Schwellen | 7.476 | 896 | 728 | 53,76 % |
| Ausgangsgrenze und kleinere Schwellen | **8.064** | **5.376** | **0** | **94,44 %** |

Ein Gleichstand erfordert aktive Motorzellen und zählt als
Fehler. Bei leerem Ziel bleiben alle vier Varianten in allen 2.016
Prüfungen still. In jedem Netz erreicht das angeforderte Bild
das innere Feld exakt. Auch bei einer falschen Bewegung für y
stimmt dieses Feld mit dem tatsächlich angeforderten y überein.

Die [bisherige Prüfung](retention.md) mit 24 Bewegungen und
Ruheentscheidungen je vertrautem Paar gelingt mit dem bisherigen
Modell und der Ausgangsgrenze in 432 von 432 Fällen. Bei höheren
Schwellen gelingen 360 und bei engerer Eingangsgrenze 369.
Alle zugehörigen Gewichte und Impulse während der Übung stimmen
vor dem Eingriff auf der Kopie innerhalb jedes Starts und jeder
Bedeutung überein.

## Wie sich die Grenzen unterscheiden

Die 4.096 lernenden Motorverbindungen führen von 128 visuellen
Zellen zu 32 Motorzellen. Die Eingangsgrenze von 0,125 pro
Motorzelle ergibt nach dem Eingriff insgesamt 4,00
Gewichtseinheiten. Mit der Ausgangsgrenze von 0,05 pro visueller
Zelle sind es 4,06. Diese zweite Grenze verteilt das Gewicht nach
der Herkunft der Signale. Beide Varianten verwenden dieselben
Schwellen von 0,042 bis 0,09. Die Kontrollvariante mit höheren
Schwellen verwendet 0,225 bis 0,37.

| Vorteil der Ausgangsbegrenzung in Prozentpunkten | Mittel | 98,33-%-Intervall |
|---|---:|---:|
| Beide Erfolgsanteile gegenüber höheren Schwellen | +9,49 | +8,80 bis +9,72 |
| Beide Erfolgsanteile gegenüber engerer Eingangsgrenze | +40,68 | +37,96 bis +43,29 |
| Nur geforderte Bewegungen gegenüber bisherigem Modell | 0,00 | 0,00 bis 0,00 |

Alle 24 Starts liegen in den ersten zwei Vergleichen jeweils über
der festgelegten Grenze von drei Punkten. Im dritten liegen alle
über der Grenze von minus zwei Punkten. Die einseitige
Binomialsumme beträgt für jede Grenze 5,96 × 10⁻⁸. Die Intervalle
verwenden 99.999 Ziehungen ganzer Starts. Das Nullintervall
entsteht durch die identischen Anteile auf allen betrachteten
Starts. Es lässt offen, wie gut sich die Einstellung auf andere
Zeichen oder Bilder überträgt. Der [Versuch mit allen 35
Zeichengruppen](roles.md) zeigt eine andere Rangfolge.
Im Mittel über die wechselnden Rollen erreichen höhere
Schwellen 87,33 %, die Ausgangsgrenze 83,22 %.

## Nachrechnung

Die [unabhängige Auswertung](audit_selectivity_confirmation.py)
prüft 192 Simulationen, 83.136 Episoden, 18.798.388 protokollierte
Impulse, 8.847.360 Änderungen durch zeitliche Paarung, 18.432
Begrenzungsschritte beim Lernen und 96 Eingriffe auf Kopien.
In `research` mit NumPy sind folgende Befehle ausreichend.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/visual-code-held
python3 -B -m sensory_model.selectivity_confirmation "$p.json.gz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_selectivity_confirmation "$p.json.gz" "$p-estimates.json.gz"
~~~

Mit dem [verwendeten Rust-Stand][native] lässt sich die Messung wiederholen.

~~~sh
d=$(mktemp -d)
python3 -B -m sensory_model.selectivity_confirmation "$d/data.json.gz" --estimates "$d/totals.json.gz" \
    --binary target/release/examples/sensory_organization --folder "$d/cases" --jobs 3
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/0a641b9faaf8f44d6424e0aa51e69f17ec75c4df/research/sensory_model/SELECTIVITY_PLAN.md
[native]: https://github.com/SirGator/NERVA_Modell/tree/869997f9eeafddf4bad818996c2de1d24d7a542f/research/examples/sensory_organization
