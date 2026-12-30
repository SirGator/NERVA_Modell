# Wechselt die Handlung wirklich mit der Frage?

**Ja, bei einem Teil der neuen Einzelbilder.** Mit einer Region erreicht
NERVA 74 von 864 vollständigen Vierergruppen. Mit zwei Hauptregionen
und zwei Zusatzregionen gelingen 40 von 864. Die Übung mit
widersprüchlichen Fragen erreicht in den zugehörigen Kontrollen
zwischen null und vier Gruppen. Die meisten neuen Fragen bleiben
ungelöst.

[Vorabfestlegung][plan] · [Vorgehen](selection.md) ·
[Vorserie](results/strength.json.gz) · [Antworten](results/conditioned.json.gz) ·
[Schätzungen](results/conditioned-estimates.json.gz) ·
[Auswertung](conditioned_report.py) · [Kontrolle](audit_conditioned.py)

## Vier Entscheidungen zu derselben Aufnahme

Im [ersten Versuch](selection.md) konnten zwei richtige Antworten auf
dasselbe Fragebild genügen. Jetzt muss bei festem Bild und Zeitpunkt
auch ein Wechsel der sichtbaren Frage das Verhalten umkehren. Ein
Beispiel zeigt `i` an der ersten Position. Die zweite bleibt leer.

| Erlernte Zuordnung | Fragebild `w` | Fragebild `g` |
|---|---|---|
| `w` fragt nach dem ersten Zeichen | Eindeutig `i` | Alle 32 Zellen stumm |
| `g` fragt nach dem ersten Zeichen | Alle 32 Zellen stumm | Eindeutig `i` |

Jede Zelle dieser Tabelle muss stimmen. Ist die zweite Position
besetzt, vertauschen sich die geforderten Reaktionen. Eine
Achtergruppe verlangt Erfolg an beiden Positionen.

SS übt zweimal die gleiche Zuordnung. NS kehrt sie im ersten Block um,
SN im zweiten. In jeder Variante bleiben alle 96 Bilder in derselben
Folge. Die Anzahlen der Impulse je motorischer Gruppe stimmen ebenfalls
überein. Das Netz erhält keine Auskunft über das Übungsprogramm.
Die Fragebilder bleiben in ihrer geübten Ansicht.

## 36 weitere Starts

| Schaltung und Eingangsstärke | SS auf Übungsansichten | SS auf neuen Ansichten | NS auf neuen Ansichten | SN auf neuen Ansichten |
|---|---:|---:|---:|---:|
| Zwei Hauptregionen und zwei weitere, 0,38 | 223/864 | 40/864 | 0/864 | 0/864 |
| Eine Region, 0,51 | 189/864 | 74/864 | 4/864 | 0/864 |
| Zwei Hauptregionen und zwei weitere, 0,51 | 160/864 | 45/864 | 0/864 | 0/864 |
| Eine Region, 0,38 | 90/864 | 24/864 | 0/864 | 0/864 |

Die ersten beiden Zeilen waren für die Hauptvergleiche festgelegt.
Gegenüber dem Mittel der widersprüchlichen Übungen beträgt der Gewinn
bei den Zusatzregionen **4,63 Prozentpunkte** mit einem
97,5-%-Intervall von 3,01 bis 6,37. Für die einzelne Region beträgt er
**8,33 Punkte** mit einem Intervall von 6,42 bis 10,36. Beide Ergebnisse
stützen einen Vorteil gleichbleibender Übung. Nur die zweite Untergrenze
liegt über der vorgegebenen Schwelle von fünf Punkten.

Der direkte Vergleich hängt von der Eingangsstärke ab. Bei 0,38 liegt
der Weg über Zusatzregionen im Mittel vorn, bei 0,51 die einzelne Region.
Das Experiment begründet keine allgemeine Rangfolge der Architekturen.

## Wie weit trägt die Regel?

Bei fester Frage und wechselnder Position gelingen mit Zusatzregionen
und 0,38 auf neuen Ansichten 46/864 Vierergruppen, mit einer Region und
0,51 sind es 65/864. Beide Fragen an beiden Positionen zusammen
gelingen nur 3/432 bzw. 5/432 Mal.

Alle Übungen enthalten jeweils nur ein Zeichen. Daher sind **alle**
vollständigen Zweierfolgen neu. Die [Auszählung](audit_selection.py)
führt die ursprüngliche Paaraufteilung aus der [Positionsaufgabe](position.md)
zur Vergleichbarkeit fort. Im vorab zurückgehaltenen Teil gelingen
mit Zusatzregionen und 0,38 auf bekannten Ansichten zwei vollständige
Achtergruppen von 216. Bei neuen Ansichten erreicht in diesem Teil
keine der zwölf Bedingungen einen vollständigen Wechsel.

## Nachvollziehen

Die [offene Serie](selection_strength.py) umfasst 54 Varianten auf sechs
Starts. Auf dem Weg über Zusatzregionen bei 0,38 gelang SS bei neuen
Ansichten in 6/144 Vierergruppen, NS und SN jeweils in keiner.
Die Rate wurde für die Bestätigung auf 0,06 festgelegt, die relative
Abschwächung auf 16 %. Die 648 Simulationen der Vorserie wurden nach
einem ersten Durchgang mit einer neueren Programmversion mit dem
[festgelegten Programm][engine] wiederholt. Beide Aufnahmen stimmen
einschließlich der Ereigniszeiten überein. Das Archiv enthält die
Wiederholung. Für die Bestätigung kamen 864 Simulationen hinzu.
Bei sechs Arbeitern dauerten sie 526 s bei 3.057 CPU-Sekunden.

Die beiden Prüfprogramme kontrollieren 41.472 Wechsel, je 20.736
Vierergruppen in beiden Richtungen, 10.368 Achtergruppen zu
Einzelbildern und 15.552 vollständige Zweierfragen sowie die beiden
Intervalle. Aus `research` lassen sie sich so wiederholen.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_organization/results
python3 -B -m sensory_organization.selection_strength "$p/strength.json.gz" > /tmp/strength.log
python3 -B -m sensory_organization.audit_selection "$p/strength.json.gz" /tmp/strength.log
python3 -B -m sensory_organization.conditioned "$p/conditioned.json.gz" > /tmp/questions.log
python3 -B -m sensory_organization.audit_selection "$p/conditioned.json.gz" /tmp/questions.log
python3 -B -m sensory_organization.conditioned_report "$p/conditioned.json.gz" \
  "$p/conditioned-estimates.json.gz"
python3 -B -m sensory_organization.audit_conditioned "$p/conditioned.json.gz" \
  "$p/conditioned-estimates.json.gz"
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/06e0514d6f6e8c2f5222aadbd56e45da22b0aacd/research/sensory_organization/CONDITIONED_PLAN.md
[engine]: https://github.com/SirGator/NERVA_Modell/tree/bc67eaa1416ee45ca902b214cfc39278e902fc31/research/examples/sensory_organization
