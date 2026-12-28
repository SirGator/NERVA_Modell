# Streuung der Trainingsreize und Konkurrenz bei der Bildbenennung

Das [vorab gewählte Verfahren](refinement-variety-protocol.md) erreicht
**616 von 960 Bildern** in allen vier Benennungen. Die Referenz mit
wiederholten Bildern erreicht 627. Bei dunkleren Testbildern gewinnt die
neue Variante 49, bei helleren verliert sie 60. Sie reduziert die Zahl
der stummen Zielzellen von 358 auf 120, während die Zahl der gleichzeitig
aktiven anderen Ausgänge von 137 auf 882 steigt.

## Vergleich der Trainingsdaten

Die ersten 64 Bild-Symbol-Paare und die daraus entstandenen Kontakte
bleiben auf jedem der 20 Graphen (15441 bis 15460) und für jede Benennung
gleich. Die [lokale Regel](refinement.md) verändert die Beträge mit
Rate 0,01 nach je 16 weiteren Paaren. Tests auf getrennten Kopien nach
insgesamt 320 und 576 Paaren. Die Reihenfolge der Klassen ist in allen
Bedingungen gleich. Getestet wird auf neuen Masken mit Lichtstärken
190 und 235. Die 48 Bilder eines Graphen sind abhängige Beobachtungen.

| Helligkeit beim Üben | Masken | Nach 320 / 960 | Nach 576 / 960 | Davon dunkel / 480 | Davon hell / 480 |
|---|---|---:|---:|---:|---:|
| 210 und 255 | Bisherig | 609 | 627 | 292 | 335 |
| 210 und 255 | Wechselnd | 670 | 605 | 372 | 233 |
| 185 und 230 | Bisherig | 606 | 529 | 246 | 283 |
| 185 und 230 | Wechselnd | 619 | 675 | 356 | 319 |
| 205 und 210 | Bisherig | 583 | 443 | 175 | 268 |
| 205 und 210 | Wechselnd | 625 | 643 | 311 | 332 |
| 160 und 255 | Bisherig | 575 | 612 | 318 | 294 |
| 160 und 255 | Wechselnd | 585 | 616 | 341 | 275 |

Die beste beobachtete Kombination nach 576 Paaren (675) ist explorativ.
Der Wechsel zwischen den Masken wirkt je nach Lichtverteilung und
Zeitpunkt unterschiedlich. Der hier gewählte Vergleich erlaubt keine
allgemeine Aussage über die beste Verteilung von Trainingsdaten.

## Was leisten die neu entstandenen Verbindungen?

Ein Bild erhält +1 für vier korrekte Benennungen, −1 für vier Fehler
und sonst null. Jede Einzelantwort erfordert eine frische Entladung
der Zielzelle und ihre eindeutig höchste Aktivitätsspur. Die letzte
Spalte zählt pro Bild und Benennung jede weitere aktive Ausgangszelle
einmal, unabhängig von der Anzahl ihrer Spikes.

| Nach 576 Paaren | Punkte | Vollständig / 960 | Einzeln / 3.840 | Ziel stumm | Weitere aktiv |
|---|---:|---:|---:|---:|---:|
| Bisherige Reize | 623 | 627 | 3.404 | 358 | 137 |
| 160 und 255, wechselnd | 602 | 616 | 3.281 | 120 | 882 |
| Keine neuen Kontakte | −960 | 0 | 0 | 3.840 | 0 |
| Zufällige Quellen gleicher Polarität | 230 | 244 | 2.638 | 1.105 | 242 |
| Unabhängige Benennung | −889 | 0 | 94 | 3.736 | 431 |
| Neue E gesperrt | −960 | 0 | 0 | 3.840 | 0 |
| Neue I gesperrt | 547 | 569 | 3.182 | 114 | 1.184 |

Die Hauptbedingung gewinnt auf 8 von 20 Graphen gegen die Referenz
(−21 Punkte). Damit verfehlt sie das relative und das absolute Ziel.
Auch die beiden isolierten Vergleiche verfehlen die Vorgabe. Gegen die
enge Verteilung bei wechselnden Masken sind es −38 Punkte bei vier
Siegen. Gegen dieselben Helligkeiten bei bisherigen Masken sind es
−9 Punkte bei acht Siegen.

Das Sperren neuer hemmender Kontakte im Test kostet 47 vollständige
Bilder und aktiviert 302 zusätzliche konkurrierende Ausgänge. Die
Sperre betrifft Eingangs- und Ausgangszellen. Offen bleibt, wie viel
von dieser Wirkung auf die konkrete Wahl ihrer Quellen zurückgeht.

## Reproduktion

[Gewichte, Verbindungen, Testspuren und Ressourcen](refinement_variety).
Die Auswertung prüft unter anderem die gleichen Kontaktlisten über alle
acht Trainingspläne, die unveränderten Gewichte vor beiden Sperren,
den Zeittakt und die Spike-Spuren. Die Rust-Tests prüfen die echten
Pixel, die Häufigkeit jeder Benennung pro Bild in der unabhängigen
Kontrolle und die Trennung von Test- und Übungsmasken. Die summierte
Laufzeit der 20 Prozesse beträgt 1.314,20 s, das höchste RSS 17.700 KiB.

~~~sh
(cd Modell && cargo test --release --locked --example token_binding)
python3 -B research/token_ports/refinement_variety.py
python3 -B research/token_ports/refinement_variety.py --run /tmp/new-variety --jobs 4
~~~
