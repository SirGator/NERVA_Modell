# Nachrechnung der bestmöglichen additiven Ablesung

Die Vierergruppen liefern mindestens 564 Fehler unter 4 096 neuen
Kombinationen ohne verfügbare Plätze. Der wirkliche Abruf hatte
1 410 Fehler. Lässt sich die Lücke eingrenzen? Diese Rechnung
ist eine nachträgliche Auswertung mit bekannten Zielen.

Die neuen Kombinationen bestehen aus zwei disjunkten 8 × 8
Teilmatrizen. Die Zeilen haben jeweils dieselbe Parität und
die Spalten die entgegengesetzte. Eine additive Differenz aus
Zeilen- und Spaltenbeitrag ist nach Sortierung der Zeilenbeiträge
in jeder Spalte monoton. Positive Antworten bilden damit einen
Endabschnitt. Gleichstände und Enthaltungen können die Zahl
der Treffer gegenüber dem besten binären Schnitt nicht erhöhen.
Für alle 8! Reihenfolgen bestimmen wir in jeder Spalte den besten
der neun Schnitte. Die Summe bei der besten gemeinsamen Reihenfolge
ist exakt erreichbar. Gib den Zeilen die Werte 0 bis 7 und jeder
Spalte den Wert 1/2 minus ihre Schnittposition. Skalierung ermöglicht
jede positive Mindestmarge ohne Gewichtsbeschränkung.

Für die Vergleichbarkeit mit tatsächlichen Gleitkommawerten setzen
wir aus erster Zeile und erster Spalte jeder Matrix die additive
Fortsetzung zusammen. Auf allen frühen Differenzen muss ihr absoluter
Fehler kleiner als die positive neuronale Schwelle sein. Außerdem
prüfen wir, dass jede richtige Wahl ohne späten Beitrag tatsächlich
das entsprechende Vorzeichen dieser Fortsetzung besitzt. Damit
gilt die Treffergrenze für den gemessenen Lauf.

Die Variante mit teilweise belegter später Stufe bekommt alle Fälle
mit spätem Signal kostenlos richtig und optimiert auf dem Rest.
Dies ist eine Obergrenze für dieselbe Platzverteilung. Bei vollständig
freier später Stufe wird daraus die triviale Grenze. Nur die beiden
Gemeinsamkeiten der neuen Unterrichtsfolgen pro Los und die bereits
geprüften Potenziale werden verwendet. Das Verfahren hat alle
Zielbits und läuft außerhalb von NERVA.
