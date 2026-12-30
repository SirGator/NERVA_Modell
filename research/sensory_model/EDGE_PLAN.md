# Darf ein kompakter Fleck auf einer Seite an das Zeichen grenzen?

Bei der [ersten Kontrastschicht](field_contrast.md) blieben alle
62 Fehler des Hauptvergleichs auf die obere Kante der gerasterten
Zeichen beschränkt. Dort liegen Striche häufig so nah, dass sie
im hemmenden Außenring des Flecks Impulse erzeugen.

## Was bereits bekannt ist

Eine offene Vorrechnung mit den bekannten Vorlagen prüfte
Schwellen von sechs bis neun, verschiedene Ringstärken und das
Auslassen einer Ringseite. In dieser Vorrechnung ließ sich die
obere Kante bereinigen, wenn wir auch schwächere Nachbarn und
vollständig gefüllte Quadrate berücksichtigten. Die vier alten
Kanten, sauberen Zeichen, hellen linken Flecken und das
ausgefüllte Quadrat sind Entwicklungsmaterial.

## Geplante Schaltung

Die erregende Messung spricht ab 160 an, die hemmende ab 24.
Ein dichtes Zentrum braucht mindestens sieben starke Impulse im
inneren Quadrat von drei mal drei Pixeln. Ein schwacher Nachbar
zwischen beiden Schwellen hemmt diese Erkennung. Bei einem
vollständig gefüllten inneren Quadrat kann eine weitere Zelle die
Hemmung des Zeichens blockieren.

Vier Gruppen erhalten je die Impulse aus drei Seiten des
Außenrings, einschließlich der Ecken außerhalb der offenen
Seite. Die vier Wege arbeiten an jedem Ort in beiden Vorzeichen.
Es gibt keine Vorgabe, welche Kante gerade geprüft wird.
Die bisherige Abschaltung bei Bewegung bleibt erhalten.

Wir vergleichen die gewählte Variante mit einem geschlossenen
Ring, einer ohne Wirkung der schwachen inneren Nachbarn, einer
ohne Schutz des ausgefüllten Quadrats und einem wirkungslosen
Ausgang. Die gleiche Zahl von Zellen und Kontakten bleibt in
allen fünf Varianten erhalten.

## Neue Prüfungen

Wir verschieben das Bild um einen Pixel nach links und einen
nach unten. Der Mittelpunkt des Störfeldes liegt an jeder
Kante um zwei Pixel von der früheren Kantenmitte versetzt.
Geprüft werden beide Vorzeichen eines Kontrasts aus den
Kanalwerten 162, 192 und 226.

- Bei sieben Pixeln bleiben zwei diagonal gegenüberliegende
  Ecken frei.
- Bei acht Pixeln fehlt in der Mitte einer Seite ein Pixel.
  Die Mitte des Quadrats bleibt in beiden Formen aktiv.

Das ergibt 16 Prüfungen pro Zeichen. Wir fordern für jedes
Vorzeichen je Bildsammlung mindestens **90 %** vollständig
richtige Felder mit beiden Elektrodenmengen. Wir zählen auch
sieben und acht Pixel getrennt. Alle sauberen Zeichen und alle
bisher mit acht hellen Randpixeln bei Bewegung erhaltenen
Bilder sollen erhalten bleiben. Dasselbe gilt für die 13
ausgefüllten Quadrate. Die offenen Kanten sollen im Mittel
mehr vollständige Fälle als der geschlossene Ring erhalten.
Entscheidend ist der Vergleich innerhalb derselben Darstellung
und derselben Störung.

Die Zeichen selbst bleiben bekannt. Die Aufgabe misst den
Transfer der Störunterdrückung auf andere Formen, Positionen,
Vorzeichen und Kontraste. Als Grenze zeigen wir dieselben
kompakten Formen auch einzeln als beabsichtigte Zeichen.
Die Bewertung hängt dann von der Bedeutung des Musters ab,
zu der das Netz keine Information erhält.
