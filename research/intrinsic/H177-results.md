# H177 · Was vom letzten Bild in die nächste Lektion gelangt

[Debian-Versuch](H176.md) · [Berechnung](panel_boundary.py) · [Tests](test_panel_boundary.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/d54a99c25c73822936f32a3178da9149c11bdf9f/research/validation/CheckPanelCourse.lean)

**Der erste Übergang des zweiten Unterrichtsblocks erklärt den
gesamten zusätzlichen Unterschied in der lokalen Beobachtungsfolge
gegenüber der Wiederholung derselben Ansicht.** Bei 47 von 48
Beobachtungen stimmen die lokalen Paare in jedem der vier Vergleiche
überein. Das erste Paar weicht jeweils ab, obwohl das neu gezeigte
Bild exakt gleich ist.

In H176 steht A für „Applications“ und B für „Apps“. Für jeden
zweiten Block vergleichen wir das Vorgeführte mit seinem ersten
Auftreten in der Serie. Beispielsweise vergleichen wir den B-Block
in AB mit B am gemeinsamen Ausgangszustand. In allen vier Vergleichen
waren die 48 Sensorbilder und die 24 Vorführtasten identisch.

| Zweiter Block verglichen mit erstem Auftreten | Andere Eingangswerte im ersten Paar /4 096 | Andere Erregungen /29 | Summe absoluter Erregungsdifferenzen |
|---|---:|---:|---:|
| AA gegen A | 1 194 | 15 | 1 489 |
| AB gegen B | 1 194 | 15 | 307 |
| BB gegen B | 1 552 | 15 | 1 745 |
| BA gegen A | 1 552 | 15 | 105 |

Der lokale Kontakt sieht den Bildwert x aus dem vorigen Fenster
und die aktuelle Erregung z der Zelle. Auch z hängt vom Übergang
zwischen dem alten und dem neuen Bild ab. Ein gespeicherter
Lernstand enthält das vorige Bild. Beim Laden beginnt das Netz
deshalb mit einer anderen Vorgeschichte als beim ersten Auftreten
des Blocks. Der Aufbau des Desktops geschieht während einer Pause
der Beobachtung.

## Rechnerische Gegenprobe

Es gibt 24 Abfragen je Lernverlauf, je vier Texte unter drei
Leisten mit den Vorlagen p und z. Wir setzen zuerst den tatsächlich
gespeicherten verzögerten Bildwert am Blockanfang ein und behalten
die Erregung des ersten Auftretens. Dann setzen wir auch die
tatsächliche erste Erregung ein. Zum Schluss verwenden wir die
vollständige aufgezeichnete Folge. Die Änderungen an den Paaren
finden ausschließlich in der Auswertung statt.

| Rechenstand | Langsamer Abbau AA | AB | BB | BA |
|---|---:|---:|---:|---:|
| Nur vorheriges Bild am Übergang ersetzt | 23 | 24 | 24 | 24 |
| Auch erste Erregung eingesetzt | 16 | 24 | 20 | 24 |
| Alle Paare des jeweiligen zweiten Blocks | 16 | 24 | 20 | 24 |

Die elf Wechsel bei der zweiten Einsetzung betreffen ausschließlich
z. Bei Auftrag 61 „Do not copy. Now wait.“ unter der neuen Leiste
„Programs“ sinkt der Strom in BB von 25 924 158 auf −221 308.
Die Zelle wechselt zum schnellen Ladungsabbau. Bei Auftrag 60
„Do not wait. Now copy.“ geschieht der Wechsel in AA von 17 810 196
auf −1 659 292. Hier wäre der langsame Abbau erwünscht.

In der vollständigen Rechnung zu BA gegenüber AB unterscheiden
sich 33 797 von 118 784 Koeffizienten und 774 von 4 096
Zentrierungen. Alle 24 lokalen Entscheidungen über die Abklingrate
bleiben beim Tausch der Reihenfolge gleich. Die 29 Motorzellen,
der Kernzustand und das spätere Tastenverhalten sind damit
nicht gleichgesetzt.

Lean beweist die Invarianz unter Umordnung ganzer Paare sowie
die Korrekturterme beim Austausch verzögerter Eingänge mit festem
z. Die Messung zeigt, weshalb für die tatsächlichen Endstände auch
die veränderten Erregungen nötig sind. Die Rechnung mit sämtlichen
Paaren stellt die vier Endstände der lokalen Zähler exakt wieder her.
[H179](H179.md) verwendet für jede erneute Fortsetzung den passenden
gemessenen Übergang.

## Nachrechnung

D bezeichnet das H176-Archiv und OUT ein neues privates Verzeichnis
außerhalb davon. Aus dem Ordner `research` läuft die Prüfung mit

```bash
OPENBLAS_NUM_THREADS=1 python -B -m intrinsic.panel_boundary "$D" "$OUT/boundary.json"
python -B -m unittest intrinsic.test_panel_boundary
```

Die Ergebnisdatei hat SHA-256
`b3f31705b5d5ec0aa7d3784986c1a40143981be4666e7ecc923d5169928ac600`.
