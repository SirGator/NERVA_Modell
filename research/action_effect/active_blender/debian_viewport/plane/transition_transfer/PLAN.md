# Geometrischer Erscheinungswechsel bei unveränderten Kameratasten

Der [erste vollständige 5×5-Rundgang](https://github.com/SirGator/NERVA_Modell/tree/6102639c05b02d06e6de7e8d2e89e173383baaf2/research/action_effect/active_blender/debian_viewport/plane/transition_bank) verwendete die ursprünglichen Körper. Für eine getrennt auswertbare Prüfung der Bildübertragung erhalten jetzt zwei frische, netzlose Debian-Gäste die frühere [Szene `mirror`](../../transfer/prepare.py) in Blender 4.5.3. Ihre Körper sind gespiegelt, verkleinert und vertikal versetzt. Die fünf horizontalen Ansichten wurden bereits in einem Zweitastenversuch beobachtet. 20 weitere Stellungen und ihre Folgewirkungen werden erstmals in dieser Geometrie erhoben. Die Szene ist gegenüber dem bisherigen Vier-Tasten-Modell zurückgehalten. Frühere horizontale Beobachtungen bleiben für die Auswertung getrennt.

## Festgelegte Durchführung

* Die SHA256 der Szenendatei lautet `0262072e1735987dff1c40dbb1718da3cc441edfa952814e807f0c178f9f9132`. Beide Gäste verwenden dieselben schreibgeschützten Medien, dieselbe Kamera, Pfeiltastenbelegung und Koordinatengrenzen wie im ersten Rundgang. Es gibt keinen Zugriff auf die dauerhafte Arbeits-VM. Die Bildfolge und ihre Rohdateien verbleiben privat.
* Je Gast genau ein Euler-Rundgang ab der Mitte in der veröffentlichten Reihenfolge `forward` beziehungsweise `reverse`. Pro Stellung alle vier Tasten sowie eine Warteprobe vor der ersten Taste. Das ergibt je 80 Bewegungen, 20 Randanschläge und 25 Wartefenster. Jede Tasteneingabe muss aus einem Druck und einer Freigabe mit passender Blender-Meldung bestehen. Warten muss ohne Tasteneingabe und Kamerameldung bleiben.
* Körpersichtung und Messgrenzen bleiben unverändert. Bei Bewegung muss sich jeder der beiden Farbschwerpunkte um mindestens zehn Pixel auf der passenden Achse in der erwarteten Richtung verschieben, auf der Querachse um weniger als zwei. Bei Stillstand muss der Betrag je Achse unter einem Pixel liegen. Diese Bildmessung ist ausschließlich eine externe Kontrolle.
* Alle Schritte, Reaktionszeiten, Änderungen der RGB-Bytes, tonischen 8×8- und 32×20-Impulse sowie bisherigen und kalibrierten phasischen Antworten bleiben vollständig erhalten. Ein optischer oder sensorischer Fehler bleibt Ergebnis. Bei einem technischen Abbruch bleibt die bisherige Chronologie privat dokumentiert. Kein Ersetzen einzelner Bilder, Nachstellen von Schwellen, Wechsel der Szene oder gezieltes Wiederholen aufgrund der Resultate.

## Prüfungen

1. Erfüllen sämtliche 250 Beobachtungen die optischen Kriterien und stimmt die kalibrierte phasische Präsenz mit dem Bewegungsstatus überein?
2. Gibt es pro Stellung innerhalb jedes Gastes und dann über beide Gäste hinweg genau einen zeitaufgelösten tonischen 8×8-Code? Wie häufig ändern sich RGB-Bytes, Adressmengen oder Zeitpunkte? Werden alle 25 Stellungen unterschieden?
3. Liefern die 125 paarweise gleichen Eingaben auch bei anderer Vorgeschichte identische Zeitfolgen? Nur bei durchgängig stabiler Tonik und gleichen kalibrierten Antworten kann für diese beiden Aufnahmen dieselbe feste Impulstabelle verwendet werden. Abweichungen werden als eigene Beobachtungen aufbewahrt.
4. Überlappen die gemessenen Codes mit dem ursprünglichen 5×5-Feld oder mit den fünf zuvor gesehenen gespiegelten Stellungen? Die Primärprüfung benutzt keine früheren Impulse als Ersatz für die Neumessung.

Die Messung betrifft die Beobachtbarkeit eines physisch ausgeführten Reizwechsels. Sie enthält kein lernendes Modell und keine Beurteilung einer erlernten Steuerung.
