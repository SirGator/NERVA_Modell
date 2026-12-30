# Bildinhalt und Erhalt nach lokaler Entwicklung

**Die neuen Verbindungen passen etwas besser zu denselben Zeichen
in verschiedenen Ansichten. Der Erhalt verbessert sich dabei nicht
nachweisbar.** Das erste Ergebnis betrifft die Struktur des Graphen.
Das zweite betrifft die tatsächlichen motorischen Entscheidungen
derselben Netze.

[Vorabfestlegung][plan] · [Wie die Kontakte wechseln](local_development.md) ·
[Ergebnisse je Start](results/growth-confirm-estimates.json.gz) · [Datenindex](results/growth-confirm.json.gz)

![Bildbezug und Erhalt auf getrennten Skalen in Prozentpunkten](figures/growth.svg)

## Was hat sich entwickelt?

Die beiden Zusatzregionen erhalten dieselbe Zahl von Zellen und
Kontakten. Alle 18 Übungen kann jede Region in 20 Gruppen mit je
vier Kontakten die Quellen neu zuordnen. Plätze, erlaubte Alternativen
und Vorzeichen stehen vorher fest. Die Wahl verwendet nur die
bis dahin beobachteten inneren Spikes. Die Ausgabegruppen können
die Schaltung nicht rückwärts beeinflussen. Bei gleicher
Bildfolge entstehen in allen vier Belegungen exakt dieselben
internen Impulse und Entscheidungen.

Für die erste Variante zählen Spikes zweier Zellen innerhalb von
200 µs auf **demselben** Übungsbild. Die Gegenprobe verschiebt die
Bildfolge jeder Quelle zyklisch gegenüber dem Ziel. Sie behält
die Anzahl und Zeiten der Spikes über das Fenster hinweg und
verändert, welche Bilder zusammentreffen. Für die Hauptvergleiche
dürfen beide Verfahren nach 18, 36, 54 und 72 Übungen weiter tauschen.

Die [Strukturmessung](specificity.py) benutzt neutrale Aufzeichnungen
vom Beginn des Versuchs. Für jedes aktive Ziel auf einem Testbild
ermitteln wir, wie häufig seine Quellen auf **anderen Ansichten
desselben Zeichens** zu einer ähnlichen Zeit feuern. Wir ziehen
die entsprechende Häufigkeit für andere Zeichen derselben
Ansichten ab. Die gleichen Zeiten werden mit der ursprünglichen
und der entwickelten Verdrahtung ausgewertet. Das ist eine
Differenz von Häufigkeiten, keine Trefferquote. Die Testbilder und
ihre Namen spielen bei der Auswahl der Verbindungen keine Rolle.

## Zwei vorab festgelegte Ergebnisse

| Messung | Gleichzeitig | Verschoben | Differenz und 97,5-%-Intervall in Punkten |
|---|---:|---:|---:|
| Änderung des Bildbezugs in Punkten | +0,1610 | +0,0854 | **+0,0756** [+0,0142 bis +0,1385] |
| Erhaltene Wechsel auf neuen Bildern | 25,39 % | 26,17 % | **−0,78** [−2,99 bis +1,37] |

Der Bildbezug steigt bei 22 von 32 Starts im direkten Vergleich.
Der Effekt ist klein und seine Untergrenze liegt über null.
Beim Erhalt zeigen elf Starts einen Vorteil, 13 einen Nachteil
und acht keinen Unterschied. Das Intervall liegt innerhalb der
vorgegebenen ±5 Punkte. Wir zählen alle Fälle des ersten Paares
als Nenner. Zum Erhalt müssen beide gegensätzlichen Belegungen
vor und nach dem zweiten Lernblock richtig gelöst sein.

## Welche Kontrollen verändern die Einordnung?

| Lokale Wahl | Änderung des Bildbezugs in Punkten | Erworben | Erhalten | Zweites Paar | Beide Paare am Ende |
|---|---:|---:|---:|---:|---:|
| Unverändert | 0,000 | 55,60 % | 23,89 % | 35,29 % | 31,09 % |
| Zufall, fortgesetzt | −0,002 | 56,77 % | 23,50 % | 33,59 % | 30,27 % |
| Verschoben, fortgesetzt | +0,085 | 57,29 % | 26,17 % | 35,22 % | 32,49 % |
| Gleichzeitig, fortgesetzt | +0,161 | 57,94 % | 25,39 % | 35,35 % | 32,42 % |
| Zufall, bis nach A | +0,036 | 56,77 % | 24,41 % | 33,66 % | 30,24 % |
| Verschoben, bis nach A | +0,075 | 57,29 % | 26,82 % | 33,14 % | 31,28 % |
| Gleichzeitig, bis nach A | +0,097 | 57,94 % | 26,24 % | 34,05 % | 31,58 % |

Gegenüber dem fortgesetzten Zufallstausch liegen beide
aktivitätsabhängigen Verfahren beim Mittel der beiden Paare am
Ende um etwa zwei Punkte vorne. Gegenüber der unveränderten
Verdrahtung beträgt dieser Abstand bei zeitgleicher Wahl
+1,33 Punkte [−0,81 bis +3,52], beschreibendes 95-%-Intervall.

Die Verschiebung begünstigt selbst eine zeitliche Gruppierung.
Bei ihr steigt der Anteil innerhalb derselben Zeitgruppe um 2,62,
bei zeitgleicher Wahl um 1,88 Punkte. Außerdem enthält ein
18er-Fenster jeweils wiederholt dieselben zwei Zeichen. Eine
Verschiebung kann zufällig gleiche Inhalte zusammenführen.
Der gemessene Zusatzbeitrag hängt an der exakten Paarung der
Aktivität. Ein eigenständig entstandener regionaler Aufbau oder
eine vorteilhafte Spezialisierung im Verhalten bleiben offen.

## Nachrechnen

Die Auswertung erfasst 32 neue Starts, zwei Zeitbelegungen,
sieben Varianten, beide Reihenfolgen und vier Zuordnungen.
3.584 Simulationen benötigten mit vier Prozessen rund 769 s
Wandzeit und 2.832 s CPU. Die [unabhängige Prüfung](audit_growth.py)
zählt nur die tatsächlich getauschten Kanten und rechnet den
Erhalt aus den motorischen Spikezeiten neu aus. Sie bestätigt
448 Struktur- und 448 Erhaltungswerte aus 92.160 Vierergruppen.
Die [vollständige Prüfung](organization.py) kontrolliert zusätzlich
die verfügbaren Alternativen und die lokalen Entscheidungen.

Teilarchive der Starts [29600–29607](results/growth-29600-29607.json.gz),
[29608–29615](results/growth-29608-29615.json.gz),
[29616–29623](results/growth-29616-29623.json.gz) und
[29624–29631](results/growth-29624-29631.json.gz).

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_organization/results
python3 -B -m sensory_organization.growth_confirmation "$p/growth-confirm.json.gz" --estimates "$p/growth-confirm-estimates.json.gz"
python3 -B -m sensory_organization.audit_growth "$p/growth-confirm.json.gz" "$p/growth-confirm-estimates.json.gz"
python3 -B -m sensory_organization.growth_figure
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/73a2b1fd42f476b7cc98274dad5a408560bf8261/research/sensory_organization/GROWTH_PLAN.md
