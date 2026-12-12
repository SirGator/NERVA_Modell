# H102 · Die Tastatur reagiert wieder. Was hat das Netz gelernt?

**Die optische Dämpfung beseitigte die beobachtete Motorsättigung.**
Im Unterricht kamen 48 Tastendrücke, zehn vollständig abgesendete
Beiträge und zehn in späteren Sensorbildern sichtbare Antworten
zustande. Ein Wechsel zu einer passenden Zeichenfolge gelang auch
ohne den Text der ersten Korrektur. Ein Erwerb des Konzepts „gleich
viele“ ist damit nicht belegt.

[Versuchsplan](H102.md) · [Vergleich ohne Filter](H101-results.md) ·
[Aufzeichnung](class_scale.py) · [Nachprüfung](class_audit.py) ·
[Lean zu Aufgaben und Sättigung](https://github.com/SirGator/NERVA_Math/blob/19bd50a7daa65e2b17b2842bc5b10a567197ff3c/research/validation/CheckScaleTransfer.lean)

## Ein äußerer Eingriff vor dem Sensor

Beide Größen starten jeweils mit dem Endstand des ersten H100-Laufs
ihrer Größe einschließlich offener Impulse und letzter eigener
Tastenhandlung. Unverändertes Modellprogramm, laufende lokale
Plastizität und unveränderte Entscheidung über A, D oder Ruhe.
In H101 war die Tastatur trotz vieler Motorimpulse stumm geblieben.
Der [feste Filter](exposure.py) dividiert jeden Farbwert des vollen
Bildes durch fünf und rundet ab. Er kennt keine Aufgabe und wählt
keinen Ausschnitt. Die externe Änderung folgt aus der vorab
gemessenen Helligkeit. Sie verringert auch die Farbauflösung.

Im ersten Bild unterschieden sich die beiden Versuchsreihen vor
dem Filter in keinem Pixel. In der ersten Zeitscheibe der
Korrekturbedingung fielen die beiden Motorankünfte bei 100 000
Zellen von 35 und 35 auf 11 und 5. Der erste Verlauf mit 100 Mio.
startete ohne Filter bei 38 und 45, mit Filter bei 6 und 14 Ankünften. Der ursprüngliche
Gleichstand von vier Impulsen pro Motor trat im Unterricht in 64
von 64 Fenstern auf, nach der Dämpfung in keinem von 64.
Nach einer anderen ersten Handlung beeinflusst das Netz die weitere
Bildfolge selbst. Der Vergleich der ganzen Folge schließt diese
veränderten Erfahrungen ein.

## Unterricht im Debian-Gast

Die externe Zählregel prüft nur die vier tatsächlich getippten
Zeichen eines Beitrags. Das lokal isolierte Sprachmodell Qwen 2.5
mit 0,5 Milliarden Parametern wählt in der Korrekturbedingung aus
vorgegebenen Formulierungen. Im Vergleich liefert die externe Brücke nach
denselben vier Tasten ein vorgegebenes Beispiel. Die Unterrichtsart
wird vor der Übergabe festgelegt. Kein Zugriff des Partners auf
Neuronenzustände, Modellprozess, Lösung des Tests oder Motorausgänge.
Die Darstellung der Nachrichten im Unterricht ist extern. Zwischen
den Gästen wird nur der jeweilige Modellstand samt Handlungskopie
fortgesetzt.

| Kernzellen | Angebot | Gesendete Gruppen | Unvollständiger Rest | Erstes Sensorbild jeder Antwort¹ | Kernimpulse | Lokale Gewichtsänderungen |
|---:|---|---|---|---|---:|---:|
| 100 000 | Korrektur | daad, ddad | ada | 8, 13 | 945 846 | 4 605 969 |
| 100 000 | Beispiele | daad, ddad | ada | 7, 13 | 947 805 | 4 621 422 |
| 100 Mio. | Korrektur | dddd, adad, aada | d | 5, 9, 15 | 946 397 905 | 4 613 839 315 |
| 100 Mio. | Beispiele | dddd, adad, aadd | d | 5, 9, 14 | 951 440 578 | 4 643 795 874 |

¹ Nullbasierter Index der 16 tatsächlichen Eingabebilder pro Sitzung,
in Reihenfolge der Beitrags-IDs ab 1. Keine Ausweichantwort. Die
Erkennung der sichtbaren Antwortblase prüft den Originalbildschirm.
Die zweite archivierte PNG-Datei pro Eingang dokumentiert den
gedämpften Sensor. Ob Buchstaben für das Netzwerk unterscheidbar
sind, folgt nicht aus der Sichtprüfung des Bildschirmbilds.

Die erste Rückmeldung an das große Netz beschrieb null A und vier D
als ungleich. Die nächste Gruppe adad erfüllte die angefragte
Gleichverteilung. Im Vergleichszweig mit bloßen Beispielen kam exakt
dieselbe Gruppe. Auf die anschließende positive Rückmeldung folgte
aada. Im kleinen Korrekturzweig reichten nach der Rückmeldung zu
ddad die verbleibenden drei Tasten für keine volle Wiederholung.

## Warum der zweite Beitrag keine gelernte Korrektur belegt

Die folgenden Eingriffe fanden ausschließlich offline an Kopien der
protokollierten Bilder statt. Die ursprüngliche freie Interaktion im
Film blieb unverändert. Alle Fensternummern hier beginnen bei 1.

* **Schrift ausblenden.** Die [Schriftkontrolle](class_ink.py)
  ersetzte ausschließlich die Schriftkörper der Partnerantworten durch
  die ursprüngliche Hintergrundfarbe, vor der optischen Dämpfung.
  Positionen, Antwortflächen, Absender, eigene Beiträge und restlicher
  Bildschirm bleiben erhalten. Die erste andere Wahl im kleinen Netz
  war Ruhe statt A in Fenster 14. Bei 100 Mio. ergab sich trotz
  veränderter regionaler Impulszahlen ab Fenster 7 und Motorimpulse ab
  Fenster 8 dieselbe Folge bis einschließlich Fenster 11. Die beiden
  vollständigen Beiträge dddd und adad entstanden auch ohne die Schrift.
  Erst Fenster 12 wechselte von Ruhe zu D. Über alle Sensorbilder
  summiert änderten sich 68 308 bzw. 115 060 gedämpfte Pixel. Ab der
  ersten anderen Wahl ist die alte Bild- und Kopiefolge extern
  festgehalten. Sie liefert keine neue autonome Gesprächsgeschichte.
* **Cursor tauschen.** Zwischen beiden großen Unterrichtsverläufen
  unterschieden sich vor der ersten Antwort nur 86 Pixel in Fenster 4
  an der Schreibmarke. [Gegenseitiger Austausch](class_cursor.py)
  dieses einen Eingabebilds änderte in keiner Richtung eine Wahl bis
  einschließlich Fenster 11. Dort wählte das Netz nach Korrektur A,
  bei Beispielen Ruhe. Im kleinen Netz erschien die Beispielantwort ein
  Bild früher als die Korrektur. Rückmeldezeit, Bildanordnung und
  Inhalt sind im Vergleich weiterhin vermischt.

Der erste veränderte Tastendruck bei entfernter Schrift ist ein
Anhaltspunkt für einen kausalen Einfluss der tatsächlich gezeigten
Pixel. Die unterschiedliche Folge belegt keine Bedeutungserkennung.

## Unabhängige Prüfung mit Aufgabe.txt

Für jedes Paar derselbe gespeicherte Unterrichtsstand mit letzter
Handlung, derselbe Debian-13-Desktop ohne Partnergerät und zwei für
das Netz neue Aufträge. Der Versuchsleiter öffnete Mousepad und
schrieb die Datei sichtbar über die Tastatur. Danach konnte das Netz
an den Auftragstext A oder D anhängen oder still bleiben. Die
angehängte Folge war im Editor sichtbar. Das Netz hat den Editor
weder selbst geöffnet noch die Ergänzung selbst gespeichert.

| Kernzellen | Angebot | Zwei je Art | Vier gleiche | Exakte Treffer |
|---:|---|---|---|---:|
| 100 000 | Korrektur | `ddaaad` | `ddaa-d` | 0 / 2 |
| 100 000 | Beispiele | `-daaa-` | `-daaa-` | 0 / 2 |
| 100 Mio. | Korrektur | `aa----` | `aa----` | 0 / 2 |
| 100 Mio. | Beispiele | `aad-aa` | `aad-aa` | 0 / 2 |

Ein Minuszeichen bedeutet Ruhe. Nach allen sechs Gelegenheiten
ergaben sich 33 Tasten und 15 Pausen. Elf Pausen hatten gar keinen
Motorimpuls, vier einen Gleichstand mit gleichem erstem Impuls.
Die ersten vier Anschläge erfüllten in einem von acht Versuchen das
Ziel. Auf ddaa folgten dort jedoch zwei weitere Buchstaben. Der
primäre Endpunkt war vorab die vollständige Ausgabe. Alle acht
sichtbaren Schlusszeilen stimmten mit den Geräteprotokollen überein.

Die beiden Aufträge führten pro Unterrichtsstand höchstens in einem
von sechs Fenstern zu verschiedenen Wahlen. Schon deshalb ist ein
gemeinsames Bestehen beider Ziele laut Lean ausgeschlossen. Bei
100 Mio. unterschieden sich die regionalen Impulszahlen ab dem
ersten Fenster, die Ankunftszahlen an den beiden Motoren zwischen
den Aufträgen in keiner der 24 Zeitscheiben eines Paars.
Zwischen den Unterrichtsständen änderte sich hingegen der motorische
Verlauf. Der Test trennt dabei kürzliche Aktivität, offene Signale,
letzte Tastenkopie und gespeicherte Gewichte nicht voneinander.

## Wie viele Zellen können vor Ablauf der Frist noch Einfluss nehmen?

Für einen neuen lokalen Impuls ab Takt eins bleiben bis zum Ende
eines Fensters höchstens drei rekurrente Schritte. In sechs Fenstern
sind es höchstens 23. Die 128 direkten Motorquellen lesen den
aktuellen Takt aus. In umgekehrter Richtung lassen sich die
erreichbaren Zellindizes aus den vier Abständen exakt zählen.
Die [Berechnung über alle erlaubten Verschiebungen](motor_cone.py)
und der [Test mit den realen Rust-Nachbarfunktionen](../examples/hundred/reference.rs)
stimmen überein.

| Kernzellen | Ein Fenster | Sechs Fenster |
|---:|---:|---:|
| 100 000 | 2 048 | 42 017 |
| 1 Mio. | 2 048 | 41 750 |
| 5 Mio. | 2 048 | 41 750 |
| 10 Mio. | 2 048 | 43 008 |
| 25 Mio. | 2 048 | 41 750 |
| 50 Mio. | 2 048 | 43 008 |
| 100 Mio. | 2 048 | 43 008 |

Bei 100 Mio. sind das höchstens 0,043008 % des Kerns in sechs
Fenstern gegenüber 42,017 % bei 100 000. Gezählt werden strukturell
mögliche Ausgangsorte für eine neu auftretende lokale Änderung.
Ein einzelner Rezeptor erreicht gleichzeitig viele Orte. Frühere
Lernerfahrungen können längst in den erreichbaren Zellen vorliegen.
Die Tabelle sagt weder, dass alle gezählten Zellen feuern, noch
dass alle übrigen Zellen funktionslos sind. Sie zeigt eine Grenze
der kurzen Testzeit in Verbindung mit der konkreten Verdrahtung.

## Grenzen und Wiederholung

Nur ein Startwert, 640 ms Unterricht und 240 ms je Test in Modellzeit.
Die gesamte kontinuierliche Vorgeschichte eines geprüften Endstands
umfasst einschließlich Musterraum nur 1,36 s. Der Befund erlaubt
keine Aussage über eine Intelligenzschwelle. Ungeklärt bleiben unter
anderem selektive Aufmerksamkeit, langfristige Erinnerung, abstraktes
Regelwissen, Planung, Sprache, mathematische Fähigkeiten und autonome
Problemlösung. Die vorliegende Aufgabenwahl testet keine freie Maus-
oder Terminalbedienung. Für einen nächsten kausalen Vergleich wären
bei gleicher Netzgröße und Kontaktzahl unterschiedlich weit reichende
Wege zu den Motoren und längere Zeitfenster getrennt zu variieren.

Die Nachprüfung reproduzierte in allen zwölf Sitzungen für jedes
der 112 Fenster sämtliche ausgegebenen Modellmessungen außer der
Laufzeit und alle Entscheidungen. Die vier letzten Unterrichtsstände
waren bei der Wiederholung bytegleich gemäß SHA-256. Der höchste
Prozesswert betrug 4 610 433 024 Byte. Alle acht ersten Testbilder
entsprachen den vor Übergabe protokollierten Startbildern. Die zwölf
vollständigen Aufnahmen enthalten 5 276 Kamerabilder bei 10 Hz ohne
Wiederholungen. Die gesonderte Schriftkontrolle wurde zweimal geprüft,
einschließlich der neun Anschläge der ersten zehn Fenster bei 100 Mio.

Die [kompakten Zeitspuren](https://github.com/SirGator/NERVA_Math/blob/c546c3c185d8ea94ae81394cf26da43ae0aba41a/research/validation/CheckPackedClocks.lean)
sind unabhängig in Lean geprüft. Das Fortschreiben aller fünf
Altersfelder eines zulässigen 32-Bit-Worts ist exakt gleich fünf
getrennten Schritten mit Sättigung bei zehn. Der Beweis betrifft
die Arithmetik. Die biologische oder kognitive Bedeutung eines
Gewichtswechsels ist dadurch nicht bestimmt.

Nach der [Erhebung](H102.md) im Verzeichnis research bei denselben
Speichergrenzen und mit dem archivierten Programm ausführen. Die
Analysen benötigen nur private Aufnahmen und gespeicherte Zustände.

```bash
python -m intrinsic.class_audit "$H102" "$BIN"
python -m intrinsic.class_pixels "$H102" --blind
python -m intrinsic.class_ink "$H102" "$BIN"
python -m intrinsic.class_cursor "$H102" "$BIN"
python -m intrinsic.motor_cone
cargo test --locked --offline --release --example hundred
```
