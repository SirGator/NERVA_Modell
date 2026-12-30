# Bewegungen an mehreren Orten aus demselben Netz abrufen

Die [gemeinsame Vorübung](question_model.md) an drei
Cursorpositionen stört die Vorhersage. Eine offene Suche
auf den unverschobenen Ansichten zoom2, joint und bold
mit elf Zeichen pro Position ergab bei gemeinsamem Beginn
keines von 33 vollständigen Bildern. Bei örtlicher Freigabe
mit vier Pixeln Kantenlänge, einem Nachbarring und Schwelle
acht gelangen alle 33. Bei acht Pixeln Kantenlänge gelingen
die 33 mit und ohne Nachbarring. Diese Bilder sind Entwicklungsmaterial.

## Geplante Messung

Wir belassen alle Verbindungen der Bewegungsvorhersage bei
der bestehenden NERVA-Lernregel. Die erste Gruppe erhält den
gemeinsamen Beginn über eine zusätzliche Zelle. Die zweite
braucht am selben Eingang außerdem lokale Aktivität aus der
Umgebung. In einer dritten kappen wir den lokalen Beitrag,
während der gemeinsame Impuls allein zu schwach bleibt.
Alle drei verwenden dieselben Zellen und Kontakte, auch an
unbenutzten Orten. Die Ankunftszeit an den lernenden
Verbindungen bleibt 101 µs.

Wir messen örtliche Gruppen mit vier Pixeln Kantenlänge,
einem Ring benachbarter Gruppen und mindestens acht aktiven
Rezeptoren. Als weitere Gegenproben messen wir kleine Gruppen
ohne Ring und größere Gruppen mit und ohne Ring. Die beiden
Vorzeichen der Bildänderung dürfen zur lokalen Aktivität
beitragen. Der globale Beginn fordert weiterhin beide Vorzeichen.

## Neue Bildfolgen

Ein einziger Durchgang enthält alle sechs unterschiedlichen
Orte der Debian-Aufnahmen in der Folge base, zoom, move,
zoom2, joint und bold. In der Gegenrichtung kehren wir die
Reihenfolge der Vorübung um. Wir verwenden am jeweiligen Ort
ein h. Bei der Prüfung kommen die sieben Ansichten einschließlich
font am Ort von base vor. Das Netz erhält keine Ortskennung.

Wir verwenden je Ansicht die neun aufgezeichneten Zeichen
i, m, c, x, w, g, h, r und y. Für jede Ansicht verschieben wir
jedes Bild in vier diagonale Richtungen um jeweils einen Pixel
auf beiden Achsen. Die Kontrollbilder zeigen dasselbe Zeichen
bei ruhendem Cursor. Mit je einer zusätzlichen Leerprobe und
einer Wiederholung prüfen wir, dass frühere Antworten den Test
nicht verändern.

## Vorab festgelegte Kriterien

Für die kleine Gruppe mit Ring fordern wir bei bewegtem Cursor
mindestens **95 % von 252 vollständig richtigen Bildern je
Reihenfolge**, mindestens 30 Prozentpunkte Vorsprung gegenüber
dem gemeinsamen Beginn bei gleicher Schaltung und mindestens
90 % je Ansicht. Alle 252 ruhenden Kontrollen sollen erhalten
bleiben. Wir berichten außerdem die Gleichheit der Endgewichte
zwischen den beiden Reihenfolgen nach Pixel und Vorzeichen.

Ein Erfolg verlangt die richtigen vorzeichenbehafteten
Restpixel und die exakten lokalen Elektroden. Die Frage ist,
ob die örtliche Kopplung die verschiedenen gelernten Orte
voneinander trennt. Eine richtige Bildmessung allein belegt
keine korrekte Bewegung und keinen Erhalt der zweiten Regel.
Die Messung hält die Zahl der **Orte** und die der
**Hemisphären** begrifflich getrennt.
