# LR-0083 · Folgeprüfung zum Leitungstakt

Festlegung nach Sichtung der vollständigen Hauptreihe, vor den neuen
Starts. Bei lokal veränderlichen Leitungszeiten lagen in 37 von 46
Fehlschlägen der sauberen Endkette mindestens vier Zellen der zuerst
verfehlten Zielgruppe im 32-ms-Probenverlauf vor. Innerhalb des zugehörigen
±700-µs-Fensters waren es weniger. An 7166 der netto veränderten Kontakte
wuchs die Verzögerung, an 279 sank sie. Die lokale Regel nähert die
Übertragung der späteren zweiten Stimulation an. Möglicherweise verschiebt
sich der Takt bei einer Verzögerungsgrenze von 1800 µs pro Kontakt.

Zwei getrennte Bestätigungsreihen 83021–23 × 8321–22 und
83031–33 × 8331–32. Je sechs Sitzungen und 24 Pfade. Aus der Hauptreihe
werden die vier AESM-Arme vollständig wiederholt, jeweils gleiche
Delay-Streuung von ±300 um 1500. Auswertung derselben Spikes auf zwei
vorab festgelegten Zeitrastern. Wie bisher 2500, 4000, 5500 sowie einziges
zusätzliches Raster 2800, 4600, 6400, beide mit ±700 µs. Keine Schätzung
des Taktes aus den neuen Antworten. Die zusätzlichen Zeitpunkte verändern
die Interpretation möglicher Stufen aufgrund anderer Überlappungen mit
den physischen Laufzeiten. Die alte Prüfung behält ihr Ergebnis.

Als primäres Kriterium je Serie mindestens 25 Prozentpunkte Vorteil im
strengeren strict_prior für adaptive Leitung am zweiten gegenüber dem
ersten Raster. Der Rastereffekt muss außerdem um mindestens 25 Punkte
größer als bei fester Streuung mit STDP sein. Jeweils positive untere
95-%-Grenze im gleichen gepaarten Bootstrap wie in PLAN.md. Zusätzliche
Vergleiche mit Zeitregel allein und Permutation, Intervention, Vergleich
adaptiv am zweiten Raster gegen fest am ersten. Diese Diagnose prüft die
Abhängigkeit vom externen Takt. Ein endogener Decoder bleibt offen.

Getrennt auf denselben Starts die feste einheitliche Leitung
(alle Kontakte 1500 µs) mit Paarabstand 1700 gegenüber den ursprünglichen
2000. Erwartet mindestens zehn Prozentpunkte mehr strict_prior in beiden
Serien mit positiver unterer Intervallgrenze. Maßgeblich ist die exakte
ursprüngliche Auslese. Kein Fit, keine Kombination mit Delay-Plastizität.
