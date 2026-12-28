# Die gelernten erregenden und hemmenden Kontakte tragen gemeinsam zur Zuordnung bei

Mit Belichtung und kurzfristiger Abschwächung von Anfang an lösen
die 40 neuen Graphen **6.292 von 7.680 Positionen** unter allen vier
Zuordnungen. Nach Sperrung der neu gebildeten erregenden Kontakte
sind es null, nach Sperrung der hemmenden 5.642. Bei zufälliger
Quellwahl mit gleicher Polarität je Empfänger sind es 124.
Alle drei primären Vergleiche erfüllen die
[vorab festgelegten Anforderungen](refinement-assembly-protocol.md).

## Was die Eingangsbedingungen bewirken

Jede Spalte enthält 1.920 Positionen pro Helligkeit. Eine Position
zählt, wenn bei allen vier Zuordnungen das jeweilige Ziel feuert
und seine Spur die stärkste ist. Die letzte Spalte zählt die
richtigen einzelnen Entscheidungen von 30.720.

| Übertragung in Ausbildung und Prüfung | 160 | 190 | 235 | 255 | Vollständig | Einzeln |
|---|---:|---:|---:|---:|---:|---:|
| Unverändert | 404 | 1.535 | 1.721 | 1.263 | 4.923 | 24.088 |
| Beide erst zur Prüfung | 1.091 | 1.161 | 1.223 | 1.510 | 4.985 | 26.354 |
| Nur synaptische Abschwächung | 476 | 1.522 | 1.659 | 1.574 | 5.231 | 24.906 |
| Abschwächung, Belichtung erst zur Prüfung | 1.539 | 1.646 | 1.663 | 1.572 | 6.420 | 29.040 |
| Nur Belichtung | 1.364 | 1.364 | 1.360 | 1.155 | 5.243 | 27.286 |
| Belichtung, Abschwächung erst zur Prüfung | 1.263 | 1.264 | 1.265 | 1.398 | 5.190 | 27.121 |
| Beide durchgängig | 1.581 | 1.582 | 1.580 | 1.549 | 6.292 | 29.032 |
| Beide, Abschwächung zur Prüfung aus | 1.147 | 1.147 | 1.143 | 857 | 4.294 | 25.329 |
| Beide, zufällige Partner | 25 | 26 | 26 | 47 | 124 | 9.905 |
| Beide, neue E gesperrt | 0 | 0 | 0 | 0 | 0 | 6 |
| Beide, neue I gesperrt | 1.437 | 1.437 | 1.435 | 1.333 | 5.642 | 28.101 |

Im Vergleich zur durchgängig kombinierten Variante sinkt bei
Sperrung von I die Zahl der **fehlenden** Zielantworten von 868
auf 739. Gleichzeitig steigt die Zahl der zusätzlich feuernden
Konkurrenten von 973 auf 2.233. Damit wird ein Ziel häufiger
aktiv, gewinnt jedoch seltener. Auf 36 von 40 Graphen hilft die
gelernte Hemmung bei der vollständigen Lösung. Bei den E-Sperren
und Zufallsquellen ist die intakte Schaltung auf allen Graphen
besser. Bei den Sperren mussten keine bereits unterwegs befindlichen
Impulse entfernt werden.

## Ausbildung und laufende Anpassung

Beide Mechanismen durchgängig zu verwenden bringt gegenüber der
alleinigen Abschwächung 1.061 weitere Positionen auf 39 von 40
Graphen und gegenüber der alleinigen Belichtung 1.049 auf 40 von
40 Graphen. Auch die Vergleiche mit später Aktivierung beider
Mechanismen, später Aktivierung nur der Abschwächung und ihrem
späten Abschalten erreichen die festgelegten Grenzen.

Zwei Vergleiche verfehlen die Grenzen. Gegenüber der unveränderten
Referenz beträgt der Gewinn 1.369 auf 39 Graphen. Auf den beiden
mittleren Stufen zusammen gehen jedoch 94 Positionen verloren,
erlaubt waren 76. Wird die Belichtungsregel erst nach dem Lernen mit
Abschwächung aktiviert, entstehen sogar 128 zusätzliche vollständige
Lösungen. Nur auf 13 Graphen ist der durchgängige Einsatz besser.
Es gibt daher keinen tragfähigen Vorteil der frühen Belichtungsregel.
Die Unterschiede schließen den Zustand beim Umschalten ein.

Die Erfahrungen bestehen aus vier einfachen synthetischen
Bildklassen und vier Zuordnungen zu Symbolen. Die Nachbarregel wählt
Quellen und die lokale Übung passt Gewichte an. Die Belichtungsregel
und die Zeitkonstante von 6 ms wurden vorgegeben. Aussagekraft für
natürliche Bilder oder Sprache hat diese Prüfung allein nicht.

## Reproduktion

~~~sh
python3 -B research/token_ports/refinement_assembly.py
python3 -B research/token_ports/refinement_assembly.py --run /tmp/new-assembly --jobs 6
~~~

Die erste Zeile prüft [Kontakte und Entscheidungen](refinement_assembly)
einschließlich der unveränderten Gewichte aller Umschaltungen und
des Abgleichs mit den nicht verzweigten Prüfverläufen. Die zweite
wiederholt die [Versuche](../../Modell/examples/token_binding/release.rs).
Die Summe der Laufzeiten aller 40 Prozesse beträgt 1.803,882 s,
die höchste einzelne Prozess-RSS 22.536 KiB.
