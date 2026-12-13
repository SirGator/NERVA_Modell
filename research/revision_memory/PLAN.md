# Kann NERVA eine eigene Antwort korrigieren?

Die erste Studie zu Satzrollen ist abgeschlossen. Ihre Ergebnisse auf
QA-SRL und QAMR sind bekannt. Neue Auswertungen auf diesen Tests sind
Folgeanalysen. Wir benutzen die unveränderten Entwicklungsgewinner
des ersten Versuchs und ihre acht bestbewerteten selbst gefundenen
Textstellen. Der zweite Leser darf nie eine weitere Stelle von außen
bekommen. Bei einer fehlenden Lösung bleibt der Fall in der Wertung.

## Vor der neuen Lehre

Die ursprüngliche Entwicklung jedes Korpus wird nach ganzen Sätzen
per festem Hash im Verhältnis 4 zu 1 in Unterricht und Kalibrierung
geteilt. Die erste Stufe wurde bereits nach der ursprünglichen
Entwicklung gewählt. Der neue Unterricht ist damit zusätzlich
beaufsichtigt. Test, GS und Eingaben der Referenz bleiben unberührt.
Zusätzlich zum unveränderten ersten Rang werden folgende Auswahlen
verglichen.

1. Nur die Reihenfolge und die Abstände der ersten Stufe.
2. Eigenschaften der angebotenen Stellen mit ihren Grenzen und dem
   Umfeld, ohne die konkrete Frage und ohne den Wert der ersten Stufe.
3. Frage, Umgebung und Eigenschaften der angebotenen Stellen.
4. Frage, Umgebung, Eigenschaften der Stellen und erste Bewertung.

Jede gelernte Auswahl wird einmal direkt und einmal mit einem
Mindestvorsprung vor der ersten Antwort ausgewertet. Gleichstand mit
der ersten Wahl bedeutet Beibehalten. Die Kalibrierung wählt nach
exakten Treffern, bei Gleichstand nach weniger Wechseln, dann nach
der angegebenen Reihenfolge. Zum Kandidatenkreis gehört die unveränderte
erste Wahl. Das Vorabverfahren zur Auswahl darf nach der Bewertung
nicht geändert werden. Auf Test treffen ohne Abstimmung zwischen
Fragen. Neben richtigen Stellen zählen Gewinne und Schäden,
falsche Wechsel zwischen zwei Fehlern, vollständige Paare und neue
Frageformen. Paardifferenzen mit Wiederziehungen ganzer Sätze.

## Neue Absätze

SQuAD 2.0 ist ein eigener Test auf längeren Texten mit Fragen, die
durch den Absatz nicht beantwortbar sind. Wir verwenden ganze Absätze
und lernen von Grund auf mit NERVA. Der ursprüngliche Trainingssatz
wird nach Artikeln auf Erzeugung der Vorschläge, Lehre der Auswahl
und Kalibrierung aufgeteilt. Die offizielle Entwicklung bleibt die
zurückgehaltene Prüfung. Alle Fragen zählen. Weder die vorgeschlagenen
falschen Antworten der Annotation noch Artikelüberschriften, Nummern
oder Quellen gehen ins Netz ein. Kein externer Textencoder.

Bei vorgegebenem Absatz die Messung der Antwortqualität auf
beantwortbaren Fragen von der Erkennung unbeantwortbarer Fragen
trennen. Beide trivialen Vergleiche (immer antworten und immer
zurückhalten) ausweisen. Reine Exact-Match-Optimierung kann
übermäßige Enthaltung belohnen. Die gewählte Enthaltungsgrenze
soll bei der Kalibrierung mindestens 75 % der beantwortbaren Fragen
zur Antwort zulassen und unter dieser Nebenbedingung möglichst viele
richtige Zurückweisungen ermöglichen. Unabhängig davon den normalen
SQuAD-F1-Wert berichten. Festgehaltene Positionen und Textausgaben
nach jeder Stufe zunächst getrennt speichern. Die zur Prüfung
bestimmte Annotation erst zum Bewerten öffnen.

Als lokale Referenz Qwen2.5-Coder 7B auf 192 vorab durch den Hash
der Fragekennung (Saat 21019) gewählten verschiedenen Prüfabsätzen
ohne Beispiele oder Lösungshinweise. Die Auswahl erfolgt ohne
Kenntnis der Antwortbarkeit. Als Ausgangswert für die Interpretation
auch die Häufigkeit unbeantwortbarer Fragen berichten.
