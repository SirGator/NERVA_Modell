# Genügt ungerichtete Erkundung für spätere Bildantworten?

Wir übernehmen die [ausgewählte Bedingung](refinement-gain.md) und
testen sie an 40 neuen Graphen 22701 bis 22740. Zuerst muss jeder
Ausgang seine eigene Zeichenverbindung aufbauen. Anschließend muss
das Netz das passende Zeichen bei einem Bild ohne Zeichenreiz erzeugen.
Die Bildregeln, Belichtungen, Übungsfolgen, Auswertung und gemeinsamen
Mechanismen bleiben wie im [Rückmeldungsversuch](refinement-echo.md).

## Eingriffe vor der ersten Bildpaarung

* 128 Erkundungen auf schwarzem Bild mit je zwei Fenstern zu 50 ms.
  Nur die 504 inneren Zellen dürfen bei der Erkundung mit
  Wahrscheinlichkeit 1/8 die neun Pulse erhalten. Kein Port wird
  dabei direkt angeregt. Jeder Ausgang benötigt vorab einen inneren
  erregenden Zufluss ab 0,25. Die vier Eingänge und vier Ausgänge
  sind zu Beginn ohne direkte Zeichenverbindungen.
* Die Umgebung meldet eine eindeutige Ausgabe mit Abstand größer
  als $10^{-5}$ im Folgefenster über das zugehörige Eingabeneuron
  zurück. Jede Quelle konkurriert wie zuvor nach normierter
  Kovarianz. Keine Paarung erhält das Symbol oder die Klasse als
  Argument. Die Stärke des Gewinners ist $0{,}35\max(0,r)$.
* Dieselbe Wahl und derselbe Zustand dienen zwei weiteren Kopien
  mit der bisherigen regularisierten Steigung bzw. der konstanten
  Stärke 0,35 für alle gewählten Kontakte. Zwei weitere Kopien
  erhalten keine bzw. alle vier korrekten Kontakte mit 0,35.
* Zwei andere Rückmeldungen verwenden dieselben zufälligen Impulse.
  Bei einer Ausgabe folgt deren Nachfolger modulo vier oder das
  nächste Zeichen im festen Zyklus nach Zeitindex unabhängig vom
  Gewinner. Die Zahl der Antworten kann sich dabei ändern. Bei
  Stille entfällt die Rückmeldung in allen Bedingungen.
* Diagnostisch prüfen wir auch den dünneren Reiz mit 1/32 bei
  eigener Rückmeldung und allen drei Stärken. Die Hauptbedingung
  bleibt unabhängig vom Ergebnis 1/8.

## Bildlernen und Entscheidung

Nach der Erkundung laufen die Zustände weiter, über 64 Bildpaare,
256 Übungen und den Bildtest. Vier Zuordnungen starten von Kopien
desselben Erkundungsendes. Für das Hauptnetz werden zusätzlich die
visuellen Quellen mit gleichem Vorzeichen und Empfänger zufällig
gebildet bzw. nach dem Lernen die neuen erregenden oder hemmenden
visuellen Kontakte einzeln nach Polarität gesperrt.

Als Erfolg der eigenen Rückmeldung verlangen wir mindestens 152 von
160 richtige Verbindungen und mindestens 6.144 von 7.680 vollständig
gelöste Bildpositionen über alle vier Umbelegungen. Die Hauptvariante
darf höchstens 154 vollständige Lösungen hinter der vorgegebenen
Verdrahtung liegen. Gegenüber jeder der verschobenen, entkoppelten,
kontaktlosen und zufälligen Kontrollen verlangen wir 384 zusätzliche
Lösungen und mindestens 26 Siege auf 40 Graphen. Den gleichen Kontrast
prüfen wir separat gegenüber beiden Polaritätssperren, der alten
Steigung und der konstanten Stärke. Ebenso prüfen wir die vorhergesagte
Drehung um minus ein Zeichen bei verschobener Rückmeldung gegenüber
deren normaler Wertung. Im dünneren Versuch berichten wir dieselben
Rohgrößen und gepaarten Unterschiede zu den anderen Stärken. Ein
Gewinn an starken Kontakten allein ist kein Erfolg beim Bildlernen.
