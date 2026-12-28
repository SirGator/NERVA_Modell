# Die neu gelernte Hemmung hilft vor allem bei hellen Bildern

Auf denselben 1.920 Bildpositionen gewinnt das Netz mit neu gelernter
Hemmung bei Helligkeit 235 **137 vollständige Benennungen**, bei 190
sind es **16**. Der zusätzliche Vorteil von 121 Bildern ist auf 33 von
40 Grundgraphen positiv. Damit ist das [erste Kriterium](refinement-light-protocol.md)
erfüllt. Dagegen lassen sich bei 190 durch die Sperre nur elf fehlende
Zielreaktionen mehr beheben als bei 235. Das zweite Kriterium von 96
wird verfehlt.

## Messung

Jeder Graph 22181 bis 22220 lernt vier unterschiedliche Zuordnungen
von Halbflächen zu Symbolen in vier unabhängigen Durchläufen. Pro
Zuordnung werden zuerst 64 Bild-Zeichen-Paare mit Wiederholungen und
dann 256 Paare mit variierenden Bildern gezeigt. Die
[Antwort des Nachbareingangs](refinement-neighbor.md) steuert die
lokale Bildung und weitere Stärkenänderung der Ausgabekontakte.
Die mittlere Abweichung geht bei der weiteren Übung mit Gewicht null ein.

Bei der Prüfung erhält jede Variante pro Bild den gleichen Anfangszustand
nach 50 ms Pause. Während der folgenden 50 ms unterscheiden sich nur
die Helligkeit und die Sperre neu gebildeter hemmender Verbindungen.
Alle alten Verbindungen bleiben aktiv. Es mussten keine anstehenden
Übertragungen entfernt werden. Die durchlaufende Referenz und der
unveränderte Zweig stimmen in allen 7.680 Antworten sowie im
serialisierten Endzustand jeder der 160 Folgen überein.

| Licht | Gesperrte neue I | Vollständig | Einzeln | Ziel stumm | Weitere aktive Ausgänge |
|---:|---|---:|---:|---:|---:|
| 160 | Keine | 461 | 2.788 | 4.892 | 0 |
| 160 | Beide Gruppen | 462 | 2.804 | 4.872 | 6 |
| 190 | Keine | 1.652 | 7.300 | 368 | 15 |
| 190 | Zu Eingängen | 1.650 | 7.298 | 366 | 22 |
| 190 | Zu Ausgängen | 1.659 | 7.311 | 340 | 50 |
| 190 | Beide Gruppen | 1.636 | 7.282 | 339 | 89 |
| 235 | Keine | 1.787 | 7.521 | 98 | 99 |
| 235 | Zu Eingängen | 1.771 | 7.503 | 98 | 128 |
| 235 | Zu Ausgängen | 1.723 | 7.447 | 80 | 251 |
| 235 | Beide Gruppen | 1.650 | 7.342 | 80 | 401 |
| 255 | Keine | 1.385 | 6.880 | 38 | 925 |
| 255 | Beide Gruppen | 1.025 | 6.090 | 28 | 2.063 |

Vollständig bedeutet vier richtige Antworten bei vier erlernten
Benennungen. Die Einzelspalten zählen 7.680 Entscheidungen je Zeile.
Eine korrekte Antwort verlangt einen aktuellen Zielspike und den ersten
Rang der Zielspur. Die letzte Spalte zählt jede weitere Zelle mit
mindestens einem Spike. Mehrere können im selben Bild aktiv sein.
Wiederholte Masken bleiben abhängig, deshalb zählen bei der Entscheidung
die 40 Graphen als Einheiten.

Bei 235 kostet die getrennte Sperre zu Eingängen 16, diejenige zu
Ausgängen 64 vollständige Benennungen. Die gemeinsame Sperre kostet 57
mehr als die Summe dieser beiden Verluste. Bei 190 kostet die gemeinsame
Sperre 21 mehr. Diese Abweichung von der Summe gilt für die strenge
Treffermetrik. Auch die Schwellen der Auswertung können dazu beitragen.

Die zusätzlichen Randstufen unterscheiden zwei Fehler. Bei 160 bleibt
der Zielspike selbst ohne neue Hemmung in 4.872 Fällen aus. Bei 255
steigt durch die Sperre die Zahl aktiver Konkurrenten um 1.138.
Ein stärkerer Reiz allein wäre damit keine durchgängige Lösung. Der
Versuch isoliert die aktuelle Hemmwirkung bei vorgegebener Geschichte.
Ob unterschiedliche Helligkeiten während der Entwicklung zu besser
abgestimmten Kontakten führen, bleibt eine Trainingsfrage.

## Reproduktion

[Messdaten](refinement_light) mit 92.160 Variantenantworten, 7.680
Referenzantworten, Gewichten und Verbindungen. 380,394 s summierte
Laufzeit der 40 Prozesse, höchstens 17.980 KiB RSS je Prozess.

~~~bash
python3 -B research/token_ports/refinement_light.py
python3 -B research/token_ports/refinement_light.py --run /tmp/paired-light --jobs 4
~~~
