# H179 · Die passenden Übungszeiten für p und z fallen auseinander

[Plan](H179.md) · [Blockübergänge](H177-results.md) · [Rechnung](panel_repetition.py) · [Unabhängige Kontrolle](panel_certificate.py) · [Tests](test_panel_repetition.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/5244d747c515beb75233c73e50ad25042a27b4dc/research/validation/CheckPanelRepetition.lean)

**Auf der unbekannten Oberfläche „Programs“ gibt es für die vier
regelmäßigen Unterrichtsfolgen keine gemeinsame Übungsdauer, bei
der die lokale Regel p und z bei allen vier Aufträgen richtig
behandelt.** Der Befund gilt für jede positive ganze Blockzahl,
wenn sich die gespeicherten Beobachtungspaare exakt wiederholen.

Ein Block enthält acht Lektionen mit je sechs Beobachtungen. Die
ersten beiden Blöcke stammen aus dem echten Unterricht in Debian
13. Jede längere Folge ist eine mathematische Fortsetzung der
lokalen Zähler. Die Abklingrate der Vorlagenzelle soll für die
Aufträge 58 bis 61 abwechselnd langsam, schnell, langsam, schnell
sein. Ob daraus im Gast die korrekte Antwort folgt, muss gesondert
geprüft werden.

| Unterricht | Passende Blockzahlen für alle vier Aufträge mit p | Mit z |
|---|---|---|
| Nur Applications | 19 bis 39 | keine |
| Nur Apps | 19 bis 37 | 2 |
| Wechsel, Beginn Applications | 38, 41 bis 118, 120, 122, 124 | 6 bis 9 |
| Wechsel, Beginn Apps | 38, 41 bis 120, 122, 124 | 7 bis 9 |

Die Zahlen zählen Zusatzblöcke nach dem gemeinsamen H171-Stand
mit 192 Beobachtungen. In der zweiten Zeile ist z bei zwei
Blöcken richtig zugeordnet und verliert diese Trennung bei jeder
weiteren Wiederholung. Für p beginnt die passende Phase erst 17
Blöcke später. Ein Vergleich allein über den Anteil aller
richtigen Raten würde diesen Wechsel verdecken.

## Warum deckt die Prüfung auch beliebig lange Folgen ab?

Eine Folge mit gerader Blockzahl beginnt in der Rechnung mit den
beiden gemessenen Blöcken. Eine ungerade beginnt mit dem ersten.
Dann hängen wir k identische Paare von Blöcken an, mit dem
jeweils passenden Vorgängerbild. Nach AB folgen zum Beispiel ein
A-Block mit Vorgänger B und ein B-Block mit Vorgänger A. Beide
Übergänge kamen im Unterricht vor. Die Bedingungen dafür prüft
[H177](H177-results.md).

Für jeden Kontakt sind die Zahl n, die Summe X der Bilderingänge,
die Summe Z der Erregungen und die Produktsumme P affine Funktionen
von k. Der Koeffizient C = nP − XZ ist quadratisch. Der Ausdruck
Y = nq − X für den jeweiligen Bildeingang q ist affin. Daher
ist der lokale Strom, die Summe aller C · sign(Y), zwischen
zwei Wechseln der Vorzeichen ein quadratisches Polynom.
Ein exakt verschwindendes Y trägt null bei. Bei Strom null
gilt bereits die langsame Rate.

Die Rechnung bestimmt jeden Wechsel von sign(Y) an ganzzahligen
Stellen. Zwischen diesen Stellen prüft sie die Extremwerte der
Polynome einschließlich der beiden ganzen Zahlen um einen
möglichen Scheitelpunkt. Sobald alle Y dauerhaft ihr Vorzeichen
behalten, genügt eine Schranke für das letzte Polynom. Lean
zeigt, wann die drei Koeffizienten ab einem berechneten Startwert
den weiteren Verlauf festlegen. Diese Prüfung umfasst beliebig
große k und erfordert keine Gleitkommawurzeln.

## Getrennte Nachrechnung

Die zweite Implementierung dekodiert die zwölf Bildschirmbilder
selbst und gewinnt die Inkremente durch Differenzen der sechs
gespeicherten Zustände. Für jede der 192 Kombinationen aus
Verlauf, gerader oder ungerader Länge, Auftrag und Buchstabe
prüft sie jedes k bis zum jeweiligen Beginn der dauerhaften
Schranke. Sie gewinnt die letzten Koeffizienten aus drei direkten
Werten. Alle 30 292 Ratenentscheidungen bis einschließlich
der Schranken stimmen überein. Je zwei weitere Stromwerte nach
dem Schrankenbeginn, zusammen 384, dienen zur Rekonstruktion des
letzten Polynoms. Alle 786 432 Kontaktbedingungen sind erfüllt. Der späteste verwendete Beginn ist k = 3 072.
Die Rechnung findet 174 Wechsel der lokalen Rate.

Über die drei Bildschirmvarianten gibt es 24 Vergleiche je
Buchstabe. Bei p hat jeder Vergleich mindestens eine passende
Länge, bei z sind es neun. Kein Vergleich hat eine gemeinsame
Länge. [H180](H180.md) erweitert die Frage auf unregelmäßige
Folgen. Zusätzliche Bilder, andere Übergänge und veränderliche
Musterkontakte können zu anderen Ergebnissen führen.

Aus `research` mit H176-Archiv D und privatem Ausgabeordner OUT

```bash
export OPENBLAS_NUM_THREADS=1
python -B -m intrinsic.panel_repetition "$D" "$OUT/repetition.json"
python -B -m intrinsic.panel_certificate "$D" "$OUT/repetition.json"
python -B -m unittest intrinsic.test_panel_repetition
```

SHA-256 der lokalen Rechnung
`9112b68d4ad0aa4c0ca26c8b2da9eba72c67588a257a815ce071af5c247e1ac1`.
