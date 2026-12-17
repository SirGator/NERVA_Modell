# LR-0090-I · Prüfschritt für eine physische Umkehr im Gast

Vor Lernversuchen soll ein einzelner neuer netzloser Debian-Live-Gast
belegen, dass dieselbe HID-Folge im Verlauf der Sitzung tatsächlich
vertauschte sichtbare Wirkungen hat. Die bisherige dauerhafte VM,
das Host-Layout und die vorhandenen Gastdateien bleiben unverändert.

Wir verwenden das bisherige GTK-Zimmer, das Musterfeld, die leere
Textzeile und den unveränderten Zeiger über der Löschkachel. Im
laufenden Gast werden ausschließlich die ursprünglichen X11-Zeilen
der Tasten A und B getauscht und danach zurückgesetzt. Dazu protokolliert
das Gastprogramm den ursprünglichen und wirksamen Schlüsselplan sowie
die von GTK gelieferten Hardwarecodes und Zeichen. Keine Eingabe
durch Textübertragung, Einfügen oder direkte Änderung der Zeichenkette.

Drei Abschnitte mit jeweils identischer Folge A, B, Warten, B, A.
Vor und nach jeder Probe ist der sichtbare Anfangszustand mit dem
früher aufgenommenen Bild der Musterszene zu vergleichen. Nach einer
Taste stellt ein physischer Klick die Startansicht wieder her. Jede
Taste muss im ersten und dritten Abschnitt das eigene, im zweiten
das jeweils andere bekannte Zielbild erzeugen. Das Warten muss das
Bild unverändert lassen. Wir vergleichen alle 1.280×800 RGB-Pixel
über SHA-256 sowie die Änderungen gegenüber dem Vorbild. Die
ursprüngliche Abbildung muss nach Rückstellung wieder wirksam sein.
Ein Fehler bleibt als technische Abweichung sichtbar.

Das ist eine technische Kontrolle für den nächsten Lernversuch.
Es ist kein neuronaler Erwerbstest und kein Test allgemeiner
Anwendungsoberflächen.
