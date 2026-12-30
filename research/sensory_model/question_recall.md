# Wenn dieselbe Frage zwei verschiedene Erinnerungen abruft

Nach dem Weiterlernen scheitert die erste Regel bei der
großen Zielgrenze in allen 864 Fällen. Eine Begrenzung auf
einer Kopie des Netzes bringt **219** alte Antworten zurück.
**156 davon** bestehen die Gegenprobe mit vertauschter
Vorgeschichte. Das sind 18,1 % aller geprüften Fälle auf
19 von 24 Starts. Die [vorab festgelegten Grenzen][plan]
von 10 % und 16 Starts sind erreicht.

[Vorserie](question_access.md) · [Versuch](question_recall.py) ·
[Archiv](results/question-recall.jsonl.xz) · [Fallmasken](results/question-recall-estimates.json.gz) ·
[Nachrechnung](audit_question_recall.py) · [Am gespeicherten Modell ausprobieren](question_cap.md)
· [Direkter Vergleich beider Eingriffe](question_paths.md)

![Rückkehrfälle mit und ohne Gegenprobe nach Ansicht und Start](../sensory_organization/figures/question-recall.svg)

## Was die Gegenprobe verlangt

Zwei Netze erhalten 96 Übungen mit denselben Fragebildern
w und g. Die richtige Auswahl ist jeweils entgegengesetzt.
Beide lernen ihre eigene Regel vollständig. Anschließend
bekommen beide dieselben 192 Übungen mit u und f, einschließlich
aller gezeigten Bewegungen. Wir tauschen u und f in einem
zweiten Durchgang. Auch die beiden Bedeutungen und beide
Reihenfolgen der Zeichen müssen gelingen. Leere Positionen
erfordern Stille.

Ein Fall ist ein Zeichenpaar in einer Ansicht bei einer
Zuordnung von u und f auf einem Start. Sechs Paare, drei
Ansichten und zwei Zuordnungen ergeben 36 verbundene Fälle
pro Start. Wir zählen eine Rückkehr, wenn der erste Lernabschnitt
in beiden Vorgeschichten gelungen war, die ursprüngliche Regel
nach dem Weiterlernen scheitert und nach dem Eingriff beide
Netze wieder ihre jeweils eigene alte Regel zeigen.

Beim Abruf begrenzen wir einmalig die Summe der Gewichte
von jeder Frageelektrode zur Auswahl und zur Vorhersage
zusammen auf 1,3. Wir zeigen keine neue Übung. Die wirksamen
Gewichte der Kopie ändern sich. Alle Motorverbindungen und
alle Gewichte im gespeicherten Zustand bleiben erhalten.

## Wo die alte Regel wieder erscheint

| Große Zielgrenze | Prüffälle | Einfache Rückkehr | Mit Gegenprobe | Alte und neue Regel im ursprünglichen Netz |
|---|---:|---:|---:|---:|
| u, f | 432 | 141 | 78 | 0 |
| f, u | 432 | 78 | 78 | 78 |
| **Beide Zuordnungen** | **864** | **219** | **156** | **78** |
| davon zoom2 | 288 | 0 | 0 | 0 |
| davon joint | 288 | 216 | 156 | 78 |
| davon bold | 288 | 3 | 0 | 0 |

Nur die Ansicht `joint` trägt zur Rückkehr mit Gegenprobe
bei. Auf sieben Starts gelingt sie für beide Zuordnungen
mit allen sechs Paaren, auf zwölf Starts für eine und auf
fünf für keine. In allen 156 Fällen war vor dem Eingriff
auch die eigene alte Regel im zweiten Netz ausgefallen.
In keinem Fall beherrschen beide Netze nach dem Eingriff
zugleich ihre alte und die neue Regel.

Bei exakter innerer Auswahl bestehen 135 von 864 Fällen die
Gegenprobe. Verlangen wir die richtige Weiterleitung bei
Paaren aus den ungeübten Zeichen h, r und y, gelingen 86
von 432. Diese eigene Messung verlangt das korrekte innere
Muster. Für diese drei Zeichen haben die Netze keine Bewegung
gelernt.

## Die gleiche Änderung kann schaden

Die beiden Zielgrenzen betreffen die zulässige Gewichtssumme
beim Lernen. Die Auswahlschwelle ist bei beiden 1,025, die
Vorhersageschwellen liegen zwischen 0,21 und 0,45. Beim Abruf
verwenden beide Kopien dieselbe Begrenzung der Ausgänge.

| Ursprüngliche Vorgeschichte, je 864 Fälle | Groß, 166,4 | Klein, 66,4 |
|---|---:|---:|
| Erste Regel vor dem Weiterlernen | 864 | 864 |
| Erste Regel vor dem Eingriff | 0 | 144 |
| Für die Rückkehr zulässig | 864 | 720 |
| Einfache Rückkehr | 219 | 10 |
| Rückkehr mit Gegenprobe | 156 | 0 |
| Durch den Eingriff verlorene alte Fälle | 0 | 144 |
| Zweite Regel vor dem Eingriff | 0 | 576 |
| Zweite Regel nach dem Eingriff | 366 | 847 |
| Beide Regeln vor dem Eingriff | 0 | 144 |
| Beide Regeln nach dem Eingriff | 78 | 10 |

Bei kleiner Zielgrenze geht jeder der zuvor erhaltenen 144
Fälle verloren. Die zehn neu gelösten Fälle bestehen die
Gegenprobe für die erste Regel sämtlich nicht. Auch hier
gelingt nach der Rückkehr in keinem Fall die gemeinsame
Lösung beider Regeln in beiden Vorgeschichten.

Die Abhängigkeit von der ersten Übung zeigt, dass im Netz
noch verwertbare Information über diese Übung lag. Der
Eingriff verändert die Stärke gelernter Verbindungen. Er
belegt weder eine unveränderte innere Darstellung noch eine
vollständige Zerstörung der übrigen Zusammenhänge.

Die [Gegenprobe mit verschobenen Schwellen](thresholds.md) erhält
beim Abruf auf der Kopie alle gelernten Gewichte.

## Nachrechnung

Die Nachrechnung bestätigt 768 Netzläufe und 384 zusätzliche
Abrufkopien. Sie kontrolliert
942.336 Folgen, 212.094.898 Impulse, 147.565.664 lokale
Aktualisierungen und 33.030.144 gespeicherte Gewichte.
Die Endzustände vor dem Eingriff sind für jede Messung mit
und ohne Begrenzung identisch.

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/question-recall
python3 -B -m sensory_model.question_recall "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_question_recall "$p.jsonl.xz" "$p-estimates.json.gz"
python3 -B -m sensory_organization.question_recall_figure
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/ecc245ec8506ffb295b021834a6e62ff2ae7a897/research/sensory_model/RECALL_PLAN.md
