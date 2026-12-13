# Vorabplan zur Freigabe einer konkreten Antwort

Der alte Absatzleser, seine Prüfer für Beantwortbarkeit und für richtige
erste Antworten bleiben fest. In [LR-0064](../revision_memory/RESULTS.md)
sieht die Ausgaberegel die erste Stelle, selbst wenn der zweite Leser
eine andere wählt. Die Annotationen der beiden neuen Prüfbestände werden
erst nach dem Schreiben der Entscheidungen ausgewertet.

## Hypothese und Maß

Kann NERVA bei gleicher Anzahl sichtbarer Antworten mehr richtige
Antworten liefern und zugleich weniger unbelegte Aussagen machen?
Der Nutzen gegenüber Enthaltung ist +1 für die richtige Antwort, −1
bei fehlender Lösung und 0 für eine falsche Antwort auf eine lösbare
Frage. Anzahl, richtige Ausgaben und unbelegte Ausgaben einzeln ausweisen.

Hauptvergleich auf den festen Vorschlägen des Absatzlesers bei so
vielen Ausgaben wie beim alten Standard. Zusatzvergleiche bei einem
Viertel und der Hälfte aller Fragen (abgerundet) und bei der
Ausgabezahl der früheren vorsichtigen Regel. Jeder Leser sortiert
nur nach seinen Werten. Gleichstand löst die Eingabereihenfolge.
Zusätzlich für einzelne Fragen die Grenze mit derselben Ausgabemenge
wie der Standard in der SQuAD-Kalibrierung festhalten. Vergleich
mit Enthaltung, Abstand, den beiden alten Lesern und folgenden
Ablationen der neuen Regel.

* Nur interne Werte der beiden Leser und Abstände der Stellen.
* Nur die Frage, zur Diagnose sprachlicher Abkürzungen.
* Text und Frage ohne die gewählte Stelle und ohne alte Bewertungen.
* Text, Frage und erste bzw. tatsächlich gewählte Stelle bei gleichen
  internen Werten. Die tatsächliche Stelle ist die Hauptvariante,
  auch wenn ein anderer Versuch gewinnt.

Die beiden neuen Ausgänge lernen Zielsignale für eine richtige Ausgabe
und für eine fehlende Lösung. Für die Lehre werden die 130 früheren
Artikel dreifach geteilt. Bei jedem Durchgang die zweite Wahl und beide
alten Belegwerte nur auf den jeweils anderen Artikeln trainieren. Die
feste erste Auswahl war auf nochmals anderen Artikeln trainiert.
Gemeinsame alte Kalibrierungsparameter bleiben gleich. Keine
Lösungsstellen in den Vorschlägen ergänzen.

## Übertragung

* SQuAD 2.0 vollständig als Folgeanalyse. Artikel gemeinsam ziehen,
  wenn Unsicherheit von Unterschieden geschätzt wird. Auch die 192
  Fragen mit vorhandenen Qwen-Antworten wieder auswerten.
* SubjQA test aller sechs Bereiche als neue Prüfung auf fremden Texten.
  Gleiche Frage zum gleichen Text nur einmal zählen. Leere Stimmen
  bzw. ANSWERNOTFOUND sind keine Lösung. Bei mehreren Annotationen
  Hauptanalyse mit mindestens einer Antwort, zusätzlich strikte
  Mehrheit. Immer die ersten 1.024 Texttokens verwenden und alle
  Fragen werten. Ganze Rezensionen beim Wiederziehen zusammenlassen.
  Vergleich mit derselben lokalen Qwen-Referenz und demselben
  Aufgabenwortlaut auf je 20 über einen Hash (22019) bestimmten
  verschiedenen Rezensionen pro Bereich. Nur Beispiele, die insgesamt
  in den Referenzkontext passen. Keine Auswahl nach Lösung.
* WikiQA test als unabhängige Prüfung der Auswahl eines **Belegsatzes**.
  Die Alternativen eines Suchanliegens zusammenhalten. Für die
  Übertragung die Belegwerte jeder Alternative einzeln auslesen.
  Neben der Wahl des ersten Satzes eine inhaltliche Überlappung
  als Vergleich. Trefferrang und durchschnittliche Präzision auf
  Fragen mit Lösung und richtige erste Sätze über alle Anfragen.
  Die Satzmarkierung sagt nichts über die Wortgrenzen der Antwort.
* Getrennt von der Übertragung eine Anpassung mit derselben Lernregel
  an die jeweiligen Trainingsdaten untersuchen. Für SubjQA gleiche Texte,
  für WikiQA gleiche Fragen und Dokumenttitel wie in der Prüfung
  schon bei der Lehre ausschließen. Jede angepasste Variante getrennt
  ausweisen. Keine testabhängige Wahl eines Gewinners.

Der Vorversuch wurde bereits auf SQuAD ausgewertet. Wiederholte Nutzung
der Kalibrierung und anderer Artikel desselben Bestands liefert keine
neue unabhängige Prüfung. Die beiden neuen Aufgaben haben jeweils eine
andere Verteilung. Ein Gewinn auf einer Aufgabe impliziert keinen
Gewinn auf der anderen.
