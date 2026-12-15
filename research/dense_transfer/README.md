# LR-0081 · Trägt der Vorteil zusätzlicher Kontakte bei gemeinsamen Eingängen?

## Vergleich

Das [Screening](../density_links/PLAN.md) motivierte eine getrennte
[Festlegung](PLAN.md) mit neuen Netzstarts und Belegungen. Je Serie
wurden drei Graphen mit zwei Reizbelegungen gekreuzt. Vier Fälle teilen
eine Sitzung. Je Vergleich umfasst jede Serie 24 Fälle in sechs
Sitzungen. Die 95-%-Intervalle aus 4000 gekreuzten
Bootstrapziehungen sind beschreibend. Zwei Belegungen reichen für eine
präzise Schätzung der Streuung über neue Reizfamilien kaum aus.

Die 256 Zellen und ihre Polaritäten bleiben je Netzstart gleich. Jede
Zelle erhält 64 oder 128 verschiedene Eingänge. Alle 64 Quellen bleiben
in der größeren Variante erhalten. Die Ausgangsgewichte sind 0,065
bei 64 Kontakten in der Referenz, 0,0325 bei 64 im zweiten Vergleich
und 0,01625 bei 128 im Kandidaten. Die letzten beiden beginnen bei
gleicher absoluter Gewichtssumme 2,08 je Zelle. Die lokale Paarregel
arbeitet unverändert mit absoluten Gewichtsschritten. Nach dem Beginn
können Gewichtssummen, Aktivität und Rechenaufwand auseinanderlaufen.

In jeder Stufe von X bis W teilen die vier Alternativen gleich viele
Orte. Jeder Hinweis enthält 16 direkt stimulierte Zellen einschließlich
gemeinsamer Orte. Die Ausfallprobe lässt die ersten vier exklusiven
Zellen weg. Ausschließlich die **exklusiven Zieladressen** tragen zur
Messung bei. Das externe Urteil verlangt bei 2,5, 4 und 5,5 ms jeweils
mindestens vier aktive exklusive Zellen und ein eindeutiges Maximum.
Bei acht gemeinsamen Orten entspricht das bereits der Hälfte der
acht exklusiven Zielzellen. Der Ausfall betrifft dann auch die Hälfte
der exklusiven Eingangsorte. Der Vergleich über die Überlappungsstufen
ändert somit gleichzeitig die verfügbare Evidenz und die relative
Schwierigkeit des festen Kriteriums.

Der strenge Erfolg `strict_prior` aus LR-0080 verlangt bei beiden
Hinweisen jede Direktantwort anfangs und unmittelbar vor ihrem Erwerb
abwesend. Nach Erwerb müssen alle bisherigen Direktantworten und die
jeweils ganze Kette bis einschließlich der Ruheprüfung bestehen. Nur
Zweierfolgen werden gezeigt. Die Reizbezeichnungen und Zähler bleiben
außerhalb des Rust-Experiments.

## Ergebnis

**Der Vorteil von 128 Kontakten bleibt auf die disjunkten Reize
beschränkt.** Bei vier gemeinsamen Orten bleiben die drei direkten
Zuordnungen im dichten Gewebe einzeln fast immer abrufbar. Die
Weitergabe nach einem einzigen X-Hinweis endet bereits nach wenigen
Stufen in stark überlappender Aktivität.

Strenge Erfolge pro 24 Fälle, jeweils Serie 1 und Serie 2.

| Gemeinsame Orte pro Stufe | 64 Referenz | 64 angeglichen | 128 angeglichen | 128 eingefroren | 128 durchmischt |
|---|---:|---:|---:|---:|---:|
| 0 | 16 / 17 | 9 / 7 | 24 / 24 | offen | offen |
| 4 | 8 / 6 | 6 / 4 | 0 / 0 | 0 / 0 | 0 / 0 |
| 8 | 0 / 0 | 1 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |

Die disjunkte Reihe zeigt für den 128er-Arm gegenüber der 64er-Referenz
einen Vorteil von 33,3 und 29,2 Prozentpunkten. Die 95-%-Intervalle
reichen von 25,0 bis 58,3 und von 8,3 bis 41,7 Punkten. Bei vier
gemeinsamen Orten beträgt dieselbe Differenz −33,3 und −25,0 Punkte
(−66,7 bis 0 und −50,0 bis 0). Gegenüber 64 Kontakten mit angeglichener
Gewichtssumme beträgt sie −25,0 und −16,7 Punkte (−50,0 bis 0 und
−25,0 bis 0). Beide Serien verfehlen die primären Kriterien. Die
beobachteten Nullwerte schließen kleine Erfolgswahrscheinlichkeiten
außerhalb dieser wenigen Starts nicht aus.

### Wo die Trennung verloren geht

128 Kontakte, vier gemeinsame Orte, Vollreiz nach Ruhe. In den
Einzelproben wird jedes Ausgangsmuster separat direkt angeregt. Beim
gemeinsamen Kettentest wird nur X angeregt. Gezählt wird die richtige
Wahl an der betreffenden Stufe, unabhängig von Fehlern davor.

| Messung | Serie 1 | Serie 2 |
|---|---:|---:|
| X→Y einzeln und Y aus der Kette | 24/24 | 24/24 |
| Y→Z einzeln | 24/24 | 24/24 |
| Z aus der Kette | 7/24 | 1/24 |
| Z→W einzeln | 24/24 | 23/24 |
| W aus der Kette | 0/24 | 0/24 |

Damit stehen 143/144 einzelne direkte Treffer null vollständigen
Endketten in 48 Fällen gegenüber. Die direkten Treffer sind wiederholte
Messungen an denselben Graphen. Beim Kettentest feuern in W über die
24 Fälle zusammen 286/288 und 288/288 exklusive Zielzellen. Gleichzeitig
erreicht die jeweils stärkste Konkurrenzgruppe 288/288 in beiden Reihen.
In 15 bzw. 22 Fällen feuern alle 48 privaten W-Zellen im selben
Zeitpunkt. Keine der drei Stufen bleibt in einer dieser 48 Vollproben
vollständig stumm. Diese Fehlermessung betrifft die Auswahl unter den
Alternativen. Sie lässt die genaue neuronale Ursache offen.

### Eingriff und Ressourcen

Die Sperren auf Diagnosekopien unterbrechen die Ausgänge der passenden
privaten Y-Zellen oder der gleich vielen privaten Y-Zellen der nächsten
Gruppe. Die gemeinsame Aktivität bleibt für die Übertragung verfügbar.
Bei disjunkten Gruppen sinkt die volle Endkette im 128er-Arm gegenüber
der Scheinsperre zweimal von 24 auf null. Bei vier gemeinsamen Orten
sind beide Endzähler bereits null. Damit ist der Verlust durch die
gezielte Sperre über diese Zielgröße nicht identifizierbar. Die
erste Antwortmaske bleibt in beiden Varianten immer gleich.
Ausgangszahl, Polarität und Gewichtsmasse gleichen sich in Summe über
alle vier Fälle aus. Die Quellaktivität unterscheidet sich bei vier
gemeinsamen Orten mit 284 gegenüber 153 und 283 gegenüber 139 Spikes
in gezielter bzw. Scheinsperre.

Die anfänglich gleiche Gewichtssumme von 3194,88 über sechs Sitzungen
pro Serie steigt bei vier gemeinsamen Orten auf 7651,27 und 7618,72
mit 128 Kontakten, gegenüber 4956,98 und 4979,85 mit 64 angeglichenen
Kontakten. Die Zahl der Ankünfte in Lern- und Ruhefenstern liegt bei
5 212 369 und 5 165 841 gegenüber 2 411 376 und 2 401 332. Ein
Folgeversuch sollte bei gleicher Anfangssumme auch die absolute
Paaränderung vorab nach der Kontaktzahl skalieren und die Varianten
bei gleichem Kontaktgraph vergleichen. Damit ließe sich prüfen, ob
die spätere Zunahme konkurrierender Aktivität auf die größere Zahl
gleich großer lokaler Lernschritte anspricht. Die Gruppenwahl darf
weiterhin nur in der äußeren Auswertung vorkommen.

### Warum reicht die einzelne Zuordnung noch nicht aus?

Bei 47 von 48 Pfaden mit vier gemeinsamen Stellen und 128 Kontakten
stimmten alle drei separat geprüften direkten Antworten nach Ruhe.
Keine dieser Ketten gelang aus X. Der [explorative Eingriff](REENTRY.md)
legte die tatsächlich gemessene Zwischenwelle auf getrennten Kopien
erneut an. Die nächste Reaktion war in 7/48 Fällen korrekt. Mit
gleichen Anzahlen zufällig ersetzter erregender und hemmender
Zusatzquellen waren es 37/48. Nur mit den tatsächlich aktiven
vorgesehenen Zellen waren es 48/48. Diese Auswahl ist ausschließlich
eine Manipulation der Diagnosekopie. Der Organismus kennt die Gruppen
und ihre vorgesehenen Nachfolger nicht.

## Reproduktion

Alle 156 Sitzungen liefen ohne Abbruch oder fehlende Intervention.
Die [Daten](results) enthalten 624 Fälle, 32 136 Trainings- und
Ruhefenster, 20 748 Proben und 3744 Messungen einzelner Stufen.
Der [separate Nachzähler](audit.py) rekonstruiert alle 624 strengen
Ergebnisse aus den archivierten Aktivitätsmasken. Auch bei Konkurrenz
aller 16 exklusiven Gruppen ist keine strenge Entscheidung verschieden.
Die Sitzungsprozesse benötigten summiert 424,24 CPU-Sekunden. Die
höchste Speicherspitze eines Einzelprozesses lag bei 47 456 KiB.

Die Messung verwendete das vorhandene Programm
`target/release/examples/density_links` mit SHA-256
`c1ae146740cc471b9b21e3a95d36be9d48f53d2b34e2d7833e141a26f3ebb1e7`.
Die Quelldigests im Manifest dokumentieren den Arbeitsbaum beim Start.
Der Rust-Quelltext enthält bereits einen weiteren optionalen Aufruf für
einen anderen Versuch. Die Messung selbst erfolgte ohne Neubau.
Nach Neubau mit der erweiterten Fassung wurden sämtliche 156
Sitzungen erneut ausgeführt. Die Prüfsummen der kanonischen Eingaben
und Ausgaben und alle deterministischen Tabellen stimmten überein.

Aus `NERVA_Modell/research` mit lokalem Cargo-Cache, Python und NumPy.
Der erste Befehl überprüft ausschließlich die vorhandenen Masken.
Der zweite baut das Beispiel und führt die gesamte Matrix erneut aus.
Ein optionaler neuer Zielordner als Argument zu `verify.sh` behält die
Rohdaten.

```bash
python3 -m dense_transfer.audit
PYTHON=python3 WORKERS=4 bash dense_transfer/verify.sh
```

[Zähler](results/summary.csv), [Kontraste](results/effects.csv),
[Stufen](results/steps.csv), [Sperren](results/interventions.csv)
und [Kriterien](results/gates.json) stehen separat bereit. Die
komprimierten Tabellen enthalten Netz-, Reiz- und Fallnamen,
Mikrosekunden, rohe Zähler, Masken in Hexadezimalform und Ressourcen
je Sitzung. Im Laufprotokoll zählen `targets`, `eligible` und
`potential` ausschließlich private anatomische Paarpfade. Die
aufsummierte positive Endstärke ab eins ist eine vereinfachte
anatomische Diagnose, die Hemmung und zeitliche Dynamik auslässt.
