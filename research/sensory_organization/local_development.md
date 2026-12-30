# Entwickeln sich lokale Verbindungen aus der eigenen Aktivität?

**Die Auswahl durch ähnliche Spikezeiten verändert die Struktur.
Die zeitlich verschobene Kontrolle zeigt dieselbe Tendenz.** Der
erste Vergleich liefert daher keinen eindeutigen Hinweis darauf,
dass die Zellen gerade auf dasselbe Bild geantwortet haben müssen.
Ein Vorteil beim Erhalt der Zuordnung ist ebenfalls offen.

[Native Entwicklung][source] · [Unabhängige Prüfung](organization.py) ·
[Versuchsplan und Auswertung](development.py) · [Antworten und Spikezeiten](results/growth.json.gz) ·
[Ergebnisse je Start](results/growth-estimates.json.gz)

## Was das Netz verändern darf

Wie im [Laufzeitversuch](timing.md) senden zwei Hemisphären
Aktivität an zwei weitere Regionen. In beiden Zusatzregionen
werden jetzt lokale Verbindungen umgebaut. Der Versuch ordnet
keinem Zeichen eine Region oder Zelle zu. Weder der Name des
Reizes noch eine richtige Antwort steht der Auswahl zur Verfügung.

Vor der ersten Übung werden pro Region und Zeitpunkt 20 Gruppen
aus jeweils vier lokalen Kontakten gleicher Polarität reserviert.
Vier verschiedene Ziele erhalten die Quellen ihrer Partner. Es gibt
jeweils drei Paarungen, die alle vier Kontakte ändern. Zu jedem
Zeitpunkt stehen dieselben Kandidaten in allen Bedingungen bereit.
Die Entscheidung fällt anhand der zurückliegenden 18 Übungen.
Ein Gleichstand wird über die vorab gemischte Kandidatenreihenfolge
entschieden. Die Regeln gelten jeweils für das gesamte Experiment.

| Regel | Auswahl |
|---|---|
| Unverändert | Keine Eingriffe |
| Scheineingriff | Dieselben Kontakte entfernen und wieder anlegen |
| Zufall | Die erste der drei zufällig geordneten Paarungen nehmen |
| Gemeinsame Aktivität | Die meisten Fälle, in denen beide Zellen feuerten |
| Ähnliche Zeiten | Die meisten Fälle mit höchstens 200 µs Unterschied |
| Verschoben | Dieselbe Zeitprüfung nach eigener zyklischer Verschiebung der Übungsfolge jeder Quelle |
| Quelle vor Ziel | Die meisten Fälle mit einem Vorsprung der Quelle von 360 bis 960 µs |

Die Regel mit verschobenen Folgen erhält für jede Zelle die
Aktivierungshäufigkeit und die Verteilung der Spikezeiten. Sie kann
damit weiterhin frühe und späte Empfänger unterscheiden. Die
Verschiebung muss bei wiederholten Bildern auch nicht jede gemeinsame
Aktivierung auflösen.

Der Simulator nutzt die bestehende `DevelopmentPlan`-Funktion auf
einer Kopie bei leerer Ereigniswarteschlange. Beim Austausch behält
jeder Platz sein Gewicht, seine Verzögerung und seine Plastizität.
Alle inneren Zellen behalten zwölf innere Ein- und Ausgänge. Die
Verbindungen zwischen Regionen und die Kontakte des visuell-motorischen
Weges bleiben bestehen. Erst nach Prüfung sämtlicher Gewichte und
Endpunkte geht das Lernen auf diesem Netzstand weiter.

## Was entsteht?

Die Vorserie umfasst 1.296 Simulationen auf sechs neuen Starts
29094 bis 29099. Wir mitteln beide Lernreihenfolgen, die vier
Zuordnungen und bei gemischten Laufzeiten die beiden Belegungen der
Empfänger. Die erste Übung endet nach 36, die zweite nach 72 Bildern.
Der Umbau erfolgt nach 18 und 36 Bildern. Bei Fortsetzung kommen
54 und 72 hinzu. Jeder Zeitpunkt betrifft 160 der 1.440 lokalen
Kontakte. Kein Platz wird zweimal verändert.

In der Tabelle bezeichnet die erste Messung die Änderung des Anteils
lokaler Verbindungen zwischen Empfängern gleicher Laufzeit in
Prozentpunkten. Zu Beginn beträgt er im Mittel 50 %. Die zweite
Messung legt den fertigen Graphen über die **vor dem Lernen**
aufgezeichneten Spikezeiten der zwölf neuen Darstellungen. Wie häufig
feuerte bei einem aktiven Ziel auch die Quelle innerhalb von 200 µs?
So wird dieselbe unabhängige Aktivität für alle Graphen eines Starts
verwendet.

| Regel bei gemischten Laufzeiten | Gleiche Laufzeit, Änderung | Gemeinsames Feuern | Erstes Paar erhalten¹ | Beide Paare am Ende |
|---|---:|---:|---:|---:|
| Unverändert oder Scheineingriff | 0,00 | 7,53 % | 30,56 % | 35,59 % |
| Zufall | −0,30 | 7,40 % | 30,56 % | 37,15 % |
| Verschoben | +0,94 | 8,11 % | 31,60 % | 35,94 % |
| Gemeinsame Aktivität | −0,28 | 7,69 % | 32,99 % | 38,02 % |
| Ähnliche Zeiten | +0,57 | 7,98 % | 31,25 % | 36,81 % |
| Quelle vor Ziel | −0,65 | 7,30 % | 33,33 % | 36,98 % |
| Zufall, fortgesetzt | −0,28 | 7,49 % | 29,17 % | 34,90 % |
| Verschoben, fortgesetzt | +2,13 | 8,53 % | 31,60 % | 36,46 % |
| Ähnliche Zeiten, fortgesetzt | +1,41 | 8,37 % | 30,21 % | 36,98 % |

¹ Direkt nach der ersten Übung und nach beiden Übungen richtige
Wechsel geteilt durch alle Prüfgelegenheiten des ersten Paares.

Die Empfängergruppen sind durch die Leitungszeiten des Eingangs
vorgegeben. Das Netz verändert selbst, welche Zellen innerhalb
einer Region verbunden sind. Aus dieser Messung allein lässt sich
die Entstehung neuer funktionaler Regionen nicht ableiten.

## Zeitliche Störungen und Kontrollen

Zur Prüfung wird die Ankunft der Elektroden nach ihrer Adresse in
vier aufeinanderfolgende Gruppen mit Abstand 100 oder 300 µs
gestaffelt. Der letzte Impuls kommt dadurch 300 oder 900 µs später.
Bei fortgesetzter Auswahl nach ähnlichen Zeiten fällt der Endwert
von 36,98 auf 32,29 und 6,77 %. Bei fortgesetztem Zufallstausch
sind es 34,90, 34,72 und 6,60 %. Die Staffelung ist eine
diagnostische Veränderung der vorhandenen Aufnahmen.

Die Nachrechnung rekonstruiert 28.800 Entscheidungen aus den
aufgezeichneten inneren Spikes und Kontaktplätzen, einschließlich
der Scheineingriffe. Die vier Zuordnungen ergeben im Inneren
dieselben Zeitreihen und Entscheidungen. Ihre gemeinsamen Daten
liegen einmal im Archiv. Nach Rekonstruktion jeder einzelnen
Simulation muss deren ursprüngliche Prüfsumme stimmen. Die
Scheineingriffe reproduzieren alle ursprünglichen Antworten und
Gewichtsänderungen. Bei der Gegenüberstellung von Pause und
Fortsetzung müssen die ersten 54 Übungsantworten und die ersten
beiden Entscheidungen je Kontaktgruppe übereinstimmen.

~~~sh
p=sensory_organization/results
python3 -B -m unittest sensory_organization.test_development
python3 -B -m sensory_organization.development "$p/growth.json.gz" --estimates "$p/growth-estimates.json.gz"
~~~

[source]: https://github.com/SirGator/NERVA_Modell/tree/e7f60667f3febd5a761ce8165e3047fe90247063/research/examples/sensory_organization
