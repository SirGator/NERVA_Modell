# Dauer der Erfahrung und lokale Kontaktzahl

Die [anatomische Auswahl](placement-protocol.md) mit beiden Kriterien bleibt unverändert. Wir halten die 16 Trainingsbilder, die 24 unbekannten Testbilder, die Einzelbilddauer im Test und die unveränderten Kernzellen fest. Lernquelle ist die zeitversetzte Kovarianz. Es gibt keine Reize an den Ausgängen. Drei unabhängige Änderungen ergeben acht Bedingungen.

| Größe | Aktuell | Erhöht |
|---|---:|---:|
| Dauer des Bildes vor dem gehörten Symbol | 24 ms | 48 ms |
| Dauer des folgenden schwarzen Fensters und Zahl der Eingangsimpulse im Abstand 5,1 ms | 35 ms, 6 | 50 ms, 9 |
| Höchstzahl neuer Kontakte je Empfänger | 4 | 8 |

Die zweite Änderung variiert Dauer und Impulszahl gemeinsam. Die dritte erhöht die Obergrenze. Nicht jede Zelle erreicht sie. Alle Vergleiche behalten die gleiche Zahl unabhängiger Präsentationen. Das simulierte Zeitbudget für eine Paarung variiert von 59 bis 98 ms. Eine Aussage über geringeren Rechenaufwand folgt daraus nicht.

Entwicklung auf Seeds 15001–15010. Wir ordnen nach korrekten Umkehrungen am Ausgang, anschließend weniger stummen Antworten, geringerer simulierter Zeit und kleinerer Kontaktgrenze. Bestätigung der besten Variante und der bisherigen Referenz auf 15021–15040. Alle Kontrollen aus dem [ersten Versuch](protocol.md) bleiben erhalten. Für die strengere Bestätigung zählen mindestens 336 von 480 richtige Umkehrungen, 96 Fälle mehr als bei jeder Kontrolle sowie ein Vorteil auf 16 von 20 Netzen gegenüber zufälligen Quellen. Für einen Vorteil der Änderung selbst verlangen wir mindestens 48 Umkehrungen mehr als bei der bisherigen Referenz. Die Analyse der Eingangsaktivität bleibt getrennt.

Die Auswertung prüft weiterhin beide Wörterbücher je Bild. Das Bild ist im Test für alle Bedingungen genau 50 ms sichtbar. Ein neues Wörterbuch bei gleichen Bildern lernt ein eigener Zweig. Das ist keine Prüfung des Umlernens im selben laufenden Graphen.
