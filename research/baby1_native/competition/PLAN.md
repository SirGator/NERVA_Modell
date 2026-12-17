# Baby-1 · Motorische Hemmung im RGB-Replay

In LR-0090-G erreichen fast alle Motorgruppen im plastischen
Arm ihr Quorum. Neu ausgelöste Hemmung benötigt schon für
beide synaptischen Laufzeiten zusammen 390 µs. Wenn die
erste Motorzelle in einer Gruppe spikt, ergeben 0,58
Erregung bei Schwelle 1,0 im ausgeruhten Inhibitor noch
keinen hemmenden Spike. Frühe Konkurrenz kann daher bei
ähnlich schnell rekrutierten Gruppen ausbleiben.

Die Untersuchung kreuzt die beiden Laufzeitenpaare
210/180 und 20/20 µs mit Inhibitorschwelle 1,0 und 0,50.
Der niedrige Wert liegt unter dem schwächsten afferenten
Impuls nach räumlicher Dämpfung (rund 0,512). Die Impulsstärken, Zellorte,
Kontaktpaare, Lernregel, sieben Motorgruppen, Quorumregel
und der Ausgang Warten bleiben gleich. Alle Arme
lernen auf denselben RGB-Bildern. Die Entscheidung des
Modells verändert die wiedergegebene Bildfolge nicht.

Im Screening starten die ursprünglichen zwei plastischen
Netze aus LR-0090-G für Farb- und Formzustand erneut.
Jede Folge umfasst alle 96 Schritte. Der Basisarm muss
für jeden Schritt exakt die archivierte Antwort erzeugen.
An der bereits in LR-0090-G definierten ersten sichtbaren
Änderung werden zwei Kopien desselben Zustands mit dem
echten Folgebild und dem vorangegangenen Bild geprüft.
Der Fork erzeugt keine neue Erfahrung für den laufenden Arm.

Die primäre Messgröße ist der Anteil der Schritte, bei
denen mindestens zwei Gruppen innerhalb von 390 µs ab
dem ersten Quorum das Quorum erreichen. Der im Voraus
gewählte Kombinationsarm wird nur bestätigt, wenn dieser
Anteil im gepaarten Mittel um mindestens 20 Prozentpunkte
sinkt und der Warteanteil höchstens um 10 Punkte steigt.
Außerdem muss der Arm in mindestens drei der vier
Screening-Folgen mindestens drei verschiedene aktive
Ausgänge verwenden. Stille und exakte Gleichstände
bleiben in den Auswertungen enthalten.

Bei bestandenem Screening umfasst die Bestätigung die
vier neuen Starts 90911–90914, gekreuzt mit den vier
RGB-Folgen aus den zufällig ausgeführten LR-0090-G-Armen.
Diese Folgen sind vom Screening getrennte Handlungs-
historien in denselben beiden Umwelttypen. Jede Folge
umfasst 96 Schritte. Die Mengen der Netzstarts und
der Bildfolgen bilden die beiden Ebenen des gepaarten
Bootstrap-Intervalls. Bestätigung verlangt dieselben
Effektgrenzen, mindestens drei verschiedene aktive
Ausgänge in zwölf der sechzehn Sitzungen und ein
95-%-Intervall für den Quorumvorteil oberhalb von null.

Erfasst werden außerdem der erste Motor- und Inhibitorspike
je Gruppe, die Quorumzahl je Schritt,
Warteanteil, Ausgabeverteilung und Änderungen der Auswahl
im Bildfork. Eine größere Empfindlichkeit gegenüber dem
echten Folgebild erfordert mindestens vier zusätzliche
geänderte Ausgaben in den 16 Bestätigungsforks. Der
Vergleich misst die Wirkung eines Bildes auf den
Motorpfad. Er bewertet weder die Nützlichkeit der neuen
Aktion noch gelernte Handlung-Wirkungs-Zuordnungen.
Eine Übernahme in längere Gastläufe setzt dafür einen
eigenen geschlossenen Vergleich voraus.
