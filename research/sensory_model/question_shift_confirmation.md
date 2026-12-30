# Auf 21 von 24 Starts wird die frühere Regel wieder abrufbar

Bei unveränderten Gewichten zeigen beide Vorgeschichten in
**225 von 864 Fällen** wieder ihre jeweils eigene alte Regel.
Dazu erhöhen wir für eine Abfrage die Schwellen der 32
Vorhersagezellen um 0,55. Dieselbe Änderung an den Auswahlzellen
bringt keinen dieser vollständigen Fälle zurück. Eine stärkere
Erhöhung in der Vorhersage erreicht 30 Fälle.

[Vorab veröffentlichter Plan][plan] · [Versuch](question_shift_confirmation.py) ·
[Archiv](results/question-shift-confirmation.jsonl.xz) · [Fallmasken](results/question-shift-confirmation-estimates.json.gz) ·
[Nachrechnung](audit_question_shift_confirmation.py) · [Am Modell ausprobieren](thresholds.md)

![Alte Antworten nach vier Eingriffen und die Verteilung der Erfolge auf die drei Ansichten](../sensory_organization/figures/question-shift-confirmation.svg)

## Was die Gegenprobe zeigt

Bei jedem der 24 neuen Starts 31530 bis 31553 lernen zwei
Vorgeschichten mit identischen Fragebildern w und g zunächst
entgegengesetzte Antworten. Später folgen 192 identische
Übungen mit u und f. Wenn die Änderung der Schwelle nur eine
bestimmte Antwort bevorzugt, müsste mindestens eine Vorgeschichte
falsch liegen. Eine Rückkehr zählt ausschließlich dann, wenn
beide die jeweils eigene Regel zunächst beherrschten, nach dem
Weiterlernen beide daran scheiterten und sie auf der Messkopie
beide wieder zeigen.

Die Eingaben und die Schaltung sind dieselben wie in der
[offenen Suche](question_shift.md) mit großer Gewichtsgrenze pro
Ziel. Wir prüfen sechs Paare in drei neuen Ansichten jeweils
mit beiden Zuordnungen von u und f. Jeder dieser 36 Fälle pro
Start verlangt korrekte Bewegungen für beide Bedeutungen und
beide Anordnungen der Zeichen sowie Stille bei leerem Ziel.
Die vier Messkopien eines Modells gehen stets vom gleichen
Lernstand aus. Eine Kopie ohne Schwellenänderung muss sämtliche
Impulse des unveränderten Modells wiederholen.

Von den 864 Fällen gelingen nach 96 Übungen 858 in beiden
Vorgeschichten. Sechs Fälle in `bold` bei Start 31539
verfehlen die Anfangsbedingung. Alle 858 fallen nach den
weiteren Übungen in beiden Vorgeschichten aus. Alle 864 bleiben
im Nenner. Einzelne Fälle desselben Starts sind voneinander
abhängig.

## Die drei vorab festgelegten Prüfungen

| Prüfung | Beobachtung | Starts mit positivem Unterschied | Vorgabe | Ergebnis |
|---|---:|---:|---|---|
| Rückkehr bei +0,55 | 225 / 864 (26,04 %) | 21 | 10 %, 16 Starts | erreicht |
| Vorsprung vor Auswahl +0,55 | 225 / 864 (26,04 Punkte) | 21 | 5 Punkte, 12 Starts | erreicht |
| Vorsprung vor Vorhersage +0,65 | 195 / 864 (22,57 Punkte) | 19 | 5 Punkte, 12 Starts | erreicht |
| Rückkehr bei ungeübten Zeichen | 112 / 432 (25,93 %) | 21 | 10 %, 12 Starts | erreicht |

Die beiden Vergleiche mit anderen Schwellen bilden gemeinsam
die zweite Prüfung. Bei den ungeübten Zeichen h, r und y wird
das vollständige Muster der weitergeleiteten Elektroden gemessen.
Für diese Zeichen gibt es keine gelernte Bewegung. Die
Übertragung gilt für die Auswahl der Zeichen im selben
Aufgabenformat.

## Wie sich die Antworten verteilen

| Vorhersage +0,55 | Geprüft | Einfache Rückkehr | Mit Gegenprobe | Übertragung mit Gegenprobe |
|---|---:|---:|---:|---:|
| zoom2 | 288 | 0 | 0 | 0 / 144 |
| joint | 288 | 119 | 30 | 7 / 144 |
| bold | 288 | 237 | 195 | 105 / 144 |
| **Gesamt** | **864** | **356** | **225** | **112 / 432** |

Bei der ursprünglichen Reihenfolge u und f bestehen 120 Fälle
die Gegenprobe, bei f und u sind es 105. Auf den Starts 31538,
31551 und 31553 gelingt sie in keinem Fall. Anders als in
der offenen Suche ist die Wirkung auch in `joint` zu sehen.

Eine ergänzende Auswertung zeigt, weshalb die Antworten und
die innere Auswahl gesondert geprüft werden. Auch die exakte
innere Auswahl der bekannten Zeichen kehrt in **225** Fällen
zurück. Doch nur **210** Fälle erfüllen beide Kriterien.
Jeweils 15 Fälle erfüllen nur eines. Die stärkere Änderung um
0,65 erreicht bei den Bewegungen 30 Fälle, von denen 18 auch
bei 0,55 gelingen.

## Grenzen des Befunds

In der ursprünglichen Vorgeschichte scheitert nach 288 Übungen
auch die neue Regel in allen vollständigen Fällen, sowohl vor
als auch nach den vier Eingriffen. Eine frühere Information
wird wieder nutzbar. Es gibt hier keinen gemeinsamen Abruf
beider Regeln. Die anderen Fälle lassen offen, ob ein weiterer
Eingriff helfen würde. Der [direkte Vergleich mit einer
Gewichtsbegrenzung](question_paths.md) verwendet für beide
Eingriffe dieselben Lernstände.

## Nachrechnung

Die zweite Auswertung prüft 192 Netze, 768 Messkopien,
49.152 Schwellen, 475.968 Folgen und 108.068.255 Impulse.
Die [Abbildung](../sensory_organization/question_shift_confirmation_figure.py)
verwendet die gespeicherten Zählungen. Ihr Programm gibt auch
die Überschneidungen und die Übertragung je Ansicht aus.

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/question-shift-confirmation
python3 -B -m sensory_model.question_shift_confirmation "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_question_shift_confirmation "$p.jsonl.xz" "$p-estimates.json.gz"
python3 -B -m sensory_organization.question_shift_confirmation_figure
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/7c16ba41d0981ef997573cc917d73aa3dc6a1e34/research/sensory_model/SHIFT_PLAN.md
