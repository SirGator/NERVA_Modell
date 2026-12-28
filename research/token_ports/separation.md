# Die vier Bildklassen bleiben bis zu den Quellen der neuen Kontakte unterscheidbar

Wir wiederholen die [20 Graphen der Integrationsstudie](integration-protocol.md).
Alle 15.360 Prüfzeilen und 320 Listen von Verbindungen stimmen byteweise
mit dem Archiv überein. Von 960 Bildern gewinnt das zugeordnete Token
bei 417 Bildern unter allen vier zyklischen Benennungen. Die
[zusätzliche Beobachtung](separation-protocol.md) verändert kein
Ergebnis. Weder das Modell noch die Auswertung bedienen eine Umgebung.

## Wie weit bleiben die Muster getrennt?

Die Tabelle zählt für jeden Graphen die Bilder, für die das eigene
Klassenmuster bei allen vier Zuordnungen ähnlicher als jede andere Klasse
ist. Die Kennzahl nutzt andere Prüfungsbilder mit einer anderen
Helligkeit und einer anderen Lücke. Sie misst Unterscheidbarkeit im
Nachhinein. Nur die aktive Ausgabe des richtigen Tokenneurons ist ein
Aufgabenerfolg.

| Gruppe | Anteil mit neuem Spike | Unterscheidbar nach Anzahl / 960 | Unterscheidbar nach Spur / 960 |
|---|---:|---:|---:|
| 64 Sensoren | 43,75 % | 960 | 960 |
| Direkte erregende Zellen | 45,05 % | 960 | 960 |
| Direkte hemmende Zellen | 45,13 % | 960 | 960 |
| Indirekte erregende Zellen | 2,66 % | 811 | 785 |
| Indirekte hemmende Zellen | 3,09 % | 450 | 443 |
| Quellen der neuen Ausgangskontakte | 44,53 % | 960 | 959 |
| Summe dieser Kontakte je Ziel | 81,26 % | 960 | 960 |
| Vier Eingabeneuronen | 56,13 % | 822 | 690 |
| Vier Ausgabeneuronen | 56,26 % | 804 | 688 |

Bei den direkten erregenden Zellen ist die mittlere Kosinusähnlichkeit
der Spikezahlen zur eigenen Klasse 0,8404, zu überlappenden Hälften
0,4379 und zur Gegenhälfte 0,0208. An den vier Ausgängen lauten diese
Werte 0,9371, 0,4966 und 0,1404. Auch bei einer im Mittel stärkeren
Ähnlichkeit zur eigenen Klasse können Fehlentscheidungen entstehen.
Die beiden indirekten Gruppen zeigen besonders selten Spikes. Diese
Sparsamkeit allein gewährleistet keine zuverlässige Trennung.
Die zwei stillen Kopien möglicher Handlungen werden geprüft und aus
der Sensorgruppe ausgeschlossen. Rückkopplung von Handlungen ist aus.

## Zusatzanalyse der Rangfolge

Ein nachträglicher Vergleich wählt pro Bild den größten Eintrag des
Vierervektors, ohne Vergleichsbilder zu verwenden. Gleichstände zählen
als Fehler. Alle neu gebildeten Kontakte haben das gleiche Gewicht.
Ihre aufsummierten Spikezahlen bilden daher eine Kontrolle für den
gesamten Antrieb aus diesen Verbindungen. Dabei fehlen Ankunftszeiten,
Zellzustand, bestehende Kontakte und weitere Wechselwirkungen.

| Beobachtete Größe | Eindeutig richtig / 3.840 | Alle vier / 960 | Gleichstand an der Spitze mit Ziel |
|---|---:|---:|---:|
| Summe neuer Quellspikes je Ausgang | 3.676 | 835 | 21 |
| Summe der Quellspuren je Ausgang | 3.647 | 815 | 0 |
| Zahl neuer Spikes am Ausgang | 2.591 | 337 | 1.123 |
| Tatsächliche Ausgangsspur | 2.967 | 417 | 0 |

In 784 Einzelprüfungen führt die Summe der Quellspikes zum gewünschten
Rang und die Netzwerkentscheidung verfehlt ihn. In 75 Fällen gilt die
umgekehrte Richtung. Bei den Ausgabeneuronen selbst gewinnt die
Aktivitätsspur 377 richtige Entscheidungen gegenüber der bloßen
Spikezahl und verliert eine. Wir behalten die originale neuronale
Entscheidung bei. Der Befund legt eine gezielte Untersuchung der
Signalübertragung und Integration zwischen Quelle und Ausgang nahe.

Der Versuch benötigte 99,51 Sekunden bei 13.884 KiB maximalem RSS des
Simulationsprozesses. Die 27.470.080 Bytes zusätzlicher
Zellbeobachtungen werden nur in der Diagnose aufgezeichnet.
[Pro Netz und Gruppe](separation/observations.tsv) ·
[Prüfsumme und Ressourcen](separation/record.tsv)

Die Auswertung benötigt NumPy. Der erste Aufruf verwendet die archivierte
Tabelle. Der zweite wiederholt die Simulation in einem neuen Verzeichnis
und prüft die Portwerte gegen die Archivdaten.

```bash
python3 -B research/token_ports/separation.py
python3 -B research/token_ports/separation.py --collect /tmp/nv-populations
```
