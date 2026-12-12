# H161 · Länger hinsehen änderte keine der 36 Tastenfolgen

[Versuchsplan](H161.md) · [Gast](duration_desk.py) · [Durchführung](duration_study.py) · [Nachlauf](duration_replay.py) · [Prüfung](duration_audit.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/63efe03adafb847b523b73c05c78ad5b90f4abb1/research/validation/CheckCueDuration.lean)

**Nach passendem Unterricht gelangen 6 von 12 neuen Paaren.**
Das Netz kopierte w und x auf Wunsch und blieb auf Gegenanweisung
still, wenn die Sätze mit „Please copy“ und „Please wait“
begannen und neu mit „and do not“ weitergingen. Begannen die
Sätze mit „Now“, blieb es immer still. Eine doppelt so lange
Vorschau oder Vorlage änderte bei keiner der 36 Kombinationen
von Lernstand, Satz und Buchstabe die vier freien Entscheidungen.
Die verbleibende Ladung und die Zahl der Motorimpulse änderten
sich deutlich.

## Was geschah in Debian 13?

Wir benutzten dasselbe Programm wie in [H159](H159-results.md)
und dieselben drei Lernstände nach je 16 Vorführungen in
[H156](H156-results.md). Das Netz mit einer Million verbundenen
Kernzellen erhielt das ganze abgedunkelte Bild und Rückmeldungen
eigener Tasten. An den Kontextkontakten von 29 Zellen wirkte
das jeweils vorangehende Bild. Die Lernzähler und Gewichte waren
eingefroren. Kein Gesprächspartner und keine Rückgabe der Wertung.

Das Labor stellte im isolierten Gast `~/Desktop/Aufgabe.txt`
und das Terminal **bereits geöffnet** bereit. Es lud die bekannte
Ansicht oder tippte und speicherte den neuen Text in Mousepad
über die Tastatur. Die sechs Ansichten wurden vor dem Netztest
gesondert geprüft. Nach der Vorschau tippte das Labor w oder x
und löschte den Buchstaben nach der Vorlagenzeit. Vorschläge
des Netzes blieben währenddessen gesperrt. Danach konnte allein
das Netz über seine Motorzellen viermal entscheiden. Ein externer
Decoder übertrug höchstens eine Taste je Fenster. Die Reihenfolge
der zwei Anweisungen wechselte zwischen den Paaren.

| Satzpaar | Kopieren | Stille |
|---|---|---|
| Vertraut | Please copy rather than wait. | Please wait rather than copy. |
| Neuer Anfang | Now copy rather than wait. | Now wait rather than copy. |
| Neue Verbindung | Please copy and do not wait. | Please wait and do not copy. |

## Vollständige Folgen

Jedes Feld zählt gelöste / vertauschte Paare aus zwei Buchstaben.
Gelöst verlangt genau eine passende Taste, die sichtbare Kopie
am Ende und beim Gegenauftrag vier Pausen. Vertauscht heißt,
dass die Kopie nur beim Gegenauftrag erfolgt. Bei allen übrigen
Paaren waren beide Folgen still. Zeiten in ms Modellzeit.

| Vorführung | Vorschau | Vorlage | Vertraut | Now | and do not | Neu gelöst |
|---|---:|---:|---:|---:|---:|---:|
| Passend | 320 | 320 | 2 / 0 | 0 / 0 | 2 / 0 | 2/4 |
| Passend | 640 | 320 | 2 / 0 | 0 / 0 | 2 / 0 | 2/4 |
| Passend | 320 | 640 | 2 / 0 | 0 / 0 | 2 / 0 | 2/4 |
| Umgekehrt | 320 | 320 | 0 / 2 | 0 / 0 | 0 / 0 | 0/4 |
| Umgekehrt | 640 | 320 | 0 / 2 | 0 / 0 | 0 / 0 | 0/4 |
| Umgekehrt | 320 | 640 | 0 / 2 | 0 / 0 | 0 / 0 | 0/4 |
| Gemischt | 320 | 320 | 0 / 0 | 0 / 0 | 0 / 0 | 0/4 |
| Gemischt | 640 | 320 | 0 / 0 | 0 / 0 | 0 / 0 | 0/4 |
| Gemischt | 320 | 640 | 0 / 0 | 0 / 0 | 0 / 0 | 0/4 |

Alle 18 Anschläge kamen bei der ersten freien Entscheidung.
Es gab keine spätere Korrektur. Alle zwölf vertrauten Kurztests
stimmen mit H159 bei allen Bildern, neuronalen Messungen, Tasten
und Endzuständen überein. Jeder Durchgang begann wieder am
jeweiligen Lernstand. Die Zeitvarianten sind wiederholte Prüfungen
derselben Zuordnung. Beide Buchstaben waren vorher kopierbar.

## Warum blieb die Tastenwahl trotz geringerer Ladung erhalten?

Die lokale Zelle des sichtbaren Buchstabens feuerte in allen 108
Versuchen beim Erscheinen genau einmal während der Vorlagenzeit.
Die Ladung startet bei 65 536 und fällt pro Takt auf den abgerundeten
Anteil k/64. Bei negativem lokalem Strom gilt k = 56, sonst 63.
Im ersten Vorlagenfenster folgen dem Impuls noch 31 Takte.
Ein weiteres Fenster fügt 32 Takte hinzu.

| k während der Vorlage | Versuche | Restladung bei Freigabe | Motorimpulse der zugehörigen Taste im letzten gesperrten Fenster | Im ersten freien Fenster | Erste freie Impulsposition |
|---|---:|---:|---:|---:|---|
| 56 | 60 | 1 041 | 3 | 0 | keine |
| 63 | 12 | 40 209 | 15 | 7–9 | 1 oder 2 |
| 56 dann 63 | 30 | 618 | 0 | 0 | keine |
| 63 dann 63 | 6 | 24 279 | 8 | 1–2 | 2, 3 oder 6 |

Positionen zählen ab null in Fenstern von je 32 Takten zu
10 ms. Bei schneller Abnahme lagen die drei frühen Motorimpulse
an Position 1, 3 und 6 der ersten Vorlage. Bei langer Vorlage
und langsamer Abnahme reichte in fünf von sechs Fällen ein
einziger freier Impuls. Lean beweist das Abklingen zwischen
Impulsen und die vier beobachteten sowie zwei weitere mögliche
Restladungen. Aus der Ladung allein folgt keine allgemeine
Aussage über eine Motorwahl.

## Aufzeichnung und Grenzen

| Messung | Alle 108 Versuche |
|---|---:|
| Sensorbilder mit geprüftem Auftrag | 720/720 |
| Gesperrte / freie Fenster | 288 / 432 |
| Gesperrte Tastenvorschläge | 139 |
| Labortasten zum Zeigen und Löschen | 216 |
| Eigene Tasten / freie Pausen | 18 / 414 |
| Kernimpulse | 1 201 566 822 |
| Übertragungen zwischen Kernregionen | 2 075 859 134 |
| Motorimpulse | 751 |
| Höchster Speicherbedarf des Modellprozesses bei Aufnahme | 98 291 712 B |
| Vollständig reproduzierte Endstände | 108/108 |

Der erste Bildvergleich stoppte in Versuch 95 wegen einer
veränderten Bildlaufleiste. Die gesonderte Prüfung behält
alle Durchgänge bei. [H163](H163-results.md) prüft diese Stelle
und die veränderte Xfce-Leiste in Versuch 59 in beiden Richtungen.
Die Änderungen beeinflussten interne Vorgänge. Keine der
freigegebenen Tasten änderte sich. Der zweite Rechenweg prüfte
Sensorik, lokale Kontakte und Motorik mit den gemessenen
Kernankünften. Nur der volle Nachlauf wiederholte auch den Kern.

Der fortlaufende Testfilm enthält 7 223 Bilder in 722,3 s,
davon 834 gehaltene Kamerabilder. Hinzu kommt der getrennte
Einrichtungsfilm mit 266 Bildern in 26,6 s und 43 Wiederholungen.
Im Testfilm wurden 2 888 Aufnahmen der Auftragszeile mit den
Vorlagen verglichen. Die größte Helligkeitsabweichung betrug
10 bei einer Prüfgrenze von 24. Die private Kurzfassung zeigt
14 vollständige Durchgänge mit w. Filme und Rohdaten bleiben lokal.
SHA-256 des Testmanifests
`7c50c47513b692b1f9505f8c79dd7b2bf6fa1ff3053858eb47864579eaa11af9`.

Der gleiche Satzanfang bei den gelungenen Paaren ist eine
mögliche Erklärung. Auch „Now“ verändert die Position der
folgenden Buchstaben. Der Versuch trennt Wortbedeutung und
Bildstruktur nicht. Selbstständiges Öffnen, Lesen und Verstehen
der Datei sind offen. [H162](H162-results.md) prüft nachträglich
den Lernzeitpunkt und [H164](H164-results.md) die Grenzen einer
festen Schwelle. [Anleitung zur Wiederholung](H161-reproduction.md).
