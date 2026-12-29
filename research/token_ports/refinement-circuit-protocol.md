# Welche visuellen Partner müssen lokal entstehen?

Wie im [neutralen Versuch](https://github.com/SirGator/NERVA/blob/7e5e261/docs/research/local-recruitment-protocol.md)
trennen wir die Auswahl der erregenden von der Auswahl der
hemmenden Partner, diesmal beim Bildlernen von Sensory. Die
Graphen 22781 bis 22820 sind neu. Die Portbindung erfolgt wie
im [Versuch zur Anregungsdichte](refinement-density.md).

## Zeichenkontakte vor dem Bildlernen

Bei Dichte 1/32 werden nur innere Zellen ungerichtet angeregt.
Wir vergleichen 256 statt 128 Erkundungen mit den identischen
ersten 128 Reizen und Rückmeldungen. Alle gewählten
Zeichenverbindungen starten im Hauptlauf mit Betrag 0,35.
Es gibt keine Eintragung ohne positive lokale Evidenz. Dies ist
ein vorgegebener Anfangswert. Die Quellwahl ist lokal gelernt.
Nach den 256 Beobachtungen vergleichen wir auch den Betrag aus
der Korrelation und die vorgegebene korrekte Zuordnung bei 0,35.
Wir prüfen wieder fehlende Kontakte, Rückmeldung des Nachfolgers
und eine vom Gewinner unabhängige Folge. Die Kontrollen starten
ebenfalls mit 0,35 für tatsächlich gewählte Kontakte.

## Erregung und Hemmung beim anschließenden Bildlernen

Nach 64 Bild-Zeichen-Paaren entstehen bei allen acht Ports wie
zuvor höchstens 32 visuelle Kontakte je Empfänger. Für jeden
Kontakt erzeugen wir eine zufällige Alternative ohne doppelte
Quelle je Empfänger. Die vier Kombinationen übernehmen dieselbe
Zahl und Reihenfolge der Vorzeichen, dieselben Beträge und dieselbe
Vorgeschichte bis zur Bildung dieser Kontakte. Die 256 Übungen
ändern die Gewichte anhand der jeweiligen eigenen Antworten.
Im Hauptlauf werden zusätzlich die neu gebildeten visuellen
Kontakte pro Vorzeichen im fertigen Graphen gesperrt.

## Entscheidung

Wir verwenden die bisherigen Schwellen. Die selbst gewählten
Zeichenverbindungen sollen mindestens 152 von 160 Mal stimmen.
Der Hauptlauf mit beiden lokal gewählten visuellen Quellgruppen
soll mindestens 6.144 vollständige Lösungen erzielen und höchstens
154 hinter der vorgegebenen Verdrahtung liegen. Gegenüber fehlender,
entkoppelter oder verschobener Zeichenverbindung sowie der
zufälligen Wahl beider visueller Quellgruppen sind mindestens 384
zusätzliche Lösungen und 26 Siege auf 40 Graphen erforderlich.
Dieselbe Schwelle gilt für die separate Auswertung der Gegendrehung,
der akuten Sperren, des längeren Verlaufs und der Anfangsstärke.

Die isolierten Beiträge der visuellen E- und I-Wahl sind die
jeweils über die andere Wahl gemittelten Unterschiede zugunsten
der lokalen Zuordnung. Die Wechselwirkung ist der E-Beitrag bei
lokaler I-Wahl abzüglich des E-Beitrags bei zufälliger I-Wahl.
Wir werten beide Richtungen mit 384 und 26. Die Änderungen von
Zustand und Lernmenge bei längerer Erkundung bleiben gekoppelt.
Die Aufgaben und die Kriterien stehen fest, die generelle
Eignung für natürliches Sprachlernen bleibt offen.
