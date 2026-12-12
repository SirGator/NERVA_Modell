# H162 · Welches Bild gehört zur lokalen Erregung?

[Plan](H162.md) · [Nachrechnung](learning_lag.py) · [Tests](test_learning_lag.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/d5e6d1ba2b2d6c2a420c9585ef2bf74dbc1a4266/research/validation/CheckLearningLag.lean) · [Wiederholung](H161-reproduction.md)

**Bei „Now“ änderte die zeitliche Zuordnung im Unterricht alle
sechs ersten Kopierentscheidungen des passend unterrichteten
Zweigs.** Bei kleiner Schrift und geänderter Satzstellung blieb
die Übertragung aus. Im gemischten Zweig waren einzelne scheinbare
Erfolge von einem einzigen Bild vor Unterrichtsbeginn abhängig.

Das ist eine nachträgliche Rechnung am Archiv. In [H161](H161-results.md)
sind auf dem Film die Antworten des ursprünglichen Netzes zu sehen.
Wir halten den Motoranfang nach dem Unterricht und alle gemessenen
Ankünfte aus dem Kern fest. Eine geänderte Lernregel im laufenden
Netz könnte während des Unterrichts auch diesen Anfang verändern.

## Auswertung

Je Bild kombinieren 29 Zellen ihre Erregung mit 4 096 sichtbaren
Musterhäufigkeiten. Wir rekonstruierten die lokalen Zähler aus
denselben drei Folgen zu je 96 Bildern aus H156. Im Test stammt
das Muster bei allen Varianten aus dem vorigen Bild. Die erste
Vorschau greift auf das letzte Unterrichtsbild zurück. Innerhalb
der Unterrichtsfolge vergleichen wir folgende Varianten.

- **Aktuell** nutzt das Bild zum Zeitpunkt der Erregung wie in H156.
- **Vorher** nutzt das jeweils vorige Bild. Beim ersten Schritt
  ist das der im gemeinsamen H135-Zustand gespeicherte Bildschirm.
- **Wiederholt** nutzt statt dieses Vorgängers das erste Unterrichtsbild.
- **Aktuell 95** und **Vorher 95** lassen dieselbe erste Erregung
  in der jeweiligen Rechnung weg.

Die ursprünglichen Zähler stimmten in allen drei Gruppen exakt.
In allen 576 Fenstern bis einschließlich der ersten freien Antwort
aus 168 Durchgängen reproduzierte die Referenz die 29 Ströme,
die Motorrechnung und die Tastenwahl. Bei Abweichungen könnte
der Gast anschließend andere Bilder liefern. Daher zählt hier
nur die erste freie Wahl pro Anweisung.

## Erste Wahlen je Paar

Die Zahlen geben an, bei wie vielen Paaren die passende Taste
nur beim Kopierauftrag bzw. nur beim Gegenauftrag gewählt wurde.
Jedes Feld zählt richtige / umgekehrte Paare. Die beiden Archive
enthalten gemeinsame vertraute Fälle. Wir addieren sie nicht.

| Archiv | Unterricht | Paare | Aktuell | Vorher | Wiederholt | Aktuell 95 | Vorher 95 |
|---|---|---:|---:|---:|---:|---:|---:|
| H159 | Passend | 10 | 6 / 0 | 6 / 0 | 6 / 0 | 6 / 0 | 6 / 0 |
| H159 | Umgekehrt | 10 | 0 / 4 | 0 / 8 | 0 / 6 | 0 / 4 | 0 / 6 |
| H159 | Gemischt | 10 | 0 / 0 | 2 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| H161 | Passend | 18 | 12 / 0 | 18 / 0 | 18 / 0 | 12 / 0 | 18 / 0 |
| H161 | Umgekehrt | 18 | 0 / 6 | 0 / 12 | 0 / 15 | 0 / 6 | 0 / 15 |
| H161 | Gemischt | 18 | 0 / 0 | 6 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |

In H161 war das Ergebnis bei allen drei Zeitfolgen gleich.
Im passenden Zweig blieb der Gewinn bei „Now“ auch nach Weglassen
des ersten Lernkontakts bestehen. Im umgekehrten Zweig kamen bei
„Vorher“ beide Buchstaben mit „and do not“ in Gegenrichtung hinzu.
Bei „Wiederholt“ und „Vorher 95“ kam außerdem w bei „Now“ hinzu.

Im gemischten Zweig trennten sich bei „Vorher“ die beiden Buchstaben
in H159 bei „Kindly“ und in H161 bei „and do not“. Alle acht
Unterscheidungen verschwanden bereits durch Ersetzen des allerersten
Vorgängerbilds. Eine Reaktion in der Richtung der Aufgabenstellung
kann also auch bei uneindeutigen Vorführungen entstehen.

## Beispiel der lokalen Rechnung

In der kurzen Vorschau mit w in „Now copy rather than wait.“
lag der Strom beim Einsetzen der Vorlage bei −539 372 000.
Die geänderten Koeffizienten trugen +833 705 800 bei und die
neue Zentrierung −106 195 752. Zusammen ergab das +188 138 048.
Beim Gegenauftrag blieb der Strom negativ. Er änderte sich von
−2 451 696 608 auf −1 609 405 120. Die Nullgrenze blieb fest.
Der Strom wird in ganzzahligen Modelleinheiten angegeben.

Lean zerlegt die Stromänderung in diese zwei Beiträge. Bei n
Beobachtungen ändert der Austausch allein des ersten Bildes den
Koeffizienten je Kontakt um die Bilddifferenz multipliziert mit
`n · z₁ − Σ z`. Auch bei identischem Bildmittel kann die zeitliche
Zuordnung das Vorzeichen wechseln. Im passenden Zweig lag in der
ursprünglichen Rechnung der Kopierstrom bei allen 10 H159- und
18 H161-Paaren über dem Gegenstrom. [H164](H164-results.md)
erklärt, weshalb eine andere feste Schwelle nicht alle trennen kann.

Als unabhängiger Test ist eine neue Unterrichtsphase mit von Beginn
an verzögertem Eingang nötig. Die Prüfung sollte beide Anfangsbedingungen
einschließen, eine eindeutige Beziehung zur gemischten Kontrolle
fordern und neue Anweisungen zurückhalten.
