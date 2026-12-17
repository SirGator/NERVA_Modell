# Lokale Vorhersage des dritten Bildes

Ausgangsgraph ist `41351f536c4d407e7583bf71b032d28b9712c497` mit 40-µs-Staffelung.
Der Versuch fragt, ob vorhandene Korrespondenzspikes und eine bestätigte
Motorkopie einen späteren lokalen Versatz vor Erhalt des dritten Bildes
vorhersagen können. Die Graphknoten erhalten keine Markierungen, Kamerapositionen,
Bewegungsrichtungsvorgaben, Tiefenangaben oder erwarteten Aktionen.

Der Endpunkt einer Korrespondenz `A → B` trifft an der Rasteradresse in `B`
mit deren tatsächlichem signierten Rezeptorsignal und einer von zwei gleich
verdrahteten Motorgruppen zusammen. Je Eingang 0,38 und Schwelle 1 verlangen
alle drei Pfade. Vorlagen für alle vier geometrisch möglichen Folgeversätze
`−2, −1, +1, +2` an derselben Rezeptoradresse beginnen mit Gewicht 0,005.
Vorhersagezellen haben Schwelle 0,05 und dieselbe Staffelung zu den tatsächlich
genutzten lokalen Feldern. Vier gleichzeitige untrainierte Kandidaten bleiben
unter der Schwelle. Zwei aufeinanderfolgende bestätigte Gewichtsschritte an
demselben Kontakt können die Schwelle im anschließenden gefrorenen Test
überschreiten. Weder die Motorgruppe noch der bisherige Versatz ist fest an
eine bestimmte Folgeerwartung gebunden.

| Zeit ab Beginn | Neuronale Eingänge und Prüfung |
| --- | --- |
| 0–12,5 ms | `A` und `B` durchlaufen die unveränderte lokale Korrespondenzschaltung. |
| 20 ms | Quittierte Motorkopie. |
| 20,1–28 ms | Dreifachkoinzidenz, Vorhersage und gestaffelte Feldspikes. |
| 24–27 ms | Dasselbe `B` wird als erstes Bild des Beobachtungswegs angeboten. |
| Ab 32 ms | Erst jetzt wird `C` eingeplant, sofern die Probe ein echtes `C` enthält. |
| 36,5–36,7 ms | Reale Bewegungskorrespondenz `B → C` und separater Bestätigungskontakt. |
| 64 ms | Das nächste Erwerbsfenster beginnt bei leerem Ereignisplan. |

Die lokale Regel `ArrivalConfirmationConfig` verwendet 20 ms, Zuwachs 0,030
und Abnahme 0,022. Ein fester Phasenimpuls öffnet den Beobachtungspfad nach
32 ms. Nur die zeitgleiche native Korrespondenz des tatsächlichen Reizes
kann den jeweiligen Bestätigungskontakt auslösen. Die Beobachtung erreicht
den Vorhersageknoten mit Gewicht 0,02 und löst selbst keine Feldprognose aus.
Erst die nächste Ankunft an demselben Kandidatenkontakt veröffentlicht
seinen vorherigen Änderungsschritt. Die letzte ausstehende Bestätigung
wird beim Einfrieren ohne künstlichen Vorschlag verworfen. Ein prognostischer
Feldspike hat keinen Pfad zum Bestätigungskontakt.

Synthetische Prüfung mit gleichbleibendem `A/B`, zwei Ortsstreifen und zwei
balancierten Motorkopien. Die intakten frühen Antworten sollen sowohl
verschiedene lokale Versätze als auch den motorabhängigen Richtungswechsel
nach drei Darbietungen jeder Zuordnung zeigen. Eine Probe ohne `C` muss
dieselben frühen Antworten liefern. Einzelne Schnitte des Vorlaufs, der
`B`-Verankerung und des Motorwegs müssen die frühe Antwort unterdrücken und
den tatsächlichen späten Reiz erhalten. Eingefrorene Gewichte und während
des Erwerbs unterbrochene Bestätigungen sind eigenständige Kontrollen. Alle
Arme verwenden dieselben Zellen und Kontakte.

Bei der physischen Prüfung bleiben Fortsetzung in eine neue Ansicht und
Rückkehr in ein zuvor beobachtetes `A` getrennt. Wiederholte Texturen,
verdeckte Kanten und Ausgangslagen ohne lokal wiederverwendbare
Lernerfahrung können die Prognose verhindern.
