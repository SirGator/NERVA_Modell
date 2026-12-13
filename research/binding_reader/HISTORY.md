# Kann eine kurze Hemmung Fehlantworten nach einem Quellenwechsel verhindern?

Folgeversuch nach den 330 beobachteten neuen Antworten bei
Entzug des vorgesehenen Absatzes in [MLQA](COMPETITION.md).
Auch die absolute und relative Freigabe auf XQuAD und GermanDPR
sind bereits bekannt. Neu ist der Vergleich mit jeder der drei
anderen Entnahmen und einer im Neuron verbleibenden Hemmung.

Zu allen 4 517 Fragen prüfen wir sämtliche vier Entnahmen, je
genau einen Absatz. Die vier Texte, Frage, Bewertungen, Abstandsregel
und deren Schwelle aus der Kalibrierung bleiben fest. Die kleinere
Menge erscheint entweder allein oder direkt nach der vollen Menge.
Wir messen den Preis des Schutzes auch dann, wenn ein konkurrierender
Text verschwindet und die richtige Quelle übrig bleibt.

Pro Folge startet eine NERVA-Zelle bei null, Schwelle eins,
Zeitkonstante 16 ms. Eine abgelehnte erste Antwort löst einen
hemmenden Eingang −1 aus. Eine freigegebene zweite Antwort
erzeugt +1,5, sonst null. Nur ein Impuls im zweiten Schritt gibt
das Zitat aus. Gemessen werden frische Vorlage und Vorlage nach
4 oder 16 ms. Die Verzögerungen sind Simulationszeit und haben
keinen Bezug zur Laufzeit des Encoders. Eine Kontrolle vertauscht
die erste Entscheidung zyklisch in der nach Fragekennung
sortierten Folge. Sie erhält die Häufigkeit des hemmenden Signals.

Als Ergebnis zählen je Entnahmeart die noch ausgelösten Antworten,
die neu ausgelösten Antworten nach einer vorherigen Ablehnung,
richtige Quellen und normalisiert exakte Antworten mit richtiger
Quelle. Zusätzlich betrachten wir die Fälle mit mindestens einer
verbesserten richtigen Antwort beim Entfernen einer Ablenkung.
Nur zwei Werte gehen in die Impulssimulation ein. Die Kennzeichnung
der beabsichtigten Quelle und der Inhalt des Zitats bleiben bei
der Auswertung. Der Vergleich untersucht eine kurzfristige
Zustandsänderung. Es gibt keine Änderung der Lernrate oder der
synaptischen Gewichte in diesem Schritt.
