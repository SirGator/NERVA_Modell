# Erkennen stabilere Quellen die vier Bildhälften zuverlässiger?

[Die verteilten Lücken im Lernbild](appearance-protocol.md) verringerten
die Zahl vollständiger Fehler. Bei der Auswahl neuer Verbindungen könnte
aber ein stark schwankendes Signal ein schwächeres, zuverlässigeres Signal
verdrängen. Wir prüfen die Rangfolge der Quellen vor einer Synapsenbildung
mit unverändertem Zugang zu Kandidaten.

Für eine mögliche Verbindung beobachten wir die Stärke der Quellaktivität
am Ende des Bildes und die Aktivität des Ziels nach den Tokenreizen.
C ist die Summe ihrer zentrierten Produkte. X und Y sind die entsprechenden
Summen der quadrierten Abweichungen. Die gemeinsame Implementierung für
kontinuierliche und ereignisgetriebene Netze soll drei Rangfolgen anbieten.

| Einstellung | Rangwert |
|---|---|
| covariance | C |
| correlation | ρ = C / √(XY) |
| weighted | C · ρ |

Bei konstanter Aktivität ist ρ für die Rangfolge null. Für die Zulassung
bleibt bei allen Varianten C / 64 ≥ 0,01 erforderlich. Es werden nur die
bereits vorab festgelegten Zellen beobachtet. Beim Wachsen sieht die Regel
weder Bildklassen noch richtige Antworten. Der Vergleich muss dieselben
Empfänger je Runde und dieselben Gewichte bewahren. Pro Ziel und Runde
wird höchstens ein bisher fehlender Kontakt gebildet.

Wir übernehmen die Variante scatter ohne Zusatzpause beim Lernen mit
64 Lernbildern, 32 Wachstumsrunden, Radius 1, Gesamtgewicht höchstens
1,5 pro Ziel und 50 ms Bildabstand im Test. Es gelten weiterhin vier
Beschriftungen, 48 unbekannte Testbilder, die drei Kontrollbedingungen
und die Anforderung einer eindeutigen Entscheidung mit neuem Spike.

Zur Auswahl dienen die zehn bisherigen Entwicklungsgraphen 15071 bis
15080. Für die Wiederholung vergleichen wir die bessere der zwei neuen
Rangfolgen mit covariance, auch wenn beide schlechter sind. Wir maximieren
die Differenz aus vollständig richtigen und vollständig falschen Bildern.
Bei Gleichstand entscheiden mehr richtige Einzelantworten, zuletzt die
einfachere Rangfolge correlation. Auf 20 neuen Graphen 15181 bis 15200
mit umgekehrter Bildfolge verlangen wir mindestens 96 zusätzliche Punkte,
positive Differenzen auf mindestens 15 der 20 Graphen und mehr richtige
Einzelantworten. Das übergeordnete Ziel bleibt mindestens 672 von 960
Bildern mit vier richtigen Antworten. Beide Kriterien werden getrennt
berichtet.
