# LR-0090-B · Vorabplan zur lokalen Aktivitätsregulation

## Frage und Aufbau

In LR-0090-A waren die schwachen Debian-Zustände in der Relay-Bank
unterscheidbar, während die Empfängerbank O in der ruhigen
Bedingung in 144/144 Proben stumm blieb. Hier wird geprüft, ob
sich die Erregbarkeit von O an tatsächlich erhaltene lokale
Eingänge anpassen kann und ob der Gewinn auch für neue Bilder gilt.

Wir nutzen den LR-0089-Brückenfaktor 1,5 und aus LR-0090-A
die Hemmung des eigenen Pools oder des horizontalen Nachbarpools
(Versatz zwei, Stärke 1,0, Verzögerung 180 µs). Jeder Arm hat
1.248 Zellen und 3.456 aktive, positiv belegte Kontaktbeträge.
Je Hemmungsart bleiben Kontakte, Gewichte, Orte, Laufzeiten
und sensorische Impulse exakt gleich. Erregung und Hemmung
werden aus der präsynaptischen Polarität bestimmt.
Synaptische und strukturelle Plastizität sind eingefroren.

Relay R behält in allen Armen seine schnelle lokale Anpassung.
In O werden verglichen:

- Feste Grundschwelle ohne schnellen Zusatz.
- Feste Grundschwelle mit dem schnellen Schritt 0,34 pro Spike
  und Abklingen mit 8 ms wie LR-0090-A.
- Derselbe schnelle Zusatz mit lernender Grundschwelle.
- Für die Bestätigung eine Umordnung der gelernten Grundschwellen
  innerhalb jedes RGB-Vorzeichenkanals aus demselben O-Zustand.
  Die Verteilung bleibt auch je Kanal gleich. Das ist eine
  diagnostische Intervention nach der Exposition.

## Lokale Regel

Nach jedem 25-ms-Abschnitt wird die native, zeitkorrigierte
exponentielle Spike-Rate der Zelle abgelesen (Zeitkonstante
100 ms). Der lokale Referenzwert ist 18 Hz. Die angeforderte
Änderung ist η mal Abweichung vom Referenzwert, begrenzt auf
±0,035 je Schritt. Ein negativer Schritt verlangt eine lokale
Eingangsrate von mindestens vier Potentialeinheiten pro
Sekunde. Gemessen wird der Eingangsbetrag einschließlich
Hemmung. Die Grundschwelle wird auf [0,55, 1,50] begrenzt.
Es wird kein intrinsischer Antriebsstrom ergänzt.
R und die sensorischen bzw. hemmenden Zellen erhalten
keine langsam lernende Schwelle.

Der Forschungs-Host ruft die Regel an abgeschlossenen
Zeitgrenzen auf. Jede Änderung benutzt nur Zustand und
Eingang der betreffenden Zelle. Die Simulation, einschließlich
aller anstehenden Kontakte und lokalen Zustände, läuft weiter.
Die Regel erfährt keine Reizlabels, Zuordnungen oder Messwerte
des Auswerters.

## Exposition und Test

28 Abschnitte mit je 25 ms. Ein vor den Proben fest
erzeugter Strom räumlich verteilter Pulse zeigt pro Abschnitt
ein anderes schwaches Eingangsmuster. Jeweils im vierten
Abschnitt kommt ein ortsfester Hintergrund hinzu, der auch
im späteren Konkurrenztest verwendet wird. Die Pulsfolge
wird für alle Arme eines Paars wiederverwendet. Sie enthält
keine Testbilder. Alle Arme laufen durch dieselbe anschließende
Pause von 150 ms. In der Pause und in den voneinander
unabhängigen Testforks bleiben die Grundschwellen fest.
Der schnelle Zusatz bleibt seiner jeweiligen Einstellung
entsprechend aktiv. Die umgeordneten Schwellen verwenden
dieselbe Pause und dieselbe Verteilung wie die lokale Regel.

Nach Abklingen der schnellen Zustände werden neue Rasterbilder
und Aufnahmen mit verschobenem Zeiger geprüft. Schwache Reize
nutzen die feste Teilfolge mit zwei von bis zu acht Pulsen
je Adresse. Gleich adressierte starke Reize behalten alle
zulässigen Pulse. Jede Dose wird mit und ohne gemeinsamen
Hintergrund geprüft. Das Zeitfenster beträgt 10 ms. Ein
Leerreiz liefert in jedem Arm die Hintergrundantwort.
Eine gesonderte stumme Trainingsfolge kontrolliert das
Absenken von Schwellen ohne irgendeinen Eingang.

Auswahlserie mit drei Netzen (90101–90103) und drei
Rasterbelegungen (9031–9033). Gekreuzt werden die beiden
Hemmungsarten mit den festen Kontrollen und drei
Schrittweiten η = 0,0004, 0,0008 und 0,0016 pro Hz.
Der primäre Vergleich ist lokale Regel gegenüber dem
schnellen Zusatz im eigenen Pool. Gewählt wird aus
geeigneten Armen die höhere Trefferzahl schwacher
Reize ohne Hintergrund, bei Gleichstand die kleinere
Schrittweite. Die Wahl wird für beide Hemmungsarten
eingefroren. Falls kein Arm für die Auswahl geeignet
ist, folgt die gleiche Wahl explorativ unter den drei
Stufen mit dokumentiert verfehltem Auswahlkriterium.

Bestätigung mit sechs neuen Netzen (90111–90116), sechs
neuen Rasterbelegungen (9041–9046) und vier frischen
Debian-Aufnahmen (90091–90094). Die Räume haben dieselbe
Testoberfläche wie frühere Aufnahmen. Wiederholte optische
Zustände können dieselben RGB-Hashes erzeugen.
Das Replay steuert weder Gast noch Motorik.

## Endpunkte

Primär zählt die strikte Zuordnung schwacher Proben ohne
Hintergrund zum eigenen Bild aus einer vollständig aktiven
Referenzbank. Stille, fehlende Referenzen und Gleichstände
zählen als Fehlschläge. Ziel im eigenen Pool sind mindestens
50 % richtig zugeordnete und mindestens 80 % vom Leerreiz
unterscheidbare schwache Proben. Der Anstieg der richtigen
Zuordnungen gegenüber der schnellen Regel soll mindestens
20 Prozentpunkte betragen. In der Bestätigung muss die
untere Grenze des gepaarten 95%-Intervalls positiv sein.

Der Schutzwert für schwache und starke konkurrierende Reize
beträgt jeweils höchstens fünf Prozentpunkte Verlust in
der strikten Zuordnung sowie bei schwachem Reiz höchstens
fünf Punkte mehr Stille. In der Bestätigung zählen die
unteren bzw. oberen relevanten Intervallgrenzen.
Ein stiller Leerreiz ohne Hintergrund muss in O in
jedem kontrollierten Fall stumm bleiben. Fehlende
Referenzsätze werden separat gezählt. Eine Marge wird
für den Paarvergleich nur berechnet, wenn beide
verglichenen Referenzsätze und beide Antworten aktiv sind.

Die umgeordnete Regel prüft zusätzlich, ob die Zuordnung
der neuen Schwellen zu den erfahrenen Eingängen nützlich
ist. Die untersuchte Schwellenverteilung wird im
Bestätigungsdatensatz aus der jeweiligen Exposition
übernommen. Die Überlegenheit gegenüber dieser Kontrolle
ist ein getrenntes Kriterium für eine ortsspezifische
Wirkung. Netzwerk- und Belegungsachsen werden unabhängig
gepaart resampelt. Alle Zählungen der Auswahl und der
Bestätigung werden dokumentiert.
