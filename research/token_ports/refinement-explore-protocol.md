# Welche Anregung reicht für selbst gewählte Zeichen aus?

Die [Rückmeldung](refinement-echo.md) bildete die fehlenden
Verbindungen zuverlässig, aber jede Ausgabe folgte der gezielt
angeregten Zelle. Wir untersuchen die Grenze zwischen einer
vorgegebenen Folge und der Reaktion des Netzes auf ungerichtete
Reize. Im Mittelpunkt steht die Phase vor dem ersten Bild-Zeichen-Paar.

## Suche ohne Bildklassen

20 neue Graphen 22661 bis 22680. Identische Portwahl wie im
Rückmeldeversuch, mit allen 16 offenen Verbindungsrichtungen.
Pro Variante 32 Versuche zu zweimal 50 ms. Im zweiten Zeitfenster
wird wie zuvor das tatsächlich ausgegebene Zeichen zurückgemeldet.
Im ersten Zeitfenster vergleichen wir die folgenden Reize.

* Schwarzbild ohne weiteren Reiz und unabhängige schwarzweiße
  Pixel mit 1/8 oder 1/2 aktiven Bildpunkten.
* Schwarzer Hintergrund mit zufälliger Anregung der inneren 504
  Zellen. Pro Versuch wird jede dieser Zellen unabhängig mit
  Wahrscheinlichkeit 1/32, 1/8, 1/4 oder 1/2 angeregt. Keine
  der acht Portzellen erhält dabei einen direkten Reiz.
* Als Diagnose ein gemeinsamer, gleicher Reiz an allen vier
  Ausgängen zusätzlich zur Anregung von 1/8 der inneren Zellen.
  Wir testen Pulsamplituden 0,1, 0,2 und 0,4.
* Als zweite Diagnose unabhängig an jeder der vier Ausgangszellen
  mit Wahrscheinlichkeit 1/4 die bisherige Pulsfolge, ohne
  Vorgabe eines Gewinners.
* Als obere Kontrolle die frühere gezielte Anregung.

Alle Anregungen verwenden neun Pulse im Abstand von 5,1 ms und
soweit oben nicht abweichend festgelegt Amplitude 1,5. Derselbe
Zufallsstrom liefert geschachtelte Teilmengen bei geänderter
Intensität. Die Auswahl des Gewinners erfordert neue Spikeaktivität
und einen Vorsprung von mehr als $10^{-5}$ im Spurzuwachs. Bei
Stille oder zu kleinem Abstand entfällt die Rückmeldung. Für die
lokale Wachstumsregel bleiben alle 32 Zeitfenster erhalten, auch
jene ohne Ausgabe.

## Entscheidung

Wir zählen vor jeder visuellen Ausbildung getrennt die Zahl der
ausgegebenen Zeichen, die Abdeckung aller vier Ausgänge, die
lokal gewählten Verbindungen sowie das Gewicht. Eine Verbindung
ist korrekt, wenn ihr Ursprung derjenige Eingang ist, an den das
Zeichen des Empfängers zurückgemeldet wird. Zusätzlich berichten
wir, wie viele korrekte Verbindungen mindestens Gewicht 0,25
erreichen. Eine zufällige Aktivität in der falschen Reihenfolge
kann ebenfalls die Bildung eines Kontakts auslösen.

Eine Variante ohne direkte Anregung der Portzellen soll mindestens
76 von 80 richtige Kontakte ergeben und mindestens 16 der 20
Graphen vollständig verbinden. Wir bevorzugen die meisten vollständig
verbundenen Graphen, dann die meisten korrekten Kontakte und bei
Gleichstand die geringste zusätzliche Anregung. Falls keine dieser
Varianten die Hürde erreicht, werten wir die Diagnosearme getrennt
nach denselben Kriterien. Eine gute Kalibrierung zeigt noch keine
funktionierende Bildassoziation. Für eine solche Aussage braucht
es eine gesonderte Prüfung auf neuen Graphen.
