# Wenn der motorische Vorimpuls das Umlernen ermöglicht

In der Vorserie löst das Modell die umgekehrte Positionsregel in
**69 von 72 Fällen**. Die beiden Änderungen wirken gemeinsam.
Nur die zusätzliche Hemmung erreicht keinen vollständigen Fall.
Nur die stärkere Demonstration erreicht ebenfalls keinen. Die
Fähigkeit, anschließend zur ursprünglichen Bedeutung zurückzukehren,
bleibt in allen 72 Fällen erhalten.

[Lokaler Versuch](continuous.md) · [Vorherige Schwierigkeit](switches.md) ·
[Versuchsbedingungen](reversal.py) · [Messungen](results/visual-reversal.json.gz) ·
[Auswertung](results/visual-reversal-estimates.json.gz) ·
[Vorabfestlegung für die nächste Prüfung](REVERSAL_PLAN.md) ·
[Ergebnisse auf 24 weiteren Starts](reversal.md)

## Eingriff während der Übung

Der [Schaltung](../examples/sensory_organization/timed_visual/regulator.rs)
genügt der bereits vorhandene Vorimpuls der Motorik. Während jeder
Übung erhalten alle 32 Motorzellen denselben Vorimpuls. Ihre
gemeinsame hemmende Zielzelle erreicht jetzt über 32 zusätzliche
Kontakte beide Seiten der Auswahl bei 7.401 µs. Die Stärke beträgt
0,44. Gleichzeitig steigt die gemeinsame Stärke der Eingänge von
den Demonstrationszellen von 0,58 auf 0,92. Die 32 neuen Kontakte
sind fest. Die Zuordnung der visuellen Frage zur Position bleibt
über die örtliche Paarplastizität veränderbar. In den Prüfungen
fehlen Vorimpuls und Demonstration.

Die Schaltung wurde auf Start 30690 vorbereitet. Dort wurde die
Aktivität bei acht Paaren von Parameterwerten beobachtet. Dann
folgten 27 Bedingungen auf vier weiteren Starts 30691 bis 30694.
Gemessen wird nach zwei Blöcken mit bisheriger Bedeutung und vier
mit vertauschter Bedeutung. Jeder Block enthält 48 Übungen.
Jeder der 72 Fälle verlangt 24 korrekte Bewegungen und
Ruheentscheidungen in den drei weiteren Ansichten.

| Bedingung | Neue Regel / 72 | Inneres Muster zur neuen Regel / 72 | Spikes bei Demonstration / 18.432 | Spikes ohne Demonstration / 18.432 |
|---|---:|---:|---:|---:|
| Unverändert | 0 | 0 | 18.432 | 12.169 |
| Nur Hemmung | 0 | 0 | 0 | 0 |
| Nur stärkere Demonstration | 0 | 0 | 18.432 | 12.496 |
| Beides | **69** | **63** | 18.432 | 0 |
| Beides, Hemmung 1 µs früher | 69 | 63 | 18.432 | 0 |
| Beides, Hemmung 1 µs später | 0 | 0 | 18.432 | 12.496 |
| Beides, Begrenzung nach zwölf Übungen | 69 | 63 | 18.432 | 0 |
| Beides, ohne Begrenzung | 0 | 0 | 11.237 | 511 |

Die Spikezahlen betreffen jeweils die 16 Auswahlzellen des gezeigten
Zeichens bei 7.401 µs während der Übung. Für jede Bedeutung gibt
es 24 Übungen mit und 24 ohne Demonstration pro Block. Ohne lokale
Begrenzung entstehen zusätzlich 30.827 Spikes der Auswahlzellen
zu anderen Zeiten. Die Zählung der beiden rechten Spalten allein
würde das verdecken.

Die vollständigen Übungs- und Prüfspuren sowie die Endgewichte
stimmen in allen acht Kombinationen aus Start und Bedeutung bei
1 µs verspäteter und bei unwirksamer Hemmung überein. Das gilt
auch für die rechtzeitige und die 1 µs frühere Variante. Geringe
Zeitverschiebungen außerhalb dieser beiden Punkte müssen gesondert
getestet werden.

## Verlauf in beiden Richtungen

| Zahl neuer Blöcke | Erste Umkehr / 72 | Rückkehr nach vier Umkehrblöcken / 72 |
|---|---:|---:|
| 1 | 0 | 0 |
| 2 | 18 | 42 |
| 3 | 58 | 60 |
| 4 | 69 | 72 |

Nach vier Umkehrblöcken gelingt die neue interne Weitergabe von
h, r und y in allen 36 Fällen. Die Rückkehr gelingt auch für diese
Muster. Die Bewegung bei zwei geübten Zeichen kann bereits korrekt
sein, obwohl im Detail Elektroden fehlen oder hinzukommen. Nach
der Rückkehr sind 66 der 72 inneren Musterfolgen exakt. Bei zehn
gleichen Blöcken sind es 72. Mit einer Vertauschung der
Bewegungsziele gelingt die neue Motorzuordnung nach vier
Wechselblöcken in 60 Fällen und die alte nach vier weiteren in 63.
Die innere Auswahl stimmt in beiden Fällen vollständig.

Diese Angaben betreffen wenige Netze und denselben kleinen
Bildbestand. Die Differenz von 42 zu 18 im zweiten Block liefert
für sich noch keinen Nachweis eines schnelleren Wiederlernens.
Die Ausgangszustände, Zielregeln und Übungsfolgen unterscheiden sich.

## Nachrechnung

Die [zweite Rechnung](audit_reversal.py) prüft 25.291.764
protokollierte Impulse, 34.332.688 Gewichtsänderungen durch
zeitliche Paarung und 60.096 lokale Begrenzungsschritte.
Die 216 Simulationen lassen sich im Ordner `research` mit NumPy
prüfen.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/visual-reversal
python3 -B -m sensory_model.reversal "$p.json.gz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_reversal "$p.json.gz" "$p-estimates.json.gz"
python3 -B -m sensory_model.practice_counts "$p.json.gz" former guard support both after
~~~

Für eine eigene Aufnahme mit dem [verwendeten nativen Stand][native]
ein neues Verzeichnis wählen.

~~~sh
d=$(mktemp -d)
python3 -B -m sensory_model.reversal "$d/data.json.gz" --estimates "$d/totals.json.gz" \
    --binary target/release/examples/sensory_organization --folder "$d/cases" --jobs 3
~~~

[native]: https://github.com/SirGator/NERVA_Modell/tree/c4e626d8a8329302f1b15b7ad7c27672c7bbffb6/research/examples/sensory_organization
