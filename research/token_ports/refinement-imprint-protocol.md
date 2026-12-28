# Welche Wirkung haben die ersten Bilder auf neue Kontaktstellen?

Im [Kreuzversuch](refinement-combination.md) wirkte der Übungsplan
je nach Dauer sehr unterschiedlich. Hier bleibt der spätere Plan
für alle Lernbedingungen identisch. Wir prüfen, was sich bereits
während der ersten 64 Beobachtungen entwickeln kann.

## Ablauf

20 neue Grundgraphen 15581 bis 15600, vier verschobene Zuordnungen
pro Graph und umgekehrter Klassenzyklus. Wie bisher hat jedes Bild
28 aktive Pixel, vier Auslassungen und Licht 210 oder 255. In einem
Verlauf F werden dieselben vier Bilder je Klasse viermal gezeigt.
Im Verlauf V verschieben sich die Auslassungen in den vier Durchgängen
um 0, 1, 4 und 5 Zeilen. Dadurch sieht jede Klasse 16 unterschiedliche
Bilder. Die Lichtstärken und die Abfolge der Klassen bleiben gleich.

Alle acht Portzellen wählen ihre neuen Quellen mit dem ergänzenden
Verfahren bei 1/16, höchstens 32 pro Empfänger. Die bekannten
Kontakte werden in beiden Bedingungen mit derselben Regel angepasst.
Dann kreuzen wir die Verläufe. Das erste Kürzel steht für den Zustand
des Netzwerkes samt alter Kontakte, das zweite für die Quellenliste
der neuen Kontakte. Diese erhalten einheitliche Anfangsgewichte.

* FF und VV bilden sich aus ihren eigenen Verläufen.
* FV und VF erhalten nur die neuen Quellen der jeweils anderen Bedingung.
  Es werden weder Zustände noch gelernte Gewichte übertragen.

Alle üben weitere 16 Zyklen mit den bisherigen wechselnden Masken bei
210 und 255 und lokaler Anpassungsrate 0,01. Pro Prüfbild werten wir
alle vier Benennungen aus. Für VV prüfen wir außerdem Zufallsquellen
bei identischen Vorzeichen, kein Wachstum, Sperren neuer erregender
oder hemmender Kontakte und wechselnde Benennung. Letztere ist je
Klasse und Lichtstärke ausgeglichen. In der Erwerbsphase kommt jedes
V-Bild nur einmal vor, eine Kontrolle jeder einzelnen Pixelanordnung
auf alle vier Benennungen ist bei 64 Paaren unmöglich.

## Entscheidung

Pro Graph 48 Bilder mit neuen Lichtstärken 190 und 235. Ein Punkt
für vier richtige Benennungen, minus ein Punkt für vier Fehler.
Ziel für VV gegenüber FF mindestens 48 zusätzliche Punkte von 960
mit Vorteil auf 14 Grundgraphen und ohne Einbuße an Einzeltreffern.
Für einen Beitrag der Quellwahl muss das Mittel von FV minus FF und
VV minus VF mindestens 24 Punkte erreichen und auf 14 Grundgraphen
positiv sein. Den anderen Faktor sowie die Wechselwirkung berichten
wir gesondert. Das Qualitätsziel bleibt mindestens 816 vollständige
Bilder und mindestens 240 mehr als jede der drei Lernkontrollen.
