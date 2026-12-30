# Wenn nur Frage, Bild oder Zeitpunkt wechselt

Jeder Vergleich beginnt mit demselben trainierten Netz. Wir verändern
an eingefrorenen Kopien getrennt die Frage, die beiden Zeichen und
die Bildzeiten. Die [Aufgabe zur Positionsauswahl](temporal.md)
verlangt acht richtige Antworten je Paar. Für die Weitergabe müssen
alle acht Durchläufe genau das gefragte Muster vor der Motorik zeigen.

Die 48 Simulationen enthalten acht weitere Starts (30440–30447),
zwei entgegengesetzte Bedeutungen und drei Übungsbedingungen. Alle
üben an einzelnen Zeichen in drei Ansichten. Der Test zeigt stets
zwei Zeichen aus den drei zurückgehaltenen Ansichten. In jeder Zeile
gibt es 144 vollständige Entscheidungen je Bedingung.

## Was kommt an der Motorik an?

| Änderung gegenüber unveränderten Fragebildern | Acht exakte Muster | Acht richtige Bewegungen | Richtige Einzelantworten / 1.152 |
|---|---:|---:|---:|
| Keine | 144 | 144 | 1.152 |
| Bewegter Cursor nur beim Zeichenpaar | 144 | 0 | 288 |
| Bewegter Cursor nur bei der Frage | 0 | 0 | 0 |
| Bewegter Cursor bei allen Bildern | 0 | 0 | 0 |
| Fehlendes Fragebild | 0 | 0 | 0 |

Die Aufnahmen mit und ohne Cursorbewegung stammen aus getrennten
[Aufzeichnungen](../sensory_field/README.md). Beim Wechsel der
Zeichenbilder erreichen in jeder Probe die **neuen** Elektroden das
gemeinsame Feld. Die Bewegung passt nur in einem Viertel der Fälle.
Bei verändertem Fragebild bleiben schon beide Gruppen der Auswahl
stumm. Das gleiche Endergebnis von null vollständigen Bewegungen
hat also zwei verschiedene Ursachen.

## Wie eng ist das Zeitfenster?

Beide Bilder verschieben sich gemeinsam. Ihr Abstand bleibt bei
1.200 µs. Die Frage bleibt bei der Grundansicht. Die Spalten zählen
vollständig richtige Bewegungen. Die beiden rechten Bedingungen
verwenden im Unterricht wechselnde Fragen.

| Verschiebung in µs | Grundansicht geübt | Wechsel geübt | Wechsel geübt, Schwelle 1,09 |
|---:|---:|---:|---:|
| −600 | 0 | 0 | 0 |
| −400 | 0 | 0 | 0 |
| −200 | 144 | 0 | 144 |
| −100 | 144 | 144 | 0 |
| −50 | 144 | 0 | 0 |
| 0 | 144 | 112 | 144 |
| +50 | 144 | 0 | 144 |
| +100 | 144 | 0 | 144 |
| +200 | 0 | 0 | 0 |
| +400 | 0 | 0 | 0 |
| +600 | 0 | 0 | 0 |

Bei der niedrigeren Schwelle und 100 µs früherem Beginn feuern
durchschnittlich 58,8 % der Zellen des konkurrierenden Wegs mit.
Am üblichen Zeitpunkt sind es 4,5 %. Bei der Grundansicht ohne
Wechsel genügt bereits die Verzögerung **eines** der Bilder um 200 µs,
um 576 von 1.152 Einzelantworten verstummen zu lassen. Unabhängig
davon, welches Bild verspätet ist, gehen alle 144 vollständigen
Entscheidungen verloren.

## Prüfung

[Versuch](visual_limits.py) · [Daten](results/limits.json.gz) ·
[Einzelwerte](results/limits-estimates.json.gz) · [Nachrechnung](audit_limits.py)

Eine direkte Rechnung mit den gemessenen Bildimpulsen bestätigt
17.276.346 Spikes in 87.600 Übungen und Prüfungen. Die Veränderung
der Bildzeiten verschiebt dabei auch innere Impulse. Der Prüfer
berücksichtigt deren tatsächliche Zeiten. Aus `research` ausführen.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_organization/results
python3 -B -m sensory_organization.visual_limits "$p/limits.json.gz" --estimates "$p/limits-estimates.json.gz"
python3 -B -m sensory_organization.audit_limits "$p/limits.json.gz" "$p/limits-estimates.json.gz"
~~~
