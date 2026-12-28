# Kann die kurze synaptische Erholung den nutzbaren Lichtbereich vergrößern?

Die Einzelantwort der Synapse kann bei schneller Folge von Reizen
schwächer ausfallen. Welche Wirkung die Summe auf die nachfolgenden
Zellen hat, bleibt experimentell offen. Für die verwendete Regel gibt
es [Schranken in Lean](https://github.com/SirGator/NERVA_Math/blob/fe24a91/docs/release-recovery.md).
Wir nutzen die bestehenden kurzfristigen Zustände des Frameworks
an den 256 Verbindungen von visuellen Rezeptoren zu verarbeitenden
Zellen. An den Symbolports gibt es keinen direkten visuellen Eingang.

## Gleiche Lernaufgabe

Die [bisherige Referenz](refinement-order-light.md) mit 64 Paaren
zur Bildung und 256 zur Anpassung der Kontakte bleibt erhalten.
Licht beim Lernen 210 und 255, gemischt. Keine Änderung der Taktung,
der Bildkodierung oder der lokalen Regel. Die Prüfung umfasst wieder
je 48 Positionen, vier Benennungen und die Stufen 160, 190, 235 und
255 aus einer gemeinsamen Vorgeschichte. Die normale Spur mit 190/235
bestimmt innerhalb eines Modells die weitere Vorgeschichte.

## Vorauswahl auf 22271 bis 22280

Alle temporären Synapsen starten vollständig aufgefüllt. Nutzung 1,
keine Fazilitation. Ab der zweiten Entladung beträgt die Abgabe nach
Pause d den Anteil 1 − exp(−d/τ). τ in 4, 6, 8, 10, 12, 16 oder
24 ms. Die Grundgewichte entsprechen der Referenz mit Eingangsfaktor 2.
Als statische Kontrollen vergleichen wir die Eingangsfaktoren 2, 1,9,
1,8, 1,7, 1,6 und 1,5 ohne kurzfristige Abschwächung. Keine Bedingung
kennt die Helligkeit außerhalb des Bildes. Getrennte Wahl des besten
zeitabhängigen und festen Modells nach vierfach richtigen Positionen,
dann Einzelantworten, bei Gleichstand nach obiger Reihenfolge.

## Bestätigung auf 22281 bis 22320

Vergleich des ausgewählten Zeitwerts mit dem stärksten statischen
Modell und der ursprünglichen Referenz. Bei identischen Einstellungen
genügt der gemeinsame Lauf. Der dynamische Plan wird auch nur während
des Lernens und nur während der Auswertung eingesetzt. Beim Zuschalten
beginnen die Synapsen voll, wie bei einem neuen Profil im Framework.
Beim Abschalten bleiben alle bereits unterwegs befindlichen Signale
unverändert. Weitere Kontrollen verwenden zufällige Quellen für die
neu gebildeten Kontakte bei gleichen Vorzeichen oder sperren im
vollständigen dynamischen Modell beim jeweiligen Bild die neuen E
oder I. Die Symbolport-IDs müssen über die Pläne hinweg gleich bleiben.

Ein Vorteil der zeitabhängigen Übertragung erfordert gegenüber beiden
statischen Kontrollen je mindestens 384 zusätzliche vollständige
Positionen von 7.680, positive Differenz auf mindestens 26 der 40
Graphen und höchstens 76 verlorene Positionen auf den beiden mittleren
Lichtstufen zusammen. Dieselben Kriterien gelten für einen Mehrwert
beider Zeitabschnitte gegenüber jeder zeitlich begrenzten Verwendung.
Die Abhängigkeit von beiden Vorzeichen und konkreten Quellen prüfen
wir mit 384 zusätzlichen Positionen auf mindestens 26 positiven Graphen
je Kontrollvergleich. Treffer, stumme Ziele, konkurrierende Ausgänge
und Ressourcenverbrauch werden auch bei negativen Befunden berichtet.
