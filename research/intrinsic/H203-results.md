# H203 · Was ändert die Bestätigung beim freien Tippen?

[Versuchsplan](H203.md) · [Lern- und Prüflauf](live_provisional.py) · [Nachlauf](provisional_audit.py) · [Kontakte](live_contacts.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/ce2ad91adb94d9336cce38429c7517d72727fa17/research/validation/CheckLiveProvisional.lean)

**Auch mit der vorläufigen Leitung gelang keiner der 24
Terminalaufträge. Die Regel änderte eine eigene Taste während
des Lernens und sieben der 24 späteren Prüfverläufe. Nach acht
Übungen blieben die lokalen Trefferzahlen bei 21 und 18 von 26.
Im zweiten Verlauf kam t hinzu und m ging verloren.**

## Der Schalter im laufenden Netz

In [H201](H201-results.md) waren die eigenen Tasten festgehalten.
Hier wirkte die Leitung beim Lernen und beim späteren Handeln auf
die Motorik. Wie in der [Kontrolle H199](H199-results.md) begann
jeder Verlauf am H131-Zustand nach vierzig Übungen bei Takt 20 528.
Das zusammenhängende Netz enthielt eine Million Kernzellen in acht
Regionen, insgesamt 1 012 375 Zellen und 52 044 805 Modellkontakte.
Die Topologie blieb fest. Die 29 × 1 024 lokalen Musterkontakte
speicherten zusätzlich ihren jeweiligen Schaltzustand.

Die Zelle las die Leitung vor der Aktualisierung. Bei der Kopie
einer eigenen Taste und freigegebenem Lernen änderte nur die
zugehörige Zelle ihre Mustergewichte. Hatte zuvor ein Kontakt
mindestens Gewicht zwei, behielt ein Kontakt bei neuem Gewicht
eins seinen vorigen Schaltzustand. Sonst leitete dort jedes
positive Gewicht sofort. Null blieb stumm, zwei bis vier leiteten.
Der Abzug von 128 bei eigener Kopie blieb in beiden Reihen aktiv.
Bestätigung bezeichnet hier eine lokale Wiederholung. Eine
Rückmeldung über die Richtigkeit der Handlung gab es nicht.

Im isolierten Debian 13 öffnete das Labor Aufgabe.txt und Terminal
vorab. Das außerhalb der VM laufende Netz erhielt gedämpfte Bilder
und eine Kopie der eigenen ausgeführten Taste. Kein Textkanal,
kein Chat, kein Zugriff auf den Gast über die Messauswertung.
Die Übungen umfassten jeweils sechs gesperrte Beobachtungen
einschließlich der externen Tastenvorführung, zehn freie Wahlen
und ein gesperrtes Schlussfenster. View sah die letzte Wirkung,
reset bereits die leere Zeile derselben Aufgabe. Eine Sperre
durch das Labor gilt nicht als aktives Warten.

## Tatsächliches Verhalten beim Lernen

| Messung über acht Übungen | view | reset |
|---|---:|---:|
| Eigene Tasten / Pausen | 66 / 14 | 68 / 12 |
| Vorläufige Aktualisierungen / mit Bestätigung | 40 / 27 | 42 / 27 |
| Verschiedene schon leitend benutzte Kontakte | 2 349 | 3 116 |
| Davon am Ende noch leitend | 2 348 | 2 744 |
| Leitend am Ende | 2 373 | 2 948 |
| Stumm trotz Gewicht eins am Ende | 8 | 136 |
| Übergänge zu leitend / stumm | 2 379 / 6 | 3 544 / 596 |
| Kernimpulse | 239 993 884 | 238 839 941 |
| Übertragungen zwischen Regionen | 414 579 030 | 412 579 149 |
| Motorimpulse | 5 542 | 5 658 |
| Rekurrente Gewichte erhöht / gesenkt | 292 417 479 / 277 750 675 | 290 267 254 / 275 454 399 |

Bei jedem Verlauf kam zu den eigenen Tasten eine noch aus H131
ausstehende Kopie von r hinzu. Ein Kontakt zählt als benutzt,
wenn sein Merkmal bei bereits leitendem Kontakt eintraf. Die
Übergangszahlen können denselben Kontakt mehrmals enthalten.

In view änderten sich gegenüber H199 einzelne Antriebe, alle eigenen
Tasten blieben gleich. Das Netz schickte `zyazgzhm`, `zbniuf `, eine
leere Zeile und `hlcoawpt` ab. In reset lauteten die abgeschickten
Zeilen `btczzlhm`, eine leere Zeile, `qlvou` und `qlvusyho`. Danach
wählte H203 ein m, H199 erneut Enter. Dies war die einzige andere
freie Entscheidung während des Lernens. [H204](H204.md) trennt
die ankommende Eigenkopie, die lokale Antwort und die Motorwahl.

## Der Unterschied zur festgehaltenen Lerngeschichte

| Verlauf nach Übungen | H199 tatsächlich | H203 tatsächlich | H199-Regel auf H203-Bildern und Tasten | H203 nur mit getauschtem Schlussbild |
|---|---:|---:|---:|---:|
| view 4 | 13 | 13 | 13 | 12 |
| view 8 | 21 | 21 | 21 | 19 |
| reset 4 | 15 | 15 | 15 | 17 |
| reset 8 | 18 | 18 | 17 | 22 |

Die Auswertung prüft für jeden der 26 H136-Bildwechsel ohne eigene
Kopie, ob genau die zugehörige lokale Zelle feuert. In der früheren
Nachrechnung auf der H199-Folge gewann H201 bei reset einen Treffer
von 18 auf 19. Mit der neuen eigenen Taste m fiel deren letzte
Kopie nun in das vorzeitig zurückgesetzte Schlussbild. Der dortige
Tausch gegen die echte Wirkung stellte die lokale Zuordnung für m
zusammen mit d, g und k wieder her. Die beiden rechten Spalten
halten die eigenen Aktionen fest. Sie beschreiben keine neuen
Gastversuche. Unter den Buchstaben beider Zielbefehle erkannten
die tatsächlichen H203-Endstände l, s, p und w. Beiden fehlte d.

## Die 24 Prüfungen ohne Unterricht

Jede Prüfung startete am zugehörigen vollständigen Zustand.
Nach einer Vorschau hatte das Netz 16 freie Entscheidungen.
Das Lernen war eingefroren. Für die beiden neuen Print-Fragen
nach acht Übungen blieb es je Verlauf bei 0/2. Schon die erste
eigene Taste verfehlte in allen 24 Prüfungen das Ziel. Es gab
21 Enter-Anschläge, fünf Pausen und keine passende Ausgabe.
E steht für Enter, B für Rücktaste, _ für Leerzeichen und -
für Pause. Alle 16 Fenster jeder Frage sind aufgeführt.

| Zustand | Frage | Inhalt | Ort | Erste unterschiedliche Wahl ab 1 |
|---|---|---|---|---:|
| view4 | Show | `gljiisisblBctvBt` | `gjjiisisbojvjwwb` | 2 |
| view4 | Report | `gjsiifisg-rvbv_d` | `gjciifisg-rvbv_d` | 3 |
| view4 | Print | `gjwiisisgljvj_mt` | `gjcizs_ogljvjmmt` | 3 |
| view8 | Show | `EnyEExjEwhuhBaBq` | `EvpEExjEwhuhzqBt` | 2 |
| view8 | Report | `nwppiy-ExtqEEuEE` | `xnppiyhlpfuxaaee` | 1 |
| view8 | Print | `Eyapjyjebdreaete` | `Eyapjyjyptrezete` | 8 |
| reset4 | Show | `gllih_z_gl_tt_dd` | `glwih_z_zo_tv__t` | 3 |
| reset4 | Report | `gllihf__gt_vo_dd` | `glcihf__gl_vo_dd` | 3 |
| reset4 | Print | `gllih-Edqjjoo_nt` | `gzlih-Ecqjjoowft` | 2 |
| reset8 | Show | `nnloiltddduxoddd` | `nnkzholdddddlddd` | 3 |
| reset8 | Report | `hnaniluldduxaddq` | `nnqziluddduxaddq` | 1 |
| reset8 | Print | `hjyzhEEkdduqoeaq` | `hqyzhEEkddqeobaq` | 2 |

Bis einschließlich der ersten unterschiedlichen Wahl pro Fragepaar
unterschieden sich die Sensorbilder ausschließlich in den 2 000
Pixeln des ausgetauschten Wortes. Die vorherigen Tastenkopien
waren gleich. Dass ein geändertes Bild die Wahl verändert, belegt
kein Verstehen des Wortes. Bei den freien Entscheidungen direkt
nach einer eigenen Taste wiederholte H203 diese 52 von 355 Mal,
die Kontrolle 46 von 355 Mal. Alle Prüfungen teilen einen einzigen
ursprünglichen Lernzustand.

## Verifikation und Reichweite

Der erste geänderte Schaltzustand im technischen Kontrolllauf trat
in reset bei Index 27 auf. Die Unterbrechung unmittelbar danach
lieferte bei Wiederaufnahme bis zum Ende der ersten 68 Fenster
dieselben Messungen und denselben vollständigen Zustand wie der
durchgehende Lauf. Die unabhängige Rechnung aus den Bildern und
der vollständige Nachlauf prüften 272 Lernfenster, 408 Prüffenster
und 28 Endzustände einschließlich der Schaltmasken. Die Kameraspur
enthält bei 10 Hz 1 678 und 2 220 Bilder. Davon wurden 255 und
222 Bilder gehalten. Sie zählen nicht als neue Netzbeobachtungen.

Lean zeigt, wie ein gespeicherter Schaltzustand bei gleicher
Gewichtsgeschichte in beiden Richtungen einen Impuls verändern
kann. Nur bei Gewicht eins wird ein weiteres Bit zur Beschreibung
der Leitung benötigt. Ein lokaler Impuls legt die Motorwahl nicht
allein fest. Die Reichweite für verschiedene Terminalausgaben
untersuchen [H205](H205.md) und [H206](H206.md).

Zum Nachlauf ab `research/` mit den privaten Aufnahmen und freien
Ausgabezielen dienen folgende Befehle.

```sh
python -B -m unittest intrinsic.test_live_contacts intrinsic.test_provisional_audit
python -B -m intrinsic.provisional_audit "$INTR/H203" train
python -B -m intrinsic.provisional_audit "$INTR/H203" tests
python -B -m intrinsic.live_contacts "$INTR/H203" "$INTR/check-H203/contacts.json"
```

SHA-256 der unabhängigen Kontaktprüfung
`43d4b215df67b3b2cbf81e99230fb4a6810b4845e6cbb6874ed435e88d31566b`.
