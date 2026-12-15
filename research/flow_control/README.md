# LR-0084 · Wie viel Aktivität darf eine Quelle verteilen?

**Ein lokales Ausgangsbudget erhielt in zwei Serien 94 und 92 von je 96
Ketten mit drei Übergängen.** Dieselben dicht verbundenen Graphen
ohne Budget erreichten 4 und 0. Das Ergebnis gilt für vier gemeinsam
gelernte Ketten mit vier gemeinsamen Zellen pro 16er-Reiz. Bei acht
gemeinsamen Zellen blieben nur 24 und 22 Ketten stabil.

[Vorabplan](PLAN.md) · [Rust](../examples/flow_control.rs) ·
[Auswahl](results/calibration/ranking.csv) · [Ergebnisse](results/summary.csv) ·
[Intervalle](results/effects.csv) · [Kriterien](results/gates.json)

## Was die Regel sieht

Ein Neuron hat ein eigenes Limit B in Gewichtseinheiten. Seine ausgehenden
Kontakte konkurrieren um diesen Betrag, unabhängig von Reizidentität,
Vorzeichen oder Lage des Empfängers. Sei A die aktuelle Summe der Beträge
und R die Summe geschützter Anteile r. Nur bei A > B reduziert der
[Rust-Kern](https://github.com/SirGator/NERVA/blob/6080dca17177925178b4e64656757a212420207e/src/framework/budget.rs)
jeden Betrag w auf r + (w − r) (B − R) / (A − R).
Die Begrenzung ist eine einzelne Operation. Zwischen zwei Eingriffen
kann STDP die Summe erneut erhöhen. Bereits ausgelöste Ereignisse behalten
ihre Amplitude. Der Ausgangsgrad ist je Zelle verschieden, der Eingangsgrad
beträgt 128. Der Eingangsvergleich verwendet dieselbe Rechnung je Empfänger.
Auch plastisch markierte hemmende Kanten können dabei schwächer werden.
Keine Regel liest die Auswertung oder kennt interne Regionsnamen.

Alle 12 Referenzläufe ohne Eingriff ergaben die alten Eingabe- und
Ausgabeprüfsummen von [DenseTransfer](../dense_transfer/README.md).
Die Kalibrierung bestand aus 27 Bedingungen mit je drei Netzen und zwei
Belegungen. Ein Ausgangslimit von nur einmal der anfänglichen Summe
erhielt 0/24 Ketten. Bei zweimal waren es 15/24 ohne Reserve und 0/24
mit Reserve bis zur Anfangsstärke. Gewählt wurden vor Öffnen der
Bestätigung für Ausgang und Kombination jeweils Faktor 3 und für den
Eingang 1,5, jeweils ohne Reserve. Der SHA-256 der
[Auswahl](results/calibration/selection.json) ist
`7f76aafd5842c7338beeecea6150a8766f7895e6b7f799e747fc4333719f4a9c`.
Die Kalibrierung fand ihr bestes Ausgangsergebnis am Rand des Rasters.
Ein optimaler Faktor bleibt unbekannt.

## Paarweiser Erwerb und Erhalt

Pro Serie sechs unabhängige Graphen mal vier Belegungen, mit vier
Alternativen im selben Gewebe. Die 96 Antworten sind abhängig.
256 stationäre Zellen, 32 768 Kontakte, Anfangsbetrag 2,08/128,
1,5 ms Leitung, 2 ms zwischen den gepaarten Reizen. Nacheinander 16
Darbietungen jeder Zuordnung pro Block. Die vollständige Kette wurde
nie eingegeben. 206 fortlaufende Fenster von je 32 ms ergeben 6,592 s
einschließlich 256 ms Schlussruhe. Prüfungen auf eingefrorenen Kopien.

`strict_prior` verlangt das Fehlen aller drei Zuordnungen zu Beginn und
jeweils unmittelbar vor ihrem Erwerb. Alle schon gelernten Einzelbindungen
und jedes erreichte Präfix müssen beim jeweiligen Test mit 16 und 12
Hinweisimpulsen stimmen, auch nach der Schlussruhe. Vier eigene Zellen
und strikter Vorsprung vor jedem Konkurrenten sind nötig. Die gemeinsame
Komponente bleibt im Gewebe aktiv. Nur der Beobachter wertet exklusive
Stellen aus. Schweigen und Gleichstand scheitern.

| Bedingung, jeweils 4/16 gemeinsam sofern nicht angegeben | Serie 1 von 96 | Serie 2 von 96 |
|---|---:|---:|
| Unbegrenzt | 4 | 0 |
| Ausgang alle 192 ms, primär | 94 | 92 |
| Eingang alle 192 ms | 79 | 82 |
| Erst Ausgang, dann Eingang | 95 | 93 |
| Ausgang alle 32 ms | 96 | 92 |
| Ausgang alle 704 ms | 90 | 77 |
| Gewichte fest | 0 | 0 |
| Durchmischte Paare | 0 | 0 |
| Kurzzeitdepression allein | 7 | 2 |
| Frühere 64er-Referenz, Anfangsgewicht 0,065 | 23 | 17 |
| 0/16 gemeinsam, unbegrenzt und Ausgang jeweils | 96 | 96 |
| 8/16 gemeinsam, unbegrenzt | 0 | 0 |
| 8/16 gemeinsam, Ausgang | 24 | 22 |

Der primäre Vorteil gegenüber dem unbegrenzten Arm betrug **93,75 und
95,83 Prozentpunkte**. Gekreuzte gepaarte 95-%-Bootstrapintervalle über
Graph und Belegung waren [75,00 bis 100] und [87,50 bis 100]. Bei wenigen
Ausgangseinheiten können diese Intervalle sehr grob sein. Die kombinierte
Regel gewann je einen Fall gegenüber dem reinen Ausgang. Beide Intervalle
dieses sekundären Unterschieds schließen null ein.

## Was geht unterwegs verloren?

Unbegrenzt gelangen nach Ruhe bereits 286 und 288 von 288 einzelnen
Übergängen. Das Budget erhielt jeweils 288. Der Vorteil entstand
überwiegend bei der Weiterleitung. Beim vollen Hinweis rekrutierte die
erste Antwort mit Budget in beiden Serien in **keinem** der 96 Fälle
mindestens vier exklusive Zellen einer falschen Alternative. Ohne Budget
waren es 78 und 88. Auf der letzten Stufe sank diese Mitaktivierung
von 93 auf 6 und von 96 auf 0. Die Zahl aktiver richtiger Zielzellen
sank dabei ebenfalls leicht. Siehe [Stufen](results/steps.csv).

Bei Blockade der Ausgänge der zwölf richtigen privaten Y-Zellen auf
der Prüfkopie blieben 0 und 0 vollständige Ketten beim vollen Hinweis.
Bei Blockade der zwölf Zellen eines anderen Y waren es 95 und 96.
Die erste Antwort blieb jeweils identisch. Dies stützt eine Vermittlung
über Y. Anzahl der Quellen, aber weder Polarität noch Gewichtsmasse der
entfernten Kanten, waren bei dieser Sperre festgelegt. Eine ausschließliche
Übertragung längs einer einzigen Bahn folgt daraus nicht.

## Warum konkurrierende Quellen wichtig sind

Im unbegrenzten Modell wird die gemessene Y-Welle nach Ruhe auf einer
Kopie einzeln stimuliert. Von 96 solcher Wellen führten nur 34 und 24 zum
richtigen Z. Wurden allein die tatsächlich aktiven vorgesehenen Y-Zellen
stimuliert, waren es 96 und 96. Eine reine Verminderung der Reizmenge ist
damit noch als Erklärung möglich.

Deshalb ersetzten wir die zusätzlichen Zellen je achtmal. Wir glichen
ihre Zahl exakt sowie Grad- und Gewichtssumme je Polarität auf ±5 % ab.
Dabei blieben die Ziele der Verbindungen frei. Serie 1 ergab 652 richtige Z
unter 768 Ziehungen. Serie 2 ergab 649 unter 764, bei vier fehlenden
Ziehungen in drei Fällen. Pro Hinweis zuerst über gültige Ziehungen
gemittelt stieg der Erfolg gegenüber der gemessenen Welle um 49,48 und
59,86 Punkte. Bei Nullwertung aller fehlenden Ziehungen blieben 49,48
[34,51 bis 63,67] und 59,51 [43,49 bis 74,22] Punkte.
[Diagnosedaten](results/matching/summary.csv) · [Effekte](results/matching/effects.csv)

Die Zielverteilung der konkurrierenden Verbindungen ist damit ein
plausibler weiterer Faktor. Auch die räumliche Lage und der Zustand der
Ersatzzellen können beitragen. Das Angleichen betrifft diese Wiedergabe,
keine Gleichhaltung der gesamten Aktivität von Budget- und Referenzarm.

## Zeit und größere Tiefe

[Plan](TRANSFER.md) · [Daten](results/transfer/summary.csv) ·
[Kontraste](results/transfer/effects.csv) · [Kriterien](results/transfer/gates.json)

Je Serie vier neue Graphen mal drei Belegungen, jetzt zwei Alternativen
pro Sitzung, vier gemeinsame und zwölf eigene Zellen pro Reiz. Die neun
Reizstufen belegen 252 der 256 Zellen. Acht paarweise Erwerbsphasen und
960 ms Schlussruhe ergeben 10,176 s. Für eine Tiefe d müssen alle
Einzelbindungen bis d erhalten bleiben, jedes Präfix bei erstmaligem
Erreichen stimmen und das Präfix bis d auch in allen weiteren Prüfungen
gelingen. Primär ±700 µs um den erwarteten Zeitpunkt, zusätzlich exakte
Zeitpunkte. Alle 288 Sitzungen wurden erneut ausgeführt.

| Bedingung | Tiefe 4 von je 24 | Tiefe 8 von je 24 |
|---|---:|---:|
| Synchron, unbegrenzt | 2 und 2 | 0 und 0 |
| Synchron, Ausgangsbudget | 12 und 13 | 0 und 0 |
| ±150 µs je Impuls nur beim Erwerb | 23 und 20 | 14 und 14 |
| ±150 µs nur beim Abruf | 12 und 14 | 0 und 0 |
| Beide Zeitstreuungen mit Ausgangsbudget | 23 und 18 | 14 und 12 |
| Beide Zeitstreuungen ohne Budget | 19 und 20 | 3 und 6 |
| Zwischen den Blöcken ersten Hinweis wiederholen | 0 und 0 | 0 und 0 |
| Stattdessen gleich viele zufällige Impulse | 12 und 15 | 1 und 0 |

Synchron erfüllten die Tiefen drei und vier alle Vergleichskriterien
in beiden Serien. Bei Tiefe zwei ist die unbegrenzte Kontrolle stärker
als bei vier, die geforderte Überlegenheit fällt in Serie 2 aus.
Das Kriterium ist kein monotoner Kapazitätswert. Beim gestreuten Erwerb
und Abruf erreicht die untere Grenze des Zusatznutzens des Budgets für
Tiefe acht in Serie 2 genau null. Die [Folgeprüfung](JITTER.md) wurde
deshalb auf den beobachteten Unterschied beim Erwerb ausgerichtet.

## Unabhängige Prüfung der Zeitstreuung

[Vorabplan](JITTER.md) · [Daten](results/jitter/summary.csv) ·
[Effekte](results/jitter/effects.csv) · [Kriterien](results/jitter/gates.json)

Sechs neue Graphen mal vier Belegungen und zwei Ketten je Sitzung.
Alle 288 Sitzungen wurden unabhängig nachgerechnet. Die exakten und
die zeitlich breiteren Zellmasken stimmten bei allen 69 120 aktiven
Prüfungen überein. Leere Prüfungen blieben stumm. Diese Auswertung
verwendet unveränderte Leitung und synchronen Abruf.

| Erwerb bei Tiefe acht | Serie 1 von 48 | Serie 2 von 48 |
|---|---:|---:|
| Synchron, mit Budget | 0 | 1 |
| Jede Reizgruppe als Ganzes verschoben | 0 | 1 |
| Impulse einzeln gestreut, mit Budget | 17 | 21 |
| Impulse einzeln gestreut, ohne Budget | 5 | 4 |
| Impulse einzeln gestreut, Paarungen durchmischt | 0 | 0 |
| Impulse einzeln gestreut, Gewichte fest | 0 | 0 |

**Das primäre Kriterium wurde verfehlt.** Beide Serien blieben unter
24 Fällen. Die gepaarten Vorteile gegenüber synchronem Lernen und der
gemeinsamen Verschiebung waren jeweils 35,42 [16,67 bis 56,25] und
41,67 [18,75 bis 66,67] Prozentpunkte. Gegenüber dem gleich gestreuten
Arm ohne Budget betrugen sie 25,00 [6,25 bis 47,92] und 35,42
[14,58 bis 54,17] Punkte. Beide engeren Vergleichskriterien wurden
erfüllt. Mit gezielter Unterbrechung blieben 0 und 0 ganze Ketten bei
vollem Hinweis erhalten, mit fremder Unterbrechung 18 und 27. Die
erste Welle blieb in allen Fällen unverändert.

Die Streuung verändert zeitliche Koinzidenzen und möglicherweise die
Zahl der wirksamen STDP-Paare. Das konkrete vermittelnde Geschehen
müsste man an den eintreffenden Impulsen und den Gewichtsänderungen
prüfen. Die kontrollierte zeitliche Variation kam aus dem Reizplan.
Die Zellen haben keine Zeitstrategie selbst gewählt.

## Reaktivierung ohne sensorische Hinweise

[Plan](REST.md) · [Lokale Spur](../examples/trace_reentry.rs) ·
[Ergebnisse](results/rest/summary.csv)

Eine schnelle und eine langsame lokale Spur trieben Zellen in je 42
Ruhefenstern pro Serie an. Beide erzeugten **keine einzige vollständige
Folge**. Schon die erste Stufe blieb ohne eindeutige Identität. Die
langsame Spur erzeugte 1773 und 1595 Entladungen sowie 21 274 und 16 604
Gewichtsänderungen. Mit denselben Antriebszeiten an permutierten
Zelladressen erschien zufällig je eine ganze Folge. In allen Armen
gelangen nach Ruhe 24 und 23 von 24 Ketten. Deutlich mehr Aktivität blieb
also ohne messbaren Gedächtnisvorteil bei hohem Ausgangserfolg.
Die Ruhephase enthält einen vom Host nach lokaler Aktivität erzeugten
Zusatzantrieb. Spontane Reaktivierung ohne Antrieb bleibt offen.

## Reproduktion

Im Verzeichnis `NERVA_Modell/research` mit Python, NumPy und den lokal
verfügbaren Cargo-Abhängigkeiten des Projekts ausführen.

```bash
PYTHON=python3 WORKERS=6 bash flow_control/verify.sh
PYTHON=python3 WORKERS=6 bash flow_control/verify_transfer.sh
```

Ein optionales Argument je Skript bestimmt ein neues Arbeitsverzeichnis
für vollständige native Antworten. Die Skripte vergleichen Tabellen,
Entscheidungen und Hashes. Laufzeiten, Prozessspeicher, lokale Buildstände
und Versionsangaben sind separat protokolliert. Die Initialisierung,
Pulspläne, Prüfsummen und Zellmasken bleiben in den Teilverzeichnissen
unter `results` nachvollziehbar. `manifest.json.gz` nennt die damaligen
Ausgangscommits und Quellhashes. Messungen während der Entwicklung gingen
der Veröffentlichung voraus. Spätere Änderungen betrafen unter anderem
die Auswertungen gültiger Ziehungen, weitere Versuchsarme und die Berichte.
Für den Nachbau diesen veröffentlichten Stand einschließlich des
Budgetkerns verwenden. Alle 1530 Sitzungen einschließlich
der diagnostischen Wiederholungen liefen auf der CPU. Die größte
Prozessspitze im Messsatz lag bei 121 112 KiB. Für jeden Lauf stehen
CPU-Zeit, reale Laufzeit und Prozessspitze in den Ressourcentabellen.
Die Zeilen in den getrennten Studien sind keine unabhängigen
Wiederholungen eines einzigen Versuchs. Keine
Kosten- oder Erfolgszahl floss an das neuronale Gewebe zurück.
