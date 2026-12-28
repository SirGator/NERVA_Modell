# Ändern wiederholte lokale Korrekturen die Bildbenennung?

Nach der [Auswahl der alten Verbindungen](retention.md) erreichen die
neuen Pfade nur 496 von 960 Bildern. Alle neuen Synapsen haben dort
dieselbe Stärke. Wir prüfen, ob der Unterschied zwischen der frühen
und der späteren Reaktion die neu gebildeten Pfade verbessern kann.

## Ablauf

Wir übernehmen die Kontaktwahl mit zentrierter Korrektur und die
Wurzelregel für alte Kontakte aller acht Ports. 64 Bild-Symbol-Paare
liefern ihre Evidenz. Anschließend kommen bis zu 16 weitere Zyklen mit
je 16 Bild-Symbol-Paaren hinzu. Bilder, Reihenfolge, Dauer und
Lichtstärken bleiben innerhalb der Versuchsreihe gleich. Der Strom
läuft durch. Für jeden Test zweigen wir eine genaue Kopie ab und
verwenden nie Testaktivität zum Lernen.

In jedem Zyklus beobachtet nur jede neue Verbindung die neu
hinzugekommene Aktivität ihrer Quelle im Bildfenster x, die eigene
Empfängeraktivität f im selben Fenster und die Reaktion z auf den
nachfolgenden Symbolreiz. Auch bei der ersten Wiederholung hat die
Empfängerzelle bereits die neuen Verbindungen. Alte Gewichte und alle
Zellparameter bleiben von da an fest.

| Regel | Beobachtete Differenz | Statistik |
|---|---|---|
| Fest | Keine Anpassung | Kontrolle bei gleicher Übung |
| Roh | z − f | Unzentrierte Produkte |
| Zentriert | z − f | Kovarianz |
| Angeglichen | c · z − f | Kovarianz |

Bei der Angleichung wird je Empfänger c aus dem eigenen aktuellen
Zyklus bestimmt, als Wurzel aus (Mittel(f²) + 0,01) / (Mittel(z²) + 0,01).
Die Korrektur nutzt die gemeinsame Regel des Frameworks mit
Regularisierung 0,01 und Betragsgrenze 0,25. Für die Aktualisierung
jedes Zyklus gilt dieselbe Ausgangsaktivität aller Verbindungen. Bei
mehr als 1,5 eingehender Gesamtsumme neuer Beträge werden diese je
Ziel gemeinsam auf 1,5 verkleinert. Keine neue Topologieänderung.

## Auswahl und Kriterien

Zehn neue Graphen 15281 bis 15290. Je Lernregel vergleichen wir die
Lernraten 0,002, 0,01 und 0,04 nach 1, 4 und 16 Zyklen. Pro Zykluszahl
gibt es eine feste Kontrolle. Auswahl der lernenden Variante nach
Punkten (alle vier Namen richtig abzüglich alle falsch), vollständigen
Bildern und einzelnen Treffern. Bei Gleichstand weniger Zyklen,
kleinere Rate, dann Tabellenreihenfolge.

Prüfung auf 15291 bis 15310 mit umgekehrter Klassenfolge. Vergleiche
mit festen Gewichten und derselben Anzahl Darbietungen, außerdem mit
einer Verteilung der erlernten Gewichte gleichmäßig je Empfänger und
Quellpolarität nach dem Lernen. Weitere Kontrollen sind zufällige
Quellen gleicher Polarität, unabhängige Benennung, keine Neubildung
sowie die getrennte Blockade der neuen E- und I-Verbindungen bei der
Auswertung. Bei unabhängiger Benennung rotiert die Zuordnung in jedem
Zyklus. Bei weniger als vier Wiederholungen ist die Nachphase allein
nicht ausgeglichen. Der erste Block ist vollständig ausgeglichen.

Ziel mindestens 672 von 960 vollständig richtigen Bildern und Abstand
mindestens 240 zu den drei Kontrollen ohne Bildung, mit zufälligen
Quellen und mit unabhängiger Benennung. Gegenüber festen Gewichten
verlangen wir 96 Punkte Vorsprung insgesamt, Siege auf mindestens 14 von 20
Graphen und keinen Rückgang der Einzeltreffer.
Gegenüber der Gleichverteilung verlangen wir 48 zusätzliche Punkte
insgesamt und mindestens 14 gewonnene Graphen.
