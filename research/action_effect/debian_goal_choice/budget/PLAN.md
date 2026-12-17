# LR-0090-I · Vorabplan zur Ausgangsbegrenzung beim Umlernen

Kann lokale Konkurrenz die alte Zuordnung verdrängen, wenn dieselben
Sensorimpulse wiederholt mit der jeweils anderen Motoraktivität auftreten?
Wir übernehmen unverändert die [Umkehrfolge](../reversal/PLAN.md) mit
zwölf Netzstarts 93601–93612. Bewegung, sensorische Folgen und
Auswertung sind vorgegeben. Die nativen Kontakte erhalten keine
Etiketten, Antworten oder Bewertungen.

## Intervention

Nach jedem 64-ms-Erfahrungsfenster prüft die vorhandene lokale
Regel `BudgetSide::Outgoing` getrennt die 768 Merkmalszellen.
Je Zelle dürfen die 16 plastischen Kontakte zu den Planmotoren in
Summe maximal **8 × 0,75 + 8 × 0,05 = 6,4** tragen. Das entspricht
einer Gruppe unter maximaler Leitstärke und acht Kontakten beim
Erwartungswert der anfänglichen Gewichte. Es gibt keine Bevorzugung
bestimmter Ausgänge. Die Reserve ist null. Bei Überschreitung werden
alle plastischen Ausgänge der jeweiligen Zelle im selben Verhältnis
verkleinert. Feste Kontakte zur Hemmung sind zusätzlich in tatsächlicher
Höhe geschützt. Keine Anpassung des Budgets anhand der Ergebnisse.

Kontrollen ohne Begrenzung erhalten dieselbe Zell- und Kontaktzahl,
Kontaktposition, Initialisierung, Lernregel, sensorische Pulsbilanz
und Reihenfolge der Motoranschlüsse. Die realisierte Gewichtsmasse
darf sich durch die Intervention ändern. Beide Varianten erhalten
je eine unveränderte Folge und eine mit 24 ursprünglichen,
48 umgekehrten und 48 wieder ursprünglichen Blöcken. Ein Block umfasst
die beiden bestätigten Debian-Tasteneffekte und Warten. Die Umkehrung
tauscht die Zuordnung im Replay. Kein neuer Gast wird gestartet.

## Kriterien

Jeweils derselbe fortlaufende Zustand pro Arm. Eingefrorene Kopien
vor Erwerb und nach den Blöcken 24, 25, 28, 36, 48, 72, 73, 76, 84,
96 und 120 erhalten nur die archivierten Zielimpulse. Die unbeschränkte
Kontrolle muss in Graphhash, Erwerbsereignissen und Probeantworten mit
den archivierten Läufen der Umkehrstudie übereinstimmen. Fehlschläge
dieser Prüfung wären technische Fehler.

Streng richtige Paare verlangen für beide Ziele ausschließlich das
passende Quorum von mindestens sechs verschiedenen Planmotorzellen
je Gruppe und stummes Warten. Primär müssen mindestens 9/12 begrenzte
Netze jeweils bei 24, 72 und 120 Blöcken dieselbe geforderte Abfolge
von Erwerb, Umkehr und Wiederherstellung erfüllen. Der Gewinn gegenüber
unbegrenzter Umkehr muss mindestens drei Netzstarts betragen.
Die unveränderte begrenzte Kontrolle muss die ursprüngliche Zuordnung
bei allen drei Zeitpunkten in mindestens 9/12 Netzen behalten.
Alle Warteproben bleiben still. Zwischenzeitliche Doppelauswahl,
Stille, Projektionshäufigkeit und Gewichtsmasse werden beschreibend
berichtet. Der Test betrifft eine bekannte Impulsform. Er liefert
keinen unabhängigen Nachweis für andere Inhalte oder Gedächtnis.
