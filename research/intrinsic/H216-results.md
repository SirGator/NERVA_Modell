# H216 · Das vorherige Bild kündigt die nächste Tastenwirkung an

[Plan](H216.md) · [Nachrechnung](anticipate.py) · [Tests](test_anticipate.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/90ec4eddf36f2093e98a59a676edd1f19a085ad0/research/validation/CheckAnticipation.lean)

**Bei ortsübergreifend zusammengefassten Bildmustern stimmten
alle acht vorgeführten Folgen einschließlich Enter und der
anschließenden Pausen. Bei den sechs Prüfstarts stimmten nur
zwei erste Vorhersagen.** Beide Verläufe aus
[H211](H211-results.md) ergaben dieselben Trefferzahlen.

Während der Vorführung tippte das Labor. Nach jedem Anschlag
erhielt die nächste Vorhersage wieder das tatsächlich gezeigte
Bild. Die Rechnung erzeugte weder eigene Tasten noch eigene
Folgebilder. Sie prüft, welche visuelle Reaktion sich jeweils
einen Schritt im Voraus ankündigt.

## Wie die Verbindung lernt

Wir hielten die Wirkungskontakte von H211 nach acht weiteren
Übungen bei Takt 29 232 fest. Pro Verlauf spielten wir die ersten
sechs Bilder jeder Übung in der ursprünglichen Reihenfolge ab.
Aus 48 Bildern entstanden 47 Übergänge. Auch der Wechsel zur
nächsten Vorführung blieb enthalten. Die neue Verbindung erhielt
weder die Labortasten noch die Aufgabenbezeichnungen oder eine
Bewertung. Es gab in diesen Fenstern keine eigene Tastenkopie.

Jeder Eingang steht für ein binäres Muster in einem 8 × 8 Pixel
großen Feld. Ein Pixel gilt bei einer gedämpften Kanalsumme bis
einschließlich 71 als dunkel. Wir verglichen zwei Arten von
Eingängen über den gesamten Bildschirm.

- **Ortsfest** bedeutet, dass die Position zum Muster gehört.
  Die 16 000 Felder eines Bildes überlappen sich nicht.
- **Zusammengefasst** bedeutet, dass ein Muster an jedem Ort
  denselben Eingang aktiviert. Wir prüfen alle vollständigen
  Feldpositionen einschließlich überlappender Felder. Ein Muster
  zählt pro Bild einmal, unabhängig von seiner Häufigkeit.

Ein Eingang hält seine Aktivität bis zum nächsten Bild fest.
Eine Wirkung wie die sichtbare Ausgabe nach Enter kann dann
eine Zelle aus [H215](H215-results.md) aktivieren. Der Eingang
zählt seine Beobachtungen und an jedem Kontakt die gemeinsamen
Vorkommen mit der jeweiligen nachfolgenden Reaktion. Beide
Zähler bleiben bei zwei stehen.

Ab der zweiten Beobachtung ist der Eingang wirksam. Folgte ihm
die betreffende Wirkung mindestens zweimal, wirkt er auf die
Vorhersagezelle erregend, sonst hemmend. Eine Vorhersage verlangt
mindestens einen wirksamen Eingang und keinen hemmenden.
Mehrere Zellen dürfen gleichzeitig feuern.

## Welche Folgen die Zellen vorhersagten

Nach vier und nach acht Vorführungen prüften wir jeweils alle
acht aufgezeichneten Folgen. Vier zeigen `ls`, vier zeigen
`pwd`. Für einen Treffer mussten sämtliche sechs Vorhersagen
einer Folge stimmen. Dazu gehören die Zeitpunkte, an denen das
Labor keine Taste mehr drückte. Die Prüfstarts werten nur das
erste Bild jedes der sechs eingefrorenen H211-Tests aus.

| Felder | Wirkung und zeitliche Zuordnung | Folgen nach 4 | Folgen nach 8 | Prüfstarts nach 4 | Prüfstarts nach 8 |
|---|---|---:|---:|---:|---:|
| Ortsfest | Zweistufig, nächstes Bild | 4/8 | 4/8 | 2/6 | 2/6 |
| Zusammengefasst | Zweistufig, nächstes Bild | 8/8 | 8/8 | 2/6 | 2/6 |
| Ortsfest | Nur Faktor 16, nächstes Bild | 0/8 | 0/8 | 2/6 | 2/6 |
| Zusammengefasst | Nur Faktor 16, nächstes Bild | 0/8 | 0/8 | 2/6 | 2/6 |
| Ortsfest | Zweistufig, gleiches Bild | 0/8 | 0/8 | 0/6 | 0/6 |
| Zusammengefasst | Zweistufig, gleiches Bild | 0/8 | 0/8 | 0/6 | 0/6 |

Die Tabelle gilt jeweils für den ungestörten Verlauf und den
Verlauf mit äußerer Rücktaste. Die Vorführungen wiederholen
dieselben beiden Befehle. Die acht Folgen sind daher kein Test
an acht verschiedenen Befehlen.

Bei ortsfesten Feldern kündigten die Zellen nach dem sichtbaren
`pw` gleichzeitig d und Enter an. Bei zusammengefassten Mustern
antwortete dort allein die Zelle für d. Erst nach `pwd` folgte
Enter. Die strenge Wirkungserkennung allein lieferte bei beiden
Befehlen kein Enter. Bei zeitgleicher Kopplung fehlte bereits
die erste Vorhersage.

Nach acht Vorführungen hatten die ortsfesten Eingänge bei
verzögerter zweistufiger Auslese 16 363 verschiedene Kennungen
und 96 083 bestätigte Kontakte. Bei der zusammengefassten
Variante waren es 24 078 Kennungen und 111 721 bestätigte
Kontakte. Der Vergleich ändert zugleich die Ortsbindung und
die Zahl der ausgewerteten Feldpositionen. Er trennt deren
Einflüsse nicht.

## Wo die Übertragung ausblieb

Bei beiden Show-Aufträgen sagte die verzögerte zweistufige
Variante den passenden Anfang voraus, einmal l und einmal p.
Bei Report und Print blieben alle vier Anfangsbilder ohne
Antwort. Diese Formulierungen kamen schon in früheren Prüfungen
vor. Das längere Abspielen derselben Beispiele änderte daran
nichts.

Für die Nachprüfung zählten wir für jede mögliche Antwort die
wirksamen Eingänge ohne zweimal bestätigten Kontakt. Diese
Lücke entspricht der Zahl der hemmenden Eingänge. Über die
48 Beispielbilder und die sechs Prüfstarts entfielen je Verlauf
und Lernstand 34 Vergleiche auf gewünschte und 1 532 auf übrige
Zellen. Wo Stille verlangt war, zählten alle 29 Zellen zur
zweiten Gruppe. An jedem Bild waren Eingänge wirksam.

| Felder | Größte Lücke einer gewünschten Antwort | Kleinste Lücke einer unerwünschten Antwort | Gemeinsam mögliche Toleranz |
|---|---:|---:|---|
| Ortsfest | 17 | 0 | keine |
| Zusammengefasst | 7 | 10 | 7, 8 oder 9 |

Diese Grenzen galten in beiden Verläufen nach vier und acht
Vorführungen. Bei ortsfesten Feldern hatten vor d sowohl d als
auch Enter eine Lücke von null. Keine gemeinsame Obergrenze
kann die beiden Antworten dort trennen.

**Die Toleranz von acht für [H217](H217.md) wurde nachträglich
an diesen Daten gewählt.** Damit gehören die sechs bisherigen
Aufträge zu den Entwicklungsdaten. Die Tabelle beschreibt
die Trennbarkeit der bekannten Bilder. Sie belegt keine
Übertragung auf neue Aufträge.

H217 prüft im Debian-Gast drei Bedingungen. In der Kontrolle
bleibt die Vorhersage von der Motorik getrennt. Die strenge
Variante leitet eine Vorhersage nur bei fehlender Hemmung
weiter. Die tolerante erlaubt bis zu acht hemmende Eingänge.
Beide aktiven Varianten verlangen mindestens einen
erregenden Kontakt. Für die Wertung müssen die eigenen
Tasten einschließlich Enter und die sichtbare Ausgabe stimmen.
Die beiden neuen Formulierungen mit geändertem Satzende
werden getrennt ausgewertet.

## Was Lean absichert

Bei einer nichtleeren Eingangsmenge, auf die zweimal dieselbe
Wirkung folgte, sagen die Zellen diese Wirkung erneut voraus.
Sie ist genau dann eindeutig, wenn für jede fremde Zelle
mindestens ein Eingang die nötigen zwei gemeinsamen Vorkommen
verfehlt. Einzelne Kontakte können ihre Bestätigungen in
verschiedenen Situationen sammeln. So kann selbst eine Antwort
auftreten, die beim vollständigen Bild nie beobachtet wurde.

Sind alle Eingänge eines Bildes bereits wirksam, bleibt jede
bisherige Antwort bei weiterer Anwendung dieser Lernregel
erhalten. Das gilt auch für eine Fehlantwort. Ein bisher
unbekannter Eingang kann dagegen später erstmals hemmend
wirken. Lean beweist außerdem die Bedingung für eine gemeinsame
Toleranz. Die konkreten Abstände stammen aus der Messung.

## Wiederholung

Ab `research/` mit den privaten H211-Aufnahmen der Übungen und
Prüfungen sowie den zugehörigen Zuständen. Für die Auswertung
einen neuen Dateipfad verwenden.

```sh
python -B -m unittest intrinsic.test_anticipate
python -B -m intrinsic.anticipate "$INTR/H211" "$INTR/setup-H216/results.json"
```

SHA-256 der Auswertung
`d4bf215ff0e3df757013dfd6ea921d71b653d2d4bae15c82712a763ca6803f0d`.
