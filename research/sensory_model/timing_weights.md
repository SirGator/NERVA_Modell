# Wo die Zeitregion ihre Erfahrung speichert

Nach dem Lernen vertauschen wir an jeder Zeitmesszelle die
acht Gewichte der Eingänge aus dem Sehfeld. Jede Zelle behält
dieselben acht Werte. Dennoch trifft das Netz bei **791 von 1.248**
gestörten Folgen den Zeitpunkt. Vorher waren es **935**. Der
Rückgang zeigt sich auf allen acht Starts.

Derselbe Eingriff an den inneren Kontakten kostet in der Summe
vier rechtzeitige Auslösungen. Setzt man die inneren Gewichte
dagegen auf den Anfangswert zurück, gehen 273 verloren. Die
innere Verstärkung ist hier wichtig. Bei der Zuordnung zu
einzelnen Kontakten zeigt sich die stärkere Wirkung am Eingang.

Beim [Übertragen auf das reguläre Sehmodell](visual_placement.md)
ändert sich die Auswahl der Tasten ebenfalls häufiger beim
Verschieben der Eingänge. Dort ist der Unterschied bereits in
der Kontrolle ohne Lernen zu sehen.

[Vorab festgelegter Ablauf][plan] · [Versuch](timing_weights.py) ·
[Archiv](results/timing-weights.jsonl.xz) · [Fallmasken](results/timing-weights-estimates.json.gz) ·
[Nachrechnung](audit_timing_weights.py) · [Am Modell ausprobieren](timing_tissue.md#den-ort-der-erlernten-gewichte-prüfen)

![Gewinne und Verluste bei gleichem Lernstand und Zahl rechtzeitiger Auslösungen nach zwei Arten von Störung](../sensory_organization/figures/timing-weights.svg)

## Gleiche Netze vor dem Eingriff

In der [Prüfung an 20 Starts](timing_pairs_confirmation.md)
verbessert das Lernen der inneren Kontakte bei einem hemmenden
Gewicht von 0,10 das Ergebnis. Schon beim Üben kann dadurch
die Aktivität anderer Zellen und damit das Lernen am Eingang
anders verlaufen. Diesmal verändern wir die Kontakte erst
beim Abruf auf einer Kopie.

Die acht neuen Starts 31560 bis 31567 verwenden die Schaltung
mit vier gleich großen Hemisphären und 384 erregenden
Zeitmesszellen. Beide Kontaktgruppen lernen. Auf 96 Übungen
mit einzelnen Zeichen folgen 96 Paare aus je zehn Lichtimpulsen
im Abstand von 180 µs. Die beiden Bedeutungen der Fragebilder
ergeben dieselben Gewichte in der Zeitregion und dieselben
Auslösezeitpunkte. Pro Start zählen wir 156 physische Folgen
einmal. Die Entscheidung muss anschließend für beide Bedeutungen
stimmen.

## Rechtzeitige Auslösungen und Abbruch

Die 22 Störimpulse treffen gleichzeitig oder in zwei Gruppen
von je elf ein. Die Zellen sollen genau 50 µs nach dem dritten
Fragefragment auslösen. Bei Abbruch fehlt dieses letzte Fragment.
Dann ist jede Auslösung ein Fehler.

| Eingriff | 22 auf einmal | Neu / verloren | Zweimal elf | Neu / verloren | Fehler bei Abbruch |
|---|---:|---:|---:|---:|---:|
| Unverändert | 935 | 0 / 0 | 593 | 0 / 0 | 313 |
| Eingänge verschoben | 791 | 29 / 173 | 516 | 19 / 96 | 457 |
| Innen verschoben | 931 | 8 / 12 | 591 | 12 / 14 | 317 |
| Beide verschoben | 793 | 30 / 172 | 510 | 19 / 102 | 455 |
| Eingänge je Zelle gemittelt | 734 | 8 / 209 | 466 | 4 / 131 | 514 |
| Innen je Zelle gemittelt | 938 | 9 / 6 | 597 | 12 / 8 | 310 |
| Beide je Zelle gemittelt | 728 | 10 / 217 | 465 | 5 / 133 | 520 |
| Zwei globale Mittelwerte | 531 | 0 / 404 | 410 | 3 / 186 | 717 |
| Eingänge auf 0,82 zurückgesetzt | 493 | 0 / 442 | 392 | 0 / 201 | 755 |
| Innen auf 0,04 zurückgesetzt | 662 | 0 / 273 | 453 | 0 / 140 | 586 |

Für jede Zelle und Gruppe ist eine zyklische Verschiebung
um ein bis sieben Plätze festgelegt. Bei den Eingängen ändern
sich auf den acht Starts zusammen 24.514 von 24.576 Gewichten
an ihrer jeweiligen Position, innen 21.792. Beim Mitteln je
Zelle bleibt die jeweilige Summe bis zur Rundung erhalten. Bei
zwei globalen Mittelwerten bleibt nur die Summe jeder ganzen
Gruppe erhalten.

Durch das Mitteln beider Gruppen je Zelle treffen 197 Folgen
mehr den richtigen Zeitpunkt als beim Mitteln über alle Zellen.
Das spricht dafür, dass sich die unterschiedlichen Stärken der
Zellen auf den Abruf auswirken. Beim inneren Verschieben
gewinnen acht Folgen und zwölf verlieren. Selbst ein kleiner
Gesamtunterschied kann also einzelne Folgen betreffen.

## Vollständige Entscheidungen und Übertragung

Ein Entscheidungsfall verlangt richtige Bewegungen für die
beiden Anordnungen eines Zeichenpaars und Stille bei leerem Ziel,
jeweils für beide Fragen und Bedeutungen. Bei der Übertragung
messen wir die Auswahl auf den Elektroden für h, r und y,
die keine eigene Bewegung gelernt haben.

| Eingriff | Fälle bei 22 / 144 | Fälle bei zweimal elf / 144 | Ungeübte bei 22 / 576 | Ungeübte bei zweimal elf / 576 |
|---|---:|---:|---:|---:|
| Unverändert | 122 | 98 | 551 | 519 |
| Eingänge verschoben | 111 | 95 | 535 | 510 |
| Innen verschoben | 123 | 98 | 550 | 519 |
| Beide verschoben | 111 | 93 | 534 | 506 |
| Eingänge je Zelle gemittelt | 106 | 95 | 531 | 506 |
| Innen je Zelle gemittelt | 122 | 98 | 551 | 519 |
| Beide je Zelle gemittelt | 105 | 95 | 531 | 507 |
| Zwei globale Mittelwerte | 94 | 90 | 507 | 497 |
| Eingänge zurückgesetzt | 95 | 90 | 505 | 497 |
| Innen zurückgesetzt | 102 | 91 | 524 | 501 |

Bei vollständigen Fragen ohne Störung lösen alle zehn
Bedingungen alle 144 Fälle. Gerade die Störungen und der
Abbruch legen die Unterschiede offen. Die Eingriffe zeigen,
was bei diesen Prüfungen zum Abruf beiträgt. Die Schaltung
verwendet feste Hemisphärengrenzen. Sie hat deren Einteilung
nicht selbst gelernt. Die Untersuchung umfasst eine Verschiebung
je Zelle und Start sowie eine Stärke der Hemmung. Sie lässt offen,
ob andere Umlagerungen der inneren Gewichte mehr bewirken.

## Nachrechnung

Die unabhängige Auswertung prüft 160 Netzläufe mit 130.720
Folgen und 93.458.404 Impulsen. Sie berechnet alle 983.040
Gewichte der Zeitmesszellen auf den Messkopien erneut und
gleicht die Zeitpunkte für jede Folge mit der unveränderten
Schaltung ab.

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/timing-weights
python3 -B -m sensory_model.timing_weights "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_timing_weights "$p.jsonl.xz" "$p-estimates.json.gz"
python3 -B -m sensory_organization.timing_weights_figure
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/66b8204be71f022d97e1aa93aa13b7b2eb70a629/research/sensory_model/TIMING_WEIGHTS_PLAN.md
