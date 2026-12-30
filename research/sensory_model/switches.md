# Wenn die alte Antwort die nächste Übung beeinflusst

Auf vier neuen Starts mit der [lokalen Begrenzung](retention_pilot.md)
löst ein leeres Netz nach zwei Blöcken eine umgekehrte Positionsregel
in **72 von 72 Fällen**. War zuerst die bisherige Regel gelernt,
gelingt die umgekehrte nach zwei, vier und sechs zusätzlichen
Blöcken in **keinem** vollständigen Fall. Ein Wechsel der
Bewegungsziele bei gleich bleibender Position gelingt häufiger.

[Versuch](switches.py) · [Einzelmessungen](results/visual-change.json.gz) ·
[Auswertung](results/visual-change-estimates.json.gz) ·
[Nachrechnung](audit_retention.py)

## Welche Zuordnung wechselt?

Ein Block enthält 48 Übungen mit einzelnen Zeichen. Die Starts 30680
bis 30683 beginnen mit beiden Bedeutungen der Fragebilder. Bei S
gilt jeweils die ursprüngliche Zuordnung. N vertauscht die Positionen,
M die Bewegungen für i und m sowie für c und x. Jeder Start liefert
18 Fälle. Ein vollständiger Fall verlangt alle 24 Reaktionen mit und
ohne Zeichen an der angeforderten Position. Für die eigene innere
Auswahl wird in jeder Folge das vollständige Elektrodenmuster
gemessen. Die drei lokalen Grenzen greifen nach jeder Übung.

| Abfolge | Alte Zuordnung / 72 | Geänderte Zuordnung / 72 | Innere Auswahl nach alter Regel / 72 |
|---|---:|---:|---:|
| Zwei S | 72 | – | 72 |
| Zwei N ab leerem Netz | 0 | 72 | 0 |
| Zwei S, ein N | 55 | 0 | 54 |
| Zwei S, zwei N | 6 | 0 | 6 |
| Zwei S, vier N | 0 | 0 | 0 |
| Zwei S, sechs N | 0 | 0 | 0 |
| Zwei S, vier N, vier S | 0 | 0 | 0 |
| Zwei M ab leerem Netz | 0 | 69 | 72 |
| Zwei S, ein M | 15 | 0 | 72 |
| Zwei S, zwei M | 0 | 22 | 72 |
| Zwei S, vier M | 0 | 55 | 60 |
| Zwei S, vier M, zwei S | 33 | 0 | 54 |
| Zwei S, vier M, vier S | 57 | 0 | 60 |
| Zehn S | 57 | – | 60 |

Bereits nach dem ersten M stimmen 72 innere Musterfolgen vollständig
mit der ursprünglichen Positionsregel überein. Nur 15 der 72 Fälle
erfüllen auch noch alle alten Bewegungsvorgaben. Beim längeren
Durchlauf lässt selbst ohne Wechsel die Leistung nach. Da die
Reihenfolge der Übungen von Block zu Block variiert, erlauben die
frisch trainierten Kontrollen hier noch keinen direkten Schluss
über die Geschwindigkeit des Wiederlernens.

## Was während des Übens geschieht

Ein Block enthält pro Bedeutung 24 Übungen mit Demonstration und
24 ohne. Die zum gezeigten Bild gehörende Auswahlgruppe enthält
16 Zellen. Über vier Starts und zwei Bedeutungen ergeben sich
3.072 mögliche Aktivierungen je Bedingung. Die folgenden Zahlen
gelten bei 7.401 µs für die Übungen **ohne** Demonstration.

| Block | Regel beibehalten | Ab Block 3 umkehren |
|---|---:|---:|
| 1 | 0 | 0 |
| 2 | 52 | 52 |
| 3 | 462 | 3.072 |
| 4 | 651 | 3.066 |
| 6 | 929 | 2.970 |
| 8 | 1.005 | 2.913 |

Bei vorhandener Demonstration feuern in jedem Block alle 3.072
Zellen dieser Zählung. Im ersten Block nach der Umkehr ist diese
Aktivität auch ohne Demonstration vollständig vorhanden. Eine
mögliche Folge ist, dass die geübten Fragebilder die bisherige
Wahl während des weiteren Lernens immer wieder verstärken. Der
Vergleich beruht auf einer Beobachtung der Aktivität. Für den
Ursachentest wird der gemeinsame Vorimpuls während der Übung über
[weitere hemmende Kontakte][native] auf die Auswahlzellen geleitet.
Der [erste Vergleich der Eingriffe](reversal_pilot.md) trennt die
Hemmung von der Änderung der Demonstrationsstärke.

## Prüfen

Die Nachrechnung rekonstruiert 25.991.333 aufgezeichnete Impulse,
37.596.672 Gewichtsänderungen durch zeitliche Paarung und 60.288
lokale Begrenzungsschritte aus 224 Simulationen. Im Ordner
`research` mit NumPy laufen die Prüfungen mit folgenden Befehlen.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/visual-change
python3 -B -m sensory_model.switches "$p.json.gz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_retention "$p.json.gz" "$p-estimates.json.gz" --switches
python3 -B -m sensory_model.practice_counts "$p.json.gz" SSSSSSSSSS SSNNNNNN
~~~

Für die Aufnahme galt der [Stand vor der zusätzlichen Hemmung][base].
Eine Wiederholung verwendet ein frisches Verzeichnis.

~~~sh
d=$(mktemp -d)
python3 -B -m sensory_model.switches "$d/data.json.gz" --estimates "$d/totals.json.gz" \
    --binary target/release/examples/sensory_organization --folder "$d/cases" --jobs 3
~~~

[base]: https://github.com/SirGator/NERVA_Modell/tree/960cc7c21176487935b6edd7d7cd3e78d3415825/research/examples/sensory_organization
[native]: ../examples/sensory_organization/timed_visual/regulator.rs
