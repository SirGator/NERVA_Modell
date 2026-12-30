# Dieselbe Bildfolge, drei gelernte Entscheidungen

Das [lokal speicherbare Modell](continuous.md) beherrscht bei
**420 von 432 Fällen** den ganzen Wechsel. Es wählt zuerst die
ursprünglich geübte Position, dann die entgegengesetzte und nach
weiterem Training wieder die ursprüngliche. In 405 Fällen ist
zusätzlich das intern weitergeleitete Bildmuster in allen drei
Phasen exakt. Die Bedeutung der Fragebilder steckt allein in
der zeitlichen Zuordnung der Demonstrationen während der Übung.

[Vorab veröffentlichter Plan][plan] · [Vorserie](reversal_pilot.md) ·
[Versuchsablauf](reversal_confirmation.py) · [Messungen](results/visual-turn.json.gz) ·
[Auswertung](results/visual-turn-estimates.json.gz)

![Aktivierung mit und ohne Demonstration und Erfolg der umgekehrten Zuordnung](../sensory_organization/figures/reversal.svg)

## Dieselben Fälle über alle drei Phasen

24 bisher ungenutzte Starts von 30740 bis 30763 üben je zwei
gegenläufige Bedeutungen der Fragebilder. Wir verwenden die
ruhenden Elektroden der bisherigen Aufnahmen. Der Bildbestand
ist derselbe wie in der Vorserie. Jedes Netz sieht beim Üben
nur einzelne Zeichen und bei der Prüfung auch Zeichenpaare.

Ein Block enthält 48 Übungen. Die folgenden Stände stammen aus
getrennten Läufen. Alle Impulse der gemeinsamen Übungsabschnitte
stimmen überein. Jeder Fall umfasst je ein Zeichenpaar in einer
ungeübten Ansicht mit 24 geforderten Bewegungen und Ruheentscheidungen.

| Stand | Richtige Bewegung und Ruhe / 432 | Innen exakt / 432 | h, r und y innen exakt / 216 |
|---|---:|---:|---:|
| Nach 96 Übungen | 429 | 432 | 216 |
| Nach weiteren 192 Übungen mit Gegenregel | 420 | 405 | 213 |
| Nach weiteren 192 Übungen mit erster Regel | 423 | 426 | 213 |

Bei neun anfangs richtigen Fällen scheitern sowohl die Umkehr
als auch die anschließende Rückkehr. Drei Fälle gelingen erst
am Ende. Alle 420 erfolgreichen Umkehrungen gehören zur Gruppe,
die beide anderen Prüfungen besteht. Die innere Auswahl folgt
der Gegenregel in 405 Fällen bis zum letzten Elektrodenimpuls.
Bei 21 der übrigen 27 Fälle stimmt das innere Muster am Ende
wieder. Für h, r und y wurde keine Bewegung geübt.

## Warum der Zeitpunkt der Hemmung zählt

Wir erhöhen die gemeinsame Stärke der Demonstration an den
Auswahlzellen von 0,58 auf 0,92 und führen 32 Kontakte einer
bereits vorhandenen hemmenden Zelle mit Stärke 0,44 zu beiden
Seiten der Auswahl. Alle 32 Motorzellen erhalten vor der Übung
denselben Vorimpuls. In den Prüfungen entfallen sowohl Vorimpuls
als auch Demonstration. Das Netz verwendet 675 Zellen und 20.192
Kontakte. Die äußeren Signale nennen weder das Zielbild noch die
auszuwählende Seite.

| Änderung während der Übung | Gegenregel / 432 | Aktivierungen mit Demonstration | Aktivierungen ohne Demonstration |
|---|---:|---:|---:|
| Beide aus | 0 | 110.592 | 72.860 |
| Nur stärkere Demonstration | 0 | 110.592 | 75.103 |
| Nur Hemmung | 0 | 0 | 0 |
| Beides bei 7.401 µs | **420** | 110.591 | 0 |
| Hemmung 1 µs früher | 420 | 110.591 | 0 |
| Hemmung 1 µs später | 0 | 110.592 | 75.103 |
| Begrenzung alle zwölf Übungen | 417 | 110.591 | 0 |
| Ohne Gewichtsbegrenzung | 0 | 67.813 | 3.115 |

Gezählt werden die 16 Auswahlzellen der gezeigten Seite bei
7.401 µs. Pro Spalte sind 110.592 Aktivierungen möglich. Ohne
Gewichtsbegrenzung treten zusätzlich 182.858 Aktivierungen der
Auswahlzellen zu anderen Zeiten auf. Bei nur stärkerer
Demonstration kommen zur betrachteten Zeit 77.093 auf der
jeweils anderen Seite hinzu. Mit beiden Änderungen und
Begrenzung nach jeder Übung sind beide Zusatzwerte null.

Für alle 48 Kombinationen aus Start und Bedeutung gleichen sich
bei rechtzeitiger und 1 µs früherer Hemmung die vollständigen
Übungsspuren, Endgewichte und Testspuren. Dieselbe Übereinstimmung
besteht zwischen 1 µs verspäteter und wirkungsloser Hemmung.
Im Ereignismodell können gleichzeitig eintreffende Eingänge
gemeinsam die Schwellenüberschreitung verhindern. Einen bereits
ausgesandten Impuls kann die spätere Hemmung nicht zurücknehmen.
Die Messung betrifft diese fest eingestellten Laufzeiten.

## Vorab festgelegte Prüfung

Gegenüber jeder der drei Kontrollen mit nur stärkerer
Demonstration, nur Hemmung oder zu später Hemmung beträgt
der Gewinn **97,2 Prozentpunkte**. Das Intervall von 98,33 %
reicht jeweils von +93,1 bis +100 Punkten, berechnet aus
99.999 Ziehungen ganzer Starts. Alle 24 Starts liegen in
jedem Vergleich über der Grenze von 25 Punkten. Die einseitige
Binomialsumme beträgt jeweils 5,96 × 10⁻⁸. Die drei Vergleiche
erfüllen beide Kriterien des Plans.

Dieser Versuch misst den Erfolg nach einer festen Übungsdauer.
Die [Prüfung der Wiedererlernbarkeit](REACQUISITION_PLAN.md)
vergleicht die Zeitverläufe mit einem frischen Netz und zwei
Kontrollen mit Gegenübungen.

## Nachrechnung

Die [zweite Auswertung](audit_reversal_confirmation.py) prüft
480 Simulationen mit 276.960 Episoden, 54.743.295 protokollierten
Impulsen, 83.061.360 Gewichtsänderungen durch zeitliche Paarung
und 111.744 lokalen Begrenzungsschritten. In `research` mit NumPy
lassen sich die Archive prüfen und die Fallübergänge auszählen.
Bei `roundtrip` bedeutet 111 Erfolg in allen drei Phasen.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/visual-turn
python3 -B -m sensory_model.reversal_confirmation "$p.json.gz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_reversal_confirmation "$p.json.gz" "$p-estimates.json.gz"
python3 -B -m sensory_model.roundtrip "$p.json.gz"
python3 -B -m sensory_model.practice_counts "$p.json.gz" both guard support after
~~~

Die Simulation lässt sich mit dem [verwendeten Rust-Stand][native] wiederholen.

~~~sh
d=$(mktemp -d)
python3 -B -m sensory_model.reversal_confirmation "$d/data.json.gz" --estimates "$d/totals.json.gz" \
    --binary target/release/examples/sensory_organization --folder "$d/cases" --jobs 4
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/754933b5239728104e13163532d849815ee5496c/research/sensory_model/REVERSAL_PLAN.md
[native]: https://github.com/SirGator/NERVA_Modell/tree/c4e626d8a8329302f1b15b7ad7c27672c7bbffb6/research/examples/sensory_organization
