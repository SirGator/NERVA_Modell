# Die visuelle Partnerwahl wirkt vor allem über erregende Quellen

Nach 256 ungerichteten Erkundungen verknüpfen **alle 40 Graphen**
ihre vier Zeichenports korrekt. Im anschließenden Bildtest gelingen
**6.263 von 7.680 Positionen** vollständig. Die [Hauptkriterien](refinement-circuit-protocol.md)
sind erfüllt. Der Austausch der erregenden Bildquellen vor dem
Gewichtslernen kostet 6.133 Lösungen. Beim Austausch der hemmenden
Bildquellen gehen 218 verloren. Dieser zweite Unterschied erreicht
die gesetzte Grenze von 384 nicht.

## Zwei getrennte Lernschritte

Auf schwarzem Bild regen wir jede innere Zelle mit Wahrscheinlichkeit
1/32 an. Die acht Ports erhalten dabei keinen direkten Impuls. Auf
3.150 der 10.240 Versuche folgt ein eindeutiges Ausgabezeichen.
Erst dann wird dieses Zeichen über seinen regulären Eingang
zurückgemeldet. Die lokale Kovarianzregel wählt bei 367 bis 408
verfügbaren erregenden Kandidaten alle 160 Partner richtig.
Neu gebildete Zeichenverbindungen starten mit dem **vorgegebenen
Betrag 0,35**. Mit den bekannten korrekten Partnern sind alle
protokollierten Kontakt-, Partner- und Antworttabellen identisch.

Im selben Modell folgen 64 Bild-Zeichen-Paare und die Bildung der
visuellen Verbindungen. Bei vier getrennten Zuordnungen je Graph
entstehen 37.221 erregende und 3.739 hemmende Kontakte. Wir ersetzen
die Quellen wahlweise durch zufällige Partner bei festem Empfänger,
Vorzeichen und Anfangsbetrag. Tatsächlich ändern sich 37.114 bzw.
3.697 Quellen. Jede Variante übt anschließend ihre eigenen
Antworten an 256 Paaren. Beim Test werden nur Bilder gezeigt.

| Visuelle Quellen | 160 | 190 | 235 | 255 | Vollständig | Einzeln / 30.720 |
|---|---:|---:|---:|---:|---:|---:|
| Beide lokal | 1.549 | 1.551 | 1.551 | 1.612 | **6.263** | 28.885 |
| Nur E lokal | 1.506 | 1.508 | 1.507 | 1.524 | 6.045 | 28.561 |
| Nur I lokal | 30 | 30 | 30 | 40 | 130 | 8.626 |
| Beide zufällig | 41 | 41 | 41 | 61 | 184 | 9.996 |
| Neue E nach dem Lernen gesperrt | 0 | 0 | 0 | 0 | 0 | 4 |
| Neue I nach dem Lernen gesperrt | 1.508 | 1.511 | 1.508 | 1.502 | 6.029 | 28.572 |

Über die jeweils andere Partnerwahl gemittelt ergibt sich für E
ein Gewinn von 5.997 vollständigen Antworten auf 40 Graphen. Für
I sind es 82 bei 26 Siegen und zwölf Niederlagen. Die Differenz
der E-Effekte beträgt 272 bei 27 Siegen. Anders als beim
[neutralen Empfänger](https://github.com/SirGator/NERVA/blob/5a2065f/docs/research/local-recruitment.md)
liegen sowohl diese Wechselwirkung als auch der I-Beitrag unter
der vereinbarten Schwelle. E-Kontakte sind rund zehnmal so häufig.
Eine Gleichwertigkeit einzelner Quellen oder ein fehlender Nutzen
anderer hemmender Verbindungen lässt sich daraus nicht ableiten.

Die spätere Sperre der neuen I-Kontakte kostet 234 Lösungen bei 30
Siegen des intakten Graphen. Bei Helligkeit 255 nimmt die Zahl
konkurrierender Antworten von 204 auf 460 zu. Gleichzeitig sinkt
die Zahl stiller Antworten von 200 auf 140. Dieser Zielkonflikt
verdient eine getrennte Untersuchung.

## Kontrollen der Zeichenverbindungen

| Erkundung oder Kontaktregel | Richtige Partner | Vollständig |
|---|---:|---:|
| 256, eigene Ausgabe | 160 | 6.263 |
| Vorgegebene Kontakte | 160 | 6.263 |
| Gleiche erste 128 Beobachtungen | 158 | 5.951 |
| 256, Betrag aus Korrelation | 160 | 6.156 |
| 256, unabhängige Rückmeldung | 23 | 2 |
| 256, Rückmeldung des Nachfolgers | 0 | 0 |
| Keine Zeichenverbindung | 0 | 0 |

Mit verschobener Rückmeldung entstehen 160 erwartungsgemäß gedrehte
Kontakte. Die dazu passende Gegendrehung der Bewertung liefert 6.133
vollständige Lösungen auf denselben Antworten. Die längere Erkundung
gewinnt 312 Lösungen auf 16 Graphen und der feste Betrag 107 auf 24.
Beide Einzelvergleiche verfehlen die Schwellen. Die Bildwelt enthält
vier Zeichen und kontrollierte Varianten von Helligkeit und Position.
Eine Übertragung auf freie Sprache bleibt zu prüfen.

## Reproduktion

~~~sh
python3 -B research/token_ports/refinement_circuit.py
python3 -B research/token_ports/refinement_circuit.py --run /tmp/new-circuit --jobs 6
~~~

Die [Messungen](refinement_circuit) benötigten zusammen 2.625,68 s
über alle 40 Prozesse, höchstens 23.084 KiB RSS je Prozess. Die
früheren Auswertungen zu [Dichte](refinement-density.md) und
[Übertragung](refinement-transfer.md) liefern unveränderte Ergebnisse.

Der [Gruppierungsversuch](refinement-grouping.md) zerlegt die
Wirkung der akuten Sperre für jede einzelne Bildantwort.
