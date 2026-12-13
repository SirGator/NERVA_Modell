# Zusatz vor der Auswertung der neuen Tests

Im neuen Unterricht fällt auf, dass der frühere Leser mit zweiter
Auswahl nur 51 von 4.292 belegten Rezensionsfragen exakt löst.
Für die Prüfung der Enthaltung bleibt diese Ausgabe eingefroren.
Daneben untersuchen wir den Wissenserhalt bei neuem Unterricht.

Der erste Absatzleser des bisherigen Laufs wird mit seiner
veröffentlichten mittleren Gewichtung als Eingangszustand geladen.
Aus dem SubjQA-Unterricht werden nur genaue abbildbare Wortgrenzen
verwendet. Bei mehreren Lösungen wird die erste abbildbare gewählt.
Alle neuen Leser sehen dieselben zwei Durchgänge über dieselben
Beispiele in identischer Reihenfolge. Die Mittelung beginnt mit der
ersten Aktualisierung des neuen Unterrichts. Die alten Durchläufe
werden weder wiederholt noch in den neuen Mittelwert eingerechnet.

1. Unveränderte ursprüngliche erste Wahl.
2. Dieselbe Auslese nach weiterem Unterricht auf Rezensionen.
3. Zusätzliche Auslese derselben Breite von null an nur für Rezensionen.
4. Eine erlernte Auswahl zwischen 1 und 2 sowie zwischen 1 und 3.
   Variante 1 und 2 mit erlernter Auswahl ist der Hauptvergleich.
   Der Schalter lernt die Herkunft aus Text, Frage und deren
   Überschneidungen auf jeweils gleich vielen Beispielen der früheren
   zweiten Lehre und der neuen Trainingsmenge. Kennungen, Dateinamen,
   Herkunft, Reihenfolge und richtige Antworten fehlen beim Abruf.
   Bei Gleichstand bleibt die erste Auslese aktiv.

Alle vier Varianten antworten immer mit einem Ausschnitt. Keine zweite
Rangwahl, damit die Wirkung der Änderung im ersten Leser sichtbar bleibt.
Primär Wort-F1 unter den beantwortbaren Fragen, außerdem genaue Treffer,
Verluste, Gewinne und Fehler der Bereichswahl separat auf den SQuAD-
und SubjQA-Prüfungen messen. Die beiden parallelen Speicher kosten
zusätzlichen Platz. Zur Kontrolle bei gleicher Speicherkapazität auch
mit vertauschter und zufälliger Bereichswahl vergleichen. Die vorgelernte
Herkunft ist zusätzliche Aufsicht. Das Verfahren prüft eine vorgegebene
Arbeitsteilung. Es ist kein Beleg für ihre selbständige Entstehung.
