# LR-0090-I · Ausgangsbudget beim Umlernen

**Die vorab gewählte Ausgangsgrenze von 6,4 verhinderte bereits den
vollständigen Ersterwerb.** Nach 24 Blöcken wählten alle zwölf Netze
mit Budget für A die passende Gruppe mit acht Stimmen. Bei B blieben
sämtliche Planmotorzellen stumm. Diese Asymmetrie bestand auch nach
120 Blöcken ohne Wechsel der Zuordnung fort. Das
[gemeinsame Kriterium](results/gate.csv) für Erwerb, Umkehr und
Wiederherstellung wurde mit und ohne Budget in 0/12 Fällen erreicht.
Ohne Wechsel behielten alle zwölf unbegrenzten Netze beide Zuordnungen.

[Vorabplan](PLAN.md) · [Rust-Eingriff](src/main.rs) ·
[Ablauf](capture.py) · [Auswertung](analysis.py) ·
[Ereignisarchiv](results/observations.json.gz)

## Gleiche Erfahrung und Kontakte

Der Eingriff verwendet den unveränderten
[Graphen zur Zielauswahl](../native/README.md) mit 1.952 Zellen und
14.608 Kontakten. Für die [zwölf Starts der Umkehrreihe](../reversal/PLAN.md)
wurden jeweils dieselben Graphen, Motorgruppen, Rezeptorpulse und
Handlungsfolgen mit und ohne Budget wiederholt. Ein fortgesetzter
Zustand durchläuft 24 ursprüngliche, 48 umgekehrte und 48 wieder
ursprüngliche Blöcke. Die parallele Kontrolle behält die ursprüngliche
Zuordnung bei. Jede Zielprobe startet auf einer eingefrorenen Kopie.

Die native Regel prüft nach allen 360 Erfahrungsfenstern jede der
768 Merkmalszellen separat. Sie kürzt überzählige plastische
Ausgangsgewichte proportional. Die Grenze von 6,4 entspricht acht
Kontakten mit Gewicht 0,75 plus acht mit Gewicht 0,05. Feste
Hemmwege sind zusätzlich geschützt. Keine Bewertung oder erwartete
Taste fließt in diese Regel ein. Die kumulierten Gewichtsänderungen
durch die Begrenzung stehen getrennt von den STDP-Ereignissen in
der Tabelle. Die tatsächlich realisierte Gewichtsmasse darf abweichen.

Die [24 unbegrenzten Läufe](results/checkpoints.csv) reproduzierten
Graphhashes, alle Erwerbsspuren und die Antworten der früheren
Umkehrreihe vor dem Erwerb und an allen 264 späteren Prüfpunkten.
Alle 576 Warteproben waren still, einschließlich der wiederholten
Kontrollzustände. Die archivierten Debian-Effekte haben nur eine
gemeinsame Impulsform. Der Versuch enthält keine neue VM-Interaktion.

## Welche Fehler bleiben?

Die [Auswertung](results/summary.csv) trennt fehlendes Quorum und
gleichzeitige Quoren beider Gruppen. Je Prüfzeitpunkt liegen zwölf
A/B-Paare und damit 24 einzelne Tastenziele vor.

| Wechselarm | Block | Beide Ziele passend | Beide Quoren | Kein Quorum |
| --- | ---: | ---: | ---: | ---: |
| Frei | 24 | 12/12 | 0/24 | 0/24 |
| Begrenzt | 24 | 0/12 | 0/24 | 12/24 |
| Frei | 72 | 0/12 | 24/24 | 0/24 |
| Begrenzt | 72 | 0/12 | 0/24 | 12/24 |
| Frei | 120 | 0/12 | 24/24 | 0/24 |
| Begrenzt | 120 | 0/12 | 0/24 | 11/24 |

Die größte Summe plastischer Gewichte einer Ausgangszelle lag
nach dem ersten Erwerb ohne Budget in allen zwölf Netzen bei 12.
Unter der Begrenzung blieb sie unter oder gleich 6,4.
[Je Netzstart](results/paired.csv) misslang der vollständige Wechsel.
Bei fehlendem Ersterwerb ist eine Aussage über den Erhalt beider
Fähigkeiten im begrenzten Arm nicht möglich.

## Explorative Erklärung

Bei allen [528 späteren Prüfpunkten](results/features_exploratory.csv)
erschienen für A die Merkmale 684 und 688 im Abstand von 73 µs, für
B die Merkmale 685 und 688 im Abstand von 1.288 µs. Die zweite
Merkmalszelle ist beiden Zielen gemeinsam.

Ein vereinfachtes Rechenbeispiel nimmt einen ersten Beitrag von
0,75 und für die gemeinsame Zelle eine gleichmäßige Aufteilung
von 6,4 auf 16 Kontakte an. Bei Ruhe, Schwelle 1 und einer
Membranzeitkonstante von 4.000 µs ergibt sich vor räumlichen
Verlusten für einen Abstand Δ der Wert
`0,75 × exp(−Δ/4000) + 0,4`. Für A wären das etwa 1,136, für B
etwa 0,944. Die tatsächlichen Einzelgewichte wurden hier nicht
auf Gleichverteilung geprüft. Dieser Modellvergleich motiviert den
nächsten Versuch, den zeitlichen Abstand unabhängig von Merkmal und
Motorgruppe zu tauschen. Er beweist keine Ursache des beobachteten
Ausfalls.

## Wiederholung

Ab `NERVA_Modell/research` vergleicht der erste Aufruf die archivierten
Kontrollen und berechnet die fünf Tabellen neu. Der zweite baut nur
den separaten Budget-Host, führt drei Rust-Tests aus und wiederholt
alle 48 fortgesetzten Zustände.

```bash
bash action_effect/debian_goal_choice/budget/verify.sh
bash action_effect/debian_goal_choice/budget/verify.sh --replay
```
