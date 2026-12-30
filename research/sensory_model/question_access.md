# Was eine andere Gewichtsgrenze beim Abruf zurückbringt

Nach 192 Übungen mit u und f scheitern in zwei Varianten
alle 54 Fälle mit w und g. Eine einmalige Begrenzung der
Ausgänge jeder Frageelektrode auf einer Kopie des Netzes
bringt bei der größeren Zielgrenze **18 alte Fälle** zurück.
Die neue Regel gelingt dann in keinem dieser Fälle. Bei der
kleineren Zielgrenze kehren **sechs Fälle** zurück, in denen
zugleich die neue Regel gelingt. Alle Rückkehrfälle betreffen
die Ansicht `joint`.

[Versuch](question_access.py) · [Archiv](results/question-access.jsonl.xz) ·
[Fallmasken](results/question-access-estimates.json.gz) · [Nachrechnung](audit_question_access.py)

## Wie die Kopien entstehen

Wir verwenden auf den drei Starts 31300 bis 31302 die
[alte und die neue Frage](question_confirmation.md) sowie
die Auswahlschwelle 1,025 und die Vorhersageschwellen 0,21
bis 0,45. Beim Lernen variiert die zulässige Gewichtssumme.

| Übungsart | Begrenzung beim Lernen | Erlaubte Summe für die beiden Fragewege |
|---|---|---:|
| Quelle | 1,3 pro Frageelektrode | 166,4 |
| Ziel klein | 1,075 pro Auswahlzelle und 1 pro Vorhersagezelle | 66,4 |
| Ziel groß | Beide Zielgrenzen im gleichen Verhältnis erhöht | 166,4 |

Jede Variante übt zuerst 96 Mal mit w und g, danach 192 Mal
mit u und f. Vor dem Weiterlernen gelingen alle 54 alten
Fälle. Wir prüfen, dass alle elf Abrufbedingungen derselben
Übungsart vor dem Eingriff exakt dieselben Gewichte, Impulse
beim Lernen und Zwischenprüfungen haben.

Auf den Testkopien können über der jeweiligen Grenze liegende
Kontakte abgeschwächt werden. Dazu kommen weder ein Beispiel
noch eine Rückmeldung hinzu. Die Motorverbindungen und die
Gewichte des gespeicherten Zustands bleiben erhalten. Es
handelt sich um einen Eingriff in die wirksamen Gewichte der
Kopie. Das Netz ruft die Antworten damit unter veränderten
Bedingungen ab.

## Alle elf Abrufbedingungen

Die drei Zahlen je Zelle zählen **alte Regel / neue Regel /
gemeinsamer Erfolg** von je 54 Fällen. Die sieben Zahlen in
der ersten Spalte stehen für eine gemeinsame Grenze pro
Frageelektrode für Auswahl und Vorhersage. Die drei letzten
Zeilen begrenzen die Summe pro Zielzelle beim Abruf.

| Eingriff beim Abruf | Quelle | Ziel klein | Ziel groß |
|---|---:|---:|---:|
| Ohne Eingriff | 33 / 51 / 33 | 0 / 33 / 0 | 0 / 0 / 0 |
| 0,40 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| 0,55 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| 0,70 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| 0,85 | 15 / 18 / 9 | 0 / 6 / 0 | 0 / 0 / 0 |
| 1,00 | 18 / 42 / 18 | 0 / 24 / 0 | 0 / 0 / 0 |
| 1,15 | 18 / 51 / 18 | 0 / 42 / 0 | 6 / 6 / 0 |
| 1,30 | 33 / 51 / 33 | **6 / 48 / 6** | **18 / 0 / 0** |
| Auswahl 1,075 | 18 / 42 / 12 | 0 / 33 / 0 | 0 / 0 / 0 |
| Vorhersage 1,00 | 18 / 51 / 18 | 0 / 33 / 0 | 0 / 0 / 0 |
| Beide Zielgrenzen | 18 / 42 / 12 | 0 / 33 / 0 | 0 / 0 / 0 |

## Was die Fälle unterscheidet

Bei der großen Zielgrenze gewinnt die Ausgangsgrenze 1,15
sechs alte Fälle auf Start 31302. Bei 1,30 gewinnt sie je
sechs auf allen drei Starts. Bei der kleinen Zielgrenze
fallen die sechs gemeinsamen Erfolge auf Start 31302. Hier
gelingen zugleich sechs exakte innere Auswahlen und drei
Übertragungen auf h, r und y.

Bei der beim Lernen verwendeten Quellgrenze bringt keine
Variante einen weiteren alten Fall zurück. Eine stärkere
Begrenzung kann sogar alle 33 bisherigen gemeinsamen Erfolge
aufheben. Bei 1,30 bleiben die 33 gemeinsamen Erfolge, 36
exakten Auswahlen und 18 Übertragungen erhalten.

Die drei Starts und die Auswahl der Abrufgrenze gehören zu
einer offenen Suche. Eine Antwort kann durch Ähnlichkeit
der Fragebilder auch ohne Erinnerung an die erste Übung
zustande kommen. Die [neue Gegenprobe](RECALL_PLAN.md)
fordert deshalb für dieselben Bilder nach identischen späteren
Übungen zwei unterschiedliche Antworten je nach Vorgeschichte.
[156 Fälle auf 19 von 24 neuen Starts](question_recall.md)
erfüllen diese Bedingung.

## Reproduktion

Die unabhängige Prüfung erfasst 198 Netze und 180 Eingriffe
auf Kopien. Sie berechnet 242.946 Folgen, 52.755.653 Impulse,
34.620.520 lokale Aktualisierungen und 9.510.912 gespeicherte
Gewichte nach.

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/question-access
python3 -B -m sensory_model.question_access "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_question_access "$p.jsonl.xz" "$p-estimates.json.gz"
~~~
