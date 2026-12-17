# LR-0090-I · Vier Tastaturfunktionen auf einem lokalen Debian-Desktop

## Vorabfrage

Beim [Verschieben einer vollen Textzeile](../debian_goal_choice/saturation_flow/README.md)
veränderte schon eine zufällige A/B-Folge den Bildschirm in 377
von 384 Gelegenheiten. Für eine spätere Prüfung von Handlungsfolgen
brauchen wir wiederkehrende Zustände, in denen eine Richtungstaste,
Eingabe oder Zurück jeweils wirken oder ins Leere gehen kann.

Der vorhandene Debian-Live-Start, die GTK-Oberfläche mit optischer
Fokusprüfung, die Auslieferung einzelner QEMU-Tasten und die
RGB-Sensorprogramme sind unabhängig nutzbar. Die bisherige Anwendung
quittiert jedoch nur A/B als Tastaturaktionen. Deshalb erhält ein
eigener flüchtiger Gast ein lokales GTK-Leseprogramm. Es richtet in
einem privaten temporären Ordner drei Unterordner mit je zwei
Textdateien ein. Jede Datei besitzt zwei Seiten. Die Dateien werden
beim Öffnen lokal gelesen. Alle Inhalte stammen aus dem Versuch.
Es gibt weder ein Netzwerk noch einen Zugriff auf persönliche
Gastzustände oder Dateien.

## Oberflächen und Messung

Jeder Gast beginnt mit der Auswahl des ersten Ordners. Hoch und Runter
bewegen die Auswahl innerhalb der aktuellen Liste oder wechseln im
Dokument die Seite. Am Rand bleiben sie wirkungslos. Eingabe betritt
einen Ordner oder öffnet eine Datei auf der ersten Seite. Im Dokument
bleibt sie ohne Wirkung. Escape schließt das Dokument oder verlässt den
Ordner und hält die zuvor gewählte Position der übergeordneten Liste.
In der obersten Liste bleibt Escape wirkungslos. Es gibt keinen
automatischen Umlauf, keine blinkende Markierung und keine speziellen
Erfolgssignale.

Dies ergibt 3 sichtbare Ordnerauswahlen, 6 Dateiauswahlen und 12
Leseseiten. Der Gast quittiert allein die physische Taste und ihren
Hardwarecode. Über die Verbindung zum Gast sind lediglich die
Startbereitschaft und diese Quittungen zugänglich. Der externe
Beobachter rekonstruiert den erwarteten Zustand erst aus der
protokollierten Folge. Er vergleicht wiederholt erreichte
Vollbilder, prüft die tatsächlichen Zustandsänderungen und bestimmt
die abgedeckten Funktionen. Keine Zustandsnummer, Position, Tastenfolge
oder Bewertung ist ein Eingangssignal für einen Organismus.

Vor jedem Eingriff muss das reale Bild dem letzten Nachbild entsprechen.
Jeder Schritt misst die unveränderte tonische 8×8-Transduktion des
ganzen Vorbildes und die ursprüngliche sowie die zuvor kalibrierte
Differenzspur aus beiden Vollbildern. Die zurückgehaltenen Rohbilder
bleiben lokal. Hashes, Impulsfolgen, Zeiten und Hardwarequittungen
werden gespeichert. Bei einem Abbruch gibt es keine Aussonderung oder
Ersatzmessung.

## Festgelegte Kontrollen

Zwei getrennte, frisch gebootete Gäste absolvieren je 64 physische
Anschläge ab demselben Startbild. Der Zufallsarm zieht mit
`Random(94081)` unabhängig gleichverteilt aus Hoch, Runter, Eingabe
und Escape in dieser Reihenfolge. Die externe Referenz besucht die
Ordner in zwei Durchgängen, zunächst vorwärts und dann rückwärts.
Sie öffnet beide Dateien, liest jeweils die zweite Seite, kehrt
zur ersten Dateiauswahl zurück und verlässt den Ordner. Das ergibt
zehn Anschläge pro Ordner sowie zwei Übergänge pro Durchgang.
Diese vorab festgelegte Folge ist eine technische Positivkontrolle.

Erst nach diesen 64 Entscheidungen prüft der Referenzgast alle
21 × 4 Möglichkeiten jeweils einmal getrennt. Jeder Fall startet
auf der ersten Ordnerauswahl, navigiert mit festem Präfix zur
Testlage und liefert genau eine Testtaste aus. Anschließend kehren
zwei Escape und zweimal Hoch unabhängig vom Ausgang zur Startlage
zurück. Auch diese Eingriffe werden aufgezeichnet. Sie zählen
weder zu den beiden 64er-Läufen noch als zusätzliche unabhängige
Wiederholungen von Prüffällen.

## Vorabentscheidung

- Beide 64er-Läufe, sämtliche 84 Einzelprüfungen und alle Hilfsschritte
  müssen mit korrekten Hardwarequittungen, vollständiger Bildkette
  und ohne technische Fehler vorliegen.
- Die untersuchten Zustände müssen genau 21 verschiedene, bei Rückkehr
  identische RGB-Bilder bilden. Auswärtige Tastenschritte dürfen keine
  künstlichen Bildänderungen erzeugen. Jede der vier Tasten muss
  in der Einzelprüfung sowohl wirken als auch wirkungslos bleiben.
- Die Referenz muss 64 sichtbare Wirkungen und alle sechs Dokumente
  mit beiden Seiten erreichen. Der Zufallslauf muss mindestens zwölf
  wirksame Entscheidungen weniger erreichen.
- Als gesondertes Sensorkriterium sollen mindestens 18 verschiedene
  exakte tonische Impulsfolgen entstehen. Von den wirksamen
  Einzelschritten sollen mindestens 90 % kalibrierte Differenzimpulse
  auslösen und alle unwirksamen stumm bleiben.

Dies ist eine technische Laborprüfung mit einem Zufallsstart. Sie
prüft keine neuronale Handlungsauswahl und keine selbst entwickelte
Strategie. Die vollständige Zustandsprüfung liefert unabhängig vom
einzelnen Zufallsverlauf die erreichbare Zahl wirksamer Tasten pro
Ausgangslage.
