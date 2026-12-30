# Gleiche mittlere Lernrate, unterschiedliche Auswahl

Auf drei Starts erhält NERVA nach 96 neuen Übungen je nach
Verteilung der Lernraten zwischen **0 und 102 von 108 Fällen**
für beide Regeln. Mit gleichem Faktor für alle beteiligten
Zellen gelingen 72. Mit unveränderter Lernrate sind es 90.
Bei längerer Übung schrumpft jeder dieser Vorteile.

[Versuch](question_rates.py) · [Daten](results/question-rates.jsonl.xz) ·
[Fallmasken](results/question-rates-estimates.json.gz) · [Nachrechnung](audit_question_rates.py)

## Welche Kontakte langsamer lernen

Wir verwenden die lokale Messung und die beiden
[Zuordnungen der neuen Fragen](question_layout.md) von
Start 31300 bis 31302. Innerhalb der Auswahl und der Vorhersage
gibt es je vier Gruppen mit je acht Schwellenrängen. Die
Verteilung wiederholt sich für beide zeitlichen Wege und
beide Vorzeichen. Jede ausgewählte Zelle erhält einen festen
Faktor für die Lernrate ihrer plastischen Eingänge. Alle
Motorverbindungen behalten den bisherigen Faktor 1.

Mit dem Faktor 0,5 für die Hälfte der 8.192 Eingänge ergibt
sich der mittlere Faktor 0,75. Die gleichmäßige Kontrolle
verwendet 0,75 an allen 8.192 Kontakten. Welche Kontakte in
einer Übung tatsächlich aktiv sind, bestimmt weiterhin die
Schaltung. Gleiche mittlere Faktoren sichern daher keine
gleiche Änderung der gesamten Gewichtssumme.

## Gemeinsame Erfolge bei beiden Fragepaaren

In den ersten beiden Spalten stehen die Ränge mit halber
Lernrate, aufsteigend von 0 bis 7. Die Angaben **u** und **f**
bezeichnen das erste Fragebild in der Zuordnung der zweiten
Phase. Jede Zuordnung hat 54 Fälle. Die erste Phase ist in
beiden Zuordnungen gleich und geht zweimal in die Summe ein.
Für einen gemeinsamen Erfolg muss derselbe Fall für w und g
bereits vor dem Weiterlernen gelungen sein.

| Auswahl | Vorhersage | Erste vorab / 108 | Nach 96 mit u | Nach 96 mit f | Summe / 108 | Nach 192 mit u | Nach 192 mit f | Summe / 108 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Unverändert | Unverändert | 108 | 36 | 54 | 90 | 33 | 21 | 54 |
| Alle 0,75 | Alle 0,75 | 78 | 33 | 39 | 72 | 24 | 24 | 48 |
| Alle | Keine | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Keine | Alle | 72 | 6 | 36 | 42 | 27 | 21 | 48 |
| 0 bis 3 | 0 bis 3 | 98 | 43 | 49 | 92 | 27 | 28 | 55 |
| 4 bis 7 | 4 bis 7 | 72 | 0 | 0 | 0 | 0 | 0 | 0 |
| 0 bis 3 | 4 bis 7 | 74 | 0 | 0 | 0 | 0 | 0 | 0 |
| 4 bis 7 | 0 bis 3 | 108 | 48 | 54 | **102** | 27 | 33 | 60 |
| Gerade | Gerade | 98 | 37 | 49 | 86 | 18 | 15 | 33 |
| Ungerade | Ungerade | 108 | 18 | 54 | 72 | 27 | 33 | 60 |
| Gerade | Ungerade | 98 | 13 | 49 | 62 | 27 | 28 | 55 |
| Ungerade | Gerade | 108 | 42 | 54 | 96 | 18 | 15 | 33 |

Bei der gegenläufigen Verteilung mit langsamen oberen Rängen
in der Auswahl und langsamen unteren Rängen in der Vorhersage
gelingen nach 96 neuen Übungen alle 108 alten und 102 neue
Fälle. Von den 102 gemeinsamen Erfolgen gehen bis zur nächsten
Messung 42 verloren. Keiner kommt hinzu. Die innere Übertragung
auf h, r und y fällt von 51 auf 33 von 54 Fällen.

Bei den langsamen unteren Rängen in beiden Regionen wie auch
beim gleichmäßigen Faktor gelingen nach 96 neuen Übungen 108
alte und 102 neue Fälle. Der Unterschied von 92 zu 72 gemeinsamen
Erfolgen kommt hier aus den unterschiedlichen Anfangsergebnissen.
Dieser Unterschied allein belegt keinen besseren Erhalt.

Die [Prüfung auf 24 weiteren Starts](RANK_PLAN.md) wurde nach
dem ersten Start dieser offenen Suche festgelegt. Sie prüft
primär die unteren Ränge beider Regionen gegenüber dem
gleichmäßigen Faktor. Die jetzt sichtbar gewordene beste
Verteilung bleibt dort eine Gegenprobe. Die
[Auswertung nach dem ersten Lernerfolg](question_rank.md)
zeigt, wie viel der spätere Abstand bereits beim ersten
Fragepaar entsteht.

## Reproduktion

Bei Faktor 1 stimmen alle Impulse, Gewichte und Eingriffe
mit der [früheren Messung](question_layout.md) überein. Die
unabhängige Prüfung rekonstruiert 144 Netze, 176.688 Folgen,
37.637.462 Impulse und 19.906.560 lokale Aktualisierungen.

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/question-rates
python3 -B -m sensory_model.question_rates "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_question_rates "$p.jsonl.xz" "$p-estimates.json.gz"
~~~
