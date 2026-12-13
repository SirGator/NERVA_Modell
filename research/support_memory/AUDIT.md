# Korrektur der Eingabedaten nach dem ersten Lauf

Nach der ersten Auswertung fiel der fast fehlerfreie Wechsel des
Aufgabenbereichs auf. In 2.300 von 2.362 sichtbaren Testtexten stand
am Ende das Wort `ANSWERNOTFOUND`. SubjQA stellt diese Stelle in
den Rohdaten auch bei beantwortbaren Fragen bereit. In den übrigen
62 Eingaben lag sie hinter der Längengrenze. Das Wort verrät die Quelle,
auch wenn es keine Einzelantwort belegt.

Deshalb vor Aufteilung, Unterricht und Abruf aus jedem Rezensionstext
das angehängte Feld entfernen. Alle betroffenen Leser, die Referenz
und den Bereichsschalter erneut berechnen. Identitäten, Methoden,
Ausgabebudgets und Fragen beibehalten. Die Ergebnisse nach Korrektur
sind eine kontrollierte Wiederholung nach Einsicht in die ersten
Testwerte. Die ursprüngliche Fassung ist keine gültige Kontrolle
für eine quellenunabhängige Entscheidung.

Die zufällige Vertauschung der gelernten Wahl innerhalb eines Bereichs
erhält dessen Häufigkeit und kann daher bei fast konstanter Wahl kaum
etwas ändern. Als zusätzliche nachträgliche Kontrolle beide Prüfbereiche
zusammenlegen und exakt dieselbe Gesamtzahl neuer Entscheidungen zufällig
verteilen. Weitere Diagnose mit einer zufälligen Auswahl je Frage und
mit getrennter Auswertung neuer Frageformulierungen.

Bei der Nachkontrolle enthielten auch 40 längere Annotationen des
gesamten Trainingsarchivs und 13 längere Testannotationstexte das
technische Wort als letztes Token. Beim Einlesen wird es ebenfalls
entfernt. Eine Markierung allein bleibt eine Stimme ohne Antwort.
Nach dem Entfernen der Kennzeichnung aus den Eingabetexten wurde die
Referenz erneut ausgeführt. Die spätere Änderung der Lösungstexte ließ
die Eingabedatei bytegleich. [benchmark.py](benchmark.py) prüft
die gespeicherten Kennungen und die Prüfsumme jeder einzelnen
Anweisung erneut gegen die bereinigten Texte und Fragen.
