# Wartet das Sehnetz auf die vollständige Frage?

Auf den Entwicklungsstarts 31440 bis 31442 untersuchen wir
[verteilte Hemmung](time_suppression.py), die
[Weiterleitung über eine hemmende Zelle pro Elektrode](time_gate.py)
und direkte Summation. Beim ersten Start löst die direkte
Summation mit langer Zeitkonstante bei 16 frühen Eingängen
schon nach dem ersten Fragment aus. Die folgenden 675 Zellen
zeigen trotzdem dieselben Impulse wie bei vollständigen Fragen.
Deshalb prüfen wir zusätzlich Eingaben, die mittendrin enden.

## Vorab festgelegte Prüfung

Die neuen Starts 31450 bis 31473 erhalten je 96 Übungen
mit vollständigen Bildern. Wir wiederholen beide Bedeutungen
der Fragen w und g mit denselben Bildelektroden und denselben
Zeiten je Start. Eine Prüfung verändert keine Gewichte.
Die 156 Eingabefolgen je Bedeutung umfassen auch leere
Bildplätze und die Zeichen h, r und y ohne Bewegungsübung.

Wir vergleichen drei Schaltungen mit je 1.065 Zellen und
22.880 Verbindungen. Der Auslöser sammelt die eingehenden
Signale bei einer Zeitkonstante von 5.000 µs und einer
Schwelle von 22,25. Jede der 128 Elektroden erreicht ihn
direkt nach 50 µs und über eine hemmende Zelle nach 920 µs.
Die Hemmung von 0,84 entspricht ungefähr dem nach 870 µs
verbliebenen Anteil der ersten Ladung. Die übrigen Teile der
Schaltung und ihre Lernregeln sind gleich.

| Variante | Hemmung je Elektrode | Laufzeit zum Kurzzeitspeicher |
|---|---:|---:|
| copy | 0,84 | 330 µs |
| idle | 0 | 330 µs |
| fast | 0,84 | 100 µs |

Wir prüfen zuerst die ungestörte Referenz. In den gestörten
Folgen stehen am Anfang 22 gleichzeitige Elektroden, zweimal
elf im Abstand von 180 µs oder eine wechselnde Zahl von eins
bis 22. Die Elektroden stammen aus Zufallsrauschen oder einem
ungeübten Zeichen. Die drei Fragmente der eigentlichen Frage
beginnen nach 1.200 bis 2.200 µs. Das letzte trifft 320 bis
440 µs nach dem ersten ein. Jede Elektrode der späteren
Zeichen schwankt unabhängig um bis zu 400 µs. Für die
Abbrüche behalten wir bei 22 gleichzeitigen Eingängen nur
das erste oder die ersten beiden Fragefragmente. Es kommt
kein weiteres Signal. Als Grenzprobe dienen 23 gleichzeitige
Elektroden vor der vollständigen Frage.

## Bewertung

1. Wir verlangen bei 22 gleichzeitigen Vorimpulsen für
   `copy` mindestens 99 % unveränderte Impulsfolgen und
   gegenüber **jeder** Kontrolle mindestens zehn Prozentpunkte
   Vorsprung auf mindestens 20 der 24 Starts. Der Vergleich
   umfasst alle 675 nachgeschalteten Zellen und die Zeiten
   relativ zur tatsächlich gemessenen Auslösung.
2. Nach jedem der beiden Abbrüche dürfen bei `copy` höchstens
   1 % der Eingaben auslösen. Gegenüber `idle` verlangen wir
   für beide Abbrüche auf mindestens 20 Starts jeweils
   mindestens zehn Prozentpunkte weniger Auslösungen. Auch
   eine Freigabe der Elektroden messen wir gesondert.
3. Wir berichten für alle Eingaben die Ergebnisse jeder
   Variante. Dazu gehören die Auslösung beim letzten Fragment,
   die unveränderten Verläufe, vollständige Entscheidungen
   für beide Bedeutungen und die genaue innere Auswahl bei
   h, r und y. Für die Grenzprobe erwarten wir ein frühes
   Auslösen. Ein auf 24 gleichzeitige Elektroden trainiertes
   Netz kann die Absicht hinter einem vollständigen fremden
   Bild aus dessen Größe allein nicht erkennen.

Die Auswertung fasst die 312 Folgen je Start zusammen.
Die beiden Bedeutungen und wiederverwendete Bildansichten
zählen als verbundene Messungen. Die Prüfung deckt dieses
zeitliche Muster ab. Eine Übertragung auf beliebige Bildfolgen
oder andere Sensoren bleibt offen.
