# Wohin lässt sich der Vorteil beim Wiederlernen übertragen?

Die [Wiederlernkurven](reacquisition.md) deuten darauf hin, dass
die erste Zuordnung nach 192 Gegenübungen noch einen Einfluss hat.
Wir prüfen direkt im Netz, welche der drei Gruppen von jeweils
4.096 lernenden Verbindungen diesen Einfluss übertragen können.

## Offene Suche

Für die Starts 31000 bis 31003 werden alle unten beschriebenen
Eingriffe offen untersucht. Auf Start 31000 lösen nach 96 erneuten
Übungen beide Netze ohne erste Regelerfahrung null von 18 Fällen
in der gemeinsamen Bewertung. Werden ihnen die Kontakte der
Vorhersage aus dem Netz mit dieser Erfahrung gegeben, gelingen
zwölf Fälle. Im umgekehrten Versuch bleiben drei Fälle richtig,
obwohl keine vollständige innere Auswahl gelingt. Die Messung
nach 96 Übungen und die fünf Vergleiche sind daher gezielt gewählt.

## Festlegung für die Starts 31010 bis 31033

Die 24 Starts sind von der Suche getrennt. Jeder Start umfasst
zwei Bedeutungen derselben Fragebilder. Pro Bedeutung und Eingriff
trainieren wir die Empfänger mit 432 einzelnen Demonstrationen.
Die [Spender][exchange] besitzen dieselben Anfangswerte und
sehen dieselben Bilder. Während der ersten 96 Übungen erhalten
sie jeweils die andere motorische Rückmeldung. In den nächsten
192 Übungen stimmen auch die Rückmeldungen überein.

- Im Regelversuch lernt ein Netz zunächst die erste Zuordnung,
  anschließend die umgekehrte Bedeutung der Fragen. Das andere
  lernt durchgehend die umgekehrte Bedeutung.
- Im Motorversuch ändert sich nur die Bewegung für die Zeichen
  innerhalb der Paare i/m und c/x. Die Positionsregel bleibt gleich.

Nach der 288. Übung und dem Abklingen der Aktivität tauschen
wir einzelne Gruppen von Kontakten einseitig aus. Jeder Eingriff
läuft für beide Richtungen auf getrennten Netzen. Danach folgen
für alle Empfänger dieselben 144 Übungen der ersten Zuordnung.
Während des Lernens gibt es weder Zugriff auf Testantworten
noch einen weiteren Austausch.

| Versuch | Übertragene Kontakte | Kontrolle mit identischen Gewichten |
|---|---|---|
| Regel | Auswahl, Vorhersage, beides gemeinsam | Bewegung |
| Motorik | Bewegung | Auswahl und Vorhersage gemeinsam |

Zusätzlich läuft jede Vorgeschichte ohne Eingriff. Das ergibt
16 Bedingungen und zwei Bedeutungen je Start. Wir prüfen die
[Kontakte](exchange.py) vor und nach jedem Austausch und messen
mit 156 Folgen je Bedeutung sowie einer Leerprobe. Es gibt fünf
Messzeitpunkte nach insgesamt 96, 288, 360, 384 und 432 Übungen.
Bei 288 messen wir unmittelbar nach dem Eingriff. Die unabhängige
[Nachrechnung](audit_exchange.py) prüft Impulse und Gewichte,
die Herkunft aller Kontakte, die Gleichheit der Scheinversuche
und den vollständigen weiteren Verlauf bei Übertragung aller
abweichenden Kontakte.

## Maß für die Wirkung

Die Hauptgröße ist der Anteil vollständiger Fälle nach **96
erneuten Übungen**. Ein Fall verlangt 24 richtige Entscheidungen
über beide Fragebedeutungen hinweg, einschließlich leerer
Positionen. Alle 18 Fälle je Start zählen. Der Empfänger ohne
erste Erfahrung soll durch den Austausch besser werden und
der Empfänger mit erster Erfahrung entsprechend schlechter.
Der Mittelwert der beiden gerichteten Differenzen ergibt die
Wirkung. Jeder Start hat dasselbe Gewicht.

Wir prüfen diese Wirkung für die drei Eingriffe im Regelversuch
und den Eingriff im Motorversuch. Der fünfte Vergleich prüft,
ob die Wirkung der Vorhersage diejenige der Auswahl übertrifft.
Für jeden der fünf [Vergleiche](exchange_confirmation.py) muss
das zweiseitige 99-%-Perzentilintervall aus 99.999 Ziehungen
ganzer Starts vollständig über fünf Prozentpunkten liegen.
Zusätzlich muss die einseitige Binomialsumme für Starts über
dieser Grenze unter 0,01 liegen, mit einer Nullwahrscheinlichkeit
von 0,5. Ausbleibende Überlegenheit belegt keine Gleichwertigkeit.

Ergänzend betrachten wir die Auswahl auf den 128 inneren Zellen,
die Weiterleitung ungeübter Zeichen und den zeitlichen Verlauf.
Ein Erfolg weist auf eine funktionale Spur in diesem Modell hin.
Er sagt für sich genommen nichts über ein allgemeines Verständnis
der Aufgabe aus.

[exchange]: https://github.com/SirGator/NERVA_Modell/blob/68be8eef1e39746d2592a1e35903780cae16f4bf/research/examples/sensory_organization/timed_visual/exchange.rs
