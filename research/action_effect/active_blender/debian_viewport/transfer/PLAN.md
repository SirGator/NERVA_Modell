# Zwei neue Ansichten in der Debian-Blender-Anwendung

Vorabplan ab Modellstand `ae22e5d`. Diese Prüfung erzeugt neue physische Eingaben für spätere Übertragungstests. Es gibt keine Auswahl durch das neuronale Modell. Die vier Bildfolgen und beide Varianten bleiben für die motorische Untersuchung untrainiert.

* `light` ändert die Weltfarbe auf lineares Grau 0,18 und die flachen Objektfarben auf (0,10, 0,52, 0,98) und (0,94, 0,26, 0,08), jeweils als drei RGB-Werte. Die Geometrie bleibt erhalten.
* `mirror` behält Farben und Tiefen. Bei allen Meshpunkten wird x mit −0,8 und y mit 0,85 multipliziert. Zusätzlich verschieben sich die cyanfarbenen und bernsteinfarbenen Gruppen vertikal um −0,05 bzw. +0,055 ihrer Referenztiefe. Das ist eine gemeinsame Änderung von Lage und Größe. Ein isolierter Effekt der Spiegelung lässt sich daraus nicht ableiten.

Blender 4.5.3 läuft in vier frischen, netzlosen Debian-Live-Gästen. Nur die geladene Szene ändert sich gegenüber dem bisherigen Startpfad. Die Anwendung und das Live-Medium bleiben schreibgeschützt. Unveränderte Kamera, Anfangsstellung 0, Schrittweite 0,25 und Grenzen ±2. Die Eingaben gehen ausschließlich über die QEMU-Tastatur. Kein Laden früherer Bildschirmabzüge, keine Änderung des dauerhaften Desktops.

Je Szene startet ein Gast mit der Tastenfolge `LLLRRRRRLL`, ein anderer mit `RRRLLLLLRR`. Vor jeder Taste liegt ein Zeitfenster ohne Eingabe. Jeder Gast sieht alle zehn Paare aus Stellung und Taste genau einmal, acht wirksame Bewegungen, zwei Randanschläge und zehn Wartefenster. Die Reihenfolgen spiegeln sich. An den Rändern kommt die nach außen gerichtete Taste immer vor der Rückfahrt. Gleiche Szenen und Wege ergeben wiederholte Beobachtungen. Die vier Starts sind keine 80 unabhängigen Proben.

## Kriterien

1. Alle 40 Tastendrücke mit separater Freigabe am Gerät und passender Blender-Quittung. Alle 40 Wartefenster ohne Tastaturmeldung. Ununterbrochene Bildkette aus echten, vierfach stabilen Vollbildern mit 1280 × 800 RGB-Pixeln. Abbruch bei ungeklärtem Fokus-, Quittungs- oder Hardwarefehler. Alle angefangenen Sitzungen und Abweichungen bleiben dokumentiert.
2. Beide sichtbaren Körper bewegen sich bei jedem der 32 Positionswechsel um mindestens 10 Pixel in der zur Kamera entgegengesetzten Richtung. Jeder Anschlag und jedes Warten verschiebt die Körper um weniger als einen Pixel. Die zwei Farbschwerpunkte dienen nur der nachträglichen externen Sichtprüfung. Pro Variante fünf unterscheidbare Kamerabilder. Exakte Gleichheit wiederholter Ansichten, Zahl veränderter Pixel und größte Kanalabweichung separat. Kein Verwerfen kleiner Rasteränderungen.
3. Unveränderte native Vollbildrezeptoren. Tonische signierte Antworten bei 32×20 und 8×8 Feldern. Phasische Antworten vor und nach der früheren Kalibrierung bei 8×8. Erfasst werden auch fehlende Pulse, Kollisionen und Fehlalarme bei unbewegter Kamera. Technisches Ziel für die kalibrierte Phasik sind Pulse bei allen Bewegungen und Stille bei sämtlichen übrigen Schritten.
4. Als zusätzlicher Sensortest erhält die bereits veröffentlichte lokale Bewegungsschaltung ausschließlich die beiden 32×20-Pulslisten pro Übergang. Identische Auswertung wie beim Kamerapiloten. Vorhersage je Variante mindestens 14 von 16 korrekte Richtungen, keine Evidenz bei unbewegter Kamera. Räumliche Permutation, getrennte frühe und späte Zuleitung sowie zeitlich versetzte zweite Zuleitung bleiben eigene Kontrollen. Keine nachträgliche Neukalibrierung.

Öffentlich bleiben Geräteberichte, Bildprüfsummen, Rohimpulse und Messdaten. Private RGB-Abzüge und Anwendungsdateien bleiben außerhalb des Repositorys. Der Test zeigt gegebenenfalls technisch verwertbaren Eingang bei neuer Darstellung. Er enthält weder eine gelernte Handlung noch eine Prüfung geänderter Kameragrenzen.
