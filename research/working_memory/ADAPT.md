# Zusatzversuch zur Lernregulation am Schriftwechsel

Die erste neue Schrift hat die Erkennung stark beeinträchtigt.
Diese Hypothese entsteht **nach** dem ersten Schriftversuch und
vor der Erzeugung der folgenden Daten. Die Hypothese ist, dass
eine aus den ersten Beispielen gespeicherte inverse
Korrelationsmatrix beim Weiterlernen besonders die alte Schrift
schützt. Der Bezug zu [analytischem fortlaufendem
Lernen](https://proceedings.neurips.cc/paper/2022/hash/4b74a42fc81fc7ee252f6bcb6e26c8be-Abstract.html)
liegt im Erhalt von Statistiken bei festen Merkmalen. Hier bleiben
sowohl die Klassen als auch die Architektur gleich. Es wechselt
die Darstellung der Eingabe. Die Matrix ist ein übergreifender
Lernzustand und kein Modell einer einzelnen biologischen Synapse.

* 100 000 Zellen, Startwert 81. Acht neue Durchläufe zu je
  34 Einzelbildern in DejaVu Sans Bold, Zufallsstart 9801.
  Keine Hinweisdemo und keine weiteren Wörter. Standardversatz
  wie im ersten Unterricht. Einmalige schrittweise Aktualisierung
  mit den jeweiligen Lehrsignalen. Die Routengewichte bleiben
  eingefroren. Als früheren Zustand erhält die neue Lernphase
  ausschließlich die ungerundeten Projektionsgewichte und die
  inverse Matrix für jede der beiden Eingangsarten.
* Festgelegter Hauptvergleich nach **acht** Durchläufen. Gleicher
  Ausgangspunkt mit intakter oder durch I/α ersetzter inverser
  Matrix. Vergleich zusätzlich mit dem alten Leser und einem
  nur auf der neuen Schrift trainierten Leser. Zwischenergebnisse
  nach 1, 2 und 4 Durchläufen dienen der Beschreibung. Keine
  Auswahl anhand neuer Tests. Die früher gewählten Abbildungen
  und Regularisierungen bleiben erhalten. Ein getrennter
  Kontrollprozess vergleicht die ungerundete Lösung mit der
  direkten gemeinsamen Rechnung aus beiden Unterrichtsreihen.
* Zwei neue fortlaufende Messungen an einer Million Zellen
  mit demselben Kernstart 981, Startwert 9802 für 60 weitere
  zufällige Folgen der Länge 3 bis 8. Alle drei Aufträge zu jeder
  Folge in jeder Schrift mit identischen Versatzwerten und
  Wartezeiten. Der Unterricht enthält keine solchen Folgen.
  Einzelbilder aus dem begrenzten Raster dürfen sich wiederholen.
  Der Leser erhält keine Schriftkennung. Der Hauptarm läuft
  direkt in Rust, die Vergleichsarme sehen dieselben protokollierten
  Impulse. Vor der Wertung werden alle Projektionen festgelegt.
* Primärwerte sind der Anteil vollständig erfüllter Aufträge
  getrennt für die alte und neue Schrift und der Unterschied im
  gepaarten Mittel beider Schriften. Unsicherheit durch 2 000
  Ziehungen mit Zurücklegen über die 60 Folgen, in jeder Ziehung
  alle zugehörigen Aufträge und beide Schriften zusammen.
  Startwert 9803. Die gleiche Kernentwicklung pro Arm folgt aus
  der Leseschnittstelle ohne Rückkopplung.
