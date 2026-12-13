# EFR1 · Gleiche Erfahrung, veränderliche Vernetzung

Vor Beginn der Netzläufe festgelegter Vergleich. Die Gestaltung des
Versuchs kennt die zwei Fragetypen und den Aufbau der Bildreihen.
Die Aufnahmen aus [H268](../intrinsic/H268.md) und
[H269](../intrinsic/H269.md) entstehen unabhängig von diesem Versuch.

## Ressourcen

Je 1 024, 4 096 und 16 384 NERVA-Zellen mit je acht verschiedenen
Eingängen ohne Selbstkante. Je Größe drei Startwerte 71, 83 und 97.
Für jeden Startwert sind die anfänglichen Kanten und die zufällige
Projektion identisch. Eine zufällige gerichtete Rundverbindung
ist vor Austausch geschützt. Zusammenhang ist somit konstruiert.
Beim Austausch bleibt die Zahl der Kanten gleich. Zeit und
Rechenaufwand der einzelnen Regeln dürfen sich unterscheiden.

| Arm | Lokale Regeln zusätzlich zur gemeinsamen Kontaktbestätigung |
|---|---|
| A | Feste zufällige Kanten |
| B | Schwächere Verbindungen durch stärker mitaktive Nachbarn ersetzen |
| C | Wie B, dazu örtliche Konkurrenz und diffundierendes Aktivitätsfeld |
| D | Wie C, dazu zelleigene Schwellenanpassung, erhöhter Schutz bestätigter Kontakte und gelegentlich weit entfernte Kandidaten |

Die letzte Bedingung prüft die Kombination. Ein Vorteil ließe sich
keinem einzelnen Bestandteil zurechnen. Keine Rückmeldung aus der
Auswertung, keine Zielwerte oder Worteingänge. Der Versuch verwendet
echte NERVA-Zellen in einer eigenen synchronen Versuchsschaltung.

## Bildfolge

Je Aufnahme das erste Sensorbild nach dem sichtbaren Fragewechsel
(Fenster 9, ab null). Die optische Vorstufe wählt 256 zufällige
Stellen aus den in H268 wechselnden binären Pixeln. Sie bleibt für
H269 unverändert. Alle Zellen empfangen eine zufällig zugewiesene
Bildstelle. Die Verteilung ist über die Stellen ausgeglichen.

Die 16 Bilder aus H268 erscheinen zwölfmal in aufgezeichneter
Reihenfolge. Für Prüfungen wird das Lernen eingefroren. Wir messen
vor dem Lernen, nach dem ersten und nach dem zwölften Durchgang.
Ein zusätzlicher Durchgang mit unabhängig durchmischten Pixeln prüft
die Anfälligkeit des Gelernten für Störungen. Die ursprüngliche
Zuordnung wird dabei beibehalten. H269 bleibt bei allen Lernschritten
ausgeschlossen. Bei vier komplementären Abdeckungen fehlt jeweils
ein Viertel der Bildstellen samt aller zugeordneten Rezeptoren.
Nur verdeckte Stellen zählen. Primärmaß ist die mittlere Trefferquote
über beide Pixelzustände, gleich gewichtet. Eine konstante Antwort
erreicht 50 Prozent. Sichtbare und verdeckte Stellen werden im
Netz durch dieselbe Dynamik verarbeitet.

## Struktur, Ausfall und Gegenproben

Nach dem zwölften Durchgang suchen wir Gemeinschaften im
unbewerteten, symmetrisierten Kontaktgraphen mit Louvain. Mehrfache
Verbindungen der beiden Richtungen zählen einzeln. Wir messen
Modularität, Gruppenzahl, Kantenwechsel und verbleibende Gruppengrenzen
nach der Störung. A und eine durchmischte Zuordnung derselben
Gruppengrößen dienen als Vergleiche.

Unter den Gruppen mindestens mittlerer Größe (Median) wählen wir die
mit dem größten absoluten Unterschied der mittleren Impulsanteile
zwischen den beiden sichtbaren Fragen in H268 aus. Die Auswahl ist
eine externe Auswertung. Wir prüfen Richtung und Größe dieses Effekts
auf H269. Dann unterbrechen wir die ausgehende synaptische Übertragung
dieser Gruppe und zum Vergleich die gleich vieler zufälliger Zellen.
Wir prüfen den Leistungsverlust auf der bevorzugten Frage getrennt
von der anderen. Eine zweite Gegenprobe kappt Verbindungen zwischen
Gruppen und vergleicht gleich viele zufällige Kanten. Bei gleicher
Leistung fehlt hier ein Nachweis spezifischer Zusammenarbeit.

Wir berichten alle Arme und Startwerte einschließlich negativer
Ergebnisse. Drei Initialisierungen je Größe erlauben eine erste
Orientierung. Derselbe Fragetext kann in beiden Bildreihen gleich
aussehen. Ein neuer Ordnername allein belegt keine Abstraktion.
Die Blindprüfung misst neuronale Musterergänzung im Nachlauf.
Ein eigentlicher Regionennachweis benötigt außerdem neue Reize,
weitere Startwerte, aktivitätsangepasste Gegenproben und eine
kausale Prüfung der eigenen Motorwahl in der VM.
