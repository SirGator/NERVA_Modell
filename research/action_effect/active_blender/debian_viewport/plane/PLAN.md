# Blender-Kamerafeld im isolierten Debian-Gast

Eine frische Debian-Live-Sitzung lädt die bekannte Blender-Szene und
das schreibgeschützte Programmmedium. Eine eigene modale Eingabe bewegt
nur die Kamera. Die Pfeiltasten ändern horizontal bzw. vertikal eine
von zwei ganzzahligen Koordinaten zwischen −2 und +2. Ein Schritt
entspricht 0,25 Szeneneinheiten. Blickrichtung und Kameraparameter
bleiben fest. Der dauerhafte Desktop ist an der Messung unbeteiligt.

Der vorab festgelegte Ablauf beginnt mit einem Wartefenster und führt
jede Taste aus der Mitte aus, gefolgt von der zugehörigen Rückkehr.
Nach zwei Links- und zwei Abwärtsschritten folgen die unteren und linken
Anschläge sowie ein Wartefenster. Eine Schlangenlinie durchläuft alle
fünf Zeilen. Am oberen rechten Eck folgen beide Anschläge und ein
Wartefenster. Zwei abwechselnde Links- und Abwärtsschritte führen zurück
in die Mitte und enden mit einer Wartebeobachtung. Das ergibt 48
Gelegenheiten, 44 quittierte Tasten, 40 Bewegungen, vier Anschläge und
vier Wartefenster. Es läuft immer nur ein Gast dieses Versuchs.

Alle Tasten müssen genau einen QEMU-Druck, eine Freigabe und eine
passende Blender-Meldung besitzen. Nach jeder Gelegenheit wird der
aktuell gezeichnete Bildschirm als vollständiges RGB-Bild erfasst.
Bei einer tatsächlichen horizontalen bzw. vertikalen Kamerabewegung
müssen sich die beiden sichtbaren Markierungen entlang der gewählten
Achse jeweils mindestens 10 Pixel in der erwarteten Bildrichtung
verschieben. In der anderen Achse sind jeweils weniger als zwei Pixel
zulässig. Bei Anschlag und Warten sind in beiden Achsen weniger als ein
Pixel zulässig. Alle 25 Stellungen müssen erreicht und durch mindestens
25 verschiedene erste RGB-Bilder unterschieden werden. Wiederansichten
werden separat erfasst. Kein nachträgliches Verwerfen kleiner Änderungen.

Die native Transduktion erhält ausschließlich die unveränderten
vollständigen Bildschirmbilder. Wir speichern tonische 32×20-Impulse
und die zuvor verwendete kalibrierte phasische Antwort je Bildpaar.
Die kalibrierte Antwort soll bei allen Bewegungen vorhanden sein und
bei den acht stationären Gelegenheiten stumm bleiben. Positionsmeldung
und externer Markierungsschwerpunkt dienen nur der Messtechnik. Der
Skriptplan wählt die Tasten vorab und verwendet weder Bildwerte noch
Auswertungsergebnisse für die nächste Wahl. Öffentliche Daten enthalten
Prüfsummen, Impulse und technische Quittungen. Vollbilder bleiben privat.
