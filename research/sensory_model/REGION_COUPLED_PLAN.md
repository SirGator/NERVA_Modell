# Vier Funktionen in derselben visuellen Handlung

Vorabplan für `sensory_organization --coupled`. Die getrennten
[Regionsversuche](../REGIONEN_TEST.md) motivieren die vier Faktoren.
Die [Parallelprobe am VM-Modell](REGION_INTERACTION_PLAN.md) verwendet
ein anderes Netz und ein anderes Erfolgskriterium.

## Versuchsablauf

24 neue Starts 33000–33023. Die Parität vertauscht die Bedeutung
der beiden Fragen. Pro Start die bisherige visuelle Schaltung mit
675 Zellen und 20.160 Kontakten in 96 Durchgängen mit Einzelzeichen
trainieren. Die gelernten Gewichte in einen erweiterten Graphen mit
983 Zellen und 27.120 Kontakten übernehmen. Nur die letzten 4.096
Kontakte zum Lampenfeld dürfen jetzt weiterlernen. Jede Bewegung
entsteht aus den visuellen Impulsen. Ihre Kopie gelangt über Synapsen
in denselben Graphen wie das Kontextbild.

Je Start, Gewebevariante und Lampenwelt 48 Erfahrungen mit zwei Zeichen,
zwei Fragen und zwei Kontextbildern in den drei bekannten Ansichten.
Nur genau ein ausgelöster, angeschlossener Aktor schaltet eine Lampe.
Welche es ist, hängt von diesem Aktor, dem Kontext und der Welt ab.
Die zweite Welt vertauscht die Folgen bei identischen Eingaben.
Während des Lernens bekommen beide Lampenfelder einen gemeinsamen
Impuls bei 8.101 µs, die echte Folge erst nach der Messgrenze von
10.600 µs, abwechselnd bei 10.750, 10.950, 11.150 und 11.350 µs.
Im Test entfallen beide Impulse. Vor jedem Test eine eigene Kopie
des erlernten Zustands anlegen. Nur Bilder und Zeiten eingeben.

## Vollständiger Vergleich

| Bit | Funktion | 0 | 1 |
|---|---|---|---|
| 1 | Kleinhirnähnliche Vorhersage | Schnelle und langsame Kopien gemischt | Getrennte Empfängergruppen |
| 2 | Basalganglienähnliche Konkurrenz | Keine Gegenhemmung am Bildrelais | Gegenhemmung mit Gesamtgewicht 0,75 |
| 4 | Thalamusähnliche Auswahl | Keine Sperre des unpassenden Zeitkanals | Gelernte Sperre mit Gewicht 1,2 |
| 8 | Präfrontale Hypothese zum Erhalt der Frage | 340 µs Membranzeit | 850 µs in den 32 Auswahlzellen |

Die Gewebevariante gilt ab dem Lernen der Folgen, mit je 384 Kontakten
zu 100 und 700 µs. Die anderen drei Eingriffe erfolgen erst beim Abruf.
Bei regulärer Ankunft liegen 100 µs zwischen Frage und Bild am
Auswahlort, bei Verspätung 250 µs. Die längere Membranzeit hält im
einfachen exponentiellen Abklingen den Quotienten aus Abstand und
Zeitkonstante gleich. Sie verändert auch andere lokale Signale.
Als zusätzliche Kontrolle im vollen Arm nur die 16 Kontakte vom
Aktor zur Handlungskopie stilllegen.

## Messung

Pro Bedingung 24 Fälle je Schwierigkeit aus drei ungesehenen
Ansichten, zwei Reihenfolgen von i und m, zwei bekannten Fragen und
zwei Kontexten. Beide Bilder pünktlich, beide mit nur 18 von 24
Elektroden, beide 150 µs verspätet oder nur das ungefragte Bild.
Die Hauptmessung verlangt in **beiden** Welten genau den richtigen
Aktor und vor der Messgrenze die jeweils richtige Lampe mit mindestens
vier Stimmen und zwei Stimmen Vorsprung. Auch Stille, Mehrfachwahl,
richtige Bewegung allein und falsche Vorhersagen zählen bei
vorhandenem Ziel im Nenner mit. Bei fehlendem Ziel getrennt prüfen,
ob sowohl Aktoren als auch eindeutige Lampenvorhersage ausbleiben.

Primär die gemeinsame Trefferquote über die drei Fälle mit Ziel
zwischen dem vollen Arm und jedem einzelnen Weglassen vergleichen.
Für die Verspätung zusätzlich den Gewinn durch die längere
Membranzeit mit und ohne Sperre vergleichen, gemittelt über die
beiden anderen Faktoren. Für Bewegung und gemeinsame Treffer
alle paarweisen Wechselwirkungen und die Wechselwirkung vierter
Ordnung über die 16 Bedingungen angeben. Differenzen in
Prozentpunkten, beschreibende 95-%-Perzentilintervalle aus 100.000
gepaarten Ziehungen ganzer Starts. Den Beitrag der Kopie an derselben
Motorwahl kontrollieren. Weder ein besserer Gesamtwert noch eine
Wechselwirkung identifiziert eine anatomische Region.

## Präzisierung vor der Serie 33000–33023

Im technischen Vorlauf 32999 löste ein Einzelimpuls mit Gewicht 1,6
bereits einen Aktor aus. In allen 48 Erfahrungen feuerten drei oder
vier Aktoren gleichzeitig. So entstand keine einzige reale Rückmeldung.
Für alle Hauptbedingungen gilt daher ein einheitliches Gewicht von
0,332 pro Kontakt zwischen Motorzelle und Aktor. Bei Schwelle 1
reichen drei gleichzeitige Eingänge selbst ohne Dämpfung nicht.
Vier reichen auch bei größtmöglicher Entfernung, denn
`4 × 0,332 × exp(−√1,94 / 5) > 1`. Die Koordinatendifferenzen betragen
höchstens 0,9, 0,7 und 0,8. Diese Festlegung betrifft alle vier
Aktorgruppen gleich. Mehrere gleichzeitig aktive Gruppen bleiben
Fehler. Der Vorlauf geht in keine Auswertung ein.
