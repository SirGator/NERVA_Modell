# LR-0087 · Gemeinsame Empfänger für lokale optische Reize

**Bei 16.384 Zellen ließ sich die erste synaptische Antwort auf
zusammenhängende Kacheln wiederherstellen.** Die lokale Anbindung
erreichte im zweiten Versuch 38 von 42 strikten Zuordnungen. Mit dem
ursprünglichen Graphen und mit durchmischten Rezeptororten gelangen
jeweils 0 von 42. Jede Quelle behielt in diesem Vergleich ihre Zahl
und anfängliche Gewichtssumme an Ausgängen. Die externe Prüfladung
blieb gleich.

Die entscheidenden Einschränkungen zeigen zwei weitere Vergleiche.
Bei eingefrorenen Gewichten gelangen bereits 36 von 42 Zuordnungen.
Bei verstreuten statt zusammenhängenden Reizstellen erreichte die
lokale Schaltung mit aktiver Paarplastizität 0 von 42. Wir haben damit
eine starke Wirkung der vorgegebenen räumlichen Verschaltung und
keinen belastbaren Nachweis gelernter
Invarianz.

## Welche Bedingungen gleich blieben

Der [Vorabplan](PLAN.md) untersucht den ersten stillen Messpunkt
aus [LR-0086](../ndm_scale/README.md). Der [native Versuch](../examples/sensor_transfer.rs)
nutzt die feste NDM-0-Topologie mit lokaler Paarregel und beidseitigen
Budgets. Er behält die stationären Orte, Schwellen, Polaritäten,
Laufzeiten, 16.384 Zellen, 1.048.240 Synapsen und sämtliche einzelnen
Ein- und Ausgangsgrade. Die sieben Motoren und sieben Kopiezellen
behalten alle Anschlüsse. Im Referenzlauf 86101 × 8611 stimmen
Kantenprüfsumme, Ausgaben, Spikefolgen und die ersten 14 optischen
Messungen mit dem Archiv überein.

Die [Umverdrahtung](wiring.rs) kennt weder Kacheln noch Prüfklassen.
Sie erfolgt vor dem ersten Takt anhand des Netzseeds, der Orte und der
anfänglichen Kontakte. 240 Rezeptorzellen der 15 vollständigen Zeilen
übertragen je 16 bereits bestehende Ausgänge auf neue Empfänger.
Jede verdrängte Quelle übernimmt im Gegenzug das alte Ziel. Damit
wechseln 7.680 Kanten, rund 0,73 % des Graphen. Empfänger liegen in
weiteren Tiefen des Rasters und haben zuvor keinen sensorischen Eingang.
Ihre anderen Kontakte bleiben bestehen. Die 16 räumlichen Versätze
verwenden periodische Rastergrenzen, um alle Rezeptororte gleich oft
zu berücksichtigen. Die räumliche Dämpfung ist weiterhin euklidisch.
Daher sind nicht alle ausgewählten Kanten kurz.

* Bei `carry-1` nehmen beide Quellen ihre jeweiligen Gewichte beim
  Tausch mit. Die Beträge je Quelle und die gesamte hemmende
  Anfangsmasse bleiben exakt erhalten. Die Gewichtssumme je Empfänger
  darf sich ändern.
* Bei `strong-g` und `plain-1` bleibt das Gewicht an jedem
  Eingangsplatz erhalten. Dadurch bleibt die Gewichtssumme je Ziel
  exakt gleich. Die Quellen können unterschiedliche Anteile erhalten.
  Bei `strong-1` ist die Topologie identisch zu `carry-1`. Bei
  `plain-1` werden die ersten Plätze der Zufallsziehung verwendet.
* `shuffled` permutiert die Rezeptorzuordnung über den ganzen
  Eingriff innerhalb derselben Polarität. Die übrigen Kanten,
  die Empfänger und das Vorzeichen je neuem Platz bleiben gleich.
  Die mittlere planare Länge der 3.840 neuen Rezeptorkontakte beträgt
  im Median über die sechs Starts 2,94 Rasterabstände bei `carry-1`
  und 7,97 nach der Permutation.

Das ist eine kontrolliert konstruierte Anfangsverschaltung. Weder
ihre selbstständige Entstehung noch ein dauerhafter Mechanismus zum
Umbau ist Gegenstand dieses Versuchs.

## Getrennte Prüfserien

Ein Start umfasst zehn zusammenhängende sensorimotorische Takte zu
100 ms. Die tatsächliche Motorwahl schaltet im Folgetakt eine Kachel.
Danach werden Gewichte und Aktionsausführung für zwei serielle Blöcke
mit je 14 optischen Prüfungen eingefroren. Der Antrieb bleibt aktiv.
Die Messung verwendet die Menge innerer Spikequellen genau 1 ms
nach Reizbeginn. Eine Teilansicht mit zwölf aktiven Stellen muss
unter sieben vollständigen Antworten mit je 16 aktiven Stellen den
richtigen, eindeutig höchsten positiven Jaccard-Wert erreichen.
Stille und Gleichstände sind Fehlschläge. Die Zuordnung wird nur
extern ausgewertet.

Vor der Replikation ergab der Pilot 13/14 für `carry-1`, 13/14
eingefroren und jeweils 0/14 für die ursprüngliche und die
durchmischte Anbindung. Die Bedingungen wurden nicht nachjustiert.
Folgende Zahlen stammen ausschließlich aus der Replikation mit
drei neuen Netzen und zwei neuen Reizbelegungen.

| Verschaltung | Kacheln von 42 | Stille von 84 | Spikes bei +1 ms | Verstreut von 42 |
|---|---:|---:|---:|---:|
| Unverändert | 0 | 84 | 0 | 0 |
| Gewicht folgt Quelle | 38 | 3 | 523 | 0 |
| Wie oben, eingefroren | 36 | 5 | 493 | 0 |
| Wie oben, durchmischt, plastisch | 0 | 82 | 4 | 1 |
| Feste starke Zielplätze, g = 1 | 38 | 5 | 495 | 2 |
| Feste zufällige Zielplätze, g = 1 | 4 | 74 | 12 | 0 |

In allen sechs Kreuzungen erfüllt der primäre Arm das
[vorab gesetzte Kriterium](results/gates.csv). Jeweils 7, 7, 6, 6,
5 und 7 der sieben Fälle gelangen, mindestens vier und mindestens
zwei mehr als in beiden Kontrollen. Die 42 Entscheidungen teilen
Netze, Zustände und Reizbelegungen. Sie eignen sich nicht für ein
Intervall aus 42 unabhängigen Versuchen. Alle 36 mit eingefrorenem
`carry-1` gelösten Fälle wurden auch plastisch gelöst. Es kamen
zwei weitere hinzu. Ein separater Erwerbstest vor der Erfahrung
und ein späterer Retentionstest fehlen.

Die Prüfblöcke enthalten jeweils 1.176 direkte Entladungen pro Arm,
entsprechend 6 × 7 × (16 + 12). Für jede Probe stimmen Reizorte,
äußere Impulszahl und Ladung zwischen den Armen überein. Im Betrieb
davor wich die fünfte Motorwahl bei 87202 × 8721 mit `carry-1` und
dessen eingefrorener Variante von der Referenz ab. Dieser Fall bleibt
enthalten. Für die anderen fünf Kreuzungen waren die Motorfolgen
gleich. Der zweite Block mit verteilten Stellen kommt immer zuletzt.
Er kontrolliert die Zahl der Reizstellen. Die Ladung kann aufgrund
unterschiedlicher Rezeptoren und Nachbarschaften gegenüber dem
Kachelblock abweichen. Reihenfolge und Nachwirkungen sind weitere
mögliche Einflüsse.

## Wie viele Signale erreichen dieselbe Zelle?

Für `strong` bleibt die Zahl der umgelegten Rezeptorkontakte
bei 3.840 und das anfängliche Gewichtsprofil je Ziel unverändert. Die Zahl verlegter Ausgänge pro Rezeptor bleibt
ebenfalls 16. In der Tabelle ist Q die Summe der Ziel-Probe-Paare
mit mindestens drei direkten Eingängen über 84 Kachelproben. Die
letzte Spalte zeigt den Median der Summe der an den ausgewählten
Plätzen eingetroffenen Beträge bei +1 ms je 14 Prüfungen.

| g | Empfänger | Plätze je Ziel | Q | Spikes bei +1 ms | Richtig von 42 | Empfangene Beträge |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 240 | 16 | 2.577 | 495 | 38 | 444,39 |
| 2 | 480 | 8 | 3.048 | 701 | 39 | 680,60 |
| 4 | 960 | 4 | 3.648 | 585 | 38 | 881,13 |
| 8 | 1.920 | 2 | 0 | 0 | 0 | 1.016,92 |

Die starke Folgeantwort bricht bei zwei Plätzen ab, obwohl die
angekommene Summe am größten ist. Die Anfangsmasse von den 240
Rezeptorzellen aus steigt hier zugleich von rund 902 auf 1.660.
Der Vergleich liefert keinen optimalen Wert für g. Insbesondere
reicht die Zahl möglicher Dreifachkontakte alleine nicht aus,
wie der Vergleich der starken und zufälligen Zielplätze mit jeweils
Q = 2.577 zeigt.

Die Lean-Sätze in `Research.Conditioning.Allocation` begrenzen diese
Anzahl je Probe. Mit m direkt aktiven Quellen gibt es exakt 16m
Eingänge in die Messmenge der Z Empfänger. Daraus folgen für
mindestens drei Kontakte je gezähltem Ziel höchstens 85 Ziele bei
vollständigem und 64 bei reduziertem Reiz. Bei höchstens zwei
Plätzen ist Q zwingend null. Die untere Zählschranke erzwingt in
diesen Versuchen auch bei höheren Platzgrenzen kein einziges Ziel.
Die vollständigen [Histogramme](results/replication.json.gz) werden
je Probe gegen diese Zählbeziehungen geprüft.

`Research.ActionChoice.Relay.three_contacts` aus LR-0086 liefert
eine zusätzliche bedingte Schwellenbetrachtung. Bei höchstens einem
Beitrag pro Kontakt und Betrag bis 0,44 können zwei Beiträge mit
Restpotential unter 0,12 die Schwelle 1 nicht erreichen. Bei g = 8
betrug der größte gemessene Einzelbetrag im lokalen Kachelblock
weniger als 0,394, die positive Restanregung höchstens 1,281 × 10⁻⁸
und die kleinste Schwelle 1. Diese Werte betreffen die tatsächlich
angesteuerten Empfänger zum Messzeitpunkt. Die Gleichungen beweisen
weder eine beliebige Rust-Trajektorie noch eine hinreichende
Bedingung für eine korrekte Zuordnung.

## Was kostet die Übertragung?

Die Betriebsspitzen und Ereignisse stehen in [costs.csv](results/costs.csv)
und [sessions.csv](results/sessions.csv). Bei der Replikation stieg
im Median die Zahl der Spikes während der ersten Sekunde von 373
auf 444 und die Zahl der Gewichtsänderungen von 3,5 auf 619 bei
`carry-1`. Im Kachelblock stieg die Gesamtzahl synaptischer Ankünfte
über alle sechs Starts von 75.290 auf 108.400. Die Summe aller
synaptischen Beträge stieg je Block im Median von 677,68 auf 1.003,06.
Damit unterscheiden sich die laufenden Aktivitätskosten trotz
unveränderter Anatomiegröße. Dies sind Zählungen und Modellgrößen.

Die empfangenen Beträge an den ausgewählten Kontakten allein lagen
bei `carry-1` im Median bei 453,94 gegenüber 418,47 durchmischt.
Dämpfung und synaptische Änderungen sind im laufenden Gewebe weitere
Wirkpfade. Eine [explorative Zusatzrechnung](CHARGE.md) rekonstruiert
deshalb die Kanten unabhängig, prüft die geordneten Kantenhashes
und die Anfangsmasse und berechnet die Antwort der 240 Empfänger
aus Ruhe bei Schwelle 1 ohne Dämpfung. In diesem reduzierten Modell
sind die erregenden und hemmenden Summen jeweils für jedes Bild
exakt gleich. Lokal gelingen dort 37/42 und durchmischt 1/42 der
Kachelzuordnungen. Diese [Rechnung](results/charge.csv) zeigt eine
Wirkung der Verteilung bei gleichem Gesamtbetrag im Einzelschritt.
Sie prüft keine dynamische Gleichheit des Stroms im Gewebe.

Ein sinnvoller Folgeversuch wäre, bei gleicher Masse und getrennt
abgeglichenen erregenden und hemmenden Beträgen einen Teil der
Kontakte durch zeitlich benachbarte Aktivität lokal umzuordnen.
Verdeckte, verschobene und räumlich verstreute Reize sollten in
balancierter Reihenfolge geprüft werden. Der Vergleich zu eingefrorenen
und zeitlich permutierten Verläufen müsste einen Neuerwerb über den
Vorteil der Anfangsgeometrie hinaus zeigen.

## Reproduktion

Im Verzeichnis `NERVA_Modell/research` genügt der erste Befehl für
Tests, Archivüberprüfung und Zusatzrechnung. Der zweite führt
zusätzlich die Simulationen in einem neuen temporären Ordner aus.

```bash
bash sensor_transfer/verify.sh
bash sensor_transfer/verify.sh --full
```

Nativ wurden ein Abgleich mit LR-0086, 30 Pilotsitzungen und
90 Replikationssitzungen gestartet. Alle 121 deterministischen
Ausgaben einschließlich der Spikezeiten stimmten beim vollständigen
zweiten Durchlauf überein. Höchstens zwei parallele Prozesse mit
je 1.600 MiB Adressraum, maximal beobachtete 860.156 KiB RSS in der
Erstserie. Im technischen Vorlauf fehlte der archivierten Prüffunktion
die erwartete Zellzahl im Auftragsobjekt. Der Adapter übergibt seitdem
die tatsächlich gemessene feste Größe. Das Laborverzeichnis
`DebianEntwicklung/Sensor-transfer-01` trennt diesen ersten Anker
von `final` und `replay`. Keine Änderung des Reizplans oder der
Gates, keine fehlenden Starts in der endgültigen Reihe.

Die beiden komprimierten Archive unter [results](results) enthalten
Manifeste, Aufträge, Kosten und alle Spikes in Mikrosekunden relativ
zum Takt. Die Git-Stände bezeichnen die Ausgangsstände. Die neu
hinzugefügten Quellen sind über SHA-256 erfasst. `blocks.csv` enthält
die Messungen je Sitzung und Reizart, `pairs.csv.gz` die einzelnen
Zuordnungen und `summary.csv` die nach Pilot und Replikation getrennten
Summen. Nach dem Aufruf mit `--full` können daraus in einem eigenen
Ordner erneut Tabellen und Zusatzrechnung erzeugt werden. Die Variable
`lauf` bezeichnet den vom Skript ausgegebenen Replay-Ordner.

```bash
python3 -m sensor_transfer.metrics --collect "$lauf" --folder "$lauf/tabellen"
python3 -m sensor_transfer.charge --save --folder "$lauf/tabellen"
```
