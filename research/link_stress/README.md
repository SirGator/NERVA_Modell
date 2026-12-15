# Wenn zeitliche Streuung und gemeinsame Eingänge zusammenkommen

Der kürzere Paarabstand hilft bei sauber getrennten Eingängen und
exakt gleichem Takt. Unter der kombinierten Belastung geht dieser
Vorteil verloren. Von zwölf verlangten strengen Erfolgen erreichte
die Variante mit vier gemeinsamen Eingängen und 1,7 ms Abstand vier
und acht in den beiden Serien. Das [vorab festgelegte Kriterium](PLAN.md)
ist in beiden verfehlt.

## Zwei neue Serien

Je Feld die strengen Erfolge in Serie A und B, jeweils von 48.
Jede Serie kreuzt vier Netzstarts und drei Reizbelegungen. Die vier
Ketten einer Sitzung haben eine gemeinsame Vorgeschichte. Die insgesamt
264 Sitzungen teilen die Generatoren von [LR-0080](../link_learning/README.md)
und [LR-0083](../timing_links/README.md). Eingabe und Auswertung folgen
[LR-0082](../overlap_learning/README.md) mit 16 Stellen pro Gruppe
und privater Zählung. Die Laufzeitfenster reichen von −700 bis +700 µs
um die Sollzeiten. `strict_prior` verlangt jede Zuordnung zunächst
fehlend, neu erworben und danach durchgehend erhalten, einschließlich
aller Teilketten auf vollständigen und reduzierten Hinweisen. Der
Zusatzbefund ist von den ursprünglichen Zeitversuchen getrennt.

| Gemeinsame Stellen auf jeder Stufe | Zeitbedingungen | 2,0 ms | 1,7 ms |
|---:|---|---:|---:|
| 0 | fest | 26 / 30 | 37 / 41 |
| 4 | fest | 15 / 17 | 21 / 16 |
| 0 | gestört | 9 / 14 | 4 / 8 |
| 4 | gestört | 5 / 6 | 4 / 8 |

Gerade unter Störungen sollte die kürzere Paarung helfen. Mit vier
gemeinsamen Eingängen lag die gepaarte Wirkung bei −2,08 und +4,17
Prozentpunkten. Die 95-%-Intervalle reichen von −8,33 bis 0 und von
−8,33 bis +16,67 Punkten. Diese Daten entscheiden keine
Gleichwertigkeit. Beim Einfrieren sowie beim Durchmischen aller
Bindungen erreichte der Stresstest bei 1,7 ms jeweils null strenge
Erfolge. Die Auflösung allein der mittleren Bindung ergab 0 und 1.

## Ist der Zwischenzustand noch beteiligt?

Mit vollständigem Hinweis nach Ruhe gelangen in diesem Arm 19 und
32 vollständige Folgen. Die temporäre Sperre der Ausgänge der zwölf
privaten Zellen des richtigen Y ließ 0 und 1 übrig, die gleich große
Kontrollsperre 20 und 30. Die erste Aktivitätsmaske blieb in allen
96 Vergleichen erhalten. Innerhalb einer Sitzung kommt jede Y-Gruppe
genau einmal als Ziel und einmal als Kontrolle vor. Gesamtzahl der
gesperrten Kontakte, erregende Teilmenge und Betragssumme waren deshalb
über die vier Fälle gemeinsam gleich. In Serie A waren es 37.143
Kontakte je Eingriffstyp, davon 29.777 erregend, in B 36.913 und
29.839. Die einzelne Quellaktivität ist damit nicht angeglichen.

Die Abhängigkeit von der passenden Zwischenpopulation bleibt messbar.
Ein kontrollierter Abruf einer Folge am Ende ist eine schwächere
Anforderung als ihr lückenloser Erwerb. Alle Gruppen, ihre Sollfolge
und die Zeitfenster liegen außerhalb der neuronalen Lernregel.

## Reproduktion

Aus `research` mit Python und NumPy, Cargo und lokalem Paketcache
`PYTHON=python3 WORKERS=4 link_stress/verify.sh` ausführen. Die
[Fallzahlen](results/summary.csv), [Kontraste](results/effects.csv)
und [Prüfkriterien](results/gates.json) stehen neben den Fenstern,
allen Probeereignissen, den beiden Auslesen derselben Spikes,
Sitzungshashes und Prozesskosten unter [results](results).
`point` und `window` dürfen nicht als getrennte Sitzungen zählen.
