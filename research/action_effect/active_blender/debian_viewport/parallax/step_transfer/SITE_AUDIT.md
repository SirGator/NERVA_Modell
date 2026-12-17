# Wo der kurze Linksschritt ausfällt

**Explorative Nachprüfung der unveränderten [Schrittweitenmessung](../STEP_FORECAST.md).** Die acht Paare mit Linksfahrt verfehlen weiterhin das feste Kriterium. Jeweils beim kurzen Schritt fehlt am Messort der linken Fläche die frühe Antwort. Im benachbarten Feld haben einzelne Vorhersagen dagegen tatsächlich ihren Ursprung auf dieser Fläche.

## Messort und Übertragung

Innerhalb jedes der acht Paare erhält das Modell identische Eingaben A und B. Erst die zweite Motorkopie unterscheidet die Fälle. Eine Linksfahrt verschiebt die Bildinhalte nach rechts. Port 2 löst die kurze, Port 1 die lange Fahrt aus. Das Zentrum der linken Fläche lag bei den kurzen Linksschritten im Erwerb bei x = 384,5 bis 450,5 und y ≈ 415,2 px. In der neuen Familie waren es x = 371,2 bis 437,5 und y ≈ 296,5 px. Mit der Lage wechselten auch Farbe, Textur und Zusammensetzung der aktiven Rezeptoren.

Die vorab festgelegte B-Apertur von ±100 px je Achse enthält in allen acht Prüfpaaren genau das Feldzentrum (420, 260). Der vertikal benachbarte Ort (420, 420) ist in der Prüffamilie allein in y um rund 123,5 px vom Flächenzentrum entfernt. Sein rezeptives Feld umfasst dennoch Rasterpunkte der Fläche.

| Messgröße über acht Paare mit jeweils gleichem A/B-Präfix | Kurz links | Lang links |
|---|---:|---:|
| Geometrisch mögliche verschiedene +1-Träger am Messort, je Probe einmal gezählt | 241 | 241 |
| Frühe Feldspikes am Messort vor C | 0 | 530 |
| Spätere Feldspikes am Messort in tatsächlicher Bildrichtung | 289 | 368 |
| Frühe Feldspikes im gesamten Gewebe dieser Auslese | 725 | 1.948 |

Am Messort waren für +1 je 15 bis 38 unterschiedliche Anker mit passender Geometrie verfügbar. Ob ein Anker feuert, hängt zusätzlich vom gelernten Weg ab. Bei der kurzen Fahrt trafen am Nachbarort insgesamt **116** frühe +1-Feldspikes ein. Inversion der Feldphase ergibt 91 Trägerzentren innerhalb von ±100 px des B-Zentrums. Für die strengere Zuordnung zum gemessenen B-Rechteck von 142 × 142 px verbleiben **50** in allen acht Proben zusammen, davon vier bis acht je Probe. Diese Zentren liegen bei y = 340 px. Eine Rasterzelle kann über den Rechteckrand ragen.

Bei **27/50** stimmen neben dem Ort auch der signierte Farbkanal und der Versatz mit einem späteren B→C-Bewegungsereignis überein. Solche Treffer traten in sieben der acht Proben auf. Bei zusätzlicher Forderung, dass auch das vorhergesagte Ende im C-Rechteck liegt, sind es **26/45**. Das ist eine nachträgliche Überlappungszählung. Sie enthält keinen Zufallsvergleich und keine neue Entscheidung über die Schrittweite. Die Träger innerhalb einer Probe sind voneinander abhängig. [Einzelwerte](results/site_audit.json)

## Rekonstruktion des Erwerbs

Pro Port gibt es 24 Fenster aus drei Reihenfolgen derselben acht Erfahrungen. Die folgende Tabelle enthält rekonstruierte lokale Bestätigungen je Fenster. Ein Feld kann dabei mehrere anliegende Kontakte bestätigen.

| Feldzentrum in px | Port | +1 | +2 | Keine | Geschätztes Gewicht für +1 nach dem Erwerb |
|---|---|---:|---:|---:|---:|
| (420, 260) | 2 | 6 | 0 | 18 | 0,043587 bis 0,043589 |
| (420, 420) | 2 | 15 | 6 | 3 | 0,289980 |
| (420, 260) | 1 | 12 | 12 | 0 | 0,037437 bis 0,117595 |
| (420, 420) | 1 | 12 | 12 | 0 | 0,117595 |

**Spuren und Modellrechnung sind getrennt.** Die native Spur enthält Feldzeitpunkte, Träger, beobachtete Bewegungsereignisse und aggregierte Zähler. Die Phasen lassen sich für jedes Feld nach dem [nativen Quelltext](https://github.com/SirGator/NERVA_Modell/blob/764744e52fde46b2bcd6879ffdc5384f8b5a0061/research/action_effect/active_blender/local_motion/parallax_forecast/src/cohort.rs) umkehren. Von der Zeit in µs werden 20.300 und 600 abgezogen. Der Quotient durch 40 zerfällt in Rasterzeile, Spalte und Kanal im lokalen 5 × 5 × 6-Schema. Für den bekannten signierten Versatz d erhält man die Startspalte aus Feldspalte + lokaler Spalte − 2 − ⌊d/2⌋. Nach Zusammenführung doppelter Vorhersagen stimmt das rekonstruierte Raster in jedem Fenster exakt mit dem nativen Raster überein.

Die Positionen der Bestätigungszellen und die Endgewichte werden indirekt geschätzt. Beim Vergleich von Richtung und Größe verwenden wir einen Vorsprung um jeweils mindestens zwei Ereignisse bei nominell 0,125 pro Beitrag und Schwelle 0,18. Das vereinfacht die Distanzdämpfung. Bei der jeweils nächsten Ankunft wird die vorausgegangene Bestätigung berücksichtigt. Der Schätzer verwendet Startgewicht 0,005, Schritte +0,030 bzw. −0,022 und dieselbe weiche Beschränkung auf [0, 1] mit angenäherter Rundung. Das auslösende Paket trägt noch das vorherige Gewicht.

Der Schätzer reproduziert in **96/96 Erwerbsfenstern und 32/32 Prüfungen** die nativen Zählungen der Eingangsgruppen, Bestätigungsfelder, aktiven Wege, Gewichtsänderungen und weitergeleiteten Ereignisse. Auch alle 20.148 frühen Feldspikes stimmen in Ort, Versatz und Phase überein. Das stützt die Rekonstruktion. Die Gewichte sind keine direkt ausgelesenen Zustände. Für den kurzen Schritt liegen die vier geschätzten +1-Gewichte am Messort unter der Auslöseschwelle von 0,05, am Nachbarort darüber.

Eine neue Prüfung könnte bei gleichem Eingang und unveränderter Apertur nur den lokalen Umgang mit ausbleibender Bestätigung variieren. Die offene Frage ist, ob schwache Wege erhalten bleiben, ohne weitere falsche Versatzvorhersagen oder Mehrfachantworten zu erzeugen. Das wäre separat mit frischen Aufnahmen zu prüfen.

## Reproduktion

Ab `NERVA_Modell/research` mit dem [ursprünglichen nativen Programm](../STEP_FORECAST.md). Der Lauf verwendet ausschließlich archivierte Impulsfolgen, prüft den vollständigen nativen Spurenhash gegen [das frühere Kontrollprotokoll](results/cohort_audit.json) und vergleicht dann die lokale Analyse mit dem gespeicherten Ergebnis.

```bash
python3 -B -m action_effect.active_blender.debian_viewport.parallax.step_transfer.site_audit \
  --binary /pfad/zum/nerva-active-blender-parallax-forecast
```
