# Wenn ein lokaler Lernweg den Erhalt erschwert

**Die gemischte Schaltung lernt beide Zuordnungen besser, wenn
bestimmte lokale Kontakte ihre Anfangsstärke behalten.** Das betrifft
die Verbindungen von frühen zu späten Empfängern. Bleiben diese
Gewichte während der Übung fest, steigt der Anteil korrekter
Zuordnungswechsel nach beiden Lernphasen von 34,22 auf 42,66 %.
Die Gegenrichtung zeigt diesen Vorteil nicht.

[Vorab veröffentlichter Plan][plan] · [Vorserie](pathways.md) ·
[Simulator][engine] · [Motorzeiten und Kontaktgruppen](results/path-confirm.json.gz) ·
[Ergebnisse je Start](results/path-estimates.json.gz)

![Verteilung der gepaarten Unterschiede bei beiden Eingriffen über 40 Netzstarts](figures/path_effect.svg)

## Derselbe Kontakt in zwei Rollen

Die [ursprüngliche Schaltung](timing.md) hat zwei Hemisphären und
zwei zusätzliche Regionen. Deren Eingänge aus den Hemisphären
sind entweder 240 oder 960 µs unterwegs. Wir vertauschen alle
schnellen und langsamen Eingänge. So wird jeder lokale Kontakt
zwischen einer früh und einer spät angeregten Zelle auch in der
umgekehrten zeitlichen Rolle geprüft. Quelle und Ziel bleiben
dieselben Zellen. Die Zuordnung zu schnell und langsam stammt aus
der Leitungslänge in Modellzeit. Ob und wann die Zelle tatsächlich
feuert, hängt von der eintreffenden Aktivität ab.

Je Start und Belegung betrifft der Vergleich 350 bis 377 der
1.440 lokalen Kontakte, im Mittel 365,2. Wir ändern ausschließlich
die Plastizität und die Gewichte dieser Teilmenge. Bei der kurzen
Rücknahme werden die betroffenen Gewichte auf einer eingefrorenen
Kopie auf ihren Ausgangswert 0,1 gesetzt. Nach dem Lösen kehren die
ursprünglichen Antworten zurück. In der zweiten Bedingung behalten
diese Kontakte das Gewicht 0,1 während beider Übungen und Prüfungen.

## Vorab festgelegte Hauptfragen

Der Vergleich zählt einen Wechsel nur bei zwei richtigen Antworten
auf dasselbe Bild unter vertauschter Zuordnung. Wir messen beide
Zeichenpaare auf drei neuen Ansichten nach beiden Lernphasen.
Es gibt je Start 96 Prüfgelegenheiten über beide Lernreihenfolgen
und beide Belegungen der Zeitgruppen.

| Eingriff früh → spät gegenüber spät → früh | Differenz | 97,5-%-Intervall | Positive Starts | Netto richtige Wechsel |
|---|---:|---:|---:|---:|
| Nur beim Abruf zurückgesetzt | +5,52 Punkte | +3,15 bis +7,86 | 31/40 | +212/3.840 |
| Beim Lernen und Abruf fest | **+8,44 Punkte** | **+5,86 bis +11,04** | **37/40** | **+324/3.840** |

Die Untergrenze überschreitet die vorab verlangten fünf Punkte
nur im zweiten Vergleich. Der erste zeigt einen positiven Beitrag
zur Wiederherstellung. Seine Größe bleibt gegenüber der festgelegten
Schwelle unsicher. Für die Intervalle werden 99.999-mal jeweils
40 vollständige Starts mit Zurücklegen gezogen.

## Was ändert sich am Verhalten?

| Früh → spät | Freies Lernen | Nur zum Abruf zurückgesetzt | Von Beginn an fest |
|---|---:|---:|---:|
| Erstes Paar nach der ersten Übung | 59,90 % | 63,54 % | 66,04 % |
| Erstes Paar bei beiden Prüfungen richtig¹ | 26,46 % | 34,38 % | 39,22 % |
| Erstes Paar am Ende | 29,22 % | 36,25 % | 41,35 % |
| Zweites Paar am Ende | 39,22 % | 43,23 % | 43,96 % |
| Beide Paare im Mittel am Ende | 34,22 % | 39,74 % | 42,66 % |
| Einzelwahlen | 46,77 % | 53,14 % | 55,95 % |
| Gleichstände | 32,33 % | 27,45 % | 24,88 % |
| Stille | 0,25 % | 0,46 % | 0,52 % |
| Aktive Zellen beider Zusatzregionen pro Bild | 44,15 | 39,94 | 39,94 |

¹ Bezogen auf alle Fälle des ersten Paars. Die kurzfristige
Rücknahme wird bei **beiden** Prüfungen separat durchgeführt.
Eine Rückkehr zuvor verlorener Einzelfälle wurde für die breitere
Sperre [gesondert gemessen](recovered.md).

Beim Festhalten verbessern sich sowohl Ersterwerb als auch Neulernen.
Gegenüber dem gleichen Eingriff auf der Gegenrichtung steigt das
zweimal richtige erste Paar um 12,76 Punkte [10,73 bis 14,79].
Für das zweite Paar ergeben sich +4,74 Punkte [2,14 bis 7,40].
Diese 95-%-Intervalle sind beschreibend. Die Verringerung von
Gleichständen erklärt einen Teil der zusätzlichen richtigen Wahlen.

## Was trägt die enge Gegenprobe bei?

Die ungehindert gelernten Gewichte erreichen von früh nach spät im
Mittel 0,189, in umgekehrter Richtung 0,094. Das kurzfristige
Zurücksetzen der Gegenrichtung ändert in allen 1.280 geprüften
Antwortserien weder die Motorzeiten noch die regionalen Zählwerte.

Die [genauer gepaarte Auswahl](matched.md) umfasst pro Zeitbelegung
nur 28 bis 65 Kontakte je Gruppe, im Mittel 45,0. Frühe und späte
Quellen haben dasselbe Ziel, Vorzeichen und dieselbe
Aktivierungshäufigkeit vor der Übung. Für diese kleinere Teilmenge
liegt der Vorteil bei +0,29 Punkten [−0,63 bis +1,20] beim Abruf
und +0,31 Punkten [−0,73 bis +1,30] bei festen Gewichten.

Damit ist für diese Schaltung eine Wirkung der **gesamten Weggruppe**
belegt. Die Beobachtung sagt wenig über einzelne Kontakte aus.
Da die Klassengrenze aus der angelegten Laufzeitverteilung stammt,
ist das Festhalten dieser Wege ein experimenteller Eingriff.
Offen bleibt, ob eine rein lokale Entwicklung den Effekt ohne
Kenntnis dieser Einteilung erzielen kann.

## Prüfung und Aufwand

Die [Hauptauswertung](path_confirmation.py) und eine
[zweite Zählung aus den Motorzeiten](audit_paths.py) stimmen in
3.840 Kennzahlen und beiden Hauptintervallen überein. Die zweite
Zählung prüft die physischen Kontaktplätze erneut. Die 5.120
Lernläufe beanspruchten bei fünf parallelen Prozessen rund
4.382 CPU-Sekunden und 954 Sekunden Laufzeit in der Ausführung der
Versuchsgruppen. Zusätzliche Erhebung der Aktivität vor dem Lernen,
Archivierung und Nachrechnung sind darin nicht enthalten.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_organization/results
python3 -B -m sensory_organization.path_confirmation "$p/path-confirm.json.gz" --estimates "$p/path-estimates.json.gz"
python3 -B -m sensory_organization.audit_paths "$p/path-confirm.json.gz" "$p/path-estimates.json.gz"
python3 -B -m sensory_organization.path_figure
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/7341884abba400500ce5b396113c784f86448553/research/sensory_organization/PATH_PLAN.md
[engine]: https://github.com/SirGator/NERVA_Modell/tree/43718e35409ddaad0cd8f257bec5bc9c8a6a5a99/research/examples/sensory_organization
