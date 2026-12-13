# Antworten bei gewählter Seite und vertauschter Frage

Zusatzversuch nach den ersten Entwicklungswerten und vor
Auswertung der Prüfantworten.

Für die 2 204 Bildfragen übernehmen wir die [eingefrorene
Suchentscheidung](../visual_reader/SEARCH.md) aus den 474 in
Adwaita Sans gesetzten GermanQuAD-Seiten. Jede der beiden
neuen Varianten erhält das Suchergebnis, unabhängig davon,
ob die richtige Seite getroffen wurde. Text und Frage bleiben
dieselben wie im damaligen Suchlauf. Der neue Leser darf die
Seite nicht nachträglich wechseln. Für identische Eingaben
verwenden wir die bereits berechnete Antwort wieder. Gemessen
werden Wort-F1, exakte Antworten und exakte Antworten mit
korrekter Quelle. Paarung und Gruppen folgen dem Hauptplan.

Eine zweite Kontrolle auf XQuAD vertauscht die Frage innerhalb
desselben Absatzes. Die Reihenfolge ist die der sortierten
Originalkennungen mit zyklischem Übergang. Wir messen, wie oft
der Leser das Zitat ändert und wie hoch die Überlappung einer
neuen Antwort mit den bisherigen Referenzen bleibt. Weil jede
Frage bereits im Hauptversuch beantwortet wird, ist hierfür
keine zusätzliche Rechnung im Encoder nötig. Einzelne Fragen
ohne abweichende Folgefrage werden nur bei dieser Diagnose
ausgelassen. Die Gegenprobe erhält keinen Einfluss auf die
Parameter oder die Auswahl eines Modells.
