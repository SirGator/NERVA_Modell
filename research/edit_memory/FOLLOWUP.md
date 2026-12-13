# Nachversuch zu Verlässlichkeit und Geltungsbereich

Festgelegt nach der [ersten Untersuchung](PLAN.md) und vor Erzeugung
der neuen Zufallsfolgen. Die Entwicklung wählte für beide Zählregeln
eine einzige Beobachtung bis zum Wechsel. Zusätzlicher Schutz half
bei langsamen, gestörten Folgen und schadete bei raschem Wechsel.
Die gelernte Frageauswahl übernahm bei 152 von 551 thematisch nahen
Weiterfragen einen gespeicherten Eintrag. Es folgen zwei getrennte
Untersuchungen.

## Zwei Erklärungen für einen Widerspruch

Eine Abweichung kann von einer fehlerhaften Beobachtung oder von
einer wirklichen Änderung stammen. Die Unterscheidung ist durch
[Piray und Daw](https://pubmed.ncbi.nlm.nih.gov/34782597/) und
[Glaze et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC4584511/)
motiviert. Wir prüfen eine eigene kleine diskrete Bayes-Filterbank
für genau zwei Antwortmöglichkeiten je Adresse.

Zwanzig Paare aus Wechselwahrscheinlichkeiten 1/128, 1/32, 1/8,
3/8 und Beobachtungsfehlern 0, 1/16, 1/8, 1/4, 3/8 starten gleich
gewichtet. Zu Beginn gilt die erste Mitteilung als verlässlich.
Bei jedem neuen Impuls teilen die beiden möglichen Zustände eines
Paares einen Teil ihrer Masse miteinander. Danach gewichtet jede
Seite die eingehende Meldung mit ihrer Wahrscheinlichkeit. Bei
gemeinsamer Normierung verändert sich der relative Einfluss der
Paare. Als Kontrollen dienen getrennte Normierung je Paar,
ein einzelnes Paar mit beiden Werten 1/8, sofortige Übernahme
und die beiden Zählregeln mit Grenze zwei. Bei der Entscheidung
integriert eine NERVA-Zelle pro Paar einen gerundeten, vorzeichen-
behafteten Beitrag zur Gesamtentscheidung. Gleichstand behält die
vorige Antwort.

Der neue Hauptvergleich verwendet die 551 Testadressen, Startwert
9411, 128 weitere Schritte je Adresse. Jeweils alle Kombinationen
aus Wechselraten 0,005, 0,065 und 0,30 mit Fehlerraten 0,06 und
0,28. Diese Werte sind vom Modellraster und den ursprünglichen
Bedingungen verschieden. Hinzu kommen zwei getrennt ausgewertete
Übergänge bei halber Laufzeit von (0,008, 0,22) nach (0,30, 0,05)
und umgekehrt. Keine Rate und kein verdeckter Zustand gehen an die
Schaltung. Gleiche Folgen für alle Kontrollen. Hauptgröße ist der
Anteil richtiger Zustände nach der Beobachtung über die sechs
gleichbleibenden Bedingungen, verglichen mit sofortiger Übernahme.
Gepaarte 95-Prozent-Intervalle aus 2 000 Ziehungen ganzer Adressen
mit Startwert 9412. Zusätzlich Richtigkeit direkt nach realem
Wechsel und bei gleichbleibendem Ziel. Für die Kombination mit
dem Textabruf zählt bei Umformulierungen ein Treffer nur bei
richtiger Adresse und richtigem Antwortzustand.

## Wann dürfen gelernte Antworten eingreifen?

Die vorsichtige Variante wählt bei unveränderten Gewichten die
beste Schwelle auf den 64 Entwicklungsfällen, die bei beiden
Kontrollfragetypen jeweils höchstens drei Übernahmen zulässt.
Gleiche Zielfunktion und Bindungsregel wie im ersten Versuch.
Das ist eine empirische Einschränkung auf Entwicklung, keine
Fehlerschranke auf neuen Fragen. Der erneute Vergleich auf MzsRE
ist nachträglich.

Auf dem bereits bekannten GermanQuAD-Test wird zum ersten Mal
die Wirkung dieser Korrekturen auf den [gemeinsamen Leser](../context_memory/RESULTS.md)
geprüft. Je vorgegebenem Absatz wird genau eine Frage mit kleinstem
SHA-256-Wert der Frage unter den zugehörigen Fällen unterrichtet.
Gleichstände entscheidet die Reihenfolge der Fälle. Ziel ist die
erste Referenz. Zusätzlich 9 000 Ablenkungen wie im ersten Versuch.
Bei jeder anderen Frage wird die normale Antwort des Lesers mit der
Antwort nach eventuellem Eingriff verglichen. Getrennte Auswertung
der Lernfragen und der übrigen, einschließlich der schädlichen
Änderungen unter den vorher exakten Antworten. Festgelegte Kontrollen
sind exakte Adressen, der immer übernommene nächste Nachbar,
Skalarprodukt, gemischter Rangwert und die gelernte Freigabe mit
beiden Schwellen. Die Messung schätzt Interferenz. Sie ist kein
neuer unberührter Test der Sprachleistung.
