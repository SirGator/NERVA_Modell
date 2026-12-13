# Ändert die Schrift der Antwort die nächste Tastenwahl?

Diese Offline-Kontrolle ergänzt den [Unterrichtsversuch](../observatory/PACED.md)
und die [Terminalversuche von Echo](#einzelne-rückmeldungen-in-echo-e8).
Sie prüft die erste mögliche Reaktion auf jede sichtbar gewordene Antwort.
Alle Vergleiche beginnen mit derselben Vorgeschichte wie die jeweilige
Originalentscheidung, einschließlich der letzten ausgeführten Taste.

Ergänzende Untersuchungen betreffen die [Wirkung des Cursors im Dateitest](GLYPH.md),
die [ersten Bilder bei zwei Schriftgrößen](EXPOSURE.md) und
[frühe Sensorimpulse in Echo](REFRACTORY.md).

## Verfahren für den Chat

1. Die [Zeitprüfung](../observatory/teaching_audit.py) ordnet die neuronalen
   Anschläge den Beiträgen zu. Die [Bildprüfung](../observatory/reply_pixels.py)
   sucht die erste sichtbare Antwort. Ohne eindeutige Bildmarke bleibt der
   Beitrag im Bericht und zählt als fehlend. Die Bestätigung im Gast und der
   100-ms-Abstand sind für die Bildwahl unerheblich.
2. Der archivierte Beobachter spielt die vollständige zweite Sitzung ab dem
   gemeinsamen Zustand nach. Vor jedem markierten Bild speichert er einen
   temporären Zwischenstand. Pro Fenster müssen Tasten, Motorzahlen,
   Modellzeit, regionale Aktivität und die Messwerte für Aktionskopien und
   Rückkopplung mit dem Journal übereinstimmen. Am Ende muss der SHA-256-Wert
   des Modellzustands dem der Originalaufnahme entsprechen.
3. Zwei zusätzliche Läufe starten jeweils unmittelbar vor dem markierten Bild.
   In `blank` erhält die Schriftfläche der jüngsten Antwort ihre Hintergrundfarbe.
   In `mirror` werden die Spalten derselben Fläche in umgekehrter Reihenfolge
   eingelesen. Das erhält pro Zeile die Häufigkeit jeder Farbe. Beide Varianten
   verwenden den vollständigen Bildschirm. Der Bildausschnitt muss mit der
   Prüfsumme der erkannten Antwortfläche übereinstimmen und freie Ränder haben.
   Absender, ältere Beiträge, Entwurf und Rest des Desktops bleiben gleich.
4. Nur der erste Eingang weicht ab. Danach werden unveränderte Bilder und
   Aktionskopien verwendet, solange die Tastenwahl übereinstimmt. Bei der ersten
   anderen Wahl endet der Zweig sofort, spätestens mit der vierten Taste des
   nächsten Beitrags oder dem Ende des Dialogteils. Bei B liegt diese Grenze
   nach Fenster 48. Die Originalkontrolle läuft auch bei B über alle 96 Fenster.

## Ausführen

Aus `NERVA_Modell/research` mit NumPy, Pillow und den lokalen Aufnahmen.
`D` bezeichnet das Verzeichnis mit den Sitzungen und `symbols/observe-rate`.
Die Manifeste enthalten absolute Pfade zum gemeinsamen Elternlauf.
Das Programm prüft die Binärdatei gegen die gespeicherte Prüfsumme.
Es benötigt weder eine laufende VM noch einen Sprachdienst.

```bash
python3 -B -m unittest reply_effect.test_replay
export NERVA_OBSERVER_BINARY="$D/symbols/observe-rate"
umask 077
out=$(mktemp -d "$D/Antwortwirkung-XXXXXXXX")
python3 -B -m reply_effect "$D"/pace{I,K,X,D,B}71 --jobs 2 > "$out/report.json"
```

Die Reihenfolge der fünf Verzeichnisse ist fest. I steht für Dialog, K für
Mengenkorrektur, X für anfänglich falsche Gleichheitsurteile, D für feste
Beispiele und B für Beispiele mit anschließender Korrektur und freier Übung.

## Bericht lesen

In `arms` steht je Lauf eine Liste `events` sowie eine `summary`. Für X sind
die **auslösenden Antworten** 1 bis 8 und ab 9 zusätzlich getrennt.
Eine Entscheidung nach Antwort 8 kann zum neunten eigenen Beitrag gehören.
Die neunte Antwort des Partners liegt zu diesem Zeitpunkt noch nicht vor.

| Feld | Gezählt wird pro sichtbarer Antwort und Eingriff |
|---|---|
| `choice` | Andere Wahl zwischen A, D und Stille im ersten Fenster |
| `motor` | Geändertes Paar der Motorimpulszahlen im ersten Fenster |
| `sensory` | Geänderte Gesamtzahl der Sensorimpulse im ersten Fenster |
| `core` | Geänderte Impulszahl in mindestens einem der acht Kernbereiche im ersten Fenster |
| `through_next_post` | Andere Wahl bis zur Abbruchgrenze, einschließlich der sofortigen Wechsel |

`journal_index`, `first_motor` und `first_choice` zählen Fenster ab null.
`stop_exclusive` ist der erste ausgeschlossene Index. `display_window`
zählt ab eins. `frame_t` bezeichnet die monotone Aufnahmezeit in
Host-Mikrosekunden. `fallback` kennzeichnet Ersatzantworten.

Für abweichende Entscheidungen enthalten `original` und `alternative`
die Impulszahlen und den Zeitpunkt des ersten Impulses je Kanal in der
Reihenfolge A, D. `first_us` ist der Abstand zum Fensterbeginn in
simulierten Mikrosekunden. Die [Zeitprüfung](motor.py) rekonstruiert
die Entscheidung aus den Motorereignissen. Ein Impuls erreicht mit einer
Mikrosekunde Verzögerung den [Decoder](../../nerva-qemu/src/motor_decoder.rs).
Bei Gleichstand mit positiven Anzahlen gewinnt der frühere erste Impuls.
Bei gleichen ersten Zeiten oder zwei leeren Kanälen bleibt die Ausgabe still.

Der Vergleich misst die Wirkung eines einzelnen optischen Eingriffs in
aufgezeichneten Zuständen. Eine veränderte Taste belegt kein Textverständnis.
Bei unveränderter Taste können sich Impulszeiten, Gewichte oder spätere
Reaktionen trotzdem unterscheiden. Die Beiträge teilen sich einen Lernverlauf.

## Messung am 12. Dezember 2026

Jede der fünf Fortsetzungen beginnt beim selben Zustand nach dem ersten
Dialog mit Startwert 71. Von den 108 Antworten in den Fortsetzungen blieb
jeweils die letzte ohne Bildnachweis. Es gab keine Ersatzantworten. Die
480 unveränderten Entscheidungen und fünf Endzustände wurden in zwei
getrennten Nachläufen reproduziert.

| Gruppe | Sichtbar | Sofort ohne Schrift | Sofort gespiegelt | Bis zum nächsten Beitrag ohne Schrift | Bis zum nächsten Beitrag gespiegelt |
|---|---:|---:|---:|---:|---:|
| I | 23/24 | 0 | 0 | 5 | 5 |
| K | 23/24 | 0 | 0 | 2 | 4 |
| X | 23/24 | 0 | 0 | 2 | 1 |
| D | 23/24 | 1 | 0 | 4 | 4 |
| B | 11/12 | 0 | 0 | 5 | 3 |
| **Gesamt** | **103/108** | **1** | **0** | **18** | **17** |

Die letzten vier Spalten zählen geänderte Tastenentscheidungen. Die
Beobachtungsdauer betrug in 6 Fällen zwei Fenster, in 93 Fällen drei
und in 4 Fällen vier Fenster. Bei den acht anfänglich falschen Antworten
in X wechselte die Wahl nach Spiegelung einmal verzögert und nach
Ausblenden nie. Ein Einfluss des Wahrheitsgehalts ist damit offen.

**Einziger sofortiger Wechsel.** Im Zweig D bei Antwort 5, Fenster 22,
erhielten A und D je vier Impulse. Der erste A-Impuls kam in beiden
Fällen nach 6.282 µs. Mit Schrift traf D nach 6.169 µs ein, ohne Schrift
nach 6.292 µs. Dadurch wechselte die Ausgabe von D zu A. Die zusätzliche
Zeitprüfung ergab bei 13 der 18 Wechsel nach Ausblenden und 8 der 17
nach Spiegelung identische Impulszahlen in beiden verglichenen Läufen.
Die Reihenfolge der ersten Impulse entschied in diesen Fällen.

Im ersten Fenster veränderte sich die Impulszahl in mindestens einem
Kernbereich beim Ausblenden 103-mal, beim Spiegeln 101-mal. Diese
Aktivitätsunterschiede schlugen sich nur selten unmittelbar in der
Tastenwahl nieder. Die ähnlichen Häufigkeiten späterer Wechsel belegen
keine Gleichwertigkeit beider Eingriffe.

## Einzelne Rückmeldungen in Echo E8

Im [Terminalversuch](../echo/E8.md) erscheinen Erklärung, neuer Reiz
und mögliche Vorführung als getrennte Eingaben vor der Entscheidung.
Die [Bildprüfung](../echo/lesson_audit.py) verifiziert die Zeichen und
den übrigen Bildschirm anhand der aufgezeichneten RGB-Werte.
Der [Nachlauf](terminal.py) übernimmt pro Rückmeldung den Zustand
unmittelbar davor. Der erste Vergleich lässt die gesamte Erklärung
einschließlich der Cursorbewegung entfallen (`blank`). Zwei weitere
Vergleiche erhalten die Position des Cursors. Bei `erase` werden die
Zeichenfelder leer, bei `mirror` werden die belegten Spalten jeder
Textzeile horizontal gespiegelt. Die übrigen Eingaben bleiben identisch.
Jede Variante erhält als sichtbare Folge das kalibrierte Bild der von ihr
selbst gewählten Taste oder das Leerbild bei Stille.

Für die nächste Entscheidung zählt wieder der unveränderte Lernverlauf.
Das unterscheidet diese Messung vom [fortlaufenden Nachlauf ohne
Erklärungen](../echo/lesson_score.py). Beide Verfahren prüfen verschiedene
Fragen. `drive` erfasst hier eine Änderung im Paar der analogen Motorwerte,
`choice` eine abweichende Wahl zwischen A, D und Stille.

Aus `NERVA_Modell/research` verweist `E` auf das lokale Archiv
`Messungen/Symbolerwerb/08`. Die Unterverzeichnisse in `long` verwenden
dieselben Namen. Deshalb enthalten die Berichte auch `mislead` für die
Anzahl anfänglicher Falschbeispiele und `seed` für den Startwert.

```bash
python3 -B -m unittest reply_effect.test_terminal
umask 077
out=$(mktemp -d "$E/Antwortwirkung-XXXXXXXX")
python3 -B -m reply_effect.terminal --binary "$E/echo" \
  "$E"/781{1-normal,3-reverse} "$E"/long/781{1-normal,3-reverse} > "$out/report.json"
```

`reply_to` bezeichnet den Index der beantworteten Handlung.
`journal_index` gehört zur nächsten Entscheidung, deren Eingabe `after`
die Antwort zeigt. `frame_t` stammt aus `input_end`. Es gibt hier
keine Bestätigung durch die Gastanwendung. `cursor_choice` vergleicht
die beiden gewählten Tasten direkt zwischen `blank` und `erase`.
Eine ausbleibende Taste zählt dabei als eigene Wahl. Die Tastaturbelegung und der
Startwert wechseln gemeinsam. Ihr jeweiliger Einfluss ist damit offen.

### Ergebnis in den vier Terminalaufnahmen

Pro Lauf wurden 36 einzelne Rückmeldungen geprüft. Davon stammen elf aus
C (Regeln der Umgebung), elf aus I (interaktiver Partner), sieben aus M
(gemischter Unterricht) und sieben aus X (vertauschte Auskunft).
In keiner der insgesamt 768 Entscheidungen der Blindproben lag eine
Rückmeldung vor. Die Spalten zeigen Änderungen gegenüber der jeweils
aufgezeichneten Wahl.

| Falschbeispiele zu Beginn | Startwert und Belegung | Leerbild | Schrift entfernt, Cursor erhalten | Schrift gespiegelt |
|---|---|---:|---:|---:|
| 4 | 7811 normal | 3/36 | 3/36 | 0/36 |
| 4 | 7813 umgekehrt | 2/36 | 1/36 | 0/36 |
| 12 | 7811 normal | 0/36 | 0/36 | 0/36 |
| 12 | 7813 umgekehrt | 0/36 | 2/36 | 0/36 |
| **Gesamt** | | **5/144** | **6/144** | **0/144** |

Vier Wechsel traten bei beiden Arten des Entfernens auf. In einem
weiteren Fall änderte nur das Leerbild die Wahl. In zwei Fällen der
längeren Reihe änderte sie sich ausschließlich beim Entfernen der
Schrift mit erhaltenem Cursor. Damit beeinflusste die Cursorposition
bei fehlender Schrift in drei Fällen die Entscheidung. Alle drei
Unterschiede betreffen Startwert 7813. Beim Wechsel vom Leerbild zu
leeren Zeichenfeldern mit erhaltenem Cursor änderte sich in der kurzen
Reihe die Wahl bei Journalindex 200 von D zu A. In der langen Reihe
wechselte sie an den Indizes 205 und 345 von A zu D.

Jeder der drei Eingriffe änderte in allen 144 Fällen mindestens einen
analogen Motorwert. Bei gespiegelter Schrift blieb die Wahl stets
gleich. Die Resultate beschreiben die Wirkung einzelner Eingaben. Sie
erlauben keine Aussage darüber, ob das Netz die Erklärung verstand.
Chat und Terminal haben verschiedene Netze, Eingaben und Entscheidungsregeln.
Ihre Fallzahlen werden getrennt ausgewertet.
