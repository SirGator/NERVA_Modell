# Zusatzkontrolle · Lernrate der beiden Ausgänge

Die erste Referenz ist fertig. Sie erreicht auf 2 033
Entwicklungssätzen maximal 1 045 vollständig richtige Antworten.
Die fünf NERVA-Leser erreichen 1 009, 1 209, 1 254, 1 258 und
1 231. Die Rollen der Testmenge wurden noch nicht ausgewertet.

Damit der Vergleich weniger von einer einzigen Lernrate für die
neu initialisierten Ausgänge abhängt, trainieren wir die Referenz
erneut vom vortrainierten Zustand. Mit gleichem Startwert, gleicher
Datenfolge und sonst unveränderten Bedingungen erhalten die zwei
neuen linearen Ausgänge die zehnfache Lernrate des Grundmodells,
also in der Spitze 0,0003. Vor der Berechnung der Prüfzahlen
das Maximum vollständig richtiger Entwicklungssätze beider
Referenzläufe wählen. Bei Gleichstand den ersten Lauf verwenden.
Beide Prüfresultate getrennt nennen. Es bleibt ein Vergleich mit
dem hier angepassten Encoder ohne Aussage über alle Sprachmodelle.
