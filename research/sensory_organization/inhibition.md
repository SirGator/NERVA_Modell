# Gelernte Hemmung und motorische Rückkopplung

Kann ein Netz eine erwartete Antwort gezielt unterdrücken, wenn
seine [Antwortauslöser längst wieder erregbar sind](motor_return.md)?
In 710 von 1.536 neuen Fällen gelingt die vollständige Folge mit
lokal gelernter Hemmung. Eine feste motorische Rückkopplung schafft
708 Fälle. In dieser Aufgabe reicht also auch der einfachere Weg.

![Erfolg der einzelnen Bedingungen und Grenzen bei verschobenem Lampenreiz](figures/inhibition.svg)

## Was wurde gelernt?

Die [16 zusätzlichen Zellen][engine] lernen während acht isolierter
Lampenübungen aus der gleichzeitigen Aktivität der 32 Lampenzellen und
aus den motorischen Antworten. Sie bekommen kein eigenes Lehrsignal.
Die Ausgänge dieser Zellen hemmen jeweils eine Motorzelle. Im
Test mit lokalem Lernen ist die motorische Verbindung zu den
hemmenden Zellen unterbrochen. Nur die erlernte sensorische Projektion
kann sie aktivieren. Bei reiner Rückkopplung bleiben die sensorischen
Kontakte am Anfangswert. Hier löst die Bewegung selbst die spätere
Hemmung aus. Beides läuft im selben NERVA-Graphen mit 964 Zellen
und 19.536 Kontakten.

Die [Vorabfestlegung][plan] trennt 240 Simulationen der Vorserie von
2.048 Simulationen auf 32 weiteren Starts. Für jede Bildkombination
müssen die erste Bewegung und die vorweggenommene zweite Bewegung
stimmen. An drei Zeitpunkten (12, 14 und 16 ms) darf das Netz bei der
erwarteten Lampe die Antwort nicht wiederholen. Die andere Lampe
muss genau eine Gegenreaktion auslösen. Wir werten die Auslöser bis zum Ende
der 64 ms aus. Alle sieben Kopien müssen für **beide** Zuordnungen
der Lampen gelingen. Die Sperrzeit der Antwortauslöser beträgt
1,2 ms. Fehler der ersten Bewegung bleiben im Nenner.

| Bedingung | Frühe Folge richtig | Vollständig | Alle vier Fälle der Ansicht |
|---|---:|---:|---:|
| Lokal gelernt | 712 | 710 | 30 |
| Sensorische Eingänge fest, Motorweg getrennt | 712 | 0 | 0 |
| Hemmziele vertauscht | 712 | 0 | 0 |
| Nur motorische Rückkopplung | 712 | 708 | 30 |
| Entwickelte Bündel, lokal gelernt | 681 | 677 | 14 |
| Entwickelte Bündel, nur Rückkopplung | 681 | 671 | 12 |
| Entwicklung mit gemischten Aktivitätsfolgen | 2 | 2 | 0 |
| Gemischte Kontakte mit höherer Stärke | 437 | 437 | 8 |
| Mögliche Fälle auf neuen Ansichten | 1.536 | 1.536 | 384 |

Die erste Bewegung stimmt in jeder Bedingung in 1.176 Fällen. Die
größten Verluste entstehen also schon **vor** der späten Lampenreaktion.
Bei den entwickelten Bündeln betrifft der Vorteil gegenüber gemischten
Aktivitätsgeschichten vor allem die frühe Vorhersage. Die
[Einschränkung der lokalen Entwicklung](formation.md) bleibt bestehen.
Zwei Gruppen synchroner Bewegungskopien sind bereits vorhanden.

| Vorab bestimmter Vergleich | Differenz in Prozentpunkten | 98,33-%-Intervall über Starts |
|---|---:|---:|
| Lokal gelernt gegenüber festen Eingängen | +46,22 | +40,76 bis +51,95 |
| Lokal gelernt gegenüber reiner Rückkopplung | +0,13 | 0,00 bis +0,52 |
| Entwickelt gegenüber zeitlich gemischt | +43,95 | +38,54 bis +49,35 |

Die zweite Spanne liegt innerhalb der vorab festgelegten ±3 Punkte.
Sie stützt eine ähnliche Erfolgsrate bei diesen Reizzeiten.
Nur einer von 32 Starts hat hier eine von null verschiedene Differenz.
Die Ergebnisse liefern keinen allgemeinen Vorrang für die Zusatzregion.

## Wie sich die beiden Wege unterscheiden lassen

Die [erste Zeitprüfung][boundary] nutzt zwölf weitere Starts und
eine Motorbelegung. Von 288 einzelnen Verläufen auf neuen Bildern
sind 145 bis zur zweiten Bewegung richtig. Davon lösen 135 die Antwort
bei 3.641 µs aus. Die hemmenden Zellen feuern bei lokaler Vorhersage
bei 3.441 µs, bei Rückkopplung bei 3.641 µs. Bei beiden Wegen liegt
die Hemmung 8.500 µs später am Motor an. Der Lampenreiz braucht
1.300 µs bis dorthin. Die frühesten erwarteten Zeitpunkte einer
erfolgreichen Unterdrückung sind somit

* 3.441 + 8.500 − 1.300 = **10.641 µs** für den gelernten Weg und
* 3.641 + 8.500 − 1.300 = **10.841 µs** für die Rückkopplung.

Genau an diesen Grenzen steigen die vollständigen Fälle von 0 auf
67 von 144. Für zehn langsamere Verläufe liegt die frühe Antwort
bei 4.241 µs. Die [nachträgliche Prüfung](late_inhibition.py) mit
denselben Starts verschiebt den Reiz um 600 µs. Die Zahl der Fälle
steigt genau bei 11.241 bzw. 11.441 µs von 67 auf 72.

Wir verkürzen nun den Rückweg der Motorik auf 8.300 µs oder verlängern
den lokalen Hemmweg auf 8.700 µs. Bei jeweils angeglichenem Eintreffen
sind die Folgen beider Antwortauslöser in 12.672 Vergleichen identisch,
einschließlich der Fehler. Die Zahl enthält Wiederholungen derselben
Ausgangslage. Der Vorsprung des gelernten Wegs lässt sich hier durch
die Leitungslaufzeit ausgleichen.

## Daten und Prüfung

[Vorserie](results/inhibition.json.gz) · [Hauptserie](results/inhibited.json.gz) ·
[Schätzungen](results/inhibited-estimates.json.gz) ·
[Zeitprüfung](results/edgein.json.gz) · [Verschobene Reize](results/edgeout.json.gz)

Die [Nachrechnung](audit_inhibition.py) prüft in der Hauptserie
5.668.864 Verläufe einzelner hemmender Zellen einschließlich
räumlicher Abschwächung und Membranzerfall. Sie rekonstruiert
1.024 entwickelte Graphen und alle drei Hauptintervalle. Die
[Zeitprüfung](audit_inhibitory_delay.py) gleicht 7.250 Vorhersagen
zur Unterdrückung mit den gemessenen Antworten ab. Die Prüfung
der [Auslöser](audit_projections.py) zählt in der Hauptserie 870.677
Spikes in 468.992 Übungen und Prüfungen.

Aus `research` lassen sich die Archive ohne neue Simulation auswerten.
Neue Läufe folgen dem [Befehl der Hauptserie](INHIBITION_PLAN.md) mit
den Modulen `inhibition`, `inhibition_confirmation`, `inhibitory_delay`
oder `late_inhibition` und jeweils eigenen Zielpfaden.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_organization/results
python3 -B -m sensory_organization.audit_inhibition "$p/inhibition.json.gz" "$p/inhibition-estimates.json.gz"
python3 -B -m sensory_organization.audit_inhibition "$p/inhibited.json.gz" "$p/inhibited-estimates.json.gz" --confirmation
python3 -B -m sensory_organization.audit_inhibition "$p/edgein.json.gz" "$p/edgein-estimates.json.gz" --boundary
python3 -B -m sensory_organization.audit_inhibition "$p/edgeout.json.gz" "$p/edgeout-estimates.json.gz" --late
python3 -B -m sensory_organization.audit_inhibitory_delay "$p/edgein.json.gz" "$p/edgeout.json.gz"
python3 -B -m sensory_organization.audit_projections "$p/inhibited.json.gz" "$p/edgein.json.gz" "$p/edgeout.json.gz"
python3 -B -m sensory_organization.inhibition_figure
~~~

[engine]: https://github.com/SirGator/NERVA_Modell/blob/1688932936445b78dd61593222e4bc0860ee6d8a/research/examples/sensory_organization/forecast/return_path/inhibition.rs
[plan]: https://github.com/SirGator/NERVA_Modell/blob/b4610205a7e09df0a0ea00b5ae4321c1a786a8ef/research/sensory_organization/INHIBITION_PLAN.md
[boundary]: https://github.com/SirGator/NERVA_Modell/blob/d3acb2ec9e65941765eb51d1d98fa5a42cee0bca/research/sensory_organization/inhibitory_delay.py
