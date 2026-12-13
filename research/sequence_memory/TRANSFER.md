# Transfer auf andere Satzformen und Vergleich vor Ort

Vorabplan nach dem Wortlernen. Das gemeinsame Modell verwendet alle
19 Zusatzwörter aus dem Unterricht mit 48 Geschichten sowie allein
„behält“ und „hinterlegt“ aus der kleinsten passenden Lerneinheit
mit zwei Paaren. Die übrigen 16 neuen Vektoren dieser Einheit gehören
zu wiederholten Fantasienamen und bleiben für dieses Modell weg.
Die Auswahl erfolgt nach dem Wortlernen. Der folgende Test hat weder
für die Auswahl noch für das Lernen Daten geliefert.

Vier neue Geschichten mit echten deutschen Ortsnamen und fünf Fragen je
Geschichte. In jeder Geschichte wird ein Objekt abgelegt und eines
weitergetragen. Je zwei Fassungen schildern denselben Verlauf. Die
erste mischt Formen aus den bisherigen Versuchen. Die zweite stammt
aus frei verfassten Sätzen mit Ortsangaben, Pronomen oder alternativen
Verben. Alle Sollantworten und Texte werden vor dem ersten Aufruf
beider Systeme festgeschrieben. Je Fassung gibt es 20 Antworten,
aber nur vier unabhängige Handlungsverläufe. Keine Hochrechnung.

Vergleich von Basisleser, erweitertem Leser und dem lokal verfügbaren
Qwen2.5-Coder 7B. Das Sprachmodell erhält dieselben Geschichten und
Fragen sowie einmal pro Anfrage eine deutsche Erklärung des Formats
mit Beispielen aus anderen Situationen. Es erhält keine weiteren
Trainingsdaten. Der Leser hat zuvor 6 144 aufgabenspezifische
Trainingsgeschichten und gegebenenfalls den Zusatzunterricht erhalten.
Das ist ein Vergleich der vorliegenden Systeme mit verschiedenem
Vorwissen. Er misst weder gleiche Rechenbudgets noch die Leistungsgrenze
eines allgemeinen Sprachmodells. Alle Aufrufe sind voneinander unabhängig.

Primär zählt die gesamte Folge der Wörter und Satzzeichen mit korrektem
Abschluss. Zusätzlich zählen wir die genaue geordnete Folge aller
genannten Orte aus der festen Liste des Tests, unabhängig von Großschreibung
und Satzbau. Bei einer Frage ohne Information muss „unbekannt“ ohne
Ortsnennung vorkommen. Das erfasst einige Formatabweichungen, kann aber
eine Negation oder eine Verwechslung der Personen übersehen. Deshalb
auch die Einzelantworten aufbewahren. Beiden Systemen ist die Liste
bei der Vorhersage unzugänglich.
