# Versuch vor dem ersten Lauf festgelegt

Kann die im Objektlabor erworbene Implikation in Programmen für
beschriftete Abhängigkeiten helfen? Kann der Agent anschließend ohne
Funktionsnamen und separate Beispieldatei einen Fehler in einem
Python-Werkzeug lokalisieren und korrigieren?

## Erwerb und Grenzen

* Der erste Sensor liefert Paare, der zweite und dritte liefern
  Mengen von Namen. Alle Eingaben haben die vier Felder `nodes`,
  `edges`, `left` und `right`. Eine Kante zeigt vom Nutzer zu
  seiner Voraussetzung. Es gibt keine Sonderbedeutung einzelner Namen.
* Die drei Messgeräte zeigen indirekte Verbindungen positiver Länge,
  die Voraussetzungen von `left` einschließlich der Startmenge und
  die Nutzer von `right` einschließlich der Startmenge. Der Lerner
  erhält pro Abfrage nur die jeweilige Ausgabe. Er sieht keine Wege.
* Die Sprache enthält u.a. Umkehrung, Identität, Mengenoperationen,
  Bildbildung, Anwendung gespeicherter Klauseln und monoton wachsende
  Schleifen bis zum Stillstand. Keine Bibliothek für Graphalgorithmen,
  keine vorgegebene Traversierung. Eine allgemeine Abbruchbedingung
  wird separat in Lean geprüft. Das Laborwissen ist eine Hypothese.
  Ob die Regel für die neue Bedeutung passt, muss gemessen werden.
* Pro Sitzung höchstens 32 Beobachtungen an höchstens sieben Knoten.
  Die Motorzellen wählen Fragen aus Vorhersagen von Python-Entwürfen.
  Die Koinzidenzschaltung lernt mit Paar-STDP. Nach jeder Sitzung
  werden Gewichte und Code gespeichert und in einem neuen Prozess gelesen.
* Danach ein fehlerhaftes Werkzeug zur Bestimmung der neu zu bauenden
  Module für angeforderte Ziele nach Änderungen. Es erhält lokale
  Tests mit überprüfbaren Ein- und Ausgaben sowie mehrere Funktionen.
  Vor und nach einer Reparatur läuft die unveränderte Testsuite.
  Änderungen nur mit explizitem Schalter und bestandenem Testlauf.
  Der Versuch bleibt eine begrenzte, symbolisch-neuronale Codesuche.

## Auswertung nach dem Einfrieren

* Je Programm alle 512 gerichteten Graphen mit drei Knoten, inklusive
  Schleifen. Für die Mengenfunktionen alle acht Startmengen, für die
  Reparatur alle 64 Paare. Zusätzlich leere Graphen, mindestens 256
  größere Fälle mit neuen Namen bis 64 Knoten, Ketten, Zyklen,
  Verzweigungen und umgeordnete Eingaben. Vergleich mit unabhängiger
  Wegsuche. Primärmaß ist die exakte Übereinstimmung der ganzen Ausgabe.
* Vorher und nachher dieselbe Anwendung zusätzlich auf lokalen
  Lean-Importen aus dem Stand `56eea907` von NERVA_Math messen.
  Die Auswahl von Modulen ist eine Modellierung der Abhängigkeiten.
  Zeitgewinn beim Bau ist kein Messziel.
* Kontrollen ohne Klauseln, ohne Schleife, ohne gespeicherte Programme
  und bei abgeschalteter Plastizität. Bei Widerspruch, erkennbarer
  Mehrdeutigkeit oder roter Testsuite keine Installation.
* Lean prüft die Bedeutung der eingefrorenen Ausdrücke unabhängig.
  Tests auf neue Fälle, formale Ergebnisse und Negativkontrollen
  verändern weder die gespeicherten Gewichte noch die Programmauswahl.
  Fehler in diesen Prüfungen werden gesondert ausgewiesen.
