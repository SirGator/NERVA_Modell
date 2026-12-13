# H223 · Ein sichtbares Ergebnis blockiert die Fortsetzung

[Plan und Aufträge](H223.md) · [Einrichtung](follow_desk.py) · [Versuch](follow_study.py) · [Nachprüfung](follow_audit.py) · [Ergebniszeilen](follow_lines.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/22718773a1aeb8776f65512f454a33326e0347bf/research/validation/CheckFollowTask.lean)

**Alle 16 ersten Aufträge gelangen. Solange ihre Ausgabe
stehen blieb, gab das Netz für keinen der acht Folgeaufträge
eine Taste aus.** Nach einem äußeren Zurücksetzen des Gasts
gelangen drei von acht Doppelfolgen. Der Wechsel des Texts in
Aufgabe.txt allein reichte in dieser Anordnung nie aus.

## Zwei Aufträge pro Netzprozess

In der isolierten Debian-13-VM waren Aufgabe.txt und Terminal
bereits geöffnet. Vor jedem ersten Auftrag übernahm derselbe
eingefrorene Lernstand von [H220](H220-results.md) ab Takt
30 768. Das Labor richtete den Gast ein. Auf ein Vorschaufenster
mit gesperrter Tastatur folgten acht freie Wahlen. Dann änderte
das Labor per Tastatur den Text in Mousepad, speicherte ihn und
wechselte zurück zum Terminal. Die Kamera lief weiter. Über
diese Lücke hinweg blieb der Netzprozess mit seiner letzten
eigenen Tastenkopie erhalten. Er bekam keine Zwischenbilder,
Labortasten, Takte oder Kennzeichnung des Übergangs. Der
erste neue Blick war bereits die nächste freie Wahl.

Für jedes Textpaar wiederholten wir den Versuch ab dem gleichen
Lernstand. Bei der Wiederholung stellte das Labor vor der Änderung
des Texts den ursprünglichen Gast mit leerem Terminal wieder her.
Dieser Eingriff gehört nicht zu den Fähigkeiten von NERVA.
Die Sensorik sah das vollständige abgeschwächte Bildschirmbild
und die eigene Tastenkopie. Der externe Decoder konnte höchstens
eine Taste pro Fenster übertragen. Es gab keinen Chat, keinen
Erfolgseingang und keine Gewichtsänderung während der Prüfung.

## Ergebnisse der zweiten Hälfte

| 64 freie Fenster je Bedingung | Ausgabe bleibt | Gast zurückgesetzt |
|---|---:|---:|
| Passende erste freie Taste | 0/8 | 3/8 |
| Neue passende Eingabe und Ausgabe | 0/8 | 3/8 |
| Anderer bekannter Befehl ausgeführt | 0 | 2 |
| Tasten einschließlich Enter | 0 | 43 |
| Pausen | 64 | 21 |
| Fenster mit angeschlossener aktiver Hemmung | 64 | 21 |
| Erregende Relaisankünfte | 0 | 152 |
| Motorimpulse | 0 | 4 468 |
| Kernimpulse | 110 135 932 | 129 096 323 |

Aufträge 18, 19 und 21 gelangen nach dem äußeren Eingriff.
Bei 22 und 24 verlangte der Text eine Auflistung. Die Eingabe
`pwd` erzeugte stattdessen den Pfad. Die tatsächlich erzeugte
Ausgabe war jeweils korrekt für den eingegebenen Befehl. Bei
20, 23 und 25 entstanden `pjgihqgi`, `eugihigf` und `higiwogf`
ohne Enter. Keine dieser drei Folgen wurde ausgeführt. Es gab
keine Rücktaste und keinen Gleichstand im Ausleser.

Die Wertung verlangt die richtigen Einzeltasten, genau eine
Einsendung und eine zuvor freie, neue Ergebniszeile am Ort
unterhalb der Eingabe. Wir verglichen Eingabe, Echo, Ausgabe
und Folgeprompt mit den Referenzen aus H220. Alle fünf
Einsendungen änderten die Ausgabezeile für den tatsächlichen
Befehl wie erwartet, einmal um 3 989 Pixel und viermal um 529.
Bei vier Wiederholungsaufträgen wäre bereits die unveränderte
alte Zeile inhaltlich passend gewesen. Keine zählte als Erfolg.

## Was die Kontrolle eingrenzt

Die 144 Fenster bis einschließlich der letzten Wahl zum ersten
Auftrag reproduzierten jeweils die passenden H220-Beobachtungen.
Im ersten neuen Blick jedes Paares waren die Aufgabenpixel
gleich. Sämtliche Unterschiede lagen im Terminal. Nach `pwd`
waren es 1 898 und nach `ls` 5 169 Sensorpixel. Bei sichtbarem
Ergebnis änderten sich gegenüber dem vorigen Bild allein die
Aufgabenpixel. Trotz der 875 492 Ankünfte an den Motorzellen
blieben die Motorimpulse aus. [H224](H224-results.md) zerlegt
die Beiträge der alten Ausgabe vor der Motorik.

Alle drei Treffer betrafen Texte mit dem vertrauten Wort
„contents“ oder „location“. Unter vier anderen Formulierungen
gab es keinen Treffer. Die acht Fälle beruhen auf nur zwei
ersten Aufträgen und einer einzigen Lerngeschichte. Lean zeigt
für die vorgesehene Reihenfolge, dass das frühere Ziel allein
höchstens vier richtige Folgen erklärt. Ein zusätzlicher
Hinweis auf „again“ würde hier schon für acht genügen, weil
genau die Wiederholungen dieses Wort tragen. Auch eine perfekte
Folge wäre daher kein ausreichender Beleg für Satzverständnis.

## Wäre eine Taste möglich gewesen?

Der [zusätzliche Nachlauf](follow_inhibition.py) verwendete für
jeden der 16 ersten Folgeschritte das tatsächliche Sensorbild und
die passende Kopie. Wir starteten jeweils zweimal am geprüften
Endzustand des ersten Auftrags bei Takt 31 056. Der reguläre
Nachlauf reproduzierte alle 16 Antworten. Beim zweiten Start
war allein der zusätzliche hemmende Strom abgetrennt.

Bei sichtbarem Ergebnis entstanden dadurch 2 266 Motorimpulse
und acht eindeutige Wahlen in der Reihenfolge e, p, h, h, o, e,
e, e. Nur das p bei 19 passte zum neuen Auftrag. Nach äußerem
Zurücksetzen war der Strom ohnehin inaktiv. Die beiden Nachläufe
stimmten bei allen acht Wahlen und 3 265 Motorimpulsen überein.
Die Hemmung verhinderte also tatsächlich verfügbare Tasten,
darunter sieben falsche. Damit ist weder eine zweckmäßige
Warteentscheidung noch eine gelöste Folgeaufgabe belegt. Keine
dieser nachgerechneten Tasten wurde an die VM gesendet.

## Technische Kontrolle und Wiederholung

Alle 272 Fenster und 16 Endzustände wurden aus den Aufnahmen
reproduziert. Die höchsten gemessenen Prozessspeicher lagen
bei 106 717 184 Bytes in der Erfassung und 420 339 712 Bytes im
Nachlauf. Die ursprüngliche Kamera lief am Stück für 241,5 s
mit 2 415 Bildern einschließlich 159 Wiederholungen. In 1 132
Kamerabildern während der Aufgaben trat bei 17 Pixelmessungen
der Textzeile ein Kompressionsfehler über 24 Helligkeitsstufen
auf, maximal 32. Die strengere erste Prüfung scheiterte.
Bei der unabhängigen Zuordnung unter 26 Textzeilen übertraf
der Abstand zur nächsten Alternative das Doppelte des jeweiligen
Maximalfehlers um mindestens 109 Stufen. Die verlustfreien
Eingaben enthielten in allen 272 Fällen die exakte Aufgabenzeile.
Nur in der vorangehenden Kalibrierung gab es beim letzten
Text zusätzlich eine Änderung an 202 Pixeln der oberen Leiste.

Ab `research/` mit den privaten H217-, H220- und H223-Archiven
in einer auf 8 GiB begrenzten Prozessgruppe ohne Swap.

```sh
python -B -m unittest intrinsic.test_follow_study intrinsic.test_follow_lines intrinsic.test_follow_inhibition
python -B -m intrinsic.follow_audit "$INTR/H223"
python -B -m intrinsic.follow_inhibition "$INTR/H223" "$INTR/setup-H223/inhibition.json"
```

SHA-256 des Prüfberichts
`0d20afbe3b568b3f7f1722ee4a2c6e0fd58296bb993339a7dfe305f11ff368ec`.
Für die Zusatzprüfung einen freien Ausgabepfad im separaten
Versuchsarchiv verwenden. Maximaler Prozessspeicher 256 741 376
Bytes. SHA-256 der Zusatzprüfung
`44c29ef21cd60f7bdc492506b6017e9d96b7f3a20b3c1dbde9077ba515ad13a8`.
