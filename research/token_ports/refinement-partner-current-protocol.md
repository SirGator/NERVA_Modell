# Welche Aktivität eignet sich zur Wahl des Partners?

Im [Versuch zur Kalibrierung](refinement-scale-choice.md) stammten
zwölf der 18 abweichenden Entscheidungen von Nachbarn mit deutlich
kleinerer maximaler Aktivität. Die bisherige Normierung durch die
Streuung der Quelle stellt schwache und starke Quellen weitgehend
gleich. Wir prüfen, wie sich die Rangfolge verändert, wenn die Zelle
bei der Auswahl die Stärke der vorhandenen Synapsen berücksichtigt.

## Lokale Beobachtungen

40 neue Startgraphen 22541 bis 22580, Bild- und Zeichenreize,
Eingangsstufe, Übungen und Prüfungen wie beim
[vorigen Vergleich](refinement-scale-choice-protocol.md). Bei
gleicher positiver Mindestevidenz nach Variante 1
vergleichen wir für den späten Spurzuwachs $x$ des Nachbarn und
$y$ des Empfängers diese Rangfolgen.

1. $\mathrm{Cov}(x,y)/\sqrt{\mathrm{Var}(x)+0{,}01}$ wie zuvor.
2. $\mathrm{Cov}(x,y)$.
3. **Hauptbedingung** $w_0\,\mathrm{Cov}(x,y)$, mit der gesamten
   anfänglichen erregenden Stärke $w_0$ dieser Richtung.
4. $w_1\,\mathrm{Cov}(x,y)$ mit der Stärke nach der lokalen
   Konsolidierung der vorhandenen Kontakte.
5. Die anfängliche Stärke allein unter denselben zulässigen
   Kandidaten, ohne die Stärke mit der Kovarianz zu multiplizieren.

Zulässig sind dieselben direkt verbundenen erregenden Vorgänger
mit der bisherigen Evidenz über 0,000001. Bei Gleichstand zählt die
kleinere Neuronenkennung. Fehlt ein Kandidat, bleibt der eigene
Zuwachs erhalten. Die Rangfolgen verwenden nur die 64 anfänglichen
Bild-Zeichen-Paare. Der gewichtete Zuwachs ist ein Maß für die
mögliche Weitergabe. Die einzelnen Ankunftszeiten und die
postsynaptische Integration sind dabei nicht aufgelöst.

## Kontrollen und Kriterien

Alle fünf Verfahren verwenden die Normierung auf den Effektivwert
eines Spikes. Wir vergleichen sie mit vorgegebener Paarung sowohl
mit dieser Normierung als auch mit 1/7. In der Hauptbedingung
prüfen wir auch zeitlich versetzte Lernwerte, zufällige Quellen
neuer Kontakte bei gleicher Polarität je Empfänger und separate
Sperren der neuen Erregung und Hemmung im Test.

Die Hauptbedingung soll mindestens 630 von 640 vorgegebenen
Partnern erkennen und mindestens die Hälfte der Fehlzuordnungen
von Variante 1 vermeiden, gemessen an der gesamten Fehlerzahl.
Vollständige Lösungen müssen mindestens 6.144 von 7.680 erreichen,
mit höchstens 154 fehlenden gegenüber der vorgegebenen Paarung
bei gleicher Normierung. Das gilt separat auch als Berichtswert
für den Vergleich mit 1/7. Wir verlangen mindestens 154 zusätzliche
vollständige Lösungen gegenüber Variante 1. Für jede Sperre,
Verschiebung und zufällige Neubildung prüfen wir wie zuvor einen
Abstand von 384 Lösungen und 26 Siege. Diese Eingriffe dienen
der Prüfung der jeweiligen Funktion. Ein kleinerer Ausfall nach
Sperre allein ist kein Grund, die intakte Schaltung zu verschlechtern.

Die anfänglich ausgewählten Ports sind weiterhin durch starke
vorhandene Synapsen verbunden. Eine Übereinstimmung mit der
Anatomie kann bei Variante 3 und 5 gerade deswegen auftreten.
Erst die Bildprüfung ohne Zeichenreiz misst die Funktion.
