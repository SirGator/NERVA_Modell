# Ergänzen sich gleichzeitig entstehende Kontakte?

Die [gestaffelte Bildung](refinement-maturation.md) änderte zugleich
den Zeitpunkt des Einbaus, die Aktivität und die verbleibende Zeit zum
Lernen. Wir prüfen die Konkurrenz der Kandidaten innerhalb desselben
lokalen Fensters. Alle gewählten Kontakte werden wie in der erfolgreicheren
Referenz unmittelbar nach den ersten 64 Bild-Zeichen-Paaren eingefügt.
Es folgen 16 Runden mit je 16 Paaren und der zentrierten Anpassung
mit Rate 0,01. Gleiche bisherige Verbindungen mit `all-half`, gleiche
Bildreize, Gewichte und Aktivität vor dem Einbau.

## Auswahl an einem Empfänger

Für jedes Paar ist r die spätere minus die frühere frische Aktivität
derselben Empfängerzelle. Ein Kandidat mit früher Aktivität x und
Quellvorzeichen p konkurriert über den bisherigen Wert

    p Cov(x,r) / √(Var(x)+0,01).

Nach Wahl der stärksten zulässigen Quelle u wird für die Auswahl der
übrigen Kontakte nur am selben Empfänger das Signal angepasst.

    r ← r − λ Cov(u,r)/(Var(u)+0,01) · (u − Mittel(u))

Die zentrierte Auswahl ist unabhängig vom Mittelwert von r. Die
[Rechnung in Lean](https://github.com/SirGator/NERVA_Math/blob/main/src/NERVA/Development/LocalResidual.lean)
beschreibt die Änderung der Kovarianz. Der Abzug ist ein geschätzter
linearer Beitrag im Lernfenster. Eine spikende Synapse wirkt anders.
Im Betrieb entfällt die Rechnung. Das Fenster darf für die Diagnose
gespeichert werden. Die Auswahl erhält weder eine Klasse noch eine
Rückmeldung über die richtige Benennung.

## Auswahl und Prüfung

Auf 15511 bis 15520 prüfen wir λ = 1/64, 1/32, 1/16, 1/8, 1/4, 1/2
und 1, an den vier Ausgangszellen oder an allen acht Portzellen.
λ = 0 muss dieselbe Kontaktliste wie die Referenz liefern. Wir wählen
unter den 14 Varianten die größte Differenz aus in allen vier
Zuordnungen gelösten Bildern und in keiner gelösten Bildern.
Bei Gleichstand entscheiden vollständige Bilder, Einzeltreffer,
kleineres λ und danach die Beschränkung auf die Ausgänge.

Auf 15521 bis 15540 mit umgekehrter Trainings- und Testreihenfolge
vergleichen wir die Wahl mit der Referenz sowie mit einem um ein
Ereignis verschobenen Abzug bei identischer Schätzung. Letzteres prüft
die zeitliche Zuordnung. Ohne neue Kontakte, mit zufälligen Quellen
bei gleichem Vorzeichen und mit unabhängiger Zuordnung prüfen wir
einfache Alternativen. Wir sperren die neuen erregenden und hemmenden
Kontakte getrennt nach der Übung. Die Gesamtzahl der Kontakte, die
Zahl und Summe hemmender Kontakte am Ausgang, stumme Ziele und
zusätzliche aktive Ausgänge werden berichtet.

Wir verlangen gegenüber der Referenz mindestens 96 Punkte Gewinn,
mindestens 14 positive Graphdifferenzen und mindestens gleich viele
Einzeltreffer. Für die zeitliche Zuordnung bzw. den Nutzen hemmender
Kontakte jeweils mindestens 48 Punkte Gewinn auf mindestens 14
Graphen mit positiver Differenz. Die Qualitätsprüfung verlangt 672
vollständige Bilder von 960 und mindestens je 240 vollständige Bilder
mehr als bei den drei einfachen Alternativen. Die unterschiedlichen
Abstände sind wie in den vorigen Versuchen vorab gesetzte Anforderungen.
