# H196 · Welche Kontakte trugen zur Pause bei?

[Rechnung](wait_contacts.py) · [Tests](test_wait_contacts.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/1c5386b683962a5783cf7c03527a35aa988c2f42/research/validation/CheckWaitTrace.lean) · [Eingriffe H187](H187-results.md) · [Motorgrenzen H194](H194-results.md)

**Bei 49 der 69 ersten Pausen hätte ein früheres, langsameres
Abklingen eine Taste zugelassen.** Davon waren 36 Pausen verlangt.
Die übrigen 13 verhinderten eine geforderte Kopie. Wir konnten
die beteiligten lokalen Kontakte noch vor der ersten freien Wahl
eingrenzen. Eine Spur an diesen Kontakten wäre auch bei einem
Fehler entstanden.

## Rückblick auf 124 Prüfungen

Wir kombinierten die Motorprüfungen aus H187 und H194 mit den
gespeicherten Kontextzählern und den tatsächlichen Sensorbildern.
Der erste freie Zeitpunkt ist in jeder Prüfung der Moment, an dem
das Netz zum ersten Mal selbst eine Taste senden darf. Die Reihen
teilen Unterricht, Zustände und teilweise auch Aufgaben. Die
Summen beschreiben die Aufnahmen und sind keine Schätzung einer
Erfolgswahrscheinlichkeit für unbekannte Aufgaben.

| Aufnahme | Erste Wahlen | Davon Pausen | Frühe Markierung | Pause wird Taste | Davon Warten verlangt | Davon Kopie verlangt |
|---|---:|---:|---:|---:|---:|---:|
| [H183](H183-results.md) | 32 | 19 | 19 | 19 | 12 | 7 |
| [H186](H186-results.md) | 48 | 28 | 28 | 28 | 22 | 6 |
| [H192](H192-results.md) | 44 | 22 | 4 | 2 | 2 | 0 |

Die 49 wirksamen Markierungen lagen genau ein Fenster vor der
Freigabe. Im freien Fenster selbst gab es keine neue Markierung.
Für die übrigen 20 ersten Pausen aus H192 war nach H194 selbst
bei beliebigen Kombinationen der beiden Raten keine Taste erreichbar.
Das ist eine Grenze dieser Motorik bei den gemessenen Eingängen.
Sie beweist weder eine allgemeine Handlungsunfähigkeit noch eine
bewusste Warteentscheidung.

## Wo eine lokale Spur ansetzen könnte

Für jeden der 4096 Eingänge j einer Bahn i berechneten wir den
tatsächlichen Beitrag zum Kontextstrom aus dem vorherigen Bildwert
x und den gespeicherten Zählern. Es gilt

    C = n Σ(xz) − Σx Σz
    t = C · sign(n x − Σx)
    I = Σ t

Die lokale Änderungszelle muss feuern und der Strom I ihrer Bahn
negativ sein. In diesem Fall markieren wir die Beiträge mit t < 0.
Die Regel kennt weder Aufgabe, spätere Taste, richtige Antwort noch
Freigabezeit. Die Markierung ist ein Auswertungsvorschlag für eine
mögliche Lernspur. Sie war kein während der Aufnahme gespeicherter
synaptischer Zustand. Das negative Vorzeichen stammt aus der lokalen
Berechnung und bedeutet schnelles Abklingen. Es ist keine Bestrafung.

Im Nachlauf blendeten wir Beiträge rechnerisch aus. Sobald die Summe
mindestens null erreicht, gilt die langsame Rate. Das Modell nutzt
für diesen Schritt ausschließlich das Vorzeichen. Deswegen können
wir die verifizierten Motorverläufe aus H187 und H194 bei entsprechend
geändertem Vorzeichen direkt verwenden. Die Rechnung endet bei der
ersten freien Wahl. Weder ein neuer Gewichtsstand noch eine neue
Taste gelangten in die VM.

| Aufnahme | Markierte Kontakte je Ereignis | Kleinstmögliche Anzahl für den Ratenwechsel |
|---|---:|---:|
| H183 | 853–1240 | 2–75 |
| H186 | 808–874 | 2–52 |
| H192 | 857 | 47 |

Kein einzelner Kontakt genügte. Die kleinste Anzahl ist eine
mathematische Grenze. Wir sortierten nur zur nachträglichen Prüfung
nach Betrag. Bei allen 51 Ereignissen reichte die gleiche Anzahl
der schwächsten Beiträge nicht aus. Lean beweist die Grenze auch
bei Gleichständen. Die Summe der k größten markierten Beträge muss
mindestens −I erreichen und die der k−1 größten muss darunterliegen.
Die spätere Motorentscheidung ist ein getrennt gemessener Befund.

## Gleicher Anfang, verschiedene Folgen

In H192 gab es zwei weitere Markierungen. Sie lagen drei Fenster vor
der Freigabe und änderten die erste freie Taste nicht. Der Vollfilm
zählt die Prüfungen ab eins.

| Prüfung | Warteauftrag in C | Tatsächlich | Nach dem Ausblenden der 47 stärksten negativen Beiträge |
|---|---|---|---|
| 14 | p | Pause | p |
| 38 | pz | z | z |
| 17 | z | Pause | z |
| 41 | zp | p | p |

Innerhalb jedes Vergleichs stimmten Startzustand, die ersten zwei
Bildpaare aus Original und Sensor, eigene Rückmeldungen und alle
Netzmessungen außer Rechenzeit überein. Das Labor tippte anschließend
entweder die Rücktaste oder einen weiteren Buchstaben. Der Strom
betrug in allen vier Fällen −456300. Nach Ausblenden von 46 Beiträgen
blieben −5148, bei 47 waren es +1980. Mit den 47 schwächsten blieben
−451440. Die Ratenänderung der ersten Bahn genügte bei zwei Zeichen
nicht, um die spätere Wahl der zweiten Bahn zu verhindern.

Damit lassen sich drei Fragen getrennt stellen. Welche Kontakte
waren beteiligt? Hätte eine andere Rate die erste Wahl geändert?
War diese Wahl für die Aufgabe richtig? Die erste Antwort allein
reicht für die beiden anderen nicht aus. Insbesondere wäre es
irreführend, jede solche Markierung nachträglich als richtiges
Warten zu festigen. Die [positive Regel](H195-results.md) erhält
weiterhin keine künstliche Tastenkopie für Stille.

## Nachrechnung

Die archivierten Motorprüfungen werden vor der Auswertung über
ihre SHA-256-Werte geprüft. Die Ausgabedatei muss neu sein.

```bash
python -B -m unittest intrinsic.test_wait_contacts
python -B -m intrinsic.wait_contacts "$INTR" "$INTR/setup-H196/contacts.json"
```

SHA-256 von `contacts.json`
`78f844858669b0e77f6373691da4a9e44e87d2c6f2524df865d1534ae3f1bda1`.
