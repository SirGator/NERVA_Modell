# Findet der Ausgang seinen Zeicheneingang durch Rückmeldung?

Bei der [Unterbrechung der Zeichenverbindung](refinement-bridge.md)
fehlte beim Lernen die Vergleichsinformation. Wir prüfen, ob sie
sich vor den ersten Bildern durch eine lokale Wachstumsregel aus
eigenen Ausgaben und nachfolgenden Eingaben gewinnen lässt.

## Aufbau auf 40 neuen Graphen 22621 bis 22660

Vier erregende Eingänge und vier erregende Ausgänge ohne direkten
Netzhautkontakt werden einmal nach anatomischer Verfügbarkeit
gewählt. Wir bevorzugen Zellen mit vielen freien visuellen Quellen.
Von keinem der vier Eingänge darf ein Kontakt zu einem der vier
Ausgänge bestehen. Alle 16 Richtungen müssen innerhalb des
Suchradius 1 liegen. Zellidentitäten bleiben im Versuch fest.

Vor dem ersten Bild laufen 32 Versuche zu zweimal 50 ms auf
schwarzem Hintergrund. Jeweils neun Pulse regen explorativ einen
der vier Ausgänge an. Wir verwenden zweimal die ausgeglichene
Folge der bisherigen 16 Reize. Ein eindeutig größter positiver
Zuwachs der Aktivitätsspur liefert das ausgegebene Zeichen.
Die Rückmeldung erregt danach mit demselben Pulsprofil dessen
Eingang. Bei Stille oder Gleichstand entfällt sie.

Für jeden Ausgang dürfen alle räumlich verfügbaren erregenden
Verarbeitungszellen ohne bestehenden Kontakt konkurrieren.
Die bisherige normierte zentrierte Paarungsregel vergleicht den
späteren Zuwachs der Quelle mit dem früheren des Empfängers.
Nur eine positiv belegte Quelle je Empfänger darf wachsen.
Wir verwenden 32 Beobachtungen, Regularisierung 0,01, Schwelle
$10^{-6}$ und die projizierte Gewichtskorrektur ab null mit Rate 1
und Obergrenze 0,35. Die Regel erhält weder den explorativen
Pulsindex noch die ausgegebene Zeichenkennung noch die Bildklasse.
Die Rückmeldung selbst enthält Information über die Portzuordnung.
Diese experimentelle Erkundung setzt eine Anregung der Ausgänge
von außen voraus.

## Kontrollen

* Die Hauptvariante läuft nach der Rückmeldung ohne Unterbrechung
  weiter. Es folgen wie zuvor 64 Bild-Zeichen-Paare, 256 zur Übung
  und die fortlaufende Prüfung. Die visuelle Regel sucht ihren
  Vergleichspartner nach einfacher Kovarianz und normiert lokal
  auf den Effektivwert eines Spikes.
* Ein Kontrollnetz übernimmt nur die gefundenen neuen Kontakte
  in den ursprünglichen Ruhezustand. So isolieren wir den Beitrag
  der strukturellen Änderung vom sonstigen Verlauf.
* Eine feste Verschiebung um ein Zeichen in der Rückmeldung sollte
  die spätere Antwort um ein Zeichen in Gegenrichtung verschieben.
  Eine entkoppelte Folge kombiniert jeden explorativen Reiz zweimal
  mit jedem Eingang. Eine weitere Variante erhält keine Rückmeldung.
* Zwei Kopien nach gleicher korrekter Rückmeldung erhalten keine
  Verbindung bzw. die vorgegebene korrekte Zuordnung mit Gewicht
  0,35. Eine weitere verwendet zufällige visuelle Quellen unter
  Erhalt der Polarität und des Empfängers.
* Die neuen visuellen erregenden und hemmenden Kontakte werden
  getrennt im fertig ausgebildeten Netz unterbrochen.

## Auswertung

Mindestens 152 der 160 Zuordnungen sollen durch Rückmeldung korrekt
entstehen. Die Hauptvariante soll mindestens 6.144 von 7.680
Positionen über alle vier Umbelegungen vollständig lösen und
höchstens 154 hinter der vorgegebenen Verdrahtung zurückbleiben.
Wir verlangen gegenüber jeder der entkoppelten, verschobenen,
stummen, wachstumslosen und zufälligen Kontrollen mindestens
384 zusätzliche Lösungen und 26 Siege auf 40 Graphen.
Denselben Kontrast prüfen wir getrennt für beide Polaritätssperren.
Die erwartete Drehung gilt als getroffen, wenn die gedrehte
Auswertung gegenüber der gewöhnlichen in der verschobenen
Variante mindestens 384 Lösungen und 26 Siege gewinnt.
Die Variante mit Ruhezustand dient der Diagnose. Graphen bilden
die Wiederholungseinheit.
