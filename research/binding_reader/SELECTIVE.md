# Antworten bei fehlender Quelle

Zusatzversuch nach dem Training des gekoppelten Lesers, während
des Vergleichstrainings und vor der Auswertung der Prüfantworten.
Die übrigen Vergleiche behalten Antwortpflicht. Nur dieser Versuch
untersucht das Auslassen einer Antwort.

## Auswahl

Wir lesen mit dem festgeschriebenen gekoppelten Modell jede
Kombination aus Frage und Text. Das größte Übergewicht des Zitats
gegenüber der leeren Alternative in irgendeinem Fenster bestimmt
den Kandidatenwert. Es gibt keinen erneuten Lernschritt. Bei
Gleichstand gewinnt der kleinere SHA-256-Wert des Textes.
Die Rolle als vorgesehene Quelle wird nicht in den Encoder gegeben.
Wir messen einmal die Quellenwahl unter vier Texten und einmal
die Entscheidung unter den drei Ablenkungen allein. Der
Ablenkungstest entfernt die vorgesehene Quelle. Eine andere
Quelle kann dennoch eine sinnvolle Antwort enthalten.

## Einstellung der Zurückhaltung

Die Schwelle wird nur anhand von [GermanDPR](https://huggingface.co/datasets/deepset/germandpr)
gewählt. Wir nehmen aus dem Trainingsteil alle Fälle mit genau
drei schwierigen Ablenkungen, deren normalisierte Frage in der
GermanQuAD-Entwicklungsmenge und außerhalb der eigentlichen
Lernmenge vorkommt. Fälle mit derselben normalisierten Frage
wie im GermanDPR-Test bleiben ebenfalls draußen. Normalisiert
werden Großschreibung und Leerraum. Für jede dieser Fragen
speichern wir das Maximum der drei Ablenkungswerte. Die Schwelle
ist der kleinste beobachtete Wert, den höchstens fünf Prozent
dieser Maxima strikt übersteigen. Bei Gleichstand mit der
Schwelle wird die Antwort zurückgehalten. Der Zahlenwert wird
vor den Folgemessungen gespeichert.

## Weitere Messungen

* Der deutsche GermanDPR-Test umfasst 1 025 Fragen. Bei der
  Überlappungsprüfung hatten 895 Fragen eine Entsprechung in
  der GermanQuAD-Lernmenge, die übrigen 130 in deren
  Entwicklungsmenge. Wir berichten beide Gruppen getrennt und
  kennzeichnen diesen Vergleich als bekannte Eingaben.
* Auf XQuAD bilden die übrigen 239 Absätze die Auswahl für
  die Ablenkungen. Wir sortieren sie nach BM25 mit k₁ = 1,2 und
  b = 0,75, mit je einem Beitrag pro unterschiedlichem Fragewort,
  bei Gleichstand nach Textprüfsumme. Die drei höchstbewerteten
  bilden die Ablenkungen. Die korrekte Quelle bleibt bei der
  ersten Auswahl ausgeschlossen. Die Suche benutzt keine
  Referenzantwort. Die bereits gespeicherte Ausgabe der
  richtigen Quelle wird wiederverwendet.

Berichtet werden die Häufigkeit einer richtigen ersten Wahl,
die Antwortquote bei vorhandener und bei entfernter Quelle sowie
der Anteil korrekter Quellen unter den zugelassenen Antworten.
Auf XQuAD wird zusätzlich nachträglich ermittelt, wie häufig
eine wörtliche Referenz in einer Ablenkung vorkommt. Die fünf
Prozent sind eine Bedingung für die Einstellungsmenge und keine
zugesicherte Fehlerrate für neue Fragen.
