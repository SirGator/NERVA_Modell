# Wie viel nützt die Regulation der vier Ausgangszellen?

**623 von 960 Bildern** lösen alle vier erlernten Benennungen aus.
Mit unveränderlichem Grundstrom sind es 619. Die Zahl der Fälle, in
denen die richtige Zelle stumm bleibt, fällt von 274 auf 258. Dafür
feuern andere Ausgänge 25 Mal öfter. Weder der gewünschte Zuwachs
noch das absolute [Qualitätsziel](refinement-current-protocol.md)
werden erreicht.

## Entwicklung

Auf den zehn Graphen 15311 bis 15320 messen wir jeweils 480 Bilder.
Die Ausgangslage mit [zentriertem Lernen](refinement.md), umgekehrter
Reihenfolge und festem Grundstrom erreicht 292 vollständige Bilder.
Der Sollwert z ist die eigene Antwort der Ausgabezelle auf den
nachfolgenden Symbolreiz. Die letzten zwei Zeilen geben feste
Aktivitätsziele vor. Die Spuren sind Zuwächse während des jeweiligen
Fensters.

| Sollwert | Rate 0,03 | Rate 0,15 |
|---|---:|---:|
| 0,5 · z | 253 | 60 |
| z | 273 | 168 |
| 1,5 · z | 289 | 291 |
| 0,2 | 278 | 199 |
| 0,35 | **296** | 291 |

Nach Punkten gewinnt der Sollwert 0,35 mit Rate 0,03 knapp
gegenüber der Ausgangslage, 293 zu 290. Eine hohe Rate kann die
Bildantwort fast vollständig unterdrücken. Bei 0,5 · z und Rate
0,15 fehlt der nötige Spike in 1.114 von 1.920 Einzelantworten.

## Bestätigung

20 neue Graphen 15321 bis 15340. Pro Graph vier Zuordnungen mit
getrennten Lernläufen und je 48 neuen Bildern. Eine Einzelantwort
braucht einen frischen Spike und die eindeutig stärkste Spur an
der richtigen Zelle. Punkte sind vollständig gelöste Bilder minus
Bilder mit vier falschen Antworten. Andere aktive Ausgänge zählen
pro Einzelversuch und konkurrierender Zelle höchstens einmal.

| Eingriff | Punkte | Vollständig / 960 | Einzeln / 3.840 | Ziel stumm | Andere aktiv |
|---|---:|---:|---:|---:|---:|
| Keine Stromanpassung | 618 | 619 | 3.401 | 274 | 254 |
| Lokaler Grundstrom | 622 | 623 | 3.408 | 258 | 279 |
| Im Test gleicher Mittelwert | 630 | 633 | 3.421 | 244 | 280 |
| Im Test alle Ströme auf null | 614 | 617 | 3.399 | 281 | 260 |
| Ohne neue Kontakte | −952 | 0 | 8 | 3.832 | 0 |
| Zufällige Quellen gleicher Polarität | 48 | 116 | 2.136 | 1.587 | 239 |
| Unabhängige Benennung | −904 | 0 | 59 | 3.777 | 284 |
| Neue E gesperrt | −960 | 0 | 0 | 3.840 | 0 |
| Neue I gesperrt | 577 | 578 | 3.333 | 245 | 392 |

Gegenüber unverändertem Grundstrom gewinnt die gewählte Variante
auf 7 von 20 Graphen vier Punkte insgesamt. Gegenüber dem einheitlichen
Strom sind es fünf Siege und −8 Punkte. Die Sperre der neuen hemmenden
Kontakte führt zu 113 weiteren aktiven Konkurrenten und kostet 45
vollständige Antworten. Die genaue Quellwahl innerhalb der hemmenden
Population wurde hier nicht isoliert. Die zugelassene Summe der
neuen Gewichte ist weiterhin 1,5 je Empfänger.

## Nachprüfung

Die [Rohdaten](refinement_current) enthalten Gewichte, Ströme,
Verbindungen, Zeitfenster und Spikes. Die Modelländerung nutzt die
[gemeinsame Zeitintegration](https://github.com/SirGator/NERVA/blob/99a50e7/src/runtime/simulation.rs)
und schreibt alle vorgeschlagenen Gewichte eines Zyklus in einer
Transaktion. Ein früherer Lauf ohne Stromanpassung mit Start 15291
liefert bytegleich dieselben Ergebnisse und Gewichte. In der Entwicklung
beträgt die summierte Prozesslaufzeit 359,55 s, bei der Bestätigung
376,17 s. Maximales RSS je Prozess 17.052 und 42.560 KiB. Beim Start
über Python kann der gemessene Höchststand auch den Prozesszustand
vor Ausführung der Rust-Datei enthalten.

~~~sh
(cd Modell && cargo test --release --locked --example token_binding)
python3 -B research/token_ports/refinement_current.py
python3 -B research/token_ports/refinement_current.py --run /tmp/new-current --jobs 4
~~~
