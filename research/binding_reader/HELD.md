# Kann die Kopplung ohne zeitlichen Abfall dasselbe lernen?

Zusatzfrage nach Auswertung der beiden Trainings. Der Unterschied
auf XQuAD von 1,74 Wort-F1-Punkten zwischen Kopplung und Addition
lässt noch zwei Ursachen zu. Die Kopplung besitzt zusätzliche aktiv
genutzte Gewichte und eine Abhängigkeit vom zeitlichen Abstand.
Beim direkten Ausschalten des Abfalls im fertigen Modell blieben
die Gewichte auf die zeitliche Variante eingestellt.

Deshalb trainieren wir ein drittes Modell mit denselben aktiven
Parametern, denselben 16 Produkten, denselben Anfangswerten,
Fragen, Stapeln und der gleichen Wahl der Epoche. Nur die
Multiplikation mit dem zeitabhängigen Faktor wird beim Lernen,
bei der Wahl der Epoche und bei der Auswertung durch
Multiplikation mit eins ersetzt. Bei der Auswahl in Rust benutzen
wir den bereits vorhandenen Zweig `held`.

Geprüft wird die Differenz **zeitlich trainiert minus konstant
trainiert**, jeweils mit der eigenen Auslese. Wir verwenden
XQuAD, GermanQuAD und MLQA mit gegebenem Text in derselben
Reihenfolge und mit denselben Maßen wie im [Plan](PLAN.md).
Die zusätzliche Kreuzung der Auslesen bei eingefrorenen Gewichten
ist eine Diagnose. Aus einem Leistungsabfall beim Wechsel allein
folgt kein Vorteil des zeitlichen Trainings. Die Ergebnisse der
ersten beiden Modelle sind bekannt. Dieser nachträgliche
Vergleich verwendet einen einzigen Startwert und hat keinen
unberührten Testdatensatz.
