# H241 · Unvollständige Bildmuster und zu frühe Antworten

[Hypothese](H241.md) · [Berechnung](required_fields.py) · [Tests](test_required_fields.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/f8b804fa187c235c077c2a7a35edeb591781d7cb/research/validation/CheckRequiredFields.lean)

**Auf den aufgezeichneten Bildern unterdrückt eine zusätzliche
lokale Bedingung sämtliche Buchstabenvorschläge vor der Frage.
Alle zwölf Einzelvorhersagen bei sichtbarer Frage bleiben
erhalten.** Im Gast wurde diese Änderung noch nicht erprobt.
Auch ein falscher Anschlag kann weiterhin Ruhe auslösen.

## Vier Buchstaben beim leeren Eingabefeld

In [H240](H240-results.md) reichten die vertrauten Muster eines
fast leeren Terminals aus, um gleichzeitig vier Buchstaben
vorherzusagen. Ein Bild konnte aus einer Teilmenge vertrauter
Muster bestehen, die alle schon mit jedem Buchstaben aufgetreten
waren. Es fehlte die Gegenprüfung, ob die bisher immer anwesenden
Muster überhaupt sichtbar waren.

Wir rekonstruierten die Vorbilder aus der lückenlosen Folge
von 48 Eingaben aus [H239](H239-results.md). Das optische
Signal im nächsten Bild bestimmt, welche lokale Spur aktualisiert
wird. Für jede Reaktion bleibt die Schnittmenge der Muster
aus den vorhergehenden Bildern erhalten. Auch nach zwei
Bestätigungen kann sie weiter schrumpfen. Für eine Vorhersage
müssen die alte Bedingung und die Anwesenheit der gesamten
Schnittmenge erfüllt sein. Das ist eine Auswertung vorhandener
Messungen, ohne neue Tasten oder geänderte neuronale Zustände.

| Ausgang | Stets gemeinsam aktiv | Davon am leeren Prompt fehlend |
|---|---:|---:|
| a | 22 344 | 5 399 |
| b | 22 315 | 5 370 |
| c | 22 329 | 5 384 |
| d | 22 200 | 5 255 |

Bei sichtbarer Liste vor der Frage fehlen bei jedem der zwölf
Namen genau 1 500 der notwendigen Muster für den passenden
Buchstaben. Nach dem Wechsel zur Frage fehlt keines mehr.

## Vergleich der beiden Regeln

| Aufgenommene Ansicht | Bisherige Vorhersage | Mit Zusatzbedingung |
|---|---|---|
| Leerer Prompt | vier Buchstaben | keine |
| ls vor Eingabetaste | Ruhe | keine |
| Liste vor der Frage | 12/12 passende Buchstaben | keine |
| Frage zu bekannten Namen | 8/8 passend | 8/8 passend |
| Frage zu neuen Endungen | 4/4 passend | 4/4 passend |
| Vorgeführte Antwort | 8/8 Ruhe | 8/8 Ruhe |

In allen 144 früheren Ansichten des ersten Auftrags aus H237
entfallen damit 32 gleichzeitige Buchstabenvorhersagen und
32 Ruhesignale. In den acht echten Kontrollfolgen aus H240
mit abgetrennter Leitung bleiben nur zwei Zeitpunkte mit einer
Reaktion. Beim ersten Blick auf die Frage wird der richtige
Buchstabe vorhergesagt. Nach der tatsächlich gedrückten
falschen Taste h meldet der Weg bereits Ruhe. Diese Ruhe ist
kein Nachweis von Richtigkeit, Fehlererkennung oder gezieltem
Abwarten.

Auch in den 136 aufgezeichneten Bildern des verbundenen
Zweigs würde keine Zusatzreaktion ausgelöst. Schon das erste
Signal wäre anders. Die späteren Bilder zeigen den alten
Verlauf nach c. Aus ihnen lässt sich nicht ableiten, welche
Handlungen das geänderte Netz tatsächlich wählen würde.

## Was die Vielfalt der Beispiele verändert

Die Kontrollrechnung verwendet aus beiden Durchgängen nur
die Übergänge mit Vorbildern aus arch. Alle vier Buchstaben
bleiben bei arch erhalten. Die frühere Regel liefert auch
bei bell und blue jeweils den richtigen Buchstaben. Mit der
neuen Bedingung fallen alle acht weg. Bei blue fehlen je
nach Buchstabe 174 bis 190 Muster, die durchgängig mit arch
erschienen. Erst mit arch und bell im Unterricht gelingt die
Übertragung auf blue wieder. Die kleinere Reihe umfasst auch
weniger Beispiele. Eine exakte Wiederholung derselben
Mengen nach der zweiten Bestätigung würde jedoch weder die
gesättigten Kontakte noch deren Schnittmenge ändern.

Lean beweist die Zurückweisung bei fehlenden Merkmalen, den
Erhalt wiederholter Vorbilder und die Möglichkeit zufälliger
Begleitmerkmale. Die Messwerte stammen aus der Nachrechnung.
Die Zusatzbedingung kennt weder die Bedeutung der Frage noch
den Nutzen des Werkzeugs. Vor einem Einsatz ist eine neue
gepaarte Bedienprüfung mit denselben Kontrollen sinnvoll.
Darin muss auch geprüft werden, ob die Hemmung nach einem
falschen Buchstaben eine Korrektur verhindert.

## Reproduktion

Mit den geprüften lokalen Archiven aus H237, H239 und H240
ab `research/` in einer 8-GiB-Gruppe ohne Swap.

```sh
python -B -m unittest intrinsic.test_required_fields
python -B -m intrinsic.required_fields "$INTR"
```

Der ursprüngliche Ausgang wurde für alle 56 Kalibrieransichten
sowie die 144 und 272 früheren Eingaben geprüft. Gleiche
Bilder sind wiederholte Prüfungen desselben Reizes.
Die lokale Ergebnisdatei `setup-H241/results.json` hat SHA-256
`598791ab93df4f6e3eeb8ece293e5e17b0c4e2c985f9590db2f1bec435578d87`.
