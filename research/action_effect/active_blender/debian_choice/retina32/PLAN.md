# Retrospektive Analyse der sechs physischen Kamerafolgen

Nach Abschluss und Auswertung des [physischen Versuchs](../README.md)
prüfen wir, ob sich die sichtbare Bewegungsrichtung aus denselben
Bildpaaren mit der neuen örtlichen Schaltung rekonstruieren lässt.
Weder der Gast noch die neuronale Motorentscheidung werden wiederholt
oder verändert. Die neue Messung hat keinen Anteil an der damaligen
Tastenwahl. Sie ändert keines der ursprünglichen Kriterien.

Einbezogen sind sämtliche 96 freien Entscheidungen im ursprünglichen
Archiv mit SHA-256
`452a4b6f00af03005d40164ae6f464382f2b6e8fd80fec0eaffc0378c18b3d36`.
Je 32 stammen von den beiden aktiven, den beiden eingefrorenen
und den beiden gleichverteilten Verläufen. Die Schrittnummern 17
bis 32 beziehen sich auf die tatsächlichen Tastaturprotokolle.
Die ersten 16 Übungsschritte je Gast bleiben ausgeschlossen.

Der bestehende native Bildsensor liefert pro Vorher- und Nachherbild
die tonischen Impulse der unveränderten RGB-Kontrastregel mit
32×20 rezeptiven Feldern. Gleiche vollständige RGB-Hashes erhalten
denselben Code. Chronologie und Häufigkeiten bleiben erhalten.
Nur die beiden Impulslisten stehen dem Bewegungsnetz zur Verfügung.
Bildidentitäten, Tasten, Kamerastufen und Armkennzeichnungen
dienen der nachträglichen Zuordnung beim Beobachter.

Die externe Richtung auf der Netzhaut ist die negative quittierte
Kamerabewegung bei der festen seitlichen Translation. Ein Tastendruck
gegen eine Grenze hat trotz tatsächlicher Ausführung und Bestätigung
die Sollrichtung null. Wir prüfen Richtung bei Wechsel getrennt von
Fehlalarm bei unbewegtem Bild und weisen zusätzlich die Anzahl der
verschiedenen Bildpaare aus. Unveränderte Parameter und Schwellen
des extern entwickelten Bewegungsnetzes bleiben Voraussetzung.
Diese Messung ist explorativ und hat keine unabhängigen neuen Szenen.

Für die ergänzende Analyse wird der bereits gebaute native
Bewegungshost mit SHA-256
`96319282b9e9c9559cc896a9c6243716f68ab0c7a913e5a7c76f68a9c8acc9d4`
unverändert eingesetzt. Je Paar prüfen wir den intakten Pfad,
beide zeitlichen Schnitte, verzögerte und räumlich permutierte
Ankunft des zweiten Bildes sowie beide Bilder in umgekehrter
Reihenfolge. Wie in der [Bewegungsstudie](../../local_motion/PLAN.md)
bestimmt die externe normierte Differenz der positiven und negativen
Ausgabespikes ab Betrag 0,10 das Richtungsvorzeichen. Bei gleichem
Bild zählen wir jede Aktivität dieser Ausgabe als Fehlalarm. Die
Kriterien der anderen Studie für unabhängige Ansichten sind hier
nicht anwendbar.
