# Welche Größe braucht ein lokales Vergleichssignal?

Die [Wahl des Nachbarn](refinement-partner.md) hat wesentlich besser
funktioniert als die Kalibrierung jeder Zelle mit ihrer eigenen
Regression. Wir lassen die Wahl vollständig unverändert und ändern
ausschließlich die Multiplikatoren der gewählten Nachbarn während
der Kontaktbildung und Übung.

## Regeln ohne Kenntnis der Zuordnung

1. **Gemeinsamer Mittelwert** der individuell geschätzten Faktoren
   aller Ausgänge mit positiver Evidenz. Dies setzt eine geteilte
   Statistik dieser vier Zellen voraus.
2. **Lokaler Mittelwert eines Spikes** geteilt durch den höchsten
   beobachteten Zuwachs des gewählten Nachbarn. Über ein Fenster
   von einer Zeitkonstante trägt ein gleichverteilt auftretender
   einzelner Spike im Mittel 1 − exp(−1) am Ende des Fensters bei.
3. **Lokaler Effektivwert eines Spikes** mit derselben Bezugsgröße
   und dem quadratischen Mittel sqrt((1 − exp(−2)) / 2).
4. **Lokale Einheit**. Der größte beobachtete Zuwachs erhält als
   Vergleich den Wert eines gerade eingetroffenen Spikes.

Wir begrenzen die Faktoren auf eins wie zuvor. Bei fehlender Auswahl
bleibt das eigene Signal stehen. Die Zeitverteilung in 2 und 3 ist
eine Annahme der Kalibrierung. Alle Verfahren nutzen dieselben 64
Paare zum Schätzen und die ursprünglichen Stärken der Synapsen im
Betrieb. Die Faktoren wirken ausschließlich auf die Messung der
späteren Reaktion beim Lernen.

## Auswahl und unabhängige Prüfung

Auf zehn neuen Graphen 22491 bis 22500 wählen wir nach vollständigen
Positionen, bei Gleichstand nach Einzeltreffern und danach nach obiger
Reihenfolge. Auf 40 weiteren Graphen 22501 bis 22540 prüfen wir diese
eine Auswahl. Die Vergleichsbedingungen auf beiden Teilmengen sind
die vorgegebene Paarung mit 1/7, die lokal gewählte Paarung mit 1/7,
die eigene Regression und die zyklische Weitergabe der geschätzten
Faktoren zum folgenden Ausgang bei unverändert gewählten Quellen.
Zwischen den vier Ausgängen verschieben wir nur die Faktoren, falls
für alle vier ein Nachbar vorhanden ist.

Auf der unabhängigen Teilmenge sperren wir ferner die neu gebildete
Erregung und Hemmung getrennt, verschieben beim Lernen die späteren
Messwerte wie zuvor oder randomisieren die Quellen der neuen
Verbindungen bei gleicher Polarität je Empfänger. Alle übrigen
Bedingungen entsprechen dem [vorigen Protokoll](refinement-partner-protocol.md).

Es gelten sämtliche dortigen Anforderungen zu Zuordnung, absoluter
Leistung, Abstand zur Vorgabe, beiden Sperren, Zeitverschiebung und
Randomisierung. Zusätzlich muss die Auswahl die frühere eigene
Regression um mindestens 384 vollständige Positionen übertreffen
mit Gewinn auf mindestens 26 der 40 Graphen. Wir berichten getrennt,
ob auch der Abstand zur lokal gewählten Paarung mit 1/7 höchstens
154 Positionen beträgt.
