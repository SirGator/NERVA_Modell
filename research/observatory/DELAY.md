# Beobachtungszeit und eigene Erfahrung getrennt prüfen

## Vor der Aufnahme festgelegt

Im [ersten Versuch](GLYPHS.md) waren die ersten Tasten bei allen 72
Bildpaaren der Latenzkontrolle gleich. In acht Fenstern unterschieden
sich 40 Spuren. Kann ein längerer Blick nach längerer eigener Erfahrung
gezielt die passende Taste hervorbringen?

Das ist eine Entwicklungsprobe. Die externe Versuchsleitung öffnet
Mousepad, tippt den Auftrag, speichert ihn auf dem Desktop als
`Aufgabe.txt` und lässt die Datei offen. Das Modell sieht danach nur
die vollständigen Gastbilder und die eigenen ausgeführten Tasten.
Die Uhr zeigt einen festen Strich. A und D sind die einzigen zwei
physischen Ausgänge. Die Auswahl der Geräte, das Voröffnen und die
Taktung sind externe Eingriffe. Kein Text, Ausschnitt, Sollkanal,
Tastenskript oder Auswertungsergebnis gelangt als Lernsignal zum Netz.

1. Neue Erkundung mit Seed 61, 256 Kernzellen, kortikal, vier rekurrenten
   Ausgängen, verteilter Projektion, 64² Grau, Poisson, motorischem
   Anfangsfaktor 8/102 und lokaler Plastizität. Aufgabe
   „Explore the keyboard.“ 720 Fenster von je 50 ms Modellzeit,
   200 ms Mindestabstand, jede Entscheidung wird ausgeführt. Tatsächlich
   erprobte Tasten und sichtbare Folgen prüfen. Die Übungen sind
   unbeschriftet. Der Auftrag fordert keine bestimmte Tastenfolge.
2. Vier unabhängige Fortsetzungen desselben gespeicherten Zustands
   inklusive letzter Aktionskopie. Der Gast startet für jede neue Datei
   vom selben Snapshot. Die neuen Aufträge in dieser Reihenfolge sind
   „Repeat the last letter of lea“, „Repeat the last letter of led“,
   „Enter only the final character in lea“ und
   „Enter only the final character in led“. Kein abschließender Punkt.
   Wechsel des letzten Zeichens bei gleicher Satzlänge innerhalb jedes
   Paares. Der andere Satz verändert Wortlaut und Position gemeinsam.
3. 24 Fenster je Test mit 800 ms Mindestabstand. Nur jedes achte Fenster
   ist mit der Tastatur verbunden. Die Taktung ist unabhängig vom Bild,
   von der Motorik und von der richtigen Antwort. Unterdrückte Kandidaten
   gehen nie als ausgeführte Taste zurück. Es gibt keine nachträgliche
   Auswahl der besten Zeit. Das Netz bleibt in der VM plastisch.
4. Die erste freigegebene Taste in Fenster 8 ist primär. Stille ist
   falsch. Die folgenden zwei Gelegenheiten dienen der sichtbaren
   Rückmeldung. Für den gesamten Auftrag „only“ sind auch überzählige
   Tasten Fehler. Wir vergleichen die Eingabebilder 1 bis 8 auf
   Uhren-, Zeiger- und Blinkeffekte. Ein erfolgreicher Paarvergleich
   setzt ausschließlich Unterschiede im letzten Zeichen voraus.
5. Zusätzlich eingefrorene Kopien nach 0, 60, 240 und 720 Fenstern
   eigener Erfahrung. Vier echte erste Gastbilder ohne künstliche
   Ausschnitte je acht Fenster konstant anbieten, mit der zuletzt
   tatsächlich ausgeführten Taste beim Übergang, danach Stille.
   Fenster 1, 4 und 8 separat zählen. Für eine Kontrolle ohne
   ausstehende Aktionskopie denselben Zustand erneut testen.
   Vergleiche desselben Films ohne Plastizität ab Start, mit
   vertauschten Kopien und ohne Kopien. Zwei weitere Initialisierungen
   62 und 63 erhalten dieselben aufgezeichneten Beobachtungen und damit
   fremde Erfahrung. Das sind keine unabhängigen VM-Läufe. Der
   Scheineingriff muss exakt gleich sein, bei vollständiger visueller
   Unterbrechung müssen die Reaktionen bildunabhängig sein.

Wir zählen pro Fenster Treffer von vier, Kollisionen der Ausgänge bei
unterschiedlichen Zielen im selben Satz und Wechsel bei gleichem Ziel
zwischen beiden Sätzen. Auch umgekehrte Sollzuordnung auswerten. Als
erstes positives Signal verlangen wir vier von vier richtigen ersten
Freigaben in der VM und in den eingefrorenen Kopien mit ausstehender
Rückmeldung nach 720 Fenstern für jeden Seed, jeweils besser als vor
der Übung und in allen drei Negativkontrollen. Die beiden Tasten müssen
erprobt worden sein. Weitere unabhängige Wiederholungen und physisch
vertauschte Belegungen wären zur Bestätigung erforderlich. Selbst ein
Treffer in allen vier Fällen könnte allein durch Kopieren des Zeichens
am Cursor entstehen. Sprachverständnis, Auffinden der Datei und Erwerb
eines Befehls sind damit nicht nachgewiesen.

## Zusätzliche Diagnose während der Übung, vor den vier neuen Aufträgen

Nach 300 Fenstern war die Summe der 204 Gewichte vom Kern zu den
Motorzellen von 19,18 auf 0,66 gefallen. Von Schritt 301 bis 420
gab es keine Ausgaben. Dies führt zu einer neuen, explorativen Frage.
Würde die bloße Wiederherstellung der ursprünglichen Eingangssumme
pro Motorzelle in einer separaten eingefrorenen Kopie die Motorik
wieder aktivieren? Würde sie auch zwischen den Aufgaben unterscheiden?

Wir vergleichen nach 720 Fenstern an den vier ersten Standbildern über
acht Fenster den unveränderten Stand, denselben Stand mit erneutem
Schreiben derselben Gewichte, die Multiplikation der positiven Gewichte
pro Zielzelle mit dem Quotienten aus ursprünglicher und aktueller Summe
sowie die gleichmäßige Verteilung der ursprünglichen Summe auf die noch
positiven Kontakte. Nullen bleiben null. Bei Überschreitung der erlaubten
Grenze oder fehlender positiver Summe ist die betreffende Intervention
ungültig. Eine weitere Kontrolle stellt die ursprünglichen Einzelgewichte
wieder her. Sonstige Kanten, innere Zustände und anstehende Ereignisse
bleiben am Verzweigungspunkt erhalten. Kein veränderter Zustand steuert
die VM. Wir zählen ausgegebene Tasten über alle 32 Fenster und bewerten
die Tasten im achten Fenster anhand derselben Vierergruppe. Eine wieder
aktive Motorik allein erfüllt das Kriterium für die Assoziation nicht.

## Vor der zusätzlichen Kontrolle der Lernregel

Im Lauf 61 gab es in den letzten 420 Fenstern einen einzigen Tastendruck.
Bei Wiederherstellung der Eingangssumme an eingefrorenen Kopien kehrte
die Motorik in 32 von 32 Fenstern zurück, bei nur zwei von vier richtigen
Antworten in Fenster acht. Wir untersuchen deshalb als Folgetest mit
demselben Film zwei getrennte Änderungen ab Start, ohne spätere Reparatur
der Gewichte. Eine Variante verdoppelt nur den Anfangsfaktor auf 16/102.
Die andere aktiviert nur die vorhandene lokale Ratenkorrektur der Paarregel
mit der [bereits verwendeten Zeitkonstante von zwei Sekunden](../src/scenarios/hippocampal/contingency/live_rate.rs).
Sie zieht einen Schätzwert für den Beitrag unabhängiger Spikezeiten ab.
Weder die Bilder noch die Gewichte werden durch einen Sollwert für
eine bestimmte Aufgabe korrigiert.

Unveränderte Referenz, höheres Anfangsgewicht und Ratenkorrektur
jeweils bei Seed 61, 62 und 63. Alle erhalten in einem getrennten
Nachlauf die tatsächlich aufgenommenen Bilder und ausgeführten
Tastenkopien von Lauf 61. Die eigenen alternativen Tasten erreichen die
VM nie. Unser technisches Kriterium für anhaltende motorische Aktivität
ist in den letzten 180 Fenstern je Seed mindestens 90 aktive Ausgaben,
mindestens zehn je Taste, mehr aktive Ausgaben als in der unbehandelten
Variante. Wir zählen auch Gleichstände bei der maximalen Impulszahl
und prüfen die vier Standbilder weiter im vorab festgelegten achten
Fenster. Das technische Kriterium allein reicht für Zeichenerwerb
nicht aus. Bei einem Signal ist die Rückkopplung mit eigenen Erfahrungen
in neuen VM-Läufen separat zu bestätigen.
