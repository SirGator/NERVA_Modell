# E9b · Mehr Verarbeitungsneuronen beim Lernen durch Vorführungen

Festlegung vor der Auswertung der größeren Schaltungen. Können mehr
neuronale Kombinationen derselben Bildsignale die in [E9a](E9a.md)
beobachteten Zuordnungen stabilisieren und auf ungleiche Buchstaben
übertragen? Beide Ausgangsfolgen, die ersten vier neuen Formen und
der frühe Prüfzeitpunkt stammen aus derselben Versuchsreihe.
Die Studie untersucht die Reproduzierbarkeit und die Wirkung der
Netzgröße auf diesen konkreten Aufgaben.

## Neue Netze ab der ersten Erfahrung

Jedes Netz beginnt mit 1.152 regulären Sehsensoren, zwei Kopien
eigener Handlungen und zwei motorischen Neuronen. Wir vergleichen
0, 256, 1.024, 4.096 und 16.384 zusätzliche Verarbeitungsneuronen.
Jedes erhält drei verschiedene zufällig gewählte visuelle Eingänge
mit identischer Stärke 0,55 und je 10 µs Übertragungszeit. Zwei
gleichzeitige Impulse reichen bei Schwelle 1 zum Feuern. Es gibt
weder eine feste Projektion zum Motor noch eine Kenntnis der Zeichen.
Die motorischen Verbindungen dieser Zellen entstehen über dieselbe
lokale Regel wie die direkten Verbindungen der Bildsensoren.
Während der Entwicklung sind Zahl und Eingänge der zusätzlichen
Zellen unverändert. Lehrer und Versuchssteuerung können sie weder
auswählen noch aktivieren.

Für jede positive Größe verwenden wir drei Verdrahtungen mit den
Startwerten 91, 92 und 93. Bei gleichem Startwert bleiben die
Eingangstripel der kleineren Population im größeren Netz erhalten.
Das Netz ohne zusätzliche Zellen wird je Gast einmal gemessen. Alle
Größen lesen die motorischen Potenziale bei 620 µs im Fenster aus,
damit der Weg über zwei Verbindungen nach dem Beispiel bei 600 µs
ankommen kann. Die Schwellwerte der Motorneuronen liegen einheitlich
bei 65.536, die Regel für die tatsächliche Wahl bleibt unverändert.
Die Nullgruppe kontrolliert die Umstellung gegenüber E9a mit 610 µs.

## Vergleich

Pro Schaltung und Gast beginnen wir mit den ursprünglichen 32 freien
Fenstern und zwölf vertauschten Beispielen mit 300 µs Abstand. Dann
teilen wir den Lernverlauf in beide Anfänge auf. Es folgen je 24 richtige
Vorführungen bei 450 µs und die 24 Beispiele mit aufgefüllten
Einzelzeichen aus E9a. Nur die Antwort des jeweiligen Netzes bestimmt
das sichtbare Ergebnisbild. Im Nachlauf verwenden wir dafür
ausschließlich die archivierten Wirkungen aus der freien Kalibrierung.
Wir vergleichen auch den Stand nach der freien Phase, nach der
Fehlinformation und vor den aufgefüllten Beispielen getrennt.
Das unterscheidet bereits vorhandene richtige Antworten, tatsächlich
erworbene Fehler und spätere Korrekturen.

Für die größte Population mit Verdrahtung 91 entstehen zwei neue
Aufnahmen in den Gastmaschinen. Darin wird die [Blindprüfung](E9a.md)
mit allen 56 Anzeigen nach fünf und zwölf aufgefüllten Einzelzeichen
in beiden Reihenfolgen durchgeführt. Für die anderen Schaltungen
verwenden wir dieselben real aufgezeichneten Vollbilder im Nachlauf.
Die Kontrolle der größten Population muss beide Aufnahmen einschließlich
eigener Entscheidungen und neuronaler Speicherstände reproduzieren.
Jede Blindprobe läuft ohne Lehrer in einer eigenen eingefrorenen Kopie.

## Auswertung

Hauptvergleich sind die 28 neuen Aufgaben nach allen zwölf aufgefüllten
Einzelzeichen, unabhängig von der Anzahl zuvor passender Demonstrationen.
Wir berichten auch den früheren Prüfpunkt, die zwölf Mischpaare,
Einzelzeichen und Doppelzeichen getrennt, die 24 alten Proben und die
zwei eigenen Wirkungen. Stille ist ein Fehler. Die reinen Leerzeichen
bleiben unbewertet. Wir prüfen den Erhalt nach 32, 128 und 512 weiteren
freien Fenstern separat. Die freien Nachläufe beeinflussen nie die
Fortsetzung des Unterrichts.

Für jede positive Größe gibt es zwölf Verläufe aus zwei Gästen, zwei
Anfängen und drei Verdrahtungen. Wir vergleichen jeden mit der passenden
Nullgruppe. Vollständiger Transfer verlangt 28 von 28 bei allen
Verläufen derselben Größe am jeweiligen Testpunkt. Für Stabilität muss
das für alle freien Intervalle gelten. Berichtet werden auch Streuung,
Änderung gegenüber der Kontrolle und tatsächlich aktive neue Zellen.
Die Ausgangsbilder und Teile der Vorgeschichte werden gemeinsam genutzt.
Aus dem Vergleich folgt keine allgemeine Aussage über die beste Größe
eines lernenden Netzes.
