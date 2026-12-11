# Kann die Schaltung ihre nächste Messung selbst auswählen?

Der bisherige Planer durchsucht Eingabefolgen in Python. Dieser Versuch
ersetzt ihn durch eine neuronale Auswahl des nächsten Eingabewerts.
Er untersucht auch, wie weit die Unterscheidungskraft der Motorzellen
die Lerngeschwindigkeit verändert. Festgelegt vor der Implementierung.

* Die bisherige zyklische Welt, die acht Operationen und deren
  gespeicherte Implementierungen bleiben gleich. Der Startwert wird
  einmal pro Maschine beobachtet. Ein Sensoraufruf mit nichtleerer
  Folge liefert nur den Endstand. Wie bisher sind die Eingaben 0 bis 5
  und höchstens zwölf Positionen je Anfrage erlaubt.
* 30 neue Aufgaben, je sechs mit Grundperiode zwei bis sechs. Der
  Generator verwirft Wiederholungen und zyklische Verschiebungen der
  beiden veröffentlichten Stichproben und der schon gezogenen Aufgaben.
  Die Commit-ID dieses Plans dient als Startwert für die Ziehung.
  Die sehr kleine Klasse der Einzelschrittmaschinen bleibt hier außen vor.
* Vor dem ersten Kontakt mit der Welt werden die Vorhersagen des
  gespeicherten Labors für die zulässigen Einzelschritte durch lokale
  Paar-STDP in einer Projektion gespeichert. Nach einem Prozessneustart
  darf die Auswahl nur noch die Gewichte, die bisherigen Sensorwerte
  und die Uhr benutzen. Aus der Bibliothek wird kein Zielprogramm
  vorgelesen. Die Reihenfolge der Operationen ist unbekannt.
* Die bisherige synaptische Positionsmatrix lernt aus den angefragten
  Endständen. Eine zweite Schaltung lässt nur Operationen aus Perioden
  zu, in denen jede Phase eine Antwort hat. Bei mehreren möglichen
  Perioden bleiben sie alle aktiv. Während eines Durchgangs durch
  zwölf Positionen bleibt dieser Stand konstant.
* Sechs Motorzellen konkurrieren um die nächste Eingabe. Jede
  unterschiedliche vorhergesagte Anzahl für diese Eingabe kann einen
  Impuls auslösen. Gleichstände werden mit vorab gemischten, für die
  Bedingungen identischen Zeitversätzen aufgelöst. Bei nur einem
  vorhergesagten Wert wird er ohne Abfrage weiterverwendet. Bei
  mehreren meldet die Welt den tatsächlichen Wert. Nur echte Messungen
  verändern die Positionsmatrix.
* Drei Bedingungen verwenden dieselbe Architektur und dieselben
  Aufgaben. Die erste unterscheidet bis zu acht vorhergesagte Werte.
  Die zweite sättigt bei zwei. In der dritten sind die Verbindungen von
  den Vorhersagen zu den Motorzellen unterbrochen. Als gesonderter
  Vergleich läuft der bisherige symbolische Planer mit seiner eigenen
  Abbruchregel. Er liefert der Schaltung keine Informationen.
* Abbruch nach maximal zwölf Durchgängen oder sobald alle zulässigen
  Programme für jede der zwölf Positionen dieselbe Operation ausgeben.
  Bei Mehrdeutigkeit oder Widerspruch folgt eine Enthaltung.
  Die kürzeste aktive Periode bestimmt die Länge der Ausgabe.
* Primärmaß ist die Zahl der für alle endlichen Eingaben von 0 bis 15
  richtigen Ausgaben innerhalb von zwölf tatsächlichen Endstandsmessungen
  je Maschine. Daneben werden die Ergebnisse nach 24, 48, 96 und 144
  Messungen, genaue Instruktionsfolgen, Fehlentscheidungen, Enthaltungen,
  Gesamtaufwand und die Entscheidungen der Motorzellen geprüft.
  Die Auswertung zählt jede Maschine genau einmal je Bedingung.
  Alle Rohdaten werden vorher festgeschrieben. Die Auswertung und Lean
  liefern keine Lernsignale.
