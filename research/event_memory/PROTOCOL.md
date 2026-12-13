# Vorhersage und Vergleich

Nach dem Entfernen überlappender Sätze sind in beiden Tests alle
994 verbliebenen Satzgruppen aus QA-SRL GS auch in QA-SRL Bank
enthalten. GS ist eine zweite Annotation, keine weitere unabhängige
Stichprobe. Die Testfragen werden getrennt ausgewertet.

Zur lokalen Referenz Qwen2.5-Coder 7B erhält jedes Modell dieselben
einzeln gestellten Fragen. Kein Verbhinweis, keine Beispiele und
keine vorgegebenen Antwortmöglichkeiten. Im Bank-Test die ersten
96 Fragen aus verschiedenen Satzgruppen nach dem Hash von 20001
und Fallkennung verwenden. Daneben 32 weitere Satzgruppen mit je
zwei Fragen und zwei disjunkten Antworten zum selben Ereignis,
mit unverändertem Text und zwei Ersetzungen. Einmal unbekannte
Namen anstelle der beiden Antworttexte, einmal dieselben Namen
vertauscht. Verb und übriger Text bleiben gleich. Beim Vergleich
der Antworten zählt die Wortfolge nach Kleinschreibung und einheitlicher
Worttrennung, zusätzlich die wörtliche Ausgabe. Bei der freien
Spannenwahl im Gesamtversuch zählen die tatsächlichen Positionen.

Die Bildung der Zusatzproben braucht die Textgrenzen aus der
Annotation. Die Modelle erhalten nur die so entstandenen Texte und
Fragen. Die Elternfälle werden in der Zusatzprobe nicht zum Trainieren
benutzt. Die regulären Testantworten werden erst nach der
Entwicklungsentscheidung bewertet.
