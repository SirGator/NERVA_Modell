# Zusatzfrage nach Sichtung der Ergebnisse

Der erste Versuch ließ 232 XQuAD-Fragen und 318 GermanQuAD-Fragen
ohne sichere Entscheidung über die ganze Sammlung. Diese Zählung
steht seit der Auswertung fest. Es folgt eine explorative Fortsetzung
mit unveränderten Gewichten, 4 096 als maximalem Abzug, denselben
Suchwerten und demselben Vorrang für die frühere Quelle. Die
Hauptauswertung bleibt unverändert.

Wir öffnen weitere Absätze, bis nach den Modellannahmen kein
anderer mehr gewinnen kann. Erreicht der Sieger den nächsten
Suchwert, endet die Suche. Zusätzlich dürfen wir eine einzelne
Quelle auslassen, wenn sich schon ohne neuronale Antwortauswahl
eine ausreichende Untergrenze für ihren Abzug herleiten lässt.

Der Prüfer kennt vier Gruppen von Signalen erst nach der
Antwortauswahl. Es sind Stärke, Abstand zur Alternative, Länge der
Antwort und Ähnlichkeit der gewählten Stelle mit der Frage. Bei
jeder dieser Größen können nur die ersten null, eins, zwei oder
drei ihrer aufsteigenden Schwellen aktiv sein. Die für diese
Quelle günstigste Teilsumme ist eine obere Schranke für ihren
Beitrag. Alle anderen Merkmale lassen sich vor der Antwortwahl
aus den beiden Texten berechnen. Wir runden Gewichte einzeln nach
oben und addieren einen Spielraum größer als die vom nativen
Leser geprüfte Abweichung von 0,0001. Wir kontrollieren die
Schranke an allen bereits gelesenen Kandidaten im Vergleich über
acht Absätze, an allen weiteren tatsächlich gelesenen Kandidaten
und am ersten ausgelassenen Kandidaten jeder betroffenen Frage,
sofern vorhanden.

Die billiger geprüften Texte werden gesondert gezählt. Diese
Prüfung selbst braucht Zugriff auf Wortmerkmale. Messgrößen
sind geänderte Quellen und Antworten, zusätzlicher Aufwand und die
Änderung des Wort-F1 bei paarweise unveränderten Fragen. Es wird
kein weiterer Parameter an den Ergebnissen ausgewählt.
