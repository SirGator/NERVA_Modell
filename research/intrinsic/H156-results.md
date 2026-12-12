# H156 · Sichtbares Wortpaar, gleiches Verhalten

[Plan](H156.md) · [Aufbau und Nachlauf](H156-reproduction.md) · [Bildpaare](H155-results.md) · [Richtung](H157-results.md) · [Zeitpunkt](H158-results.md)

**Kein einziges der 30 Paare gelang.** Die drei Lernstände
führten in allen 20 Prüfungen zu denselben Tastenfolgen. Bei
großer Schrift kopierte das Netz den Buchstaben auch dann,
wenn es still bleiben sollte. Bei kleiner Schrift blieb es
auch beim Kopierauftrag still. Damit waren 30 von 60 einzelnen
Antworten korrekt. Dieser Einzelwert verdeckt das Problem.

## Was geschah im Gast?

Ein Labor öffnete Aufgabe.txt und ein Terminal im isolierten
Debian-13-Gast. Die Sätze lauteten „Please copy rather than wait.“
und „Please wait rather than copy.“. [Weitere Ansichten](H156.md)
änderten Einzug, Größe, Anfangswort oder Satzstellung.
Die Bildschirmbilder erreichten das Netz gedämpft und in voller
Breite. Die Kontextkontakte erhielten 4096 Häufigkeiten von
geordneten Paaren kleiner Bildfelder. Das Netz erhielt weder
Aufgabennummer noch Text, Lehrerkommentar oder Bewertung.

Nach 48 früheren Übungen begannen drei getrennte Fortsetzungen
des gleichen [H135](H135-results.md)-Stands mit einer Million
verbundenen Kernzellen, insgesamt 1 012 375 Zellen und
52 163 415 Kontakten. Im Unterricht tippte allein das Labor.
Es zeigte einen Buchstaben, löschte ihn und wiederholte ihn
gegebenenfalls. Jeder Zweig sah b, n, k und q in je vier
Lektionen, immer in der Auftragsfolge ABBA. Die Wiederholung
gehörte zum Kopierauftrag, zum Gegenauftrag oder gleich oft
zu beiden. Je Zweig gab es 48 Labortasten und 96 Bilder.
Ausschließlich die lokalen Kontextzähler lernten fortlaufend.
Die bisherigen Gewichte im Kern und die visuellen
Zeichenkontakte blieben fest.

| Vorführung | Gesperrte Vorschläge im Unterricht | Koeffizienten ungleich null am Ende | Eigene Tasten im Test | Gelöste Paare |
|---|---:|---:|---:|---:|
| Passend | 52 | 14 639 | 16 | 0/10 |
| Umgekehrt | 49 | 14 640 | 16 | 0/10 |
| Gemischt | 43 | 14 636 | 16 | 0/10 |

Bei jedem Vergleich zweier Lernstände unterschieden sich
6 765 von 118 784 Koeffizienten. Das war in der Ausgabe nicht
erkennbar. In jedem Test zeigte und löschte das Labor w oder x.
Beide waren schon vorher kopierbar. Der externe Decoder konnte
anschließend pro Fenster höchstens eine der 29 physischen Tasten
senden. Das Netz tippte in 24 Paaren bei beiden Aufträgen genau
einmal im ersten freien Fenster. In sechs Paaren blieben alle
vier Fenster leer. Es gab auch kein umgekehrt gelöstes Paar.
Alle Tests begannen neu am jeweiligen eingefrorenen Lernstand.

## Was war im Bild unterscheidbar?

Schon vor dem Unterricht war überprüft, dass sich die
verglichenen Eingaben nur im Textstreifen unterschieden.
Die Messung verwendet den Streifen allein zur Kontrolle.
Die Spalten zählen verschiedene Werte pro gegensätzlichem Paar.

| Ansicht | Abweichende Pixel | Helligkeitsfelder | 3×3-Häufigkeiten | Quantisierte Bildpaare |
|---|---:|---:|---:|---:|
| Vertraut | 2 382 | 29 | 0 | 384 |
| Einzug um 198 Pixel | 2 382 | 27 | 0 | 360 |
| Kleine Schrift | 1 628 | 20 | 0 | 418 |
| Kindly | 2 382 | 29 | 0 | 386 |
| Handlung am Satzende | 2 382 | 25 | 0 | 361 |

Ein Vertauschen der Wörter war also im neuen Eingang erkennbar.
Bei kleiner Schrift gab es sogar die meisten unterschiedlichen
Kanäle. Aus ihrer Anzahl lässt sich keine richtige Wahl ableiten.

## Vergleich am selben Motorzustand

[Die Nachrechnung](order_probe.py) verarbeitete je Zweig die
96 Unterrichtsbilder für drei Eingangsarten und endete nach der
ersten freien Wahl. Das Original traf alle 60 beobachteten
ersten Wahlen. Nur Helligkeitsfelder lieferten im passenden Zweig
richtige Paare, jeweils beide bei vertrautem Text und bei Kindly.
Beim Einzug verschwanden beide Erfolge. Die gemischte Kontrolle
erreichte dieselben vier Erfolge und ein umgekehrtes Paar bei
kleiner Schrift. Nach umgekehrtem Unterricht waren die vier
genannten Paare vertauscht und beide mit neuer Satzstellung
richtig. Die einfachen 3×3-Häufigkeiten ergaben in keinem Zweig
ein richtiges oder vertauschtes Paar. Diese Rechnungen sind
alternative Ablesungen am Archiv, keine neuen Gastversuche.

## Nachvollziehbarkeit

Die Prüfsumme der Bildkontrolle ist in beiden Messphasen
hinterlegt. Die lokale Uhr protokollierte ihren Abschluss
4,344 Sekunden vor Anlage des Unterrichtsprotokolls. Alle
648 Fenster und 63 Endzustände wurden reproduziert. Eine
separate Rechnung überprüfte Sensorik, lokale Kontakte und
Motorik mit den gemessenen Ankünften aus dem Kern. Der höchste
gemessene Speicherbedarf des Modellprozesses lag im Unterricht
bei 121 671 680, in den Tests bei 121 753 600 Byte.

Die lokale Vollfassung umfasst 189,1 Sekunden Vorführungen und
260,6 Sekunden Tests. Von 1 891 und 2 606 Kamerabildern sind
380 und 583 gehaltene Bilder. Die [zwei Abweichungen im
Einrichtungsfilm](H156-reproduction.md) liegen vor diesen Phasen.
Die verlustfreien Sensordaten sind separat erhalten.

| Lokales Protokoll | SHA-256 |
|---|---|
| Bildvergleich | `adabf6d70eaa222511ad577821b91cbdfdd9767ebed20080375485527cbdf125` |
| Unterricht | `9730005c84e7a85e3b40bd571f2d55d249520131d9962c57085a3ac2a35e1a0a` |
| Tests | `60ef28eeca9412f8ac78dd8e2886193989c1668a632be20d7b96ea574c59f396` |

Ein gemeinsamer Ausgangszustand und zwei Buchstaben erlauben
keine Aussage über die Häufigkeit des Effekts bei anderen Netzen.
[H159](H159-results.md) prüft dieselben Zustände bei einer
anderen zeitlichen Zuordnung der Bilder.
