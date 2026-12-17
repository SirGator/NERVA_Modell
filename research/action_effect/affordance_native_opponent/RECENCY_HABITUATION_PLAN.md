# Lokal ankommender Kontext und synaptische Habituation

Im bisherigen Blender-Replay erhielten auch noch nie an der aktuellen Position
ausgeführte Handlungen Hemmung aus früheren Ansichten. Der neue optionale Arm
führt pro hemmendem Kontakt eine Häufigkeitsspur `f`. Am vorhandenen lokalen
Fensterabschluss steigt sie um `(1 - f) / 8`, wenn der Kontakt in diesem Fenster
eintraf, und sinkt um `f / 8` bei ausbleibender Aktivität. Bei bestätigter
Aktionskopie und sensorischer Folge multipliziert `1 - f` den neuen Zuwachs.
Der alte Gewichtsanteil zerfällt wie zuvor um acht Prozent pro Fenster, und
die Obergrenze bleibt 0,0054. Beide Schritte benötigen nur die vorhandenen
lokalen Signale. In der eingefrorenen Kontrolle bleibt auch die Spur fest.

Der Vergleich umfasst die bisherige Regel, Habituation, eine feste
Viertelung des Zuwachses, eingefrorene Synapsen und gleichverteilte Zufallswahl.
Die Viertelung prüft die Richtung einer einheitlichen Abschwächung. Ihre
Aktivität wird nicht nachträglich an die des Habituationsarms angepasst.
Die vier nativen Arme behalten Zellen, Kontakte, Verzögerungen, Initialisierung,
Reizweg und Auslese. Die zusätzliche Spur benötigt 4 Byte pro hemmendem Kontakt.

Sechs neue Netzstarts 95841 bis 95846 in zwei physisch aufgezeichneten
Blender-Umgebungen, jeweils 16 identische motorische Ausgangserfahrungen aus
der Originalszene und 64 freie Gelegenheiten. Die transferierte Szene beginnt
an derselben Kamerakoordinate mit einer neuen Optik. Der Transferarm wechselt
direkt nach dem Vorlauf von der Originalszene zur gespiegelten Szene. Jede Szene
liefert eine physische Tabelle.
Die Positionen sind nur der Versuchsauswertung zugänglich. Die unveränderte
Zufallskontrolle verwendet alle vier Pfeile. Warten bleibt möglich.

An Gelegenheiten 1, 8, 24 und 64 vergleichen verworfene Zustandskopien in
den drei plastischen Armen, welche frühen Quoren nach einer gezielten
Trennung der Kontexthemmung zurückkehren. Die übrigen Wege und die folgende
autoritative Antwort müssen exakt übereinstimmen. Berichte je Szene und
Start die Zahl früher Angebote für unversuchte wirksame Bewegungen, getrennt
von früher bereits bestätigten Bewegungen. Halte die Nenner fest und berichte
die Anzahl besuchter Positionen, neuer gerichteter Übergänge, ausgeführter
Bewegungen und Wartephasen.

Das Spezifitätskriterium fordert in mindestens vier von sechs gepaarten
Starts je Szene mehr frühe Angebote für unversuchte wirksame Bewegungen als
in beiden plastischen Kontrollen und mindestens denselben Anteil an verzögerten
Angeboten für früher bestätigte Bewegungen. Ein ausbleibender Nenner zählt
als offener Vergleich. Das Explorationskriterium fordert in mindestens vier
von sechs Starts je Szene mehr Positionen und neue gerichtete Übergänge als
in jedem Kontrollarm, bei mindestens so vielen Bewegungen wie zufällig gewählt.
Das Replay liefert keine unabhängigen Umweltrealisationen pro Netzstart.
