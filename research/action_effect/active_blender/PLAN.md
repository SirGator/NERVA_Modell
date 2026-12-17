# Aktive monokulare Wahrnehmung in Blender

## Hypothesen und Grenzen

Eine seitliche Kamerabewegung bei unveränderter Blickrichtung erzeugt Tiefeninformation in der zeitlichen Bildfolge. Zwei Szenen können dieselbe erste Projektion haben und sich durch die Wirkung derselben seitlichen Aktion unterscheiden. Bei einer Drehung um dasselbe Kamerazentrum kann diese Konstruktion weiterhin identische Projektionsfolgen liefern. Der erste Versuch prüft diese Aussagen in den Bildern und in den tatsächlich verfügbaren NERVA-Rezeptorimpulsen. Ein nachgelagerter nativer Test untersucht, ob aus quittierten Bewegungen eine Vorhersage auf neuen Ansichten entsteht. Der bisherige Nachweis gelernter Wirkungsvorhersagen stammt aus dem Leseraum. Ein zusammenhängendes räumliches Weltmodell ist ein weiterführendes Ziel.

## Szenen und Eingänge

Blender 4.5.3 rendert zwei eigens konstruierte räumliche Körper mit farbigen Oberflächen bei 1280×800 Pixeln. Ihre Geometrie in der zweiten Szene wird relativ zum Kamerazentrum so skaliert, dass dieselbe anfängliche Projektion zur vertauschten Tiefenreihenfolge gehört. Emissionsmaterialien vermeiden distanzabhängige Beleuchtung als zusätzliche Signalquelle. Die Kamera blickt bei der seitlichen Bewegung in dieselbe Richtung, die Brennweite bleibt fest. In der Drehkontrolle bleibt die Kameraposition fest. Es gibt je fünf diskrete Kamerastellungen und pro mittlerer Stellung drei Eingriffe, links, rechts und warten. Für jede Drehstellung und Szene verwendet die Messung dieselbe optische Konfiguration. Die experimentelle Matrix wird vor jeder nativen Auswertung versiegelt.

Die Eingabe in einen NERVA-Versuch besteht ausschließlich aus den bereits eingesetzten tonischen RGB-Rezeptorimpulsen, der quittierten motorischen Aktion und den vorzeichenbehafteten Impulsen der beobachteten RGB-Änderung. Koordinaten, Tiefen, Objektkennungen und Kamerarotationen sind ausschließlich in externer Szenenkonstruktion und Auswertung vorhanden. Tonic- und Änderungsimpulse verwenden denselben Pfad wie der Debian-Leseraum. Framedateien werden lokal gehalten. Versionierte Skripte und Messdaten enthalten die Prüfsummen, Kamerapositionen, Impulslisten und die Grenzen der Untersuchung. [Dokumentation zum Blender-Hintergrundrendering](https://docs.blender.org/manual/en/latest/advanced/command_line/render.html)

## Vorabprüfungen der sensorischen Voraussetzung

- In den zentralen Dreh- und Translationsstellungen muss das Rezeptorvorbild je Szene übereinstimmen. Für den Tiefentausch werden Bildhashes, exakte Pixelgleichheit und Gleichheit der tonischen Impulse separat angegeben. Eine Aussage über reale Mehrdeutigkeit an NERVAs Eingang setzt Gleichheit der tonischen Impulse voraus.
- Links und rechts müssen bei Translation sichtbare Bildänderungen mit phasischem Rezeptorsignal auslösen. Warten muss die Bilddatei und die neuronale Nullantwort erhalten.
- Die geometrisch nähere Markierung muss bei Translation die größere horizontale Verschiebung zeigen. Der Tiefentausch muss die Reihenfolge umkehren. Die externen Schwerpunkte getrennter farbiger Bildbereiche dienen ausschließlich der Verifikation. Ihr Messwert fließt nicht als Tiefeninformation in ein lernendes Modell.
- Beim reinen Drehen müssen beide Tiefenanordnungen in den Projektionsbildern und den Rezeptorimpulsen separat verglichen werden. Eine kleine Abweichung wird in Rohpixeln und Impulsen berichtet. Sie darf nicht nachträglich als Tiefensignal etikettiert werden.

## Native Folgeprüfung

Der Basiserwerb zeigt nur die beiden äußeren der drei Startstellungen in der ursprünglichen Szene. Die Zwischenstellung und der Tiefentausch bleiben zurückgehalten. Der bisherige lokale Vorhersagehost verwendet dieselben Anschlussarten für ruhenden Bildreiz, Motorkopie und sensorische Antwort. Eingefrorene, zeitlich verschobene und kopieunterbrochene Bedingungen prüfen, ob eine gelernte Vorhersage vor der nächsten tatsächlichen Rückmeldung entsteht. Die Auswertung trennt Richtung, Annäherung an die richtige signierte Antwort und Verwechslung mit der Gegenrichtung. Ein korrekter Einzelfall ist noch keine stabile Repräsentation des Objekts. Eine vom Netz nutzbare relative Tiefenordnung und die Wiedererkennung eines unbekannten Blickwinkels erfordern eigene Folgeprüfungen über neue Objekte und zusammenhängende Eigenbewegungen.
