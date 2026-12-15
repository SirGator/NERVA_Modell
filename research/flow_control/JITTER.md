# LR-0084 · Unabhängige Prüfung der zeitlichen Streuung

Nach der [Belastungsprobe](TRANSFER.md) festgelegt. Bei acht Übergängen
ergab ausschließlich im Erwerb gestreute Darbietung dort 14 und 14
von je 24 strengen Erfolgen, synchroner Erwerb jeweils null.
Hypothese für neue Graphen und Belegungen ist ein Vorteil der Streuung
beim Erwerb auch bei vollständig synchronem Abruf.

Zwei getrennte Serien 84601–06 × 8461–64 und 84611–16 × 8471–74.
Unverändert zwei Alternativen, vier von 16 gemeinsam, 256 Zellen, k=128,
1,5 ms Leitung, Prüfungen vor, zwischen und nach den acht Erwerbsblöcken.
Ausgangsfaktor 3 alle sechs Fenster. Primär nur der strenge Achtstufenerfolg.
Bei synchronem Abruf müssen die Entscheidungen im ±700-µs-Band mit den
exakten Zeitpunkten übereinstimmen. Sonst getrennt berichten. Dieselben
Entscheidungsregeln, Zellmengen und Kontrollsperren wie zuvor.

Gepaarte Arme mit derselben Impulsanzahl und identischen Prüfungen

* `out` synchrones Lernen
* `train` unabhängige Streuung jedes Lernimpulses um bis zu 150 µs
* `grouped` gleiche Streuungsverteilung, jeweils **ein** Versatz pro 16er-Gruppe
* `uncapped` wie `train`, ohne Ausgangsbegrenzung
* `shuffled` wie `train` mit balanciert durchmischten Paarungen
* `fixed` wie `train` mit eingefrorenen Gewichten

Erfolg der primären Übertragung in beiden Serien ab 50 % strikt und
jeweils mindestens zehn Prozentpunkten Vorteil gegenüber `out`,
`shuffled` und `fixed` mit strikt positiver unterer 95-%-Grenze.
Zusätzlich mindestens zehn Punkte Vorteil der Kontrollsperre gegenüber
der passenden bei identischer erster Welle. Gesonderte Fragen nach
spezifischem Vorteil zeitlich verteilter Einzelimpulse gegenüber
`grouped` und der zusätzlichen Bedeutung des Budgets gegenüber
`uncapped` jeweils mit derselben Effekt- und Intervallschwelle.
4000 gepaarte Bootstrapziehungen über die beiden Achsen, Seed 8409.
Keine Auswahl neuer Zeiten nach Öffnen dieser Daten. Keine Übertragung
des Ergebnisses auf vier konkurrierende Alternativen ohne neuen Versuch.
