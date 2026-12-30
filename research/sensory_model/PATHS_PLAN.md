# Holen zwei Abrufhilfen dieselben alten Antworten zurück?

Die [Begrenzung der Gewichte](question_recall.md) brachte auf
24 Starts vor allem alte Antworten in der Ansicht `joint`
zurück. Die [Erhöhung der Vorhersageschwelle](question_shift.md)
half in der offenen Suche in `bold`. In der anschließenden
Serie auf den Starts 31530 bis 31553 zeigte die erste Auswertung
195 Rückkehrfälle in `bold` und 30 in `joint`. Die Gruppen
enthalten bisher unterschiedliche Netze.

## Dieselben Lernstände

Wir nehmen 24 neue Starts von 31580 bis 31603. Jede Schaltung
enthält 675 Zellen und 20.192 Kontakte. Beim Lernen gilt die
große Gewichtsgrenze pro Ziel. Wir verwenden die Reize und
Aufgaben des [Schwellenversuchs](SHIFT_PLAN.md).

Vier Modelle je Start und Zuordnung der zweiten Fragen lernen
zunächst 96 Mal an w und g. Je zwei Vorgeschichten lernen
entgegengesetzte Antworten auf dieselben Bilder. Danach sehen
sie dieselben 192 Beispiele einschließlich der Bewegungen mit
u und f. In einem zweiten Durchgang sind u und f vertauscht.
Vor den folgenden getrennten Messungen müssen die Lernimpulse,
Zwischenstände, Gewichtsgrenzen und endgültigen Gewichte jeweils
exakt übereinstimmen.

| Abruf | Änderung auf der Messkopie |
|---|---|
| Ausgangszustand | Keine |
| Schwelle | Alle 32 Vorhersageschwellen um 0,55 anheben, alle Kontakte unverändert |
| Grenze | Gewichtssumme pro Frageelektrode über Auswahl und Vorhersage auf 1,3 begrenzen, alle Motorverbindungen unverändert |

## Was zählt

Ein Fall besteht aus einem Zeichenpaar, einer Ansicht und einer
Zuordnung von u und f auf einem Start. Bei sechs Paaren und
drei Ansichten ergeben sich 36 Fälle pro Start. Eine Rückkehr
verlangt, dass beide Vorgeschichten die eigene Regel zunächst
beherrschen, nach dem Weiterlernen beide daran scheitern und
beim jeweiligen Eingriff beide wieder ihre eigene Antwort
zeigen. Beide Bedeutungen, beide Anordnungen und leere Positionen
müssen stimmen. Alle 864 Fälle bleiben im Nenner.

Wir ordnen jeden Fall genau einer von vier Gruppen zu. Die
alte Regel kehrt nur bei der höheren Schwelle, nur bei der
Gewichtsgrenze, bei beiden oder in keinem der beiden Versuche
zurück. Die Ergebnisse sind für jeden Start, jede Ansicht und
beide Zuordnungen getrennt zu berichten.

1. Wir erwarten für jeden Eingriff mindestens fünf Prozent
   aller Fälle mit Rückkehr ausschließlich durch diesen Eingriff
   und jeweils mindestens zwölf Starts mit solchen Fällen.
2. In `bold` erwarten wir einen Vorteil der Schwelle, in
   `joint` einen Vorteil der Gewichtsgrenze. Beide Unterschiede
   sollen mindestens zehn Prozentpunkte der jeweiligen 288
   Fälle ausmachen und auf mindestens zwölf Starts in die
   erwartete Richtung gehen.

Für die innere Auswahl der bekannten Zeichen und die Übertragung
auf Paare aus h, r und y berichten wir dieselben vier Gruppen
ohne zusätzliche Entscheidungsgrenze. Ebenso prüfen wir die
gleichzeitige Verfügbarkeit der neuen Regel in beiden
Vorgeschichten. Die Zahl der Fälle, die mindestens einmal
zurückkehren, beschreibt die Reichweite zweier getrennter
Messungen. Ein Netz müsste vor einer Anfrage selbst erkennen,
welcher Eingriff helfen könnte. Das wird hier nicht geprüft.
