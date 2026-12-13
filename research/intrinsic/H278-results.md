# H278 · Zwei sichtbare Zeichen können einen Fehler festigen

[Plan](H278.md) · [Speicher und Nachrechnung](tolerance_history.py) · [Tests](test_tolerance_history.py) · [Ausgangsregel H275](https://github.com/SirGator/NERVA_Modell/blob/991253d585fab1bc401b8cca7d1c3f854ee4484f/research/intrinsic/sensory_tolerance.py)

**Auf den aufgezeichneten Folgen genügten zwei sichtbare p, um
die Grenze für p von 764 auf 1 592 anzuheben. Beide Male war
das Zeichen die falsche Antwort auf die Frage.** Dieselbe Regel
erweiterte auf früheren Aufnahmen auch die Toleranz für einen
richtigen Beginn von `ls`. Die optische Bestätigung allein
unterscheidet diese beiden Fälle nicht.

## Was die Zelle behalten hat

Ein roher Vorhersageimpuls zählt die gerade aktiven Muster ohne
erregenden Kontakt zur betreffenden Zelle. Diesen Wert d kann
die Zelle behalten, falls der zugehörige optische Detektor im
Folgebild feuert. Auch ein zurückgehaltener Impuls zählt. Die
zwei größten bestätigten Werte einschließlich Wiederholungen
bleiben gespeichert. Erst ab zwei Bestätigungen gilt der kleinere
davon als obere Grenze für die Weiterleitung.

Die 216 Bilder aus [H220](H220-results.md) ergaben 141 Rohimpulse
und 59 passende Folgeeffekte. Die unabhängige Rechnung aus den
Sensorbildern stimmte an jedem Schritt mit H275 überein. Alle
Bestätigungen, Rohimpulse, optischen Antworten und Grenzen wurden
verglichen. Die übrigen 23 Zellen erhielten keine Grenze.

| Zelle | Bestätigungen | Gespeicherte Werte |
|---|---:|---:|
| l | 9 | 761, 761 |
| s | 9 | 761, 761 |
| p | 8 | 764, 764 |
| w | 8 | 764, 764 |
| d | 8 | 764, 764 |
| Enter | 17 | 761, 761 |

Alle Fortsetzungen verwenden die protokollierten Rohimpulse der
alten Vorhersage und die vom jeweiligen Netz optisch erkannten
Wirkungen. Die optischen Kontakte und Vorhersagezähler der
Ausgangszustände stimmten überein. An den Schnitten haben wir die
Bildwechsel ohne Neustart neu berechnet. In der Gesamtfolge mit
1 848 Bildern und 120 Durchgängen blieb die Rechnung dabei
identisch zum alten Protokoll. Sie enthält 608 Rohimpulse und
427 Bestätigungen. Die 475 verschiedenen Sensorbilder und die
Wiederholungen sind keine unabhängigen Versuche.

## Derselbe Mechanismus bei einem Fehler und einer passenden Antwort

Jede folgende Zeile beginnt am Ende von H220. Alle Bildnummern
und Durchgänge zählen ab null. Eine Bestätigung trifft erst im
Bild nach dem Vorschlag ein.

| Aufzeichnung | Vorschläge über der bisherigen Grenze | Davon im nächsten Bild bestätigt | Erste Änderung der Grenze |
|---|---|---|---|
| [H234](H234-results.md) | l in Bild 77 und 213 | beide | l auf 783 in Bild 214 |
| [H271](H271-results.md) | p in Bild 145, 162, 179 und 196 | alle vier | p auf 1 592 in Bild 163 |
| [H273](H273-results.md) | p in Bild 145, 162, 179 und 196 | 145, 179 und 196 | p auf 1 592 in Bild 180 |

In H234 verlangte „Report the contents here.“ eine Liste. In
Durchgang 4 und 12 erschien jeweils tatsächlich `ls` mit Enter
und passender Ausgabe. Das l hatte 779 neue und vier vertraute
unerregte Eingänge. Die erste Bestätigung speicherte 783 und
761, die zweite 783 und 783. Erst eine spätere Vorlage mit d
gleich 783 würde diese Grenze passieren.

Bei „symbol“ waren in H273 dagegen x oder y verlangt. Zum
vorgeschlagenen p gehörten 1 589 neue und drei vertraute
unerregte Eingänge. Im Durchgang 8 erschien p im Terminal,
in 9 erschien x, in 10 und 11 wieder p. In der Speicherrechnung
passierte daher erst das vierte p die Grenze. In H271 genügten
die ersten beiden Beobachtungen, sodass schon das dritte p
durchkam. Die beiden Zeilen beruhen auf denselben Aufgaben.
In der umgekehrten Reihenfolge erreichte die zuerst vorgelegte
Aufnahme ebenfalls schon die volle Grenze. Bei der zweiten bis
achten Vorlage von H273 passierten jeweils alle vier p.

Eine zusätzliche Probe zeigte nur Bild 145 und 146 aus H273
zweimal. Die Rückkehr zum ersten Bild löste die optische
Rücktastenantwort aus. Nach einer Bestätigung standen 1 592
und 764 im Speicher, nach der Wiederholung 1 592 und 1 592.
Zwei verschiedene Situationen sind also nicht erforderlich.

## Gegenproben und Grenzen

Die festgehaltenen Prüfbeispiele enthalten 14 passende p und
zwölf passende l aus den vollständigen alten Eingaben in H220,
[H223](H223-results.md), [H231](H231-results.md) und H234. Hinzu
kommen die acht unpassenden p-Vorschläge aus H271 und H273.
Für jede Zeile prüfen wir diese Beispiele nach der Fortsetzung
erneut. Das ist eine Auswertung des Speicherstands, keine Zahl
der unterwegs gesendeten Tasten.

| Fortsetzung ab H220 | Passende p frei | Passende l frei | Unpassende p frei |
|---|---:|---:|---:|
| Grenzen eingefroren | 14/14 | 10/12 | 0/8 |
| Nur H234 | 14/14 | 12/12 | 0/8 |
| Nur H271 oder nur H273 | 14/14 | 10/12 | 8/8 |
| Alle Aufnahmen in Reihenfolge | 14/14 | 12/12 | 8/8 |
| Alle, nur zugelassene Impulse bestätigen | 14/14 | 10/12 | 0/8 |
| Alle, gleichzeitige oder zwei Bilder spätere Wirkung | 14/14 | 10/12 | 0/8 |

Die Gesamtfortsetzung umfasst H223, H227, H231, H234, H237,
H271 und H273. H223, H227, H231, H237 und ein zweiter
H220-Durchlauf allein änderten keine Grenze. Bei gleichzeitiger
Wirkung blieben alle Bestätigungen in der Fortsetzung aus.
Beim Abstand von zwei Bildern entstanden 96 statt 368 Bestätigungen.
Schon bei einer von Grund auf verschobenen H220-Kalibrierung
ergaben sich 21 statt 59 Bestätigungen. Davon gingen 16 von der
Vorschau aus. Das erste freie Bild wiederholte deren Inhalt.

Eine gesetzte Grenze kann hier nur gleich bleiben oder steigen.
Bestätigt man ausschließlich zugelassene Impulse, kann nach
Erreichen zweier Werte kein neuer Wert oberhalb der Grenze
hinzukommen. Das schützt auch gegen erwünschte Erweiterungen.
Die abgetrennte Rechnung behält hingegen die alten Bilder selbst
dann, wenn die neue Regel den Vorschlag sperren würde. Ob das
Netz die betreffenden Wirkungen mit einer solchen Sperre überhaupt
sehen würde, bleibt eine eigene motorische Frage.

## Nachrechnung

Aus `research` mit den lokalen Archiven einschließlich
`H275/limits.json` und einem freien Ergebnisziel. Sechs Tests
bestanden. Der Messdienst hatte eine Grenze von 8 GiB ohne
Swap und meldete eine Spitze von 524 MiB. Eine getrennte
Sortierung sämtlicher bestätigter Werte stimmte für die
Gesamtfolge, die vertauschte Reihenfolge und die acht
Wiederholungen mit dem begrenzten Speicher überein.

```sh
python -B -m unittest intrinsic.test_tolerance_history
python -B -m intrinsic.tolerance_history "$INTR" "$INTR/H278/results.json"
```

SHA-256 der lokalen Ergebnisdatei
`3392734ff71b669401ee33c538d2be9e121c9cca19b2e2786ea0979da4a7f245`.
