# Hilft frühere Erfahrung bei der Rückkehr zur ersten Zuordnung?

Die [kontinuierlich lernende Schaltung](continuous.md) soll nach
einem erfolgreichen Wechsel wieder die ursprüngliche Zuordnung
erwerben. Wir vergleichen die Geschwindigkeit mit einem frischen
Netz und mit zwei Arten von Vorerfahrung. Ein Vorteil gegenüber
einem Netz, das besonders lange die Gegenregel geübt hat, kann
allein aus der geringeren Dauer des störenden Trainings entstehen.
Deshalb gibt es eine Kontrolle mit **identischer Dauer und Abfolge
der Gegenübungen**.

[Versuchsablauf](reacquisition.py) · [Vergleiche](reacquisition_confirmation.py) ·
[Nachrechnung](audit_reacquisition_confirmation.py) · [Modellstand][native]

## Vorwissen

In der offenen [Vorserie](results/visual-relearn-estimates.json.gz)
mit vier Starts von 30730 bis 30733 liefert die Rückkehr zur ersten
Positionsregel im Zeitmittel 50,5 % vollständige Fälle. Die Gruppe
mit durchgehender Gegenregel erreicht 43,2 %, das frische Netz 56,4 %.
Beim Tausch der Motorik sind es 41,6 %, 34,8 % und 56,4 %. Diese
Werte umfassen alle 18 Fälle je Start. Der kurze Vergleich mit
gleicher Dauer der Gegenübungen fehlt in der Vorserie. Die
[Wechselstudie](REVERSAL_PLAN.md) verwendet andere Starts.

## Acht Verläufe auf 24 neuen Starts

Die Starts 30780 bis einschließlich 30803 werden mit den beiden
gegenläufigen Bedeutungen der Fragebilder geprüft. Eine Simulation
umfasst alle Messpunkte eines Lernverlaufs. Das ergibt 384
Simulationen. Jede Gruppe erhält am Ende **dieselben 192 Übungen**
in derselben Reihenfolge mit denselben Demonstrationen je Start
und Bedeutung. Die Abfragen verwenden eingefrorene Kopien.

| Vorgeschichte | Dauer vor der Rückkehr | Was sie prüft |
|---|---:|---|
| Keine | 0 | Erstes Lernen |
| SSSSSS | 288 | Durchgehendes Üben der ursprünglichen Zuordnung |
| SSNNNN | 288 | Rückkehr nach einer Umkehr der Positionsregel |
| NNNNNN | 288 | Gleiche Gesamtübung mit durchgehender Gegenregel |
| NNNN | 192 | Genau dieselben Gegenübungen wie nach SS |
| SSMMMM | 288 | Rückkehr nach einem Tausch der Bewegungen |
| MMMMMM | 288 | Gleiche Gesamtübung mit durchgehend vertauschter Motorik |
| MMMM | 192 | Genau dieselben Gegenübungen wie nach SS |

S bezeichnet 48 Übungen mit ursprünglicher Regel und Motorik.
N vertauscht für beide Fragebilder die angeforderte Position.
M vertauscht allein die Bewegungsziele innerhalb der Paare i/m
und c/x. Netz, Anfangsgewichte, Lernregeln und Versuchsansichten
bleiben je Start gleich. Während der Rückkehr wird nach 0, 24, 48,
72, 96, 120, 144, 168 und 192 Übungen gemessen. In den Verläufen mit
sechs vorherigen Blöcken liegt zusätzlich eine Messung unmittelbar
nach den ersten beiden Blöcken vor.

## Welche Fälle zählen

Ein Fall besteht aus einem Zeichenpaar und einer von drei neuen
Ansichten. Er muss alle 24 geforderten Bewegungen und Ruheentscheidungen
über beide Bedeutungen bestehen. Je Start gibt es 18 Fälle.
Für die Hauptvergleiche wählen wir getrennt für N und M jene Fälle,
die alle folgenden Kriterien erfüllen.

1. Unmittelbar nach SS gelang der ursprüngliche Fall im Wechselverlauf.
2. Direkt vor der Rückkehr lösten der Wechselverlauf und seine beiden
   Gegenkontrollen denselben Fall vollständig nach der neuen Zuordnung.
3. Zu diesem Zeitpunkt erfüllte keiner der drei Verläufe und auch das
   frische Netz den ursprünglichen Fall vollständig.

Dieselbe Auswahl gilt in allen vier Kurven der jeweiligen Frage.
Fälle werden ohne Kenntnis der Antworten nach Beginn der Rückkehr
ausgewählt. Wir berichten die Anzahl je Start und zusätzlich die
Verläufe auf allen Fällen. Ein Start ohne passende Fälle erhält
keinen Wert für die einzelne Kurve und trägt null zum paarweisen
Unterschied sowie keinen Erfolg zum Vorzeichentest bei.

## Vorab festgelegte Auswertung

Die Hauptmessgröße ist der mittlere Anteil richtiger Fälle über
192 Übungen. Wir verwenden die Trapezregel über acht gleiche
Abschnitte, sodass die beiden Randpunkte halbes Gewicht erhalten.
Alle 24 Starts tragen gleich zum mittleren Unterschied bei.
Für jede der beiden Änderungen vergleichen wir die Rückkehr
getrennt mit den drei Kontrollen. Ein deutlicher Vorteil verlangt
in jedem einzelnen Vergleich beide Bedingungen.

- Die Untergrenze des zweiseitigen Intervalls von 99,1667 % aus
  99.999 Ziehungen ganzer Starts liegt über zwei Prozentpunkten.
- Die einseitige obere Binomialsumme für die Zahl der Starts mit
  mehr als zwei Punkten Gewinn liegt bei einer Nullwahrscheinlichkeit
  von 0,5 unter 0,05 / 6.

Ergänzend berichten wir die erste von zwei aufeinanderfolgenden
Messungen mit mindestens 15 von 18 vollständigen Fällen. Ohne
eine zweite erfolgreiche Messung bleibt dieser Zeitpunkt offen.
Weitere Angaben betreffen die innere Auswahl und die Übertragung
auf die beim Entscheidungslernen ungeübten Zeichen h, r und y.

Der Vergleich mit der kurzen Kontrolle trennt die Zahl der
Gegenübungen von der früheren Erfahrung. Die gesamte Übungsdauer
unterscheidet sich hier um 96 Fälle. Die Auswahl gemeinsam
verlorener Fälle beschränkt, für welche Fälle der Vergleich gilt.
Selbst ein Vorteil gegenüber allen Kontrollen könnte auch von
anderen erlernten Eigenschaften der Schaltung stammen.

[native]: https://github.com/SirGator/NERVA_Modell/tree/d093aafe20a84aadac6411f367949d95a95d4bed/research/examples/sensory_organization
