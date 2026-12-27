# Wann ist die Zuordnung eines visuellen Reizes am deutlichsten?

Beim bisherigen [Versuch zur Stärke neuer Synapsen](strength-protocol.md)
erzielte auf den Entwicklungsgraphen bei 799 von 1.920 Einzelentscheidungen
ein Konkurrent genauso viele Spikes wie die richtige Zelle, beide lagen dabei
an der Spitze. Die letzte Spur kann einen späteren Spike stärker gewichten
als einen früheren. Wir untersuchen die Information im Zeitverlauf desselben
Bildes, ohne den Reiz, die Kontakte oder die neuronale Entwicklung zu ändern.

## Messung

Die Einstellungen bleiben bei 32 möglichen neuen Quellen je Port,
Gewicht 0,046875, Radius 1 und 50 ms Bildpause. Für die
[vier Zuordnungen](four-protocol.md) erhält jedes Testbild weiterhin
50 ms, auch bei einer früheren Ausgabe. Wir beobachten die vier
Ausgabeneuronen nach je 5 ms im laufenden Netz. Dabei bleiben der volle
Bildreiz und alle noch ausstehenden Ereignisse erhalten. Auf den
Entwicklungsgraphen müssen Kontakte und sämtliche Werte bei 50 ms mit
dem bisherigen Lauf übereinstimmen.

Wir vergleichen die zehn festen Zeitpunkte und sechs adaptive Varianten.
Eine adaptive Entscheidung entsteht zum ersten beobachteten Zeitpunkt,
an dem eine eindeutige führende Zelle seit Bildbeginn gefeuert hat
und ihr Spurvorsprung vor der zweitstärksten Zelle mindestens
0 / 0,25 / 0,5 / 0,75 / 1 / 1,5 beträgt. Fehlt ein solcher Zeitpunkt,
gilt die Auswertung bei 50 ms. Keine Entscheidung verwendet die Sollklasse,
die Portverschiebung oder zukünftige Signale. Der Gewinner einer jeden
Ausgabe ergibt sich direkt aus der neuronalen Aktivität. Für einen Treffer
muss er beim aktuellen Reiz einen neuen Spike erzeugt haben.

## Auswahl und Kontrolle

Für feste und adaptive Zeitpunkte wählen wir getrennt auf den zehn
Entwicklungsgraphen 15071 bis 15080. Es zählt die Zahl der Bilder mit
vier aktiven Treffern abzüglich der Bilder mit vier Fehlschlägen.
Bei Gleichstand entscheiden mehr richtige Einzelantworten, die geringere
mittlere Zeit zur Entscheidung und schließlich der kleinere Parameter.

Bei umgekehrter Reizfolge auf 20 neuen Graphen 15141 bis 15160 vergleichen
wir die beiden vorab ausgewählten Regeln mit der bisherigen Ablesung bei
50 ms. Ein Qualitätsgewinn verlangt mindestens 96 zusätzliche Punkte bei
960 Bildern, mehr Punkte auf mindestens 15 von 20 Graphen und mehr richtige
Einzelantworten. Dieselben Kriterien gelten für den direkten Vergleich
der adaptiven mit der ausgewählten festen Zeit. Das absolute Ziel bleibt
bei 70 % vollständigen Treffern und 25 Prozentpunkten Abstand zu jeder
Kontrolle. Wir berichten die Simulationszeit zur Entscheidung getrennt
von der Laufzeit des Prozesses. Die vollständige Simulation läuft weiter.
