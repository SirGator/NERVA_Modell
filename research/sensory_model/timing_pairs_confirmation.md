# Auf 20 neuen Starts kehrt sich der Lernvorteil um

Das Lernen in der Zeitregion hat bei einem hemmenden
Gewicht von 0,10 einen Vorteil von **45,77 Prozentpunkten**.
Bei 0,13 treffen die festen Kontakte den Zeitpunkt dagegen
**22,98 Prozentpunkte** häufiger. Beide Richtungen zeigen
sich auf allen 20 neuen Starts.

Die Unterschiede betreffen 22 gleichzeitige Störimpulse vor
der eigentlichen Frage. Bei derselben Zahl von Impulsen in
zwei zeitlich getrennten Gruppen wechselt die Rangfolge erneut.
Für eine Wahl der Schaltung muss man also wissen, wie die
Störung zeitlich verteilt ist.

[Vorab veröffentlichter Plan][plan] · [Versuch](timing_pairs_confirmation.py) ·
[Archiv](results/timing-pairs-confirmation.jsonl.xz) · [Auswertung](results/timing-pairs-confirmation-estimates.json.gz) ·
[Nachrechnung](audit_timing_pairs_confirmation.py) · [Am Modell ausprobieren](timing_tissue.md)

![Unterschiede beim richtigen Auslösezeitpunkt auf 20 Starts und vollständig gelöste Entscheidungsfälle](../sensory_organization/figures/timing-pairs-confirmation.svg)

## Vier vorab festgelegte Vergleiche

Jeder Start von 31500 bis 31519 durchläuft dieselben zehn
Bedingungen und beide Bedeutungen. Alle Schaltungen haben
1.513 Zellen und 29.664 Kontakte. Zuerst üben sie 96 Mal an
einzeln gezeigten Zeichen. Dann folgen 96 Episoden ohne
Bewegungsbeispiele. Üblicherweise kommen zehn Lichtimpulse
und 180 µs später zehn weitere. Die [Vorserie](timing_pairs.md)
erklärt die Verdrahtung und die Wahl der Gewichte.

Pro Start messen wir 156 physische Folgen. Wir zählen jeden
Auslösezeitpunkt einmal, da das gesamte Zeitgewebe bei beiden
Bedeutungen identische Impulse liefert. Rechtzeitig bedeutet
genau 50 µs nach dem dritten Fragefragment. Bei Abbruch endet
die Eingabe nach dem zweiten Fragment. Dort zählt jedes
Auslösen als Fehler. Alle vier vorab festgelegten Vergleiche
erfüllen ihre Bedingungen.

| Vergleich bei 22 gleichzeitigen Störimpulsen | Vorteil in 3.120 Folgen | Prozentpunkte | Starts mit Vorteil | Mindestwerte |
|---|---:|---:|---:|---|
| Beide Gruppen lernen gegenüber nur Eingängen | 731 | 23,43 | 20 | 10 Punkte, 16 Starts |
| Zusätzliche Reize gegenüber Ruhe | 698 | 22,37 | 20 | 10 Punkte, 16 Starts |
| Geteilte gegenüber gleichzeitigen Reizen im Training | 164 | 5,26 | 20 | 3 Punkte, 15 Starts |
| Eine gegenüber sechzehn Hemisphären | 113 | 3,62 | 17 | 3 Punkte, 15 Starts |
| Lernen gegenüber festen Kontakten bei 0,10 | 1.428 | 45,77 | 20 | 10 Punkte, 16 Starts |
| Feste Kontakte gegenüber Lernen bei 0,13 | 717 | 22,98 | 20 | 10 Punkte, 16 Starts |

Die ersten beiden Zeilen gehören zur ersten gemeinsamen
Prüfung. Bei Abbruch sinkt die Zahl der Fehlauslösungen
jeweils um dieselben 731 und 698, ebenfalls auf allen 20
Starts. Diese Fehler hängen mit der zu frühen Auslösung im
vollständigen Verlauf zusammen. Die letzten beiden Zeilen
bilden zusammen die vierte Prüfung zur Umkehrung des Vorteils.

Beim Vergleich der Aufteilung stammen bei einer Hemisphäre
alle acht inneren Eingänge aus demselben Teil. Bei sechzehn
stammen zwei aus Nachbargruppen. Der gemessene Unterschied
gilt für diese beiden vollständigen Schaltpläne. Er isoliert
keinen reinen Effekt der Zahl der Teile.

## Warum der Zeitpunkt allein nicht reicht

Bei vier Hemisphären und lernenden Eingängen und inneren
Kontakten feuern nach 22 gleichzeitigen Störimpulsen im
Mittel 143,4 der 192 hemmenden Zellen. Bei festen Kontakten
sind es 126,1. Teilt man die 22 Impulse in zwei Gruppen,
sinkt das Mittel der lernenden Region auf 133,0, während
es bei den festen Kontakten bei 126,1 bleibt.

Bei 0,13 feuert die lernende Schaltung nach 22 gleichzeitigen
Impulsen 732 Mal zu spät. Bei zweimal elf gibt es elf
Verspätungen und zwei verfrühte Auslösungen. Bei der mittleren
Hemmung von 0,12 und derselben Lernfreigabe sind es nach
22 gleichzeitigen Impulsen neun Verspätungen und sechs
verfrühte Auslösungen. Die feste Schaltung bei 0,13 kommt
mit 15 verfrühten Auslösungen auf **dieselben 3.105 rechtzeitigen
Folgen**. Sie löst dennoch sieben zusätzliche Entscheidungsfälle.

| Variante | Rechtzeitig bei 22 | Rechtzeitig bei 11 + 11 | Auslösung bei Abbruch | Fälle bei 22 / 360 | Fälle bei 11 + 11 / 360 |
|---|---:|---:|---:|---:|---:|
| Vier Hemisphären, beide Gruppen lernen | 2.273 | 1.409 | 847 | 293 | 224 |
| Nur Eingänge lernen | 1.542 | 1.035 | 1.578 | 238 | 196 |
| Feste Kontakte | 845 | 806 | 2.275 | 188 | 187 |
| Ruhephase | 1.575 | 1.077 | 1.545 | 241 | 202 |
| Gleichzeitige Reize im Training | 2.109 | 1.325 | 1.011 | 282 | 219 |
| Eine Hemisphäre | 2.310 | 1.386 | 810 | 302 | 222 |
| Sechzehn Hemisphären | 2.197 | 1.361 | 923 | 288 | 228 |
| Lernen bei 0,12 | 3.105 | 3.050 | 6 | 347 | 341 |
| Lernen bei 0,13 | 2.388 | 3.107 | 0 | 17 | 341 |
| Feste Kontakte bei 0,13 | 3.105 | 3.103 | 15 | 354 | 354 |

Ohne nähere Angabe gilt das Gewicht 0,10. Die drei Spalten
zu den Zeitpunkten haben jeweils 3.120 Folgen. Ein vollständiger
Fall umfasst alle Anordnungen eines Zeichenpaars und die
leeren Zielpositionen bei beiden Bedeutungen und Fragen.
Bei 0,13 und lernenden Kontakten bleiben nach 22 gleichzeitigen
Störimpulsen nur 84 von 240 Einzelzeichen in ihrer jeweiligen
Ansicht unter allen Fragen und Anordnungen korrekt. Diese
Einzelprüfungen gehen in mehrere Zeichenpaare ein. Das erklärt,
warum 732 Verspätungen so viele vollständige Fälle kosten können.

Ohne Störung erreichen alle Varianten 354 von 360 vollständigen
Fällen. Die sechs Fehler entfallen je zur Hälfte auf die
Starts 31507 und 31512. Die innere Auswahl ist in allen 360
ungestörten Fällen korrekt.

## Übertragung und Impulsfolgen

Die Antwort auf h, r und y wird an den weitergeleiteten
Elektroden gemessen. Diese drei Zeichen haben keine geübte
Bewegung. Bei den Impulsfolgen vergleichen wir alle 675
nachgeschalteten Zellen nach Zeitabgleich mit dem ungestörten
Lauf. Hier zählen beide Bedeutungen der Fragebilder getrennt.

| Bei 22 gleichzeitigen Störimpulsen | Gleiche Impulsfolge / 6.240 | Auswahl h, r, y / 1.440 |
|---|---:|---:|
| Lernen bei 0,10 | 5.628 | 1.354 |
| Feste Kontakte bei 0,10 | 4.660 | 1.264 |
| Lernen bei 0,12 | 6.220 | 1.434 |
| Lernen bei 0,13 | 4.776 | 1.112 |
| Feste Kontakte bei 0,13 | 6.232 | 1.439 |

Die 20 Starts sind die Einheiten der Vergleiche. Aus der
Umkehrung folgt kein allgemeiner Vorteil des Einfrierens.
Die schwache und die starke Hemmung haben hier unterschiedliche
Fehler. Im [nächsten Versuch](TIMING_WEIGHTS_PLAN.md)
prüfen wir, ob sich die Wirkung durch Verschieben der
erlernten Gewichte bei gleicher Gewichtssumme verändert.
Die [Ergebnisse auf acht weiteren Starts](timing_weights.md)
zeigen einen stärkeren Effekt der Zuordnung am Eingang als
bei den inneren Kontakten.

## Nachrechnung

Die zweite Auswertung spielt 400 Netzläufe mit 38.400
zusätzlichen Episoden durch. Sie prüft 326.800 Folgen,
231.895.646 Impulse und 31.054.414 Gewichtsänderungen in
der Zeitregion.

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/timing-pairs-confirmation
python3 -B -m sensory_model.timing_pairs_confirmation "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_timing_pairs_confirmation "$p.jsonl.xz" "$p-estimates.json.gz"
python3 -B -m sensory_model.timing_effects "$p.jsonl.xz" "$p-estimates.json.gz"
python3 -B -m sensory_organization.timing_pairs_confirmation_figure
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/b007fe9ea8acf28358bb2caaa089a47bd34e0eab/research/sensory_model/TIMING_PAIRS_PLAN.md
