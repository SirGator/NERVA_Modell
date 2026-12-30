# Wann die lernende Zeitregion zu lange wartet

Bei schwächerer Hemmung trifft die Schaltung mit vier
Hemisphären und zwei lernenden Kontaktgruppen den Zeitpunkt
in **360 von 468** Folgen. Mit festen Gewichten der Zeitregion
gelingt das 149 Mal. Bei stärkerer Hemmung liegen die festen
Gewichte mit **468 von 468** vor den lernenden mit 345.
Die 123 Fehler der lernenden Variante sind jetzt Verspätungen.

Das ist eine offene Suche an den drei Starts 31440 bis 31442.
Insbesondere die Stärke der Eingänge von 0,82 und die Hemmung
von 0,10 wurden nach ersten Versuchen an Start 31440 gewählt.

[Am gespeicherten Modell ausprobieren](timing_tissue.md) ·
[Versuch](timing_pairs.py) · [Archiv](results/timing-pairs.jsonl.xz) ·
[Auswertung](results/timing-pairs-estimates.json.gz) · [Nachrechnung](audit_timing_pairs.py) ·
[Zeitpunkte und Kontakte](timing_effects.py) · [Plan für 20 neue Starts](TIMING_PAIRS_PLAN.md)
· [Ergebnisse auf 20 neuen Starts](timing_pairs_confirmation.md)

![Anteil der Auslösungen beim dritten Fragment nach Stärke der Hemmung und Anzahl der Hemisphären](../sensory_organization/figures/timing-pairs.svg)

## Was in der Region lernt

Bei der [rein hemmenden Region](time_suppression.md) blieben
die inneren Gewichte unter der verwendeten Lernregel konstant.
Hier erhalten 384 erregende Zellen je acht Kontakte vom ersten
Sehfeld und acht vom übrigen Zeitgewebe. Zwei benachbarte Zellen
teilen sich eine hemmende Zelle. Jede der 192 hemmenden Zellen
kann pro Folge einmal feuern und erreicht alle sechs Auslöser.
Die Lernregel und die Zelldynamik stammen aus dem bestehenden
Framework. Die Zuordnung zu den Gruppen ist vorgegeben.

Nach den ersten 96 normalen Übungen folgen 96 Episoden ohne
Bewegungsbeispiele. Üblicherweise kommen je zehn Impulse im
Abstand von 180 µs. Die beiden Kontrollen bieten alle 20
Elektroden gleichzeitig oder gar keine an. Die Freigabe des
Lernens an den beiden Kontaktgruppen gilt ab Übung eins.
Alle 22 Varianten haben 1.513 Zellen und 29.664 Kontakte.

| Vier Hemisphären bei 0,10 | Änderungen am Eingang | Änderungen innen | Rechtzeitig bei 22 | Rechtzeitig bei 11 + 11 | Auslösung bei Abbruch |
|---|---:|---:|---:|---:|---:|
| Beide Kontaktgruppen | 87.295 | 30.781 | 360 | 229 | 108 |
| Nur Eingänge | 86.833 | 0 | 248 | 173 | 220 |
| Nur innere Kontakte | 0 | 25.775 | 162 | 137 | 306 |
| Feste Gewichte | 0 | 0 | 149 | 135 | 319 |
| Beide, gleichzeitige Reize | 95.315 | 13.310 | 332 | 216 | 136 |
| Beide, Ruhephase | 0 | 0 | 251 | 174 | 217 |

Die Gewichtsänderungen zählen die zusätzlichen Episoden über
drei Starts bei einer der beiden Bedeutungen. Derselbe Kontakt
kann mehrfach lernen. Die Gewichte und Impulsfolgen der
Zeitregion stimmen für die beiden Bedeutungen überein. Für
die Zeitpunkte zählen wir deshalb pro Ansicht und Aufgabe
nur eine der beiden Messungen, insgesamt 468 je Bedingung.
Eine rechtzeitige Auslösung liegt 50 µs nach dem dritten
Fragefragment. Bei Abbruch fehlt dieses Fragment.

## Die gleiche Änderung kann zu stark werden

Bei 22 gleichzeitigen Störimpulsen vor der Frage antworten
im Mittel 126,8 der 192 hemmenden Zellen bei festen Gewichten
und 143,8 nach dem Lernen beider Kontaktgruppen. Die Zahl
der feuernden Zellen ist bei den drei Ausgangsgewichten jeweils
gleich. Der Einfluss auf die Auslöser ändert sich.

| Hemmung | Kontakte lernen | Vor dem dritten Fragment | Rechtzeitig | Später | Vollständig gelöste Fälle / 54 | Auswahl h, r, y / 216 |
|---|---|---:|---:|---:|---:|---:|
| 0,10 | keine | 319 | 149 | 0 | 33 | 187 |
| 0,10 | nur Eingänge | 220 | 248 | 0 | 36 | 197 |
| 0,10 | beide | 108 | 360 | 0 | 42 | 208 |
| 0,12 | keine | 35 | 433 | 0 | 54 | 213 |
| 0,12 | nur Eingänge | 11 | 457 | 0 | 54 | 216 |
| 0,12 | beide | 1 | 463 | 4 | 43 | 216 |
| 0,13 | keine | 0 | 468 | 0 | 54 | 216 |
| 0,13 | nur Eingänge | 0 | 456 | 12 | 42 | 212 |
| 0,13 | beide | 0 | 345 | 123 | 6 | 150 |

Ein vollständig gelöster Fall verlangt für ein Zeichenpaar
und eine Ansicht alle richtigen Bewegungen und Stille bei
leeren Zielen. Dazu gehören beide Zeichenreihenfolgen und
beide Bedeutungen der Fragen. Eine einzelne falsche Reaktion
auf eine leere Position kann mehrere Fälle kosten. Für h,
r und y prüfen wir die vollständige Weiterleitung der
richtigen Elektroden in den einzelnen Entscheidungen.

Frühe Auslösung und fehlerhafte Weiterleitung fallen nur
teilweise zusammen. Bei einer Hemmung von 0,10 und beiden
lernenden Kontaktgruppen stimmen nach dem Zeitabgleich 858
von 936 nachgeschalteten Impulsfolgen mit der ungestörten
Referenz überein. Bei 0,13 sind es 690. Die zusätzliche
Wartezeit kann dem Netz helfen, die Frage zu vervollständigen.
Kommt die Freigabe zu spät, stimmen die anschließenden
Bildzeiten nicht mehr.

## Aufteilung und Gewebe

Bei 0,10 lernen beide Kontaktgruppen. Ab zwei Hemisphären
stammen zwei der acht inneren Eingänge aus Nachbargruppen.
Die zusätzlichen Varianten verwenden vier Hemisphären.
Die letzte Spalte misst die richtige Bewegung oder Stille bei
22 gleichzeitigen Störimpulsen.

| Hemisphären oder Variante | Rechtzeitig bei 22 / 468 | Bei 11 + 11 / 468 | Bei 1 bis 22 / 468 | Vollständige Fälle / 54 |
|---|---:|---:|---:|---:|
| 1 | 382 | 237 | 406 | 42 |
| 2 | 376 | 230 | 411 | 44 |
| 3 | 370 | 231 | 407 | 41 |
| 4 | 360 | 229 | 402 | 42 |
| 6 | 365 | 238 | 411 | 41 |
| 8 | 361 | 229 | 409 | 41 |
| 16 | 363 | 226 | 406 | 45 |
| Keine Brücken | 365 | 224 | 401 | 40 |
| Vier Brücken je Zelle | 368 | 228 | 408 | 41 |
| Zwei Zellgruppen | 368 | 224 | 405 | 41 |
| Vier Schichten | 366 | 229 | 412 | 42 |

Eine Hemisphäre trifft bei 22 gleichzeitigen Impulsen am
häufigsten den Zeitpunkt. Sechzehn erreichen die meisten
vollständigen Fälle. Der Einfluss der Aufteilung ist hier
kleiner als der Wechsel des hemmenden Gewichts. Die Messung
trennt noch nicht, ob die einzelnen gelernten Wege entscheidend
sind oder bereits eine stärkere mittlere Erregung genügt.

## Unabhängige Prüfung

Die Nachrechnung rekonstruiert 94.604.295 Impulse und prüft
2.433.024 Endgewichte in 132 Netzen. Bei den 12.672 zusätzlichen
Episoden erreicht kein Lichtreiz die nachfolgende Auswahl.
Auch die lokalen Gewichtsgrenzen ändern dort keine Gewichte.

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/timing-pairs
python3 -B -m sensory_model.timing_pairs "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_timing_pairs "$p.jsonl.xz" "$p-estimates.json.gz"
python3 -B -m sensory_model.timing_effects "$p.jsonl.xz" "$p-estimates.json.gz"
python3 -B -m sensory_organization.timing_pairs_figure
~~~
