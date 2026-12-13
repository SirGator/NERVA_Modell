# Vorabplan zur Wahl zwischen Lesen und Rechnen

Stand vor der Auswertung. Der [bisherige Leser](../support_memory/RESULTS.md)
konnte oft schon an der Textsorte erkennen, welchen Speicher er verwenden
sollte. Wir prüfen, was bei verschiedenen Fragen **am selben Absatz**
möglich ist. [DROP](https://aclanthology.org/N19-1246/) stellt dafür
englische Textaufgaben. [Kontrastfragen](https://aclanthology.org/2020.findings-emnlp.117/)
prüfen kleine Änderungen der Frage.

## Ziele

* Hauptvergleich auf allen 9.536 Fragen der öffentlichen Entwicklungsmenge.
  Exakte Treffer des kombinierten Lesers gegen jeweils die erste Wahl
  des bisherigen Sachlesers und des neuen, auf DROP trainierten Lesers.
  Wort-F1 nach DROP ergänzen. Gleiches Vorgehen auf den 947 Varianten
  der getrennten Kontrastdatei. Keine Testauswahl nach Antworttyp.
  Lösungen erst nach Festlegung der Vorhersagen bewerten.
* Verwenden darf der Leser den Absatz und die Frage. Beim Lernen ist
  die Endantwort bekannt. Keine Kennzeichnung des richtigen Rechenwegs,
  der Textsorte oder des geeigneten Lesers. Keine Erzeugung zusätzlicher
  Vorschläge aus Testlösungen. Ziffern, Rechenoperationen und
  Textmerkmale sind vorgegeben. Die Wahl der Operation und der beteiligten
  Stellen muss der Leser lernen.
* Einerseits Textvorschläge der alten und der angepassten ersten
  Wahl. Andererseits Zahlen aus dem Absatz, kleine Zählwerte und
  berechnete Vorschläge wie Summe und Differenz. Mehrere Wege zum
  gleichen Ergebnis beim Lernen erlauben. Die jeweils beteiligten
  Textstellen für die Diagnose aufzeichnen. Ein Treffer durch bloße
  Zahlengleichheit ist kein Nachweis des Rechenwegs.
* Kontrolle bei festgehaltenen Vorschlägen durch Beschränkung der
  Wahl auf Lesen oder auf Zahlen. Prüfen, wie viel sich allein durch
  die Wahl je Frage gegenüber einer einzigen Wahl je Absatz gewinnen
  lässt. Gewinne und Schäden getrennt, 95-%-Intervalle durch 4.000
  gepaarte Ziehungen ganzer Texte. Zusätzlich eine nachträgliche
  Obergrenze mit Kenntnis der Lösungen und eine Auswertung bei
  verschiedenen erforderlichen Antworten am selben Absatz.
* Unabhängige Prüfung durch gezielte Änderungen der Zahlen bei
  gleicher Formulierung. Neue Werte und Vorlagen zum Prüfen verwenden.
  Beide Antworten müssen stimmen. Das Zusammenwirken gelernter Auswahl
  und fest vorgegebener Rechenoperationen von einer allgemeinen
  Fähigkeit zum Rechnen abgrenzen.

## Verfahren

Doppelte Texte nach Vereinheitlichung von Leerraum und Großschreibung
aus dem Training entfernen, sobald sie auch in einer der beiden
Prüfungen vorkommen. Bei mehr als 1.024 Texttokens auf die ersten 1.024
begrenzen. Bei Fragen höchstens 64 Tokens. Kein Ausschluss langer
Prüfbeispiele. Eine doppelt vergebene Kennung in der Entwicklungsmenge
hat zwei fast identische Fragen. Die erste Vorhersage je Kennung
für beide verwenden, damit die öffentliche Auswertung anwendbar bleibt.
Bei der Kontrastdatei sind die ursprünglichen Lösungen des versteckten
Tests nicht verfügbar. Die Gruppen der Varianten getrennt untersuchen.

Die Vorhersagen des neuen Textlesers für seinen eigenen Unterricht
durch Auslassen ganzer Absätze gewinnen. Die endgültigen Gewichte
dürfen alle verbleibenden Trainingsbeispiele verwenden. Die spätere
Auswahl wird auf diesen Vorschlägen und den ohne Lösungswissen
erzeugten Zahlenwegen gelernt. Abweichungen und Folgeversuche gesondert
berichten.

Als lokale Referenz Qwen2.5-Coder 7B, dieselben Einstellungen wie
[zuvor](../support_memory/REPRODUCE.md), mit Aufgabenanweisung ohne
Beispiele. Je eine Frage pro Text. Über feste Prüfsummen 192 Fragen
aus der Entwicklungsmenge und 64 Kontrastfragen bestimmen. Höchstens
3.400 Byte für die gesamte Anweisung. Frage, Absatz und verfügbares
Textfenster sind identisch. Keine vorgegebenen Antwortmöglichkeiten.
