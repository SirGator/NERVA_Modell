# Physischer Sensorvorversuch für lokal wirkungslose Tastendrücke

Ein einziger frischer, netzloser Debian-Gast stellt nacheinander zwei
Hintergründe bereit. Zuerst wird die Kachel Muster aktiviert. Für den
zweiten Abschnitt wird Licht physisch hinzugeschaltet. Die Aufnahmen
teilen sich denselben Gast und dieselbe Kamera. Pro Hintergrund werden
mit echten Tastendrücken die 48-Zeichen-Zustände `a…a` und `b…b`
hergestellt. Die bestehende GTK-Anwendung speichert die letzten 48
getippten Zeichen. Daher bleibt im ersten Zustand bei quittiertem A und
im zweiten bei quittiertem B der sichtbare Text unverändert. Die jeweils
andere Taste verändert das letzte Zeichen. Diese Wirkung wird an echten
RGB-Bildern geprüft und der Sensor erhält ausschließlich RGB.

In jeder der vier Hintergrund-Kontext-Kombinationen kommen in vier
vorab permutierten Blöcken A, B, der vorhandene Warteaufruf sowie ein
reines Beobachtungsfenster ohne Aktuatoraufruf vor. Das ergibt 64
Gelegenheiten. Die Nachaufnahme folgt in allen Bedingungen demselben
etablierten 100-ms-Sollintervall mit Kontrolle auf ein wiederholbares
Bild. Tatsächlich bis zur stabilen Aufnahme verstrichene Zeiten werden
pro Versuch gespeichert. Bei einer Wirkung stellt der Versuchsaufbau
durch einmaliges Löschen und erneutes Anfügen des Kontextzeichens den
Ausgangszustand wieder her. Diese HID-Ereignisse sind separat dokumentiert
und laufen nicht durch den Sensorvergleich. Motorquittung, Warteaufruf
ohne Ereignis und Unterlassen des Aktuatoraufrufs bleiben getrennte
Versuchsbedingungen.

Der unveränderte native 8×8-Sensor erhält pro Fall drei vollständige
Bilder. Die zwei ersten Bilder sind die unabhängig physisch aufgenommenen
aber bytegleichen Kontextbilder, das dritte die stabile Folgeaufnahme.
Primär muss der tonische Kontrast mit Faktor 1 bereits am zweiten Bild
zwischen den beiden Kontexten im jeweiligen Hintergrund verschieden sein
und innerhalb eines Kontextes unabhängig von der erst folgenden Taste
bleiben. Wir messen exakte Spikefolgen, 250-µs-Bins, Zählungen je
Adresse und aktive Adressmengen. Sekundär wird auch kontrastverstärkte
Kodierung berichtet. Die unmittelbare Differenzspur muss beim erneuten
Vorbild vollständig stumm sein. Der primäre phasische Vergleich verwendet
die bereits vorhandene Differenzspur ×8. Sie muss bei wirklich
verändertem Folgebild nach der nichtgleichen Taste aktiv und für die
quittierte wirkungslose Taste, Warten und Idle stumm sein. Originalbilder
und Sensorimpulse werden vollständig geprüft. Der Vorversuch läuft ohne
Lernende, Kontextlabels oder Aktionskoordinaten als Modelleingänge.
