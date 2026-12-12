# Wie viele unterschiedliche Vorhersagen muss der Motor unterscheiden?

In beiden bisherigen Gruppen reichten bei voller Auflösung höchstens
13 Abfragen. Bei der Begrenzung auf zwei Ausgänge waren es bis zu 21.
Dieser Folgeversuch untersucht, ob ein vermeintlicher Schwellenwert
vom Messbudget und von der Auswahl bei Gleichstand abhängt.

## Festlegungen vor dem neuen Lauf

* Eine zusätzliche Stichprobe mit 30 bis dahin unbenutzten Zyklen,
  wieder sechs je Grundperiode zwei bis sechs. Ausschluss aller zuvor
  gezogenen Wörter einschließlich zyklischer Verschiebungen. Bei Periode
  zwei sind genau sechs Klassen übrig, hier variiert nur die Orientierung
  und die Position in der Stichprobe. Startwert ist die Commit-ID dieses
  Plans.
* Dieselbe Projektion und dieselbe rückgekoppelte Schaltung laufen mit
  jeder ganzzahligen Sättigungsgrenze von zwei bis acht. Der Ausfall der
  Verbindung wurde bereits separat untersucht. Die Untergrenze zwei
  folgt aus der Entscheidung, nur bei Uneinigkeit zu messen.
* Drei Durchgänge je Maschine und Einstellung, mit den Startwerten
  631100, 731100 und 831100 jeweils plus Maschinenindex. Die Versätze bei
  Gleichständen sind zwischen den Einstellungen abgestimmt. Das ergibt
  30 verschiedene Maschinen mit drei Wiederholungen, keine 90 unabhängigen
  Aufgaben. Die Gewichte der Positionsmatrix beginnen in jedem Lauf leer.
* Primärmaß ist erneut die Zahl der für alle endlichen Eingaben richtigen
  Programme innerhalb von zwölf Endstandsmessungen, einzeln nach
  Startwert. Zusätzlich vergleichen wir die Verteilung der Messzahlen
  und die Zahl der Lösungen nach 8, 10, 16, 24 und 144 Messungen.
  Enthaltungen und falsche Ausgaben werden getrennt gezählt.
* Vorhersage vor dem Lauf. Da Maximum und Minimum nur ihre Argumente
  zurückgeben und diese bereits durch zwei andere Operationen vertreten
  sind, können höchstens sechs verschiedene Werte auftreten. Ab sechs
  sollten die vollständigen Messfolgen bei gleichem Startwert identisch
  sein. Die genauen Feuerzeiten dürfen sich unterscheiden.
* Die Zahl der Neuronen, die verfügbaren Operationen und der Sensor
  bleiben gleich. Diese Versuchsreihe betrifft die Auswahl von Fragen bei
  begrenzter Auflösung. Aussagen über eine kritische Netzwerkgröße
  lassen sich daraus nicht ableiten.
