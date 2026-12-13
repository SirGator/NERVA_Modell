# Wann fehlt dem Leser ein Beleg?

Die 2 204 Fragen im GermanQuAD-Test haben vorgesehene Antworten.
Der [Datensatz Integreat QA](https://huggingface.co/datasets/digitalfabrik/integreat-qa)
von Digitalfabrik enthält auch Fragen mit leerer Antwortmenge.
Die Fragen wurden modellgestützt erzeugt und die Antwortsätze manuell
markiert. Die Autoren beschreiben das Verfahren in
[Kleinle, Prange und Friedrich, 2024](https://aclanthology.org/2024.konvens-main.25/).
Wir verwenden den veröffentlichten Datenstand mit 906 Fällen unter
CC BY 4.0, davon alle 666 deutschen Fälle. Davon haben 530 mindestens
eine markierte Zeile und 136 keine. Die Messung betrifft ausschließlich
die Datenannotation. Sie ist keine fachliche Beratung oder rechtliche
Einordnung der Beispiele.

## Vorabplan

Wir prüfen die Unterscheidung zwischen vorhandenen und fehlenden
Antworten. Als Ziel wird ausschließlich die Angabe verwendet, ob die
Liste der markierten Sätze leer ist. Die Vollständigkeit einer
extrahierten Textantwort ist eine andere Aufgabe. Der ausgesuchte
GermanQuAD-Leser mit festen MiniLM-Eingangsvektoren bleibt unverändert.

* Vergleich einer stets positiven Aussage und einer Ablehnung bei
  kleinem Abstand der zwei besten Textstellen. Deren Grenze stammt
  ausschließlich von den Entwicklungsartikeln in GermanQuAD.
* Ein eigener linearer NERVA-Ausgang lernt eine Assoziation zu
  den beiden Zuständen. Als Eingabe dienen Aktivierung und Abstand,
  die Übereinstimmung von Fragewörtern mit dem Text, die Ähnlichkeit
  von Wortdarstellungen und die Textlängen. Dieselbe Regel wird
  getrennt auf den Aktivierungswerten, den Oberflächenmerkmalen,
  den Vektorähnlichkeiten und auf allen Merkmalen gemeinsam geprüft.
* Fünf Teilmengen. Gleiche Seite, identischer bereinigter Text oder
  identische bereinigte Frage verbinden Fälle zu einer Gruppe.
  Die Zuordnung erfolgt nach SHA-256 der kleinsten ID einer Gruppe
  modulo fünf. Für jede Gruppe werden nur die übrigen vier Teilmengen
  zum Lernen benutzt. Jedes Beispiel wird genau einmal ungesehen
  beurteilt. Die Standardisierung erfolgt je Eingangsmerkmal nur aus
  der jeweiligen Lernmenge. Keine Änderung der Formel anhand der
  erreichten Werte.
* Zielwerte +1 bei belegten, −1 bei unbelegten Fragen. Jeweils
  gleiches Gewicht für beide Klassen beim Unterricht. Korrektur der
  synaptischen Beiträge durch den normierten lokalen Fehler, feste
  Reihenfolge per Startwert 5234, 20 Durchgänge, danach Mittelwert
  der Gewichte der letzten zehn Durchgänge. Grenze null.
* Hauptmaß ist der Mittelwert der Erkennungsraten beider Klassen.
  Zusätzlich Treffer je Klasse, Art der Fehler und Rangordnung der
  Bewertungen. Das spätere Demonstrationsmodell darf an allen 666
  Beispielen lernen. Es erhält keinen eigenen Testwert auf diesen Daten.
  Das ist ein neuer Versuch mit fünf Gruppen und einer eigenen Regel.
  Die Zahlen sind nicht direkt mit dem publizierten Versuch vergleichbar.
