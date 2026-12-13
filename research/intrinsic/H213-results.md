# H213 · Ein Pixel und zwei Korrekturen

[Plan](H213.md) · [Nachrechnung](single_pixel.py) · [Tests](test_single_pixel.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/3fba4acb7a9f0a33829123bff06d3a0454dd1166/research/validation/CheckSinglePixel.lean)

**In fünf von 16 zuvor erkannten Fällen genügte ein einziger
veränderter Pixel, damit die lokale Zelle die Antwort auf den
Buchstaben verlor.** Die erste passende Rückmeldung reichte
in keinem der fünf Fälle zur Wiederherstellung. Die zweite
reichte immer. Der Effekt trat ausschließlich in der Nachrechnung
auf. Die fünf Zeitmarken zeigen die unveränderten Ausgangsfälle
im [Versuch H211](H211-results.md).

| Index ab null | Vollfilm H211 | Zeichen | Leitende Kontakte vorher | Davon Stufe eins | Varianten mit Verlust |
|---:|---:|---|---:|---:|---:|
| 160 | 01:47,3 | g | 124 | 124 | 11/11 |
| 163 | 01:48,8 | l | 78 | 78 | 11/11 |
| 231 | 02:32,3 | l | 78 | 78 | 11/11 |
| 245 | 02:41,5 | x | 103 | 103 | 11/11 |
| 268 | 02:55,8 | m | 91 | 91 | 11/11 |

## Welche Störung zählt

Die eigene Taste hatte ein Zeichen auf den Bildschirm gebracht.
Die äußere Rücktaste hatte es vor dem nächsten Sensorbild wieder
entfernt. In der Aufzeichnung traf die eigene Kopie daher mit
einer leeren Bildänderung ein. H211 ließ bei diesen Kopien die
lokalen Kontakte unangetastet.

Für jeden Fall rekonstruierten wir den ursprünglichen Stand direkt
vor der Aktualisierung. Auf der Helligkeitsskala von 0 bis 153,
der Summe aus drei gedämpften Farbkanälen, änderten wir in einer
separaten Rechnung genau eine Stelle. Der Betrag 71 ergab wie
das Original keine aktiven Merkmale. Bei 72 erkennt die vorhandene
Sensorik eine Änderung. Ein heller oder dunkler Pixel erzeugt
im Bildinneren neun verschiedene Einzelbitmuster in überlappenden
3 × 3-Feldern. An einer Randseite sind es sechs, in der Ecke vier.

Bei gleichem Vorzeichen und gleicher Lage zum Rand ist diese Menge
unabhängig von der genauen Position. Für jede der 22 Aufnahmen
zählten wir alle zulässigen Positionen beider Richtungen und
prüften je einen Vertreter jeder vorkommenden Klasse durch die
reguläre Kodierung. In jedem Fall waren elf von 18 möglichen
Kombinationen realisierbar. Der helle Bereich am Rand ließ
dort teilweise keine weitere Aufhellung um 72 zu.

## Was eine Bestätigung verändert

Von den 22 aufgehobenen Eingaben waren 16 unmittelbar zuvor
eindeutig erkannt. In den fünf Fällen der Tabelle hatten alle
bisher leitenden Kontakte der betroffenen Zelle Gewicht eins.
Außerhalb des Buchstabenmusters waren die Gewichte null. Die
Einpixeländerung ersetzte die Leitung durch ihr eigenes kleines
Muster. Bei der anschließenden Buchstabenprobe ohne Tastenkopie
blieben alle Zellen stumm. In den elf anderen Fällen waren die
Zielkontakte bereits mindestens auf Stufe zwei und die eindeutige
Antwort blieb in allen geprüften Varianten erhalten. Keine der
sechs zuvor unerkannten Eingaben ergab einen neuen Treffer.

Bei jedem Verlust teilte die Störung mindestens ein Merkmal mit
dem ursprünglichen Zeichen. Das verleiht einzelnen gemeinsamen
Kontakten eine höhere Stufe. Die erste passende Rückmeldung
bringt den übrigen Zielkontakten Gewicht eins zurück. Die nun
aktive Bestätigungsregel lässt sie auf dieser Stufe noch nicht
wieder leiten. Eine zweite passende Rückmeldung hebt sie auf
Stufe zwei. Alle 55 betroffenen Kombinationen zeigten diese
Folge. Das sind fünf Ereignisse mit je elf Varianten, darunter
zweimal derselbe Buchstabe. Die Varianten sind keine unabhängigen
Versuche. Wir haben keine Häufigkeit von Bildstörungen gemessen.

## Formale Grenze und Kosten einer strengeren Regel

Lean zeigt für eine vorläufige Zelle mit exakt dem Muster Y auf
Stufe eins, dass nach dem Lernen einer nichtleeren Menge A der
Antrieb auf Y höchstens `16 · |A| − 15 · |Y|` beträgt.
Bei höchstens neun neuen Merkmalen und mindestens zehn
Zielmerkmalen ergibt das höchstens −6. Die Schwelle liegt bei 8.
Der Beweis beschreibt auch den Unterschied bei der Korrektur.
Bei disjunkten Mustern genügt schon die erste passende
Rückmeldung. Bei Überlappung leitet danach nur die Schnittmenge.
Nach zweien leitet wieder Y. Die Gewichte können dabei höher
als am Anfang sein.

Eine zusätzliche Sperre bis einschließlich neun Merkmalen
erhält bei beliebig vielen Einpixeländerungen den lokalen
Kontaktzustand. Die kleinste nichtleere Eingabe unter den 59
eigenen Kopien in clean hatte 76 Merkmale. In erase waren 31
von 53 Eingaben nichtleer, die kleinste hatte 50 Merkmale.
Die höhere Schwelle hätte an keinem dieser 90 nichtleeren
Lernschritte etwas geändert.

**Gegenbeispiel.** Verursacht eine eigene Taste tatsächlich nur
einen hellen Pixel im Inneren, lernt die ursprüngliche Zelle
dieses reproduzierbare Muster mit neun Merkmalen schon bei der
ersten Kopie. Die strengere Zelle bleibt auch nach vier Kopien
leer. Ohne weitere Beobachtungen ist die fremde Störung von
einer gleich aussehenden eigenen Wirkung nicht unterscheidbar.
Die strengere Regel bleibt eine Kontrolle. Sie wurde in keinem
Gastversuch eingesetzt.

## Wiederholung

Ab `research/` mit den privaten H211-Aufnahmen, der Kontaktprüfung
und den dazugehörigen Referenzen. Verwendet wird ein neues Ausgabeziel.

```sh
python -B -m unittest intrinsic.test_single_pixel
python -B -m intrinsic.single_pixel "$INTR/H211" "$INTR/setup-H213/results.json"
```

SHA-256 der Auswertung
`ec0973c6552876c0f5c933325e34f6d0207ecd3bbb84ad521214bfa8ba4127df`.
