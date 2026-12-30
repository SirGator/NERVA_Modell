# Bis zu zwölf frühe Eingänge, dann kippt die zeitliche Auswahl

Bei bis zu zwölf frühen Eingängen löst der gemeinsame Takt
auf 24 neuen Starts immer am zweiten Fragefragment aus.
In der ungestörten Referenz gelingen 423 von 432 Fällen.
**Alle 423 Erfolge bleiben erhalten.** Bei 13 frühen Eingängen
gelingt kein einziger Fall.

Die [spätere Schaltung mit verzögerter Hemmung](time_gate_confirmation.md)
erreicht auf weiteren Starts 22 frühe Eingänge. Sie lässt
sich mit [`--full-cue`](full_cue.md) getrennt von der hier
untersuchten Schaltung verwenden.

[Vorab veröffentlichter Plan][plan] · [Versuchsablauf](window_confirmation.py) ·
[Archiv](results/onset-held.json.gz) · [Auswertung](results/onset-held-estimates.json.gz) ·
[Nachrechnung](audit_window_confirmation.py)

![Zwei gemessene Eingangsfolgen, Auslösezeit und Anteil identischer Impulse bei fünf Zeiteinstellungen](../sensory_organization/figures/window.svg)

## Was die neue Zeitregion leistet

Die [Vorserie mit Hemisphären](orienting.md) hatte gezeigt,
dass schon die kleinere Schaltung auf verteilte Fragen reagieren
kann. Hier lernen alle fünf Varianten mit je 937 Zellen und
21.984 Verbindungen auf den Starts 30970 bis 30993. Jedes Netz
übt mit 96 vollständigen Fragebildern und jeweils einem Zeichen.
Zwei Netze pro Start lernen entgegengesetzte Fragebedeutungen.
Kein Eingang nennt den Zeitpunkt der eigentlichen Frage.

Im Test kommt zuerst eine Gruppe zufälliger Elektroden oder
ein Ausschnitt aus einem ungeübten Zeichen. Nach 1.200 bis
2.200 µs folgen drei Fragmente einer Frage. Das erste Fragment
hat neun bis elf Elektroden. Nach 150 bis 230 µs kommen acht
oder neun hinzu. Spätestens 440 µs nach dem ersten Fragment
sind alle 24 angekommen. Die Zeichen folgen nominell nach
2.400 und 3.600 µs. Ihre Elektroden schwanken unabhängig.

| Eingang | Vorimpuls | Abweichung der Zeichen | Gleiche Impulsfolge / 7.488 | Fälle / 432 | Ungeübte Zeichen exakt / 1.728 |
|---|---:|---|---:|---:|---:|
| Referenz mit ungeteilter Frage | keiner | 0 µs | 7.488 | 423 | 1.728 |
| Gemischt | 1 bis 12 | −400 bis +400 µs | 7.488 | 423 | 1.728 |
| Frühe Zeichen | 12 | −400 bis −330 µs | 7.488 | 423 | 1.728 |
| Überlastung | 13 | −400 bis +400 µs | 0 | 0 | 0 |

Gemischt und Überlastung verwenden nach dem Vorimpuls
dieselben Eingaben. Die Abbildung zeigt ein Paar mit zwölf
und dreizehn frühen Elektroden aus Start 30970. Verglichen
werden alle Impulse der nachgeschalteten 675 Zellen. Wir
verschieben die Zeitachse einmalig um den tatsächlich gemessenen
Unterschied der Auslösezeit. Die Zuordnung zu den einzelnen
Bildern wird dabei nicht nachträglich korrigiert.

Je Start zählen 156 Folgen pro Bedeutung. Ein Fall verlangt
24 richtige Bewegungen und Ruheentscheidungen für ein geübtes
Zeichenpaar in einer neuen Ansicht. Die Weiterleitung von h, r
und y wird getrennt an der inneren Auswahl geprüft. Eine
korrekte Weiterleitung bedeutet noch keine passende Bewegung.

## Was geschieht, wenn nur ein Parameter zurückgesetzt wird?

Die Zahl der Kontakte bleibt gleich. Die Auslöser integrieren über 400 µs bis zur Schwelle 13.
Die Speicherzellen integrieren über 1.000 µs und bleiben nach
einem Impuls 100 µs lang gesperrt. Die Tabelle gilt für zwölf
frühe Eingänge und durchweg verfrühte Zeichen.

| Schaltung | Auslösen am zweiten Fragment / 7.488 | Gleiche Impulsfolge / 7.488 | Fälle / 432 | Vorteil der gemeinsamen Einstellung in Punkten mit 98,75-%-Intervall |
|---|---:|---:|---:|---:|
| Gemeinsam | 7.488 | 7.488 | 423 | – |
| Schwelle 12 | 0 | 0 | 0 | 100,00 [100,00, 100,00] |
| Integration der Auslöser 200 µs | 1.718 | 1.718 | 0 | 77,06 [75,67, 78,37] |
| Speicherung 800 µs | 7.488 | 0 | 0 | 100,00 [100,00, 100,00] |
| Sperrzeit 300 µs | 7.488 | 2.304 | 291 | 69,23 [69,23, 69,23] |

Die letzte Spalte bezieht sich auf die identische Impulsfolge.
Sämtliche 24 Starts liegen in allen vier Vergleichen mehr als
25 Punkte vorn. Die einseitige Binomialsumme beträgt jeweils
1 / 16.777.216. Das Intervall beruht auf 99.999 Ziehungen
ganzer Starts. Gleichförmige Ergebnisse über die Starts erklären
die zusammenfallenden Intervallgrenzen.

Bei kurzer Speicherung löst der Takt pünktlich aus, doch die
frühen Zeicheneingänge erreichen beim Auslesen die Schwelle
nicht mehr. Bei langer Sperrzeit bleiben die Ausgaben von
291 Fällen richtig, obwohl jede Folge mit zwei Zeichen eine
innere Abweichung hat. Die 2.304 unveränderten Folgen haben
nur ein Zeichen. Das zeigt, warum wir die innere Aktivität
zusätzlich zum Verhalten verfolgen.

## Grenzen und Wiederholung

Die Starts sind neu. Die Bildaufnahmen und der Zeitraum für
die drei Ausleseimpulse stammen aus der Vorserie. Die fünf
Bedingungen testen gezielt die zeitlichen Parameter. Über
beliebige Bildraten, andere Objektklassen oder frei laufende
Bildströme lässt sich daraus keine Aussage ableiten.

Die unabhängige Prüfung umfasst alle 240 Simulationen.
Sie rekonstruiert 52.946.659 Impulse in 173.040 Episoden
und prüft 11.059.200 synaptische Aktualisierungen sowie
2.949.120 gespeicherte Gewichte. Alle fünf Varianten teilen
sich pro Start und Bedeutung die unveränderte Übung und die
ursprüngliche Aktivität bei pünktlichen Eingängen.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/onset-held
python3 -B -m sensory_model.window_confirmation "$p.json.gz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_window_confirmation "$p.json.gz" "$p-estimates.json.gz"
python3 -B -m sensory_organization.window_figure
~~~

Für eine eigene Messung im Verzeichnis `research` lässt sich
der [ursprüngliche Rust-Stand][native] verwenden.

~~~sh
cargo build --release --locked --example sensory_organization
d=$(mktemp -d)
python3 -B -m sensory_model.window_confirmation "$d/data.json.gz" --estimates "$d/totals.json.gz" \
    --binary target/release/examples/sensory_organization --folder "$d/cases" --jobs 3
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/5540b0064813120f8aa2c404c2120dced90a4b2a/research/sensory_model/WINDOW_PLAN.md
[native]: https://github.com/SirGator/NERVA_Modell/blob/6584ea7c9329e6869659cc381b6346abd6d570a6/research/examples/sensory_organization/timed_visual/clock.rs
