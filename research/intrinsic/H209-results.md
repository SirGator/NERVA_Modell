# H209 · Wenn die eigene Taste vor dem nächsten Bild verschwindet

[Plan](H209.md) · [Gastversuch](interference_study.py) · [Nachlauf](interference_audit.py) · [Kontakte](interference_contacts.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/6fee9a7531adeae2312a5205326813d8f1686be9/research/validation/CheckSensoryInterference.lean)

**Ohne Störung erkannte das Netz am Ende alle 26 geprüften
Buchstabenmuster. Mit äußeren Rücktasten waren es 21.
Bei zwölf rückgängig gemachten Eingaben hatte die lokale
Zuordnung unmittelbar zuvor funktioniert. Viermal ging
sie beim nächsten Bild verloren. Keiner der 24 unabhängigen
Terminalaufträge gelang.**

## Ein Beispiel aus dem durchgehenden Film

Bei 01:47,6 drückte das Labor die Rücktaste. NERVA hatte gerade
ein l getippt. Das l war für die Kamera sichtbar. Als das Netz
um 01:48,1 seine nächste Messung abschloss, sah es wieder exakt
das frühere Bild. Die Rückmeldung der eigenen Taste war angekommen.
Die äußere Taste erzeugte keine Kopie. Alle 78 bisherigen
Kontakte der l-Zelle stellten die Leitung ein. Eine spätere
ungestörte Eingabe stellte die Zuordnung wieder her.

Diese Beobachtungen stammen aus der isolierten Debian-13-VM.
Aufgabe.txt und Terminal waren vorab geöffnet. Beide Verläufe
begannen beim vollständigen Zustand view aus [H203](H203-results.md)
bei Takt 24 880. Die Million verbundener Kernzellen, die 29 lokalen
Zellen und die übrigen Eingangs- und Motorzellen liefen außerhalb
des Gasts. Insgesamt waren es 1 012 375 Zellen und 52 044 805
Modellkontakte. Das Netz sah nur die gedämpften Bilder und
Rückmeldungen seiner eigenen ausgeführten Tasten.

## Welche Bilder das Netz erhielt

Beide Verläufe durchliefen acht weitere Übungen mit externen
Tastenvorführungen und je zehn freien Wahlen. Nur in erase
drückte das Labor nach jeder ersten, vierten, siebten und zehnten
freien Entscheidung einmal die Rücktaste. Es tat dies unabhängig
vom Inhalt und auch bei einer Pause. In clean blieb die Tastatur
des Labors in diesen vier Zeitabständen unberührt. Es gab keine
Bewertung der Handlungen im Lernweg.

Von 32 Rücktasten folgten sechs auf eine Pause, vier auf Enter,
20 auf einen Buchstaben und zwei auf die Leertaste. Die letzten
beiden Gruppen ergaben 22 genaue Wiederherstellungen. Bei allen
20 Buchstaben entsprach die zwischenzeitliche Wirkung vor der
Rücktaste dem jeweiligen H136-Muster. Nach der Störung kam kein
einziges dieser Muster bei der zugehörigen Tastenkopie an.

| Index der ankommenden Kopie | Taste | Filmzeit der Messung | Leitungen verloren | Antrieb der Buchstabenprobe vorher → nachher |
|---|---|---|---:|---:|
| 160 | g | 01:46,6 | 124 | 124 → −1 860 |
| 163 | l | 01:48,1 | 78 | 78 → −1 170 |
| 234 | s | 02:32,9 | 97 | 97 → −1 455 |
| 254 | g | 02:45,7 | 124 | 124 → −1 860 |

Die Indizes beginnen bei null. Alle 22 aufgehobenen Eingaben
zusammen senkten 1 292 Kontaktgewichte um eine Stufe. 423
leitende Kontakte verstummten. Diese vier Ereignisse betreffen
drei verschiedene Buchstaben. Zwischen den beiden Verlusten von
g gewann das Netz bei Index 179 die Zuordnung zurück, bei 201
auch die für l. Die übrigen acht der zwölf unmittelbar zuvor
erkannten Zeichen blieben trotz Rücktaste erkennbar. Zehn weitere
aufgehobene Eingaben hatten vorher keine passende Einzelantwort
oder waren Leerzeichen.

## Was zusätzliches Üben bewirkte

Die unabhängige Probe fragt für jeden H136-Bildwechsel ohne eigene
Kopie, ob genau die zugehörige lokale Zelle feuert. Vor Beginn
gelang das 21-mal. In clean kamen in dieser Reihenfolge j, d, k,
q und r hinzu. Alle 54 selbst eingegebenen Buchstaben in clean
erzeugten den zum jeweiligen Zeichen passenden Bildwechsel.
Die externe Probe lieferte dem Netz keine Bilder oder Signale.

| Verlauf | Nach vier Übungen | Nach acht Übungen | Am Ende fehlend |
|---|---:|---:|---|
| clean | 25 | 26 | keine |
| erase | 22 | 21 | g, j, k, q, s |
| erase, unmittelbare Wirkung zum Lernen | 26 | 26 | keine |
| erase, keine Aktualisierung bei leerer Änderung | 22 | 23 | j, k, q |

Die beiden letzten Zeilen sind Nachrechnungen bei festgehaltenen
Eigenkopien und übrigen Bildwechseln. Die dritte verwendet ein Bild,
das nur die Kamera rechtzeitig sah. Die vierte benutzt ausschließlich
die vorhandene lokale Aktivität. [H210](H210.md) prüft, wie lange
die Annahme gleicher Handlungen dafür trägt.

## Tatsächliche Aktivität und eigene Entscheidungen

| Acht weitere Übungen | clean | erase |
|---|---:|---:|
| Eigene Tasten / Pausen | 59 / 21 | 52 / 28 |
| Verschiedene bei Leitung benutzte Kontakte von 29 696 | 2 863 | 2 546 |
| Davon am Ende noch leitend | 2 816 | 2 262 |
| Insgesamt leitend am Ende | 2 827 | 2 287 |
| Lokale Gewichte erhöht / gesenkt | 2 898 / 110 | 1 533 / 1 459 |
| Leitung an / aus | 514 / 60 | 406 / 492 |
| Kernimpulse | 237 167 150 | 233 168 925 |
| Übertragungen zwischen Regionen | 409 713 245 | 402 832 663 |
| Motorimpulse | 5 708 | 5 637 |
| Rekurrente Gewichte erhöht / gesenkt | 288 124 683 / 273 075 140 | 281 968 235 / 266 421 078 |

Nach gleichem Anfang und der ersten eigenen Taste t unterschieden
sich die Sensorbilder ab Index 7 im jeweiligen Verlauf. Die erste
abweichende freie Ausgabe lag bei 13. Ab dann änderten auch eigene
Entscheidungen die weitere Erfahrung. Der Unterschied am Ende
lässt sich daher nicht allein den unmittelbar gelöschten
Zuordnungen zurechnen. Die feste Topologie blieb erhalten.

## Unabhängige Terminalaufträge

Die Prüfungen liefen mit gesperrtem Lernen, ohne Vorführung,
Rücktaste des Labors oder Gesprächspartner. Jede der sechs
Fragen begann neu am gespeicherten Zustand. Auf eine Vorschau
folgten 16 freie Entscheidungen. Gefordert waren die vollständige
eigene Tastenfolge einschließlich Enter und die passende sichtbare
Ausgabe. Die Formulierungen waren aus H203 bekannt.

| Zustand | Richtige erste Taste | Enter | Wiederholung nach eigener Taste | Vollständig | Print |
|---|---:|---:|---:|---:|---:|
| clean 4 | 0/6 | 22 | 9/90 | 0/6 | 0/2 |
| clean 8 | 0/6 | 0 | 14/89 | 0/6 | 0/2 |
| erase 4 | 0/6 | 15 | 6/90 | 0/6 | 0/2 |
| erase 8 | 0/6 | 0 | 20/89 | 0/6 | 0/2 |

Alle zwölf Vergleiche von Inhalt und Ort ergaben verschiedene
Entscheidungen. Bis zur ersten abweichenden Ausgabe unterschieden
sich die Bilder ausschließlich in 2 000 Pixeln des Aufgabenworts.
Der vollständige lokale Buchstabentest in clean 8 zeigt, dass dieser
Test allein zur Auswahl der ersten Taste nicht hinreicht. Er
prüft den Bildwechsel beim Tippen in diesem Terminal. Das Lesen
eines bereits sichtbaren Wortes ist eine andere Aufgabe.

## Was bewiesen und was gemessen ist

Lean zeigt unter der H203-Regel, wie k eigene Kopien ohne
Änderungsmerkmale die Gewichtsstufe w
verringern, formal `max(0, w − k)`. Von den bisher
leitenden Kontakten bleiben genau die mit w größer k erhalten.
Damit genügen vier solche Kopien hintereinander, wenn keine
andere Aktualisierung dieser Zelle dazwischenliegt. Die genaue
Folge von Buchstabe und Rücktaste muss aus identischen Bild-
und Kopiegeschichten für einen deterministischen Beobachter
mit gleichem Anfangszustand ununterscheidbar von einer anderen
Ursache bleiben. Die Anwesenheit der äußeren Taste ist hier
aus der Messung bekannt. Das Netz selbst erhielt keine
Herkunftskennzeichnung.

Die Nachrechnung bestätigte alle 272 Lernfenster und 408
Prüffenster, sämtliche 28 Endzustände und die Kontakte. Von
1 779 und 2 234 Kamerabildern wurden 203 und 183 gehalten.
Die vollständige Fassung dauert 401,3 Sekunden, die Kurzfassung
82,3 Sekunden. Kein gehaltenes Bild zählt als eigener Lernschritt.

Ab `research/` mit den privaten Aufnahmen und freien Ausgabezielen.

```sh
python -B -m unittest intrinsic.test_interference_study intrinsic.test_interference_contacts
python -B -m intrinsic.interference_audit "$INTR/H209" train
python -B -m intrinsic.interference_audit "$INTR/H209" tests
python -B -m intrinsic.interference_contacts "$INTR/H209" "$INTR/check-H209/contacts.json"
```

SHA-256 der Kontaktprüfung
`b72cb773c16a796c6364ff9393033e02f3df7e732d120deeecf832c68f25339e`.
