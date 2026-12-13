# Zusatzversuch zur gewünschten Antwortlänge

Festgelegt nach der Hauptauswertung. Auf dem deutschen MLQA-Test
blieb der Gewinn im mittleren Wort-F1 unsicher, die exakte
Übereinstimmung ging zurück. Die gemeinsame Ausgabe war im Mittel
8,02 normalisierte Wörter lang. Die Referenzen hatten im Mittel
3,14 Wörter. Bei 2 024 Fragen mit höchstens einem Referenzwort
erreichte der bisherige Leser 40,6 Wort-F1 und die gemeinsame
Auswahl 37,9. Diese Beobachtung begründet eine neue Hypothese.
Die Hauptauswertung bleibt unverändert.

Der Kurzmodus soll auf Wunsch eine knappe Stelle bevorzugen.
An beiden Lesern, ihren Eingangsdaten und den je 32 stärksten
Vorschlägen ändert sich nichts. Bei gleicher Gewichtung beider
Leser erhält pro Vorschlag dessen exponentieller Potenzialwert
zusätzlich den Faktor L⁻ᵝ mit der Zahl L seiner Textpositionen.
Als Nutzen verwenden wir (1 − α) · Dice + α · identische Grenzen.
Zur Wahl stehen nur die ursprünglichen Vorschläge.

Die Wahl der Einstellung verwendet ausschließlich die
GermanQuAD-Entwicklungsfragen mit ein bis drei normalisierten
Referenzwörtern. 27 Kombinationen mit β aus 0, 0,5 und 1,
α aus 0, 0,25 und 0,5 sowie Temperatur 0,5, 1 und 1,5, in
dieser Reihenfolge. Höchster Wort-F1 auf dieser Teilmenge, bei
Gleichstand die erste Einstellung. Die Frage und der gewählte
Modus sind die einzigen Vorgaben bei der Anwendung. Die wahre
Länge ist dort unbekannt.

Die erstmalige Auswertung für diese Zusatzfrage verwendet **alle
512 deutschen Fragen des separaten MLQA-Entwicklungsteils** aus
281 weiteren Artikeln. Die Texte und Artikel dieses Teils sind vom
bereits betrachteten Test getrennt. Ihre Antworten wurden bisher
nicht ausgewertet. Primär vergleichen wir den Wort-F1 auf allen 512
Fragen mit der bereits eingefrorenen gemeinsamen Entscheidung.
Zusätzlich nennen wir exakte Antworten, Längen, Einzelverfahren,
die offiziellen Werte und getrennte Gruppen nach tatsächlicher
Referenzlänge. 2 000 gepaarte Ziehungen ganzer Artikel mit
Zurücklegen, Startwert 8302. Die Entscheidung für dieses Experiment
erfolgte nach Kenntnis der anderen MLQA-Ergebnisse. Sie lässt
keine Aussage über die unveränderte Hauptmessung hinaus auf dem
offiziellen Test zu.
