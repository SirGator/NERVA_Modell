# Wo verlieren ähnliche Bilder ihre Unterscheidbarkeit?

Wir verwenden die bereits ausgewerteten 20 Graphen 15201 bis 15220 der
[Integrationsstudie](integration-protocol.md). Die Bilder und Ergebnisse
für die Ausgabe sind bekannt. Vor dem Lesen der übrigen Zellantworten
legen wir die Analyse und Kontrollen fest. Wir verwenden ausschließlich
die künstlich erzeugten Bilder des bestehenden Versuchs.

## Beobachtung

Wir wiederholen die Referenz mit Verstärkung 2, Membranzeit 35 ms,
32 Kontaktmöglichkeiten und Stärke 1,5 pro Ziel. Alle vier Zuordnungen,
64 Lernbilder und 48 Prüfungen je Zuordnung laufen mit unveränderter
Zeitfolge. Entscheidungen und gebildete Verbindungen müssen mit dem
Archiv übereinstimmen. Wir lesen bei paired und base die zusätzlichen
Spikes während der 50 ms Bildzeit sowie die Aktivitätsspur am Ende aus.
Es gibt keine weitere Lernphase und keine Unterbrechung der Dynamik.

Wir trennen die Sensorzellen, Verarbeitungszellen mit und ohne direkten
Sensorzugang nach Polarität, die vier Eingangsports sowie die vier
Ausgangsports. Zusätzlich untersuchen wir die erregenden Quellen der
neu gebildeten Kontakte zu den Ausgängen. Auf dem ungeänderten Graphen
nehmen wir dafür dieselben Quellidentitäten wie in paired.
Wir vergleichen die Antworten der einzelnen Quellen mit der Summe
über die neuen Kontakte je Ziel. Diese Summe ist ein geometrischer
Vergleich. Sie enthält weder Leitungsverzögerung noch weitere Synapsen.
Nur die ursprüngliche Entscheidung der vier Ausgabeneuronen zählt
für die funktionale Aufgabe.

## Messgrößen

Die Besetzungsdichte ist der Anteil der Zellen mit mindestens einem
neuen Spike. Bei völliger Stille zählt die Kosinusähnlichkeit als null.
Für ein Bild vergleichen wir ausschließlich mit der anderen Helligkeit
und einer anderen ausgelassenen Linie. Damit verbleiben pro Klasse
genau fünf Vergleichsbilder. Wir mitteln ihre Kosinusähnlichkeit pro
Klasse und werten streng aus, ob der Mittelwert für die eigene Klasse
alle drei anderen um mehr als 10⁻⁸ übertrifft. Wir berichten den Abstand
zur stärksten anderen Klasse sowie getrennt die Ähnlichkeit innerhalb
der Klasse, zur gegenüberliegenden und zu den beiden überlappenden
Hälften. Die Bildpunkte selbst bilden die erste Kontrolle.

Die Kennzahlen werden pro Netz und Zuordnung berechnet. Wir zählen auch
die Bilder, die in allen vier Zuordnungen unterscheidbar bleiben. Die
vier Ausgänge vergleichen wir zusätzlich mit der tatsächlichen Wahl,
einschließlich der Bedingung eines neuen Spikes im Ziel. Alle
Ähnlichkeiten sind deskriptive Größen an bekannten Testbildern. Das
Netz erhält bei seiner Entscheidung keinen Zugriff auf Vergleichsbilder,
Klassen, nachträglich gebildete Summen oder einen zusätzlichen Decoder.
