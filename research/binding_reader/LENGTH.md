# Nachkontrolle zur Länge des Zitats

Die vier Kreuzvergleiche der [dritten Bedingung](HELD.md) sind
bereits bekannt. Auf XQuAD und MLQA half der Abfall sogar bei
konstant trainierten Gewichten. Wir prüfen deshalb explorativ eine
verbleibende Erklärung. Wie viel der Verbesserung ist mit einer
reinen Längenpräferenz im jeweiligen Fenster erreichbar?

Auf beiden gekoppelten Trainings und allen drei Textmengen halten
wir Frage, Fenster, Encoderströme, Einzelwerte der Ränder und
Bewertung der leeren Alternative fest. Für jede mögliche Länge
ermitteln wir innerhalb desselben Fensters den Mittelwert der
zeitlich gekoppelten Zusatzbeiträge über alle gleich langen Zitate.
Jedes dieser Zitate erhält dann genau diesen Mittelwert. Das
erhält den mittleren Beitrag jeder Länge in jedem Fenster und
entfernt die Bevorzugung konkreter Paare innerhalb einer Länge.
Für eine nur einmal vorkommende Länge bleibt der Wert identisch.
Es gibt keine Anpassung anhand von Sprachdaten oder Zielantworten.

Die Rechnung ist analytisch in doppelter Genauigkeit. Wir prüfen
vor der Mittelung jeden Sieger gegen die ursprüngliche Zellrechnung.
Wir bewerten die Ergebnisse mit demselben Wort-F1 und denselben
gepaarten Artikelziehungen. Die Kontrolle darf je Frage und Fenster
eine andere Längenfunktion nutzen. Sie ist keine vorab gelernte
globale Längenregel und ist als Diagnose gedacht.
