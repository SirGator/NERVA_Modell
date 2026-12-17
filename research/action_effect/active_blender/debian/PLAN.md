# Technische Vorprüfung · Blender-Kameraansichten auf einem Debian-Bildschirm

Ein neuer isolierter Debian-Live-Gast zeigt fünf vorab gerenderte
PNG-Bilder derselben Szene in nativer Größe (1280 × 800 RGB).
Der Gast verwendet nur das schreibgeschützte ISO und eine temporäre
Startumgebung ohne Datenträger oder Netzwerk. Er erhält die fünf
PNG-Dateien und einen lokalen GTK-Bildbetrachter. Die persistente
Entwicklungs-VM bleibt unberührt.

Der Betrachter beginnt an der mittleren Kamera. Nach einer Warteprobe
werden dreimal Links, fünfmal Rechts und zweimal Links physisch über
die emulierte Tastatur ausgelöst. Es folgt eine zweite Warteprobe.
An den beiden äußeren Positionen bleibt eine weitere Taste in die
gleiche Richtung wirkungslos. Die Reihenfolge steht vor dem Start
fest und die Tasten werden unabhängig von allen Sensorantworten gesendet.

Die technische Prüfung verlangt zehn bestätigte Anschläge mit
passendem Hardwarecode, zwei Warteproben, acht tatsächliche Bildwechsel,
zwei unveränderte Grenzanschläge und exakte Wiederkehr zum Ausgangsbild.
Jeder stabile Bildschirminhalt muss vollständig mit den erwarteten
dekodierten RGB-Bytes übereinstimmen. Bei Fokusverlust zeigt der
Betrachter kein Kamerabild. Der Zeiger wird in diesem Fenster ausgeblendet.

Die unveränderten nativen Rezeptoren verarbeiten erst nach Ende der
Sitzung die vollständigen Bildschirmabzüge. Wir prüfen, wie viele
tonische Impulsfolgen sich unterscheiden, welche Übergänge phasische
Impulse erzeugen, ob alle vier Gegenrichtungen dieselben Adressen
mit gegensätzlichem Vorzeichen und denselben Zeiten erzeugen und
ob bei unveränderten Bildern Impulse fehlen. Dafür werden keine
Schwellen nachgestellt. Es geht um die technische Übertragung von
Blender-Aufnahmen über den echten Debian-Bildschirm. Der Versuch
enthält weder eine Steuerung der Blender-Oberfläche noch Lernen,
Objekterkennung oder eine Messung autonomen Verhaltens.
