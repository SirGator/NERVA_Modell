# LR-0081 · Wann mehr Kontakte beim Lernen helfen

**Die Kontaktzahl hilft bei getrennten Gruppen. Die Wirkung hängt
von der Stärke der Eingänge und der Ähnlichkeit der Reize ab.**
Auf frischen Graphen brachte der Wechsel von 8 auf 64 Eingänge je
Zelle bei gleichem Einzelgewicht einen Gewinn von 64,84 und 57,03
Prozentpunkten. Bei gleicher anfänglicher Betragssumme blieben
29,69 und 23,44 Punkte. Das strengere Kriterium für Robustheit
gegen die Normierung verfehlte die zweite Serie.

Im [Übertragungstest](../dense_transfer/README.md) scheitert die im
Raster besonders erfolgreiche dichte Konfiguration an vier gemeinsamen
Eingängen je Gruppe. Fast alle Einzelübergänge lassen sich noch
abrufen. Die Antwort der letzten Stufe verliert ihre Selektivität.

[Versuchsplan und Grenzen](PLAN.md) · [Rust](../examples/density_links.rs)
· [Lean](https://github.com/SirGator/NERVA_Math/blob/main/research/investigations/LR-0081.md)
· [Zähler und Nenner](results/summary.csv) · [Effekte](results/effects.csv)
· [Entscheidungen](results/gates.json)

## Zwei unabhängige Bestätigungsserien

Vier Zuordnungen je Sitzung, acht Graphen × vier Reizbelegungen
pro Serie und Bedingung, jeweils 128 Fälle. Die Zellen empfangen
getrennt dargebotene Paare X→Y, Y→Z und Z→W. In den Prüfkopien beginnt
die Kette allein mit X. Die strenge Größe `strict` verlangt zu Beginn
fehlende direkte Bindungen, anhaltenden Abruf jeder einzelnen nach
ihrem Erwerb und aller Teilketten auf voller und um ein Viertel
reduzierter Eingabe bis nach Ruhe. Die Lesefenster sind an die
Übertragungszeit 1,5 ms gebunden. Stille und Gleichstände scheitern.
Bei den zentralen Lernarmen mit k=8 und 64 ergibt die zusätzliche
Prüfung unmittelbar vor jedem Erwerb dieselben Anzahlen.

| N=256 | Betrag je Kontakt zu Beginn | Anfangssumme pro Ziel | Streng 1 / 2 | Ganze Folge nach Ruhe, voller Hinweis 1 / 2 |
|---|---:|---:|---:|---:|
| k=8 | 0,065 | 0,52 | 0 / 0 | 0 / 0 |
| k=8 | 0,260 | 2,08 | 0 / 0 | 0 / 0 |
| k=32 | 0,065 | 2,08 | 1 / 0 | 1 / 0 |
| k=64 | 0,065 | 4,16 | 83 / 73 | 105 / 100 |
| k=64 | 0,0325 | 2,08 | 38 / 30 | 79 / 69 |
| k=128 | 0,065 | 8,32 | 82 / 92 | 85 / 92 |

Alle eingefrorenen und durchmischten Bedingungen bei k=8 und 64
ergaben null strenge Erfolge. Die Erfolgsdifferenz von k=64 zu k=8
ist damit zahlenmäßig dieselbe wie gegenüber diesen Kontrollen.
95-%-Perzentilintervalle aus 4000 gemeinsamen Ziehungen über Netz und
Belegung, vier Fälle einer Sitzung bleiben zusammen.

| Vergleich in Prozentpunkten | Serie 1 | Serie 2 |
|---|---:|---:|
| Unverändertes Einzelgewicht | +64,84 [54,67 bis 74,22] | +57,03 [40,63 bis 75,78] |
| Unveränderte anfängliche Betragssumme | +29,69 [21,09 bis 38,28] | +23,44 [10,16 bis 40,63] |

Die Untergrenzen liegen jeweils über null. Gefordert waren zusätzlich
mindestens 25 Punkte als Punktschätzung in **jeder** Serie. Die vier
Belegungen liefern nur eine grobe Schätzung der Unsicherheit.

## Was ändert sich bei 64 Eingängen?

Für jede der zwölf direkten Bindungen je Sitzung zählen wir an den
16 Zielzellen, wie viele verschiedene erregende Quellen aus der
zugehörigen Vorgängergruppe sie erreichen. Das ergibt je Serie 6144
Zielbeobachtungen mit gemeinsamem Graph und geteilten Reizgruppen.

* Bei k=8 besitzen 353 und 335 Ziele mindestens zwei solche Quellen,
  bei k=64 sind es 5275 und 5310. Der Sprung von rund 6 auf 86 Prozent
  betrifft die Verdrahtung vor dem Lernen. Sind Restpotential und
  weitere Zuflüsse null, reicht ein einzelner Kontakt mit höchstens
  0,82 bei Schwelle 1 selbst nach maximaler Verstärkung nicht aus.
* Bei k=8 und 64 mit unverändertem Einzelgewicht entstehen in beiden
  Serien jeweils genau 196.608 Entladungen im fortlaufenden Training
  pro Bedingung. Die Anzahl ist gleich, die [Ausbreitung beim
  Abruf](results/diagnostic.csv) unterscheidet sich. Bei k=64 blieben
  mit voller Eingabe nach Sperre der Ausgänge des passenden Y null
  Endketten erhalten, bei Sperre eines anderen Y 105 und 100.
  Die erste Antwortmaske war in allen Fällen identisch.
* Auch wenn beide Grade mit 2,08 beginnen, enden sie bei mittleren
  absoluten Gewichtssummen von 2,13 und 2,12 bei k=8 sowie 3,23 und
  3,20 bei k=64. Die Regel hält die Summe während des Lernens frei.
  Zusätzliche Wege, veränderte Einzeldosen und spätere Verstärkung
  sind deshalb nicht vollständig kausal getrennt.
* Bei k=128 und Einzelgewicht 0,065 hatten 11 und 9 von je 32
  Sitzungen mindestens eine Entladung auf einer leeren Prüfkopie.
  Nicht mehr eindeutig sperrbare Pfadproben sind in den Tabellen
  fehlend. Die vollständigen Lernverläufe bleiben in der Auswertung.

## Screening über sechs Zellzahlen

In jeder Zelle stehen die strengen Erfolge von 32 Fällen bei
unverändertem Einzelgewicht und bei gleicher Anfangssumme, in dieser
Reihenfolge. Vier Graphen, zwei Belegungen. Die beiden Achsen sind
eine Festlegung dieser Untersuchung. Die vorgeschlagenen 36 Plätze
enthalten eine unmögliche Kombination. Bei k=32 sind beide Bedingungen
physisch identisch und wurden nur einmal gerechnet.

| N | k=4 | k=8 | k=16 | k=32 | k=64 | k=128 |
|---:|---:|---:|---:|---:|---:|---:|
| 128 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 9 / 6 | unzulässig |
| 192 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 14 / 7 | 32 / 32 |
| 256 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 17 / 9 | 20 / 31 |
| 320 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 20 / 10 | 20 / 32 |
| 384 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 21 / 7 | 12 / 32 |
| 512 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 20 / 7 | 8 / 32 |

Beim vollständigen Graphen mit 128 Zellen und k=127 gelangen in
beiden Varianten 29 von 32. Die Abweichung vom letzten Rasterplatz
ist explizit. Für k=128 und 512 Zellen zeigten sechs von acht
Sitzungen ohne Normierung Aktivität auf leeren Prüfkopien. Die
normierte Variante hatte dort keine. Der günstige Rasterbefund gilt
für disjunkte, von außen gewählte Reizgruppen.

| Vergleich bei 0,065 je Kontakt, jeweils von 32 | 128 | 192 | 256 | 320 | 384 | 512 |
|---|---:|---:|---:|---:|---:|---:|
| p=1/4, Gruppenbreite N/16 | 0 | 2 | 17 | 31 | 32 | 8 |
| E=8192, Gruppenbreite N/16 | 9 | 1 | 0 | 0 | 0 | 0 |
| k=64, Gruppenbreite 8 | 9 | 2 | 0 | 0 | 0 | 0 |
| p=1/4, Gruppenbreite 8 | 0 | 0 | 0 | 0 | 0 | 0 |

Bei fester Gruppengröße wächst der Anteil unbenutzter Eingangsorte.
In der Hauptreihe wachsen Reizladung und Mindestzahl erforderlicher
Antwortzellen mit N. Positionen liegen im selben Volumen, die Ziehung
nutzt keine Distanzen. Die Befunde liefern weder eine Mindestdichte
noch eine allgemeine maximale Kettentiefe. Alle Versuche hier haben
höchstens drei gelernte Bindungen. Eine Zelle kann an vielen Ketten
beteiligt sein.

## Reproduktionsprüfung

[Anleitung, Ressourcen und technische Abbrüche](REPRODUCE.md).
Alle 1587 Sitzungen des Versuchs haben einen zweiten identischen
Eingabe- und Ausgabedigest. Die 1105 bereits technisch abgeschlossenen
Läufe aus der ersten Ausführung und 482 weitere Wiederholungen
bilden diesen Vergleich. Die zusätzlichen Messungen im
[Übertragungstest](../dense_transfer/README.md) sind getrennt.
