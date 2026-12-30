# Wenn die Antworten verschwunden sind, können die Gewichte noch verschieden sein

Nach 96 Gegenübungen ist kein ursprünglicher Fall mehr vollständig
richtig. Nach 1.152 Gegenübungen haben die beiden Lernverläufe in
sämtlichen Prüfungen dieselben Impulse. Ihre Gewichte unterscheiden
sich zu diesem Zeitpunkt noch in jedem Vergleichspaar. Nach 4.608
Gegenübungen sind auch die 12.288 lernenden Verbindungen in vielen
Netzen exakt gleich.

[Versuch](persistence.py) · [Berechnung der Gewichtsunterschiede](memory_trace.py) ·
[Archiv](results/visual-persistence.jsonl.xz) · [Einzelwerte](results/visual-persistence-estimates.json.gz) ·
[Nachrechnung](audit_persistence.py)

![Vergleich der identischen Impulsverläufe und Gewichte über 4.608 gemeinsame Gegenübungen](../sensory_organization/figures/persistence.svg)

## Eine kontrollierte Vorgeschichte

Wir vergleichen die Starts 31050 bis 31061 mit jeweils zwei
Bedeutungen derselben Fragebilder. Beim Regelwechsel ändern die
Fragen ihre Bedeutung. Beim Bewegungswechsel tauschen i und m
sowie c und x ihre Bewegungen. Die erste Gruppe lernt die
Ausgangszuordnung 96 Mal. Die Kontrolle übt von Anfang an die
Gegenzuordnung. Beide sehen dieselben Bilder. Nach diesen 96
Übungen sind auch alle weiteren Rückmeldungen paarweise gleich.
Auf 4.608 Gegenübungen folgen 192 Übungen der ersten Zuordnung.

Wir prüfen auf Kopien zu 26 Zeitpunkten. Für die Bewegung zählen
zwölf Starts mit je 18 Fällen. Ein Fall verlangt 24 richtige
Entscheidungen über beide Fragebedeutungen hinweg, einschließlich
der leeren Zielpositionen. Für den Vergleich der Impulse zählen
beide Bedeutungen einzeln. Von 24 Netzpaaren je Wechsel prüfen
wir je 157 Folgen einschließlich einer Leerprobe. Jeder Unterschied
bei einer Zelle oder einem Impulszeitpunkt zählt die Folge als
abweichend, unabhängig von der Motorantwort.

| Gemeinsame Gegenübungen | Erste Regel / 216 | Erste Bewegung / 216 | Abweichende Folgen bei Regelwechsel / 3.768 | Bei Bewegungswechsel / 3.768 | Alle Gewichte gleich bei Regelwechsel / 24 | Bei Bewegungswechsel / 24 |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 213 | 213 | 3.744 | 3.080 | 0 | 0 |
| 48 | 78 | 55 | 3.744 | 3.072 | 0 | 0 |
| 96 | 0 | 0 | 3.744 | 2.920 | 0 | 0 |
| 192 | 0 | 0 | 3.182 | 2.136 | 0 | 0 |
| 384 | 0 | 0 | 1.204 | 440 | 0 | 0 |
| 576 | 0 | 0 | 181 | 64 | 0 | 0 |
| 768 | 0 | 0 | 4 | 16 | 0 | 0 |
| 1.152 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2.688 | 0 | 0 | 0 | 0 | 1 | 0 |
| 3.456 | 0 | 0 | 0 | 0 | 10 | 8 |
| 4.608 | 0 | 0 | 0 | 0 | 19 | 16 |

Die exakte innere Bildauswahl für die erste Regel fällt beim
Regelwechsel nach 96 Gegenübungen auf 0 von 216. Bei vertauschten
Bewegungen bleibt sie über den gesamten Versuch in 216 von 216
Fällen erhalten. Dasselbe gilt in diesem Arm für die Weiterleitung
der ungeübten Zeichen mit 108 von 108 Fällen.

## Richtung und Größe der verbleibenden Unterschiede

Für jede Gruppe von 4.096 Kontakten bilden wir den Vektor der
Gewichtsunterschiede innerhalb eines Paars. Die Länge relativ
zum ersten Unterschied misst die verbliebene Größe. Der Kosinus
zur ursprünglichen Richtung zeigt, wie ähnlich das Muster noch ist.
Ein verschwindender Vektor hat keine Richtung. In der folgenden
Auswahl von Messpunkten existieren alle 24 Richtungen pro Spalte.
Wir rekonstruieren zuerst die tatsächlich gespeicherten Werte
mit einfacher Genauigkeit und rechnen danach mit doppelter.

| Gegenübungen | Relative Länge Vorhersage | Kosinus Auswahl | Kosinus Vorhersage | Kosinus Motorik |
|---:|---:|---:|---:|---:|
| 768 | 0,00044 | 1,00000 | 1,00000 | 1,00000 |
| 1.152 | 0,0000092 | 0,99986 | 0,99989 | 0,99996 |
| 1.344 | 0,0000014 | 0,99491 | 0,99596 | 0,99836 |
| 1.536 | 0,00000027 | 0,82639 | 0,85450 | 0,92683 |
| 1.728 | 0,00000012 | 0,42767 | 0,47306 | 0,45022 |
| 2.112 | 0,000000071 | 0,04914 | 0,09437 | 0,09225 |

Die ersten beiden Gruppen betreffen den Regelwechsel, die
Motorik den Bewegungswechsel. Die Werte sind Mittel über die
Vergleichspaare. Die jeweils übrigen Gruppen bleiben paarweise
identisch. Nach 4.608 Gegenübungen ist der größte Unterschied
eines Einzelkontakts kleiner als 0,000000008. Bei solchen
Größen beeinflusst die numerische Auflösung den Befund.

## Rückkehr nach langer Gegenübung

| Weitere Übungen | Erste Regel / 216 | Kontrolle / 216 | Erste Bewegung / 216 | Kontrolle / 216 |
|---:|---:|---:|---:|---:|
| 0 | 0 | 0 | 0 | 0 |
| 72 | 0 | 0 | 0 | 0 |
| 96 | 72 | 72 | 63 | 63 |
| 144 | 184 | 184 | 175 | 175 |
| 192 | 207 | 207 | 201 | 201 |

Alle Erfolge liegen paarweise auf denselben Aufgaben. Auch die
Impulse der Prüfungen sind bei jeder dieser Messungen identisch.
Der [Vorteil nach 192 Gegenübungen](exchange_confirmation.md)
ist hier nach 4.608 Gegenübungen bei der Rückkehr nicht mehr
nachweisbar. Die [Rückkehr an neun früheren Zwischenständen](return_curve.md)
zeigt nach 576 Gegenübungen noch Unterschiede in einzelnen
Impulsfolgen und nach 768 bei einer Messung erneut einen
kleinen Vorsprung bei der Regel.

**Was der Versuch trennt.** Eine verlorene Antwort kann mit
einer vollständig erhaltenen inneren Auswahl zusammenfallen.
Verhalten und gemessene Impulse können bereits identisch sein,
obwohl sich die Verbindungen unterscheiden. Bei identischen
Gewichten ist in diesen Verbindungen kein Unterschied der
Vorgeschichte mehr gespeichert. Die Messung belegt weder
Gleichheit aller flüchtigen Zustände noch identische Antworten
auf jeden möglichen Reiz. Sie rechtfertigt keine pauschale
Diagnose „entverstanden“.

Die unabhängige Rekonstruktion umfasst 96 Netze, 2.496
Prüfreihen, 170.630.073 Impulse und 225.607.680 synaptische
Aktualisierungen. Sie prüft die gespeicherten Zwischengewichte
mit der ursprünglichen Genauigkeit.

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/visual-persistence
python3 -B -m sensory_model.persistence "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_persistence "$p.jsonl.xz" "$p-estimates.json.gz"
python3 -B -m sensory_organization.persistence_figure
~~~
