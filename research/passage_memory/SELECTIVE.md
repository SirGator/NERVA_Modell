# Antwortauswahl und Unsicherheitsanzeige

Vor der ersten Auswertung offizieller Testantworten. Ein kleiner
Vorsprung vor der zweitbesten Textstelle kann auf mehrere plausible
Antworten hinweisen. [Kamath, Jia und Liang](https://aclanthology.org/2020.acl-main.503/)
motivieren die getrennte Prüfung der Trefferquote und des Anteils
beantworteter Fragen. Unsere einfache Variante misst den Abstand
der beiden höchsten Endwerte einschließlich Konkurrenten am selben
Endwort. Mehrfach vorhandener identischer Text an verschiedenen
Positionen zählt als Konkurrenz.

Wir wählen pro Leser vor der Testauswertung den Median des Abstands
auf den 977 Entwicklungsfragen als Anzeigeschwelle. Dann berichten
wir F1, exakte Übereinstimmung und Zahl der Beispiele oberhalb und
unterhalb dieser Schwelle. Alle Fragen bleiben im Hauptergebnis
enthalten. Dieser Versuch ist eine Diagnose. Weder der Abstand noch
die Schwelle lassen sich als verlässliche Fehlerwahrscheinlichkeit
deuten. Der Datensatz enthält Fragen mit vorgesehener Antwort.
Ob eine Antwort überhaupt im Text steht, ist eine andere Aufgabe.

Für die Negativkontrolle wechseln wir innerhalb derselben Passage
zyklisch zur Frage der nächsten ID. Bei gleichen Fragewortlauten
oder einer einzigen Frage entfällt das Beispiel nur für diese
Kontrolle. Geprüft wird die Änderung der Ausgabe sowie ihre
Übereinstimmung mit den alten Referenzen. Als einfache Vergleichswerte
dienen die ersten sechs Worteinheiten und die nach Überlappung mit
der Frage bestbewertete Satzeinheit. Beide haben keinen Zugang
zu Referenzantworten.
