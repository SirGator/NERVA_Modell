# Lernt die lokale Schaltung auch die beiden Helligkeitsgrenzen?

Im [Versuch bei gemeinsamer Vorgeschichte](refinement-light.md)
fehlten bei Licht 160 vor allem Zielreaktionen. Bei 255 traten
oft weitere aktive Ausgänge auf. Wir ändern die Beleuchtung bei
der Übung und die Reihenfolge der Reize innerhalb eines festen
Bildbestands. Das Ziel ist eine robuste Schaltung mit denselben
Lernregeln und derselben Zahl an Beispielen.

## Bedingungen

Die anfängliche Bildung der Kontakte bleibt gleich. Alle Bedingungen
eines Graphen und einer Zuordnung beginnen die Übung mit identischem
Zustand und identischen Kontakten. Es folgen 16 Lernfenster mit
je 16 Bild-Zeichen-Paaren. Der zuvor geprüfte Nachbareingang liefert
die zweite Antwort beim Aufbau und bei der weiteren Übung. Weiterhin
ändert die zentrierte Regel die Gewichte nach jedem Fenster.

Der obere Lichtwert ist immer 255, der untere 160, 185 oder 210.
Für jede Wahl gibt es drei Verteilungen derselben Bilder.

* mix wechselt die Lichtstufe mit jedem Besuch einer Bildklasse.
  Das ist bei 210 die Referenz.
* low startet mit einem Fenster auf der unteren Stufe und wechselt
  nach jedem Fenster.
* high beginnt auf der oberen Stufe und wechselt ebenfalls nach
  jedem Fenster.

Jede Klasse erhält in jedem Teil mit acht Fenstern jede der acht
Masken zweimal bei jedem Lichtwert. Bildklasse und maskierte Pixel
bleiben an jeder Position fest. Das Signal der Plastizitätsregel
besteht nur aus den bisherigen lokalen Beobachtungen. Die
Lichtstufe wird keinem Neuron als zusätzliche Information angeboten.

Die Kovarianz einer Quelle mit der lokalen Antwortabweichung enthält
bei gemischtem Licht sowohl die mittlere Kovarianz innerhalb der
Lichtstufen als auch den Beitrag der Unterschiede ihrer Mittelwerte.
Beim Gruppieren verschwindet dieser zweite Term im jeweiligen
Fenster. Zugleich ändern sich die zeitliche Nachbarschaft und die
Folgewirkungen der Gewichte. Ein Unterschied der Bedingungen würde
für sich genommen keine eindeutige mechanistische Zuordnung zulassen.

## Entscheidung

Auf den Graphen 22221 bis 22230 prüfen wir alle neun Pläne. Wie im
Lichtversuch erhält jede der 48 Positionen je Graph und jeder der
vier Benennungen dieselbe Vorgeschichte für 160, 190, 235 und 255.
Die normale Lichtfolge 190/235 setzt den Verlauf fort. Das ergibt
1.920 Positionen pro Plan und 7.680 einzelne Antworten. Auswahl
unter den acht Alternativen nach Zahl der vollständig richtigen
Positionen über alle vier Helligkeiten, dann Einzeltreffern, dann
der Reihenfolge der unteren Werte und Pläne von oben.

Auf 22231 bis 22270 prüfen wir den Gewinner gegen die Referenz,
die beiden übrigen Reihenfolgen mit den gleichen Lichtwerten und
eine neue zufällige Quellwahl mit derselben Polarität je Empfänger.
Die letzte Kontrolle erhält dieselbe Übung wie der Gewinner. An
jedem Prüfzeitpunkt beobachten wir diesen zusätzlich bei Sperre
der neuen E oder der neuen I ab dem aktuellen Bild. Diese Kopien
verändern die fortlaufende Übungs- und Testgeschichte nicht.

* Praktischer Vorteil gegenüber der Referenz ab 384 zusätzlichen
  vollständigen Positionen von 7.680 und Gewinn auf mindestens
  26 von 40 Graphen. Bei 190 und 235 zusammen dürfen höchstens
  76 vollständige Positionen von 3.840 verloren gehen.
* Ein eigener Organisationsvorteil erfordert dieselben Abstände
  gegenüber jeder der beiden anderen Reihenfolgen bei gleichem
  Bildbestand. Die Prüfung umfasst auch die beiden mittleren Stufen.
* Diagnostisch zählen wir stumme Ziele und aktive Konkurrenz.
  Eine funktionale Abhängigkeit von beiden Vorzeichen verlangt
  gegenüber jeder Sperre mindestens 384 vollständige Positionen
  und 26 positive Graphen. Entsprechend wird die Kontrolle der
  Quellwahl bewertet. Der Vergleich je Graph verwendet alle vier
  Benennungen, keine Einzelbilder als unabhängige Wiederholungen.
