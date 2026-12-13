# Die Geschwindigkeit der Anpassung mitlernen

Festlegung nach [SHIFT](SHIFT.md). Das Verteilen von 1/64 des
Gewichts auf andere Hypothesen half bei wechselnden Quellen und
kostete Treffer bei gleichbleibenden. Ein Mensch müsste bislang
zwischen den beiden Einstellungen wählen.

Jetzt arbeiten für jede Adresse drei Filterbanken mit h = 0,
1/64 und 1/16. Sie starten mit gleichem Gewicht. Jede Bank schätzt
vor der Normierung die Wahrscheinlichkeit der eingehenden Meldung.
Ihr bisheriges Gewicht wird mit dieser Wahrscheinlichkeit
multipliziert. Nach gemeinsamer Normierung erzeugen die gewichteten
Massen der drei Banken genau zwanzig Ströme wie im ersten Versuch.
Die Gewichte werden logarithmisch gespeichert. Keine Rückmeldung
über den verdeckten wahren Zustand. Ein Kontrollmodell bildet
denselben Mittelwert aus den drei Banken mit **festen** Gewichten.

Die [Arbeit zur hierarchischen Wechselrate](https://pmc.ncbi.nlm.nih.gov/articles/PMC2966286/)
motiviert die Trennung von Antwort, Zuverlässigkeit und deren
Änderungsrate. Die drei diskreten Möglichkeiten für h sind eine
eigene Entscheidung. Bei exakter Rechnung hat die Folge beobachteter
Meldungen unter der gemeinsamen Vorhersage mindestens ein Drittel
der Wahrscheinlichkeit unter jeder der drei einzelnen Banken.
Das begrenzt den zusätzlichen logarithmischen Verlust gegenüber
jeder festen Bank auf ln(3) für die gesamte Folge. Der Satz allein
garantiert keine richtige Antwort auf eine einzelne Beobachtung.

## Neue Daten und Auswertung

Startwert 9531. Vier Bedingungen mit tatsächlicher Wahrscheinlichkeit
für eine neue Quelle von 0, 1/96, 1/24 und 1/8 je Schritt. Erste
Quelle und jede neue Quelle unabhängig. Die Wahrscheinlichkeit p
für einen Wechsel der richtigen Antwort wird logarithmisch
gleichverteilt zwischen 0,004 und 0,35 gezogen. Die Fehlerquote q
ist gleichverteilt zwischen 0 und 0,37. Die Zufallszahlen entstehen
für jeden Schritt, gelten aber nur zu Beginn und bei einer neuen
Quelle. Ein Wechsel der Quelle erhält die bisherige Antwort vor dem
nächsten Zustandsschritt. Keine der drei Raten wird an das
Programm übergeben.

Je 1 024 Adressen mit richtigem Beginn und 512 weiteren Meldungen.
Gepaarte Auswertung auf denselben Folgen für alle Ansätze.
Hauptvergleich der Richtigkeit nach Beobachtung über alle vier
Bedingungen gegen h = 0. Zweitvergleiche gegen h = 1/64, h = 1/16,
den festen Mittelwert und direktes Übernehmen. 2 000 Ziehungen
ganzer Adressen mit Startwert 9532, zweiseitiges 95-Prozent-Intervall.
Zusätzlich gruppenweise Trefferquoten, Richtigkeit bei Wechseln,
Endgewichte, logarithmischer Verlust und Vergleich mit einer
unabhängigen Implementierung. Die beiden Kontrollfälle h = 0 und
h = 1/8 fallen an den Rand bzw. außerhalb des Modellrasters.
