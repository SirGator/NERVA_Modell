# H173 · Welche Bildkontakte ändern die Wahl der Abklingrate?

[Auswertung](contact_response.py) · [Tests](test_contact_response.py) · [H171](H171-results.md) · [H172](H172-results.md) · [Lean](https://github.com/SirGator/NERVA_Math/blob/8d9e5138d3acfd91c0c1bf95d22500f777f2acf8/research/validation/CheckContactResponse.lean)

**Ein Wechsel der Ausleseregel reicht für zwei vollständige
Vierergruppen mit „Please“. Bei „Kindly“ scheitert dieselbe
Variante an der umgestellten Aufforderung.** Das Ergebnis gilt für
das Vorzeichen des Stroms zur Wahl der Abklingrate. Wir haben
dafür die aufgezeichneten Bilder aus H171 neu ausgewertet.
Es gab hier keine neuen Motorentscheidungen oder Gastaktionen.

## Ein Vergleich am selben gespeicherten Zustand

Für jede von 64 Prüfungen prüfen wir alle 29 Ströme beim
Erscheinen der Vorlage. Die 1 856 Werte stimmen mit der
ursprünglichen Rechnung überein. Das zugehörige Bild stammt
wegen der Verzögerung aus dem Fenster davor. Darauf stehen
die Aufgabe und das noch leere Terminal. Es geht darum, ob
der Strom für den später gezeigten Buchstaben w oder x bei
Kopieraufträgen mindestens null ist und bei Warteaufträgen
unter null liegt. Keiner der ausgewerteten 64 Zielströme ist
in einer der vier Varianten genau null.

Pro Kontakt bezeichnet C die gespeicherte Größe
`n Σ(xz) − Σx Σz` und Y die Abweichung `n q − Σx`. x ist
eine gemessene Bildhäufigkeit nach der Quantisierung, q die
aktuelle und z eine lokale Erregung. Wir summieren erst nach
der jeweiligen Begrenzung. sign(0) ist null.

| Beitrag | alle vier Lernstände, /64 | komplette Gruppen, /16 | Satzwechsel Please, /8 | Satzwechsel Kindly, /8 |
|---|---:|---:|---:|---:|
| C · Y | 35 | 0 | 6 | 5 |
| sign(C) · Y | 32 | 0 | 4 | 4 |
| C · sign(Y) | 34 | 2 | 8 | 4 |
| sign(C) · sign(Y) | 33 | 0 | 4 | 5 |

Die Wahl von C · sign(Y) für [H174](H174.md) ist explorativ.
Sie erhielt hier beide vertrauten Vierergruppen und nutzt
ausschließlich bereits gespeicherte Größen. Über alle 64 Fälle
lag sie einen Treffer unter der bisherigen Auslese. Vorversuche
umfassten auch Wurzeln, Normierungen durch die Streuung sowie
einzelne oder erneut angehängte Lernblöcke. Eine Division von C
durch die Varianzgröße (mindestens eins) ergab im Zweig mit
Satzwechsel ebenfalls 8 und 4. Dafür wäre zusätzlich die Summe
der Quadrate von x erforderlich. Die Tabelle stellt gezielt vier
ganzzahlige Auslesen dar. Aus dieser Auswahl lässt sich kein
unabhängiger Leistungsnachweis ableiten.

## Woher kommt der Unterschied zwischen 40 und 41?

Bei beiden Aufträgen steht „Kindly“ im zweiten Satz. Im Zweig
mit Satzwechsel ist die Differenz 40 minus 41 für C · sign(Y)
über alle horizontalen Paare positiv, für w um 1 896 450 und
für x um 1 746 498. Die vertikalen Paare im Abstand 96
tragen −17 185 618 und −16 394 322 bei. Alle anderen vertikalen
Abstände tragen zur Differenz jeweils null bei.

Wir zerlegen die Paarzählung vor der nichtlinearen
Quantisierung. 2 028 geänderte untere Muster haben ihre
oberen Partner ausschließlich bei y = 0 bis 27. Wird ausgehend
von 41 nur das untere Feld der Paare durch das aus 40 ersetzt,
ändern sich 98 der 256 quantisierten Häufigkeiten. Nur das
obere Feld ändert 18, beide zusammen 106. Damit hängt das
Merkmal auch von der Umgebung der Schrift ab. Ob schon eine
Änderung dieser Umgebung bei unverändertem Text zur anderen
Wahl führt, ist eine gesonderte Frage.

Für jede der 255 nichtleeren Teilmengen der acht Abstände
verwenden wir dieselbe Auswahl in beiden Richtungen und für
beide Vorlagen. In keiner der vier Varianten trennt eine
Auswahl 40 und 41 bei der festen Nullschwelle für beide
Buchstaben korrekt. Bei einer nachträglich wählbaren gemeinsamen
Schwelle erfüllen in Tabellenreihenfolge 0, 1, 0 und 12
Teilmengen die nötige strikte Ordnung. Solche Schwellen wurden
dem Netz nicht gegeben. Die Rechnung schließt andere
Verschaltungen und neue Erfahrungen ausdrücklich nicht aus.

## Formale Reichweite und Nachlauf

Lean zeigt für exakte ganze Zahlen, wann konstante Eingänge
keinen Beitrag liefern und wie die vier Beiträge auf positive
affine Umkodierungen reagieren. Eine Begrenzung kann den
Betrag des einzelnen Beitrags nur senken oder erhalten.
Bei einer Summe können sich positive und negative Beiträge
unterschiedlich aufheben. Eine Garantie für stabilere
Entscheidungen folgt daraus nicht.

Vom Verzeichnis `research` aus läuft die Prüfung mit
`python -B -m unittest intrinsic.test_contact_response` und
`python -B -m intrinsic.contact_response "$INTR/H171" "$ZIEL"`.
ZIEL ist eine neue Datei außerhalb des Archivs. Die lokale
Ergebnisdatei hat SHA-256
`fcf51921a2c76e3f01e44b9ffe470fe381b01a1a303dc050f6918e3c893e4809`.
