# Kann die bestehende Verbindung vom Eingang zum Ausgang die lokale Regel stützen?

Die [Wiederholung](refinement-repeat.md) und die [Analyse der Ausgänge](refinement-probe.md)
legen nahe, den späteren Zuwachs der Empfängerzelle durch den des direkt
verbundenen Zeicheneingangs zu ersetzen. Wir verwenden wie bei der
[lokalen Wortregel](https://github.com/SirGator/Nerva-Token/blob/4999591/docs/benchmarks/direct-local-stories.md)
weiterhin eine Aktivitätsdifferenz. Der Versuch nutzt die vorab
zugeordneten Ports und die zeitliche Nachbarschaft von Bild und
Zeichen. Das Netz muss die Portpaarung nicht erlernen.

## Messung

40 neue Graphen 22091 bis 22130, jede der vier Benennungen, gleiche
320 Paare und jeweils eine neue Bildreihenfolge wie bei der Wiederholung.
Nur für die vier Ausgänge ändern wir die spätere Antwort z. Wie bisher
misst f die eigene frühe Bildantwort. Variante A verwendet z der
eigenen Zelle, B die spätere Spur des Eingangs geteilt durch sieben.
Der Faktor folgt aus den mittleren Reaktionen 5,15 und 0,75 der
vorherigen Beobachtung. Es gibt keine Klassenschwelle und keinen
Zugriff auf die korrekte Bildklasse im Lernverfahren.

Wir kreuzen A und B bei der Auswahl der fehlenden Kontakte und bei
der anschließenden Anpassung ihrer Gewichte vollständig. Die Abschwächung
bereits vorhandener Kontakte, die Eingangszellen, alle Bildfenster, die
Zahl der neuen Kontakte und ihr Gewichtsbudget bleiben gleich.
Primär gilt B in beiden Phasen gegen A in beiden Phasen. Zusätzlich
verschieben wir das Eingangssignal zyklisch um einen Versuch im
jeweiligen Lernfenster. Dieser zeitliche Kontrolllauf bewahrt die
Messwerte der Quelle und hebt die zeitliche Paarung auf.

## Ziele

Wie zuvor mindestens 1.632 von 1.920 Bildern bei allen vier Zuordnungen
richtig, mindestens 480 mehr als jeweils bei zufälligen Quellen,
fehlender Kontaktbildung und wechselnder Benennung. Gegen die eigene
Antwort mindestens 48 Punkte Gewinn auf insgesamt mindestens 26
Graphen mit positivem Unterschied und kein Verlust bei Einzeltreffern.
Gegen zeitliche Verschiebung mindestens 480 vollständige Bilder mehr
und 26 positive Graphen nach Punkten. Gegen die Sperre der neuen
Hemmung mindestens 96 Punkte und 26 positive Graphen. Sperre der
neuen Erregung als weitere Kontrolle. Wir zeigen die Zahl der Zellen
mit mindestens zwölf fehlenden Spikes je 48 Gelegenheiten, die vier
Kombinationen und ihre Interaktion auch bei verfehlten Zielen.
