# Wann hilft Lernen in der Zeitregion?

Die [offene Suche](timing_pairs.py) verwendet die drei Starts
31440 bis 31442. Dort löst die Schaltung mit vier Hemisphären
und lernenden inneren Kontakten bei 360 von 468 Folgen zum
dritten Fragefragment aus. Mit lernenden Eingängen allein
gelingt das 248 Mal. Wird die Hemmung verstärkt, erreicht
die Schaltung mit festen Gewichten 468 Fälle und die mit
beiden lernenden Kontaktgruppen 345. Wir prüfen, wie sich
diese Umkehrung, die Reizzeiten und die Zahl der Hemisphären
auf neuen Starts verhalten.

## Aufbau

Die 20 Starts 31500 bis 31519 durchlaufen alle zehn Varianten
mit je zwei entgegengesetzten Bedeutungen der Fragebilder.
Zuerst gibt es 96 reguläre Übungen mit Bildern und anschließend
96 Episoden ohne Bewegungsbeispiel. Die Zeitregion erhält die
Eingaben des ersten Sehfeldes. Keine Markierung kennzeichnet
den Beginn einer Frage. Alle Varianten haben 1.513 Zellen,
29.664 Kontakte und eine Schwelle von 22,25 am Auslöser.
Die [Anleitung](timing_tissue.md) beschreibt den direkten
Versuch mit einem gespeicherten Modell.

| Kennung | Hemisphären | Lernende Kontakte der Zeitregion | Zusätzliche Reize | Hemmung |
|---|---:|---|---|---:|
| h4 | 4 | beide Gruppen | 10 und 10 | 0,10 |
| input | 4 | nur Eingänge | 10 und 10 | 0,10 |
| fixed | 4 | keine | 10 und 10 | 0,10 |
| silent | 4 | beide Gruppen | keine | 0,10 |
| together | 4 | beide Gruppen | 20 gleichzeitig | 0,10 |
| h1 | 1 | beide Gruppen | 10 und 10 | 0,10 |
| h16 | 16 | beide Gruppen | 10 und 10 | 0,10 |
| both12 | 4 | beide Gruppen | 10 und 10 | 0,12 |
| both13 | 4 | beide Gruppen | 10 und 10 | 0,13 |
| fixed13 | 4 | keine | 10 und 10 | 0,13 |

Die Lernfreigabe gilt ab der ersten Übung. Die geteilten und
gleichzeitigen Reize treffen pro Episode dieselben Elektroden.
Der Abstand der beiden Gruppen beträgt 180 µs. Bei einer
Hemisphäre sind alle acht Eingänge aus der Zeitregion lokal.
Bei vier oder sechzehn stammen zwei davon aus Nachbargruppen.
Der Vergleich einer mit sechzehn Hemisphären erfasst die Wirkung
des gesamten jeweiligen Schaltplans einschließlich der Brücken.

## Messung und vier getrennte Entscheidungen

Jeder Start erhält 156 Folgen je Bedeutung unter vier Bedingungen.
Wir messen die ungestörte Referenz, 22 gleichzeitige Störimpulse
vor der Frage, zwei frühe Gruppen zu je elf Impulsen sowie einen
Abbruch nach dem zweiten Fragefragment mit 22 gleichzeitigen
Störimpulsen. Die beiden Bedeutungen müssen identische
Zeitregionen und Auslösezeitpunkte ergeben. Für die Zeitmessung
zählen wir jede physische Folge einmal. Alle Vergleiche beziehen
sich auf die gleichen 156 Folgen je Start mit 22 gleichzeitigen
Vorimpulsen. Hauptmaß ist der Anteil der Auslösungen genau 50 µs
nach dem dritten Fragment. Beim Abbruch zählt jede Auslösung
als Fehler.

1. **Innere Plastizität und zusätzliche Reize.** h4 soll jeweils
   mindestens zehn Prozentpunkte häufiger rechtzeitig auslösen
   als input und silent. Beim Abbruch soll h4 jeweils mindestens
   zehn Prozentpunkte seltener auslösen. Jeder der vier Vorteile
   soll bei mindestens 16 von 20 Starts positiv sein.
2. **Reizabstand.** h4 soll gegenüber together im Mittel mindestens
   drei Prozentpunkte häufiger rechtzeitig auslösen und bei
   mindestens 15 Starts vorne liegen.
3. **Aufteilung.** h1 soll gegenüber h16 im Mittel mindestens
   drei Prozentpunkte häufiger rechtzeitig auslösen und bei
   mindestens 15 Starts vorne liegen.
4. **Stärke der Hemmung.** Bei 0,10 soll h4 gegenüber fixed
   im Mittel mindestens zehn Prozentpunkte gewinnen. Bei 0,13
   soll fixed13 gegenüber both13 mindestens zehn Punkte gewinnen.
   Beide Richtungen sollen bei mindestens 16 Starts auftreten.

Eine Gleichheit zählt jeweils als null Siege. Ein negatives
Ergebnis genügt, damit die betreffende mehrteilige Bedingung
offen bleibt. Wir berichten alle vier Urteile einzeln. Ergänzend
zeigen wir die Ergebnisse bei zwei frühen Gruppen, die gesamte
Impulsfolge nach Zeitabgleich, die gemeinsamen Entscheidungen
und die Übertragung auf h, r und y. Die mittlere Hemmung 0,12
dient der Beschreibung des Übergangs. Wir ziehen aus dieser
Prüfung keine Schlüsse über die Überlegenheit eines Verfahrens
bei beliebig nachgestellten Ausgangsgewichten.
