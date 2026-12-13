# Vergleich bei identischer Bildabschrift

Zusatzversuch nach den ersten Zeichenfehlerraten und vor der
Auswertung der Fragen. Eine Frage pro Artikel, entsprechend
der [früher festgelegten Auswahl](../passage_memory/COMPARISON.md)
von 48 GermanQuAD-Fragen. Festgelegt ist die dritte Schrift
Adwaita Sans mit der ursprünglichen linearen Kennlinie. Diese
Schrift kam in keiner Auswahlphase vor.

Beide Fragenleser erhalten genau die Abschrift desselben
unveränderten visuellen Lesers und die gleiche getippte Frage.
Das lokale Qwen2.5-Coder 7B erhält die bisherige Aufforderung,
den kürzesten vollständigen wörtlichen Ausschnitt zu liefern.
Temperatur null, Startwert 71, höchstens 256 neue Tokens,
8 192 Kontextplätze und sechs CPU-Threads. Nicht abgeschlossene
Antworten zählen als leer. Es wird kein Antworttext nachträglich
gekürzt oder korrigiert. Ausgewertet wird die gepaarte Differenz
des Wort-F1 über alle 48 Fälle mit 2 000 Bootstrap-Ziehungen,
Startwert 10142, sowie die exakte Übereinstimmung. Diese
Stichprobe ist klein und vergleicht nur die Auswahl der Antwort
bei einem gemeinsamen Bildeingang. Qwen sieht die Abschrift,
kein Seitenbild. Es wird keine Aussage zur gesamten heutigen
Modellklasse abgeleitet.
