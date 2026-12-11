# Versuchsplan zur Bildung zyklischer Programme

Festgelegt vor dem ersten Lauf. Forschungsfrage ist, ob ein einziges
plastisches Netzwerk aus selbst gewählten Endstandsmessungen die
Operationen und deren Reihenfolge für eine wiederkehrende Folge
ausgeben kann. Der bisherige gestufte Ausdrucksgenerator wird in
diesem Versuch nicht verwendet.

## Aufgabe und Festlegungen

* 30 verdeckte Maschinen, jeweils fünf mit Grundperiode 1 bis 6.
  Die Welt zieht die Stationen mit Zurücklegen und verwirft kürzere
  Wiederholungen. Die Reihenfolge der Maschinen wird gemischt.
  Die Zufallsquelle ist die Git-Commit-ID dieses Versuchsplans.
* 0 bis 15 Objekte, Start bei zwei Objekten. Der Sensor sättigt bei
  15 und dieser Stand wird weiterverwendet. Eine Eingabe ist eine
  Folge von Anzahlen. Die Welt meldet nur den letzten Stand.
* Acht verfügbare Operationen. Behalten, Ersetzen und Addition sind
  primitiv. Rechteck, Treppe in beiden Anordnungen, Minimum und Maximum
  stammen aus dem eingefrorenen Labor. Der zeitliche Aufbau, die obere
  Grenze der Periode und das Eingabeformat sind vorgegeben.
* Zwölf Versuchsreihen zu zwölf Positionen je Maschine. Jede Messung
  beginnt mit einer leeren Eingabefolge und dem gleichen Anfangsstand.
  Die aktiven Fragen verwenden die Werte 0 bis 5. Sie bevorzugen
  Uneinigkeit der aktuell feuernden Operationen. Der Vergleich zieht
  seine Eingaben gleichverteilt. Beide haben dasselbe Messbudget.
* Der Abruf bündelt Positionen gleicher Phase. Die kürzeste Periode
  mit einer Antwort an jeder Stelle hat Vorrang. Bei konkurrierenden
  Operationen an einer Stelle enthält sich das System. Der Decoder
  bekommt keine Zielsequenz und keinen Fehlerwert von Lean.
* Zwischenstände nach 1, 2, 4, 8 und 12 Reihen. Zwei Eingriffskontrollen
  verwenden dieselben Beobachtungen wie die aktive Bedingung. In einer
  bleibt die Plastizität aus. In der anderen wird die Zuordnung der
  gespeicherten Positionszeilen beim Abruf vertauscht. Ein symbolischer
  Kontrollalgorithmus prüft für dieselben Beobachtungen die exakte
  Übereinstimmung der Einzeloperationen.

## Bewertung nach dem Einfrieren

Primärmaß ist die Zahl der Maschinen mit identischem Verhalten auf
allen endlichen Folgen mit Elementen von 0 bis 15. Eine Enthaltung
ist kein Erfolg. Die Auswertung durchsucht alle erreichbaren
Zustandspaare und liefert bei Abweichungen eine kürzeste Gegenfolge.
Zusätzlich werden identische Instruktionsfolgen, falsche Ausgaben,
Enthaltungen und der Vergleich zur symbolischen Kontrolle berichtet.
Eine andere Folge kann bei nicht unterscheidbaren Zuständen dasselbe
Verhalten erzeugen. Das Programm wird vor der Auswertung gespeichert.
Weder Zielstationen noch Gegenfolgen gehen in den Hauptlauf zurück.
