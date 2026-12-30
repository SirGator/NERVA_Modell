# Wann die Nachbarverbindungen gebraucht werden

**Nach einem einzigen unbeschrifteten Bild pro Ansicht** rekonstruiert
das NERVA-Netz in 504 von 504 bewegten Bildern das vorhergesagte
ruhige Muster. Dafür müssen die schnellen Nachbarimpulse beim Üben
und beim Abruf wirken. Nach drei Übungsbildern genügt hier jede der
beiden Phasen allein. Der Unterschied wäre bei ausschließlicher
Messung nach drei Bildern unentdeckt geblieben.

![Vier gemessene Zeitpunkte beim Üben mit h und der Prüfung mit i](figures/spread.svg)

## Was aus einem h gelernt wird

In der Ansicht mit zweifachem Zoom umfasst die wiederkehrende
[Cursoränderung](foreground.md) 784 Pixel. Das h verdeckt insgesamt
63 davon so weit, dass der unmittelbare Reiz an diesen Stellen zu
schwach bleibt. Bei 301 µs feuern 721 der Vorhersagezellen. Über die
nächsten neun Schritte von jeweils 30 µs kommen 18, 11, 8, 8, 4, 4,
4, 4 und 2 Zellen hinzu. Jede dieser Zellen hat einen lernenden Kontakt
vom gemeinsamen Beginn der Aufnahme. Je später sie feuert, desto
geringer fällt hier seine Verstärkung aus.

Beim ersten Test mit i reichen 778 gelernte Kontakte aus, um allein
durch den gemeinsamen Impuls bei 101 µs zu feuern. Die übrigen sechs
folgen durch ihre Nachbarn bei 131 µs. Schaltet man die Nachbarwege
nach der Übung ab, bleiben **dieselben 784 Gewichte verändert**. Die
sechs Vorhersagen fehlen trotzdem zur entscheidenden Zeit. Alle acht
anderen Buchstaben scheitern dann an der exakten Rekonstruktion.
Dies ist ein experimentell ausgelöster Verlust des Zugriffs auf diese
Teilfunktion. Ein Rückschluss auf eine zerstörte Lernstruktur wäre hier
falsch.

## Wie sich Übung und Abruf trennen lassen

Pro Vorzeichen hat jede Vorhersagezelle bis zu acht Rückverbindungen
in ihrer direkten Umgebung. Vier gleichzeitige Beiträge von je
0,049 überschreiten die Schwelle von 0,1875. Auch
zeitlich benachbarte Impulse können sich summieren. Das [Netz][net]
benutzt dieselben Zellfunktionen und dieselbe Lernregel wie bisher.
Der gemeinsame Impuls bei 201 µs lässt ausreichend frühe
Vorhersagen gleichzeitig wirken. Die Pixeländerungen erreichen den
Ausgang bei 301 µs. Spätere Vorhersagen werden dort gehemmt.

Alle Gruppen mit Rückverbindungen haben je Ansicht identische Zell- und
Kontaktzahlen. Zur Trennung der Phasen ändern wir nach dem Einfrieren
ausschließlich die festen Kontakte zwischen benachbarten
Vorhersagezellen. Die Prüfung kontrolliert, dass sich bei gleicher Übung
die vollständigen Aufzeichnungen der Übung und sämtliche gelernten
Gewichte decken. Die langsame Kontrolle behält die Kontakte und wirkt
erst nach 1.200 µs. Die einfache Vorwärtsverbindung greift auf eine
andere Schaltung mit weniger Kontakten zurück. Ihre Stärke 0,26
ermöglicht die Ergänzung durch vier gleichzeitig aktive Nachbarn.

| Nachbarwirkung | Alle acht nach einem Bild / 63 | Exakte Elektroden / 504 | Alle sechs nach drei Bildern / 588 | Exakte Elektroden / 3.528 |
|---|---:|---:|---:|---:|
| Beim Üben und Abrufen | 63 | 504 | 588 | 3.528 |
| Nur beim Üben | 62 | 496 | 588 | 3.528 |
| Nur beim Abrufen | 52 | 420 | 588 | 3.528 |
| Langsame Rückverbindungen | 0 | 0 | 224 | 1.690 |
| Wirkung aus | 0 | 0 | 224 | 1.690 |
| Einmal vorwärts | 37 | 319 | 584 | 3.513 |

Die vollständigen Erfolge verlangen bereits vor der Kompression
sämtliche Pixel samt Vorzeichen. Einzelne fehlerhafte Felder können
auf dieselben Elektroden fallen. Nur beim Abrufen stimmen nach einem
Bild 416 Felder und 420 Elektrodenmuster. In allen Bedingungen bleiben
die Muster bei ruhendem Cursor vollständig erhalten.

## Wie genau das Timing sein muss

Bei einem Übungsbild und Stärke 0,049 gelingen bei 15, 30 und 45 µs
jeweils alle 63 Fälle. Mit 80 µs sind es noch 56, mit 120 µs 37.
Wenn stattdessen bei 30 µs die Stärke auf 0,038 oder 0,032 sinkt,
bleiben 50 bzw. 32 vollständige Fälle. Die Zahl der möglichen
Ausbreitungsschritte vor dem gemeinsamen Impuls begrenzt den Abruf.

Alle neun Zeichen dienen reihum als einziges Vorbild. Beim Vergleich
mit drei Vorbildern verwenden wir erneut alle 84 [Dreiergruppen][triples]
in derselben festen Reihenfolge. Die 63 und 588 Fälle enthalten immer
wieder dieselben sieben Aufnahmenpaare. Die Einstellungen wurden am
bekannten Bestand entwickelt. Das Experiment identifiziert den Beitrag
der lokalen Verschaltung bei dieser regelmäßigen Bildstörung. Es misst
weder eine unbekannte Schriftfamilie noch das Verstehen von Buchstaben.

Der [nächste Versuch](alignment.md) prüft, ob dieselbe Vorhersage
bei einer Veränderung der Bildlage noch zugänglich ist.

## Reproduktion aus `research`

[Ein Bild](once.py) · [Daten](results/once.json.gz) ·
[Auswertung](results/once-estimates.json.gz) · [Drei Bilder](spread.py) ·
[Daten](results/closure.json.gz) · [Auswertung](results/closure-estimates.json.gz) ·
[Abbildung](spread_figure.py)

Die [Nachrechnung](audit_foreground.py) summiert die ankommenden
Impulse für jede Zeit und Adresse neu. Mit einer Übung reproduziert
sie 12.573.241 Spikes in 756 Netzen, mit drei Übungen 69.615.146 in
3.528 Netzen. Sie prüft beide Vorzeichen, die zeitlichen Lernfenster,
alle Gewichte, die verbleibenden Bilder und die Elektroden.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_organization/results
python3 -B -m sensory_organization.audit_foreground "$p/once.json.gz" "$p/once-estimates.json.gz" --once
python3 -B -m sensory_organization.audit_foreground "$p/closure.json.gz" "$p/closure-estimates.json.gz" --spread
python3 -B -m sensory_organization.spread_figure
~~~

[net]: ../examples/sensory_organization/foreground/graph.rs
[triples]: integrated.md
