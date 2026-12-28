# Übertragung der lokalen Kontaktwahl auf Sensory

Im [neutralen Versuch](https://github.com/SirGator/NERVA/blob/cc66b23/docs/research/local-circuit.md)
begünstigte eine lokal zu geringe Antwort erregende Quellen und ein
Überschuss hemmende. Wir testen diese gemeinsame Regel jetzt für
zeitliche Kopplung im spikenden Netz. Die spätere Beobachtung entsteht
durch das gehörige Symbol am Eingabeport im Anschluss an das Bild.
Die Ausgänge bekommen keinerlei direkten Zielstrom. Die Zuordnung von
vier Namen zu vier Mustern ist durch die Erfahrung vorgegeben.
Dekorrelation ohne zweiten Reiz allein kann die vier willkürlich
vertauschten Zuordnungen nicht identifizieren.

## Unveränderte Bedingungen

Gleiche Bildfolge, Ports, Tokenpulse, Zeitkonstanten, Kontaktbudget
und Auswertung wie in der [Konkurrenzstudie](competition.md). Wir
verändern keine bestehenden Kontakte und keinen neuronalen Parameter.
Die 64 Beispiele pro Zuordnung laufen zusammenhängend im selben
Graphen. Ein eingefrorener Zustand unmittelbar nach der letzten
Darbietung wird exakt für die verschiedenen Eingriffe verzweigt.
Alle Zweige haben dieselben vorherigen Aktivitäten, Eingänge und
wartenden Signale. Kein Zurücksetzen innerhalb einer Folge.

## Lokale Beobachtungen und Wachstum

Wir messen je Zelle ihre neu hinzugekommene Aktivität als Endspur
abzüglich der exponentiell verbleibenden Anfangsspur. x ist die
Quellaktivität im Bildfenster, f die des Empfängers im selben Fenster
und z die des Empfängers während der nachfolgenden Symbolpulse. Ziel
sind alle vier Eingabe- und alle vier Ausgabezellen. Als Kandidaten
dienen andere Verarbeitungszellen höchstens im bisherigen Radius 1,
ohne bestehende Direktkontakte zum jeweiligen Empfänger.

Die [Framework-Regel](https://github.com/SirGator/NERVA/blob/153f9e0/src/development/local_pairing.rs)
ordnet die Quellen nach Polarität mal Mittelwert von x(z − f),
geteilt durch die Wurzel aus 0,01 plus Mittelwert von x². Bei
Zentrierung werden an beiden Enden die lokalen Mittelwerte entfernt.
In höchstens 32 Runden wählt jeder Empfänger je eine neue Quelle
mit positivem Wert über 0,000001. Die Beträge aller neuen Kontakte
bleiben bei 1,5 / 32. So prüfen wir zuerst nur die Quellenauswahl.

| Variante | Freie Antwort f | Zentriert | Quellen |
|---|---|---|---|
| Referenz | Bisherige Kovarianz der gesamten Spuren | Wie bisher | E |
| roh | Ja | Nein | E und I |
| zentriert | Ja | Ja | E und I |
| nur E | Ja | Ja | E |
| nur Folgereiz | Nein | Ja | E und I |

## Auswahl und Kriterien

Die Entwicklung nutzt wieder die zehn Graphen 15071 bis 15080. Für
jede Variante prüfen wir vier zyklische Umbenennungen. Ein Bild zählt
nur bei allen vier richtigen strikten Siegern, jeweils mit eigenem Spike
während des Testbilds. Eine vollständige Verfehlung kostet einen Punkt.
Auswahl unter den vier neuen Varianten nach Punkten, vollständigen
Bildern, einzelnen Treffern und dann Tabellenreihenfolge.

Wir prüfen die gewählte Variante auch bei einem negativen
Entwicklungsergebnis auf 15241 bis 15260 mit umgekehrter Klassenfolge.
Kontrollen sind die ursprüngliche Kovarianz, keine neuen Kontakte,
zufällige Quellen mit gleichem Empfänger, Betrag und Vorzeichen,
unabhängig vertauschte Symbolpulse sowie getrennte Eingriffe an neuen
erregenden und hemmenden Kontakten. Für eine Verbesserung verlangen wir
mindestens 96 Punkte Vorsprung vor der ursprünglichen Kovarianz,
mehr Punkte auf mindestens 14 der 20 Graphen und keinen Rückgang
der einzelnen Treffer. Das getrennte Qualitätsziel bleibt 672 von
960 vollständig richtige Bilder und mindestens 240 mehr als bei jeder
der drei Kontrollen ohne informative Zuordnung oder Quellenauswahl.
Die Eingriffe an den beiden Polaritäten prüfen deren Notwendigkeit
gesondert. Ein wirkungsloser Eingriff zählt nicht als Nachweis.
