# H101 · Warum die Tastatur trotz Motorimpulsen still blieb

**In vier Unterrichtssitzungen und acht unabhängigen Dateitests kam
kein einziger neuronaler Tastendruck zustande.** In jedem der 112
Fenster feuerten beide Motorzellen gleichzeitig viermal. Der Decoder
blieb bei Gleichstand und identischem ersten Impuls still. Im
Musterraum desselben [H100-Modells](H100-results.md) hatte es nur
39 stille Fenster von 168 gegeben.

[Festgelegtes Protokoll](H101.md) ·
[Erhebungsversion](https://github.com/SirGator/NERVA_Modell/blob/bb0fa0969e49c5ea18b7d45064987f541137ad11/research/intrinsic/class_scale.py) ·
[Nachprüfung](class_audit.py) ·
[Formale Grenzen](https://github.com/SirGator/NERVA_Math/blob/19bd50a7daa65e2b17b2842bc5b10a567197ff3c/research/validation/CheckScaleTransfer.lean)

## Wo die Unterscheidung endet

Aus H100 wurden die Zustände nach der 12. Entscheidung bei 100 000 und
100 Millionen Kernzellen übernommen. In der Spalte Unterricht stehen
die angebotenen Bedingungen. Die tatsächlich abgesendeten Beiträge und
erhaltenen Antworten waren in allen vier Fällen null. Für eine
Korrektur oder ein Beispiel braucht die sichtbare Oberfläche zuerst
vier Zeichen. Kein fremder Tastendruck hat die fehlenden Beiträge
ersetzt. Damit konnten wir in dieser Reihe keine Wirkung der beiden
Unterrichtsformen auf den Wissenserwerb messen.

| Kernzellen | Unterricht | Visuelle Impulse | Kernimpulse | Lokale Gewichtsänderungen | Ankünfte je Motor und 10 ms |
|---:|---|---:|---:|---:|---:|
| 100 000 | Korrektur | 15 818 | 3 918 822 | 24 376 439 | 28–46 |
| 100 000 | Beispiele | 15 818 | 3 918 822 | 24 376 439 | 28–46 |
| 100 Mio. | Korrektur | 15 855 | 3 921 162 624 | 24 380 477 085 | 27–49 |
| 100 Mio. | Beispiele | 15 855 | 3 921 217 366 | 24 380 844 404 | 27–49 |

Pro Unterricht 640 ms Modellzeit, 16 Sensorbilder und 64 interne
Takte. Jede Gewichtsänderung ist ein Vorgang. Ein Kontakt kann mehrfach
gezählt werden. Im kleinen Paar sind die Endstände identisch. Im
großen Paar weichen die Bilder nur im zweiten Fenster an 86 Pixeln
des Cursors ab (x 49–50, y 673–715, nullbasiert). Die neuronalen
Endstände unterscheiden sich. Der Unterschied liefert hier keinerlei
Evidenz für unterschiedliche Unterrichtsinhalte.

Bei einem Beitrag von 0,075 je gleichzeitigem erregenden Eingang
überschreiten 14 Ankünfte die Schwelle 1 selbst aus der Ruhe.
Nach einem Impuls endet die Refraktärzeit bereits nach 5 ms, der
nächste Takt erfolgt nach 10 ms. Der [Lean-Satz](https://github.com/SirGator/NERVA_Math/blob/19bd50a7daa65e2b17b2842bc5b10a567197ff3c/research/validation/CheckScaleTransfer.lean)
beweist eine hinreichende Bedingung für idealisierte Beiträge und
Reset. Die tatsächlichen Takte belegen die vollständige Sättigung
auch mit der verwendeten Gleitkommarechnung. Aus schwachem Eingang
folgt umgekehrt keine Stille, da Beiträge zeitlich summiert werden.

## Zwei gegensätzliche Aufträge

Das lokale Sprachmodell und der Unterrichtsgast waren ausgeschaltet.
Auf dem getrennten Debian-13-Desktop ohne Partnergerät öffnete die
Versuchsleitung Mousepad, schrieb den Auftrag und speicherte
Aufgabe.txt auf dem Desktop. Der Text blieb geöffnet. Die
Versuchsleitung übergab danach das aktive Textfeld an das Netz.
Diese Entwicklungskontrolle prüft keine selbstständige Navigation.

| Aufgabe im Gast | Ziel nach sechs Fenstern | Richtige Versuche |
|---|---|---:|
| Write four letters with equal numbers of each kind | Genau zwei A und zwei D | 0 / 4 |
| Write four letters of the same kind | Genau vier A oder vier D | 0 / 4 |

In allen 48 Fenstern der Dateitests kamen 15 bis 36 Impulse pro
Motorzelle und Takt an. Bei 100 Mio. nach angebotener Korrektur
zählten wir für die erste Aufgabe 905 703 383 Kernimpulse, für die
zweite 906 650 728. Beide führten zu demselben motorischen Gleichstand.
Im [Pixelvergleich](class_pixels.py) unterschieden sich jeweils die
ersten vollständigen Eingabebilder eines Auftragspaars an 1 443 Orten
im Textbereich und in acht der 256 rekonstruierten Rezeptorraten.
Die Kernantworten wichen ab dem zweiten Takt des ersten Fensters ab.
Die Zahl der Eingänge an den Motorzellen unterschied sich erstmals
mit 100 000 Zellen im zweiten Fenster und mit 100 Millionen im vierten.
Bildabhängige Aktivität allein ist kein Nachweis für das Verständnis
der Wörter. Eine Datei mit der richtigen Lösung entstand nicht.

Die Zählung in Lean ergibt unter unabhängigen gleichverteilten A-, D-
und Ruheentscheidungen 90 bzw. 30 passende Folgen unter je 729.
Diese Verteilung ist ein theoretischer Vergleich. Sie beschreibt die
beobachtete Motorik nicht. Mindestens zwei der sechs Zeitfenster
müssten unterschiedliche Entscheidungen enthalten, damit beide Aufträge
vom selben Unterrichtsstand gelingen könnten. Mit nur A und D bleiben
auch direkte Eingaben von ls und pwd in einem leeren Feld ausgeschlossen.

## Protokoll und Konsequenz

Ein externer Einrichtungsversuch vor der letzten Sitzung wurde wegen
einer abweichenden Uhranzeige vor Übergabe verworfen. Er enthält 39
Steuerereignisse und keine Modellabfrage. Er ist separat archiviert.
Die zwölf vollständigen Aufnahmen in Zeitfolge enthalten 6 454
Kamerabilder bei 10 Hz. Alle 112 Entscheidungen sind enthalten.
Die vollständige unabhängige Wiederholung reproduzierte in allen
zwölf Sitzungen die Messungen und Entscheidungen bis auf die Laufzeit
sowie die vier gespeicherten Unterrichtsstände bytegleich gemäß
SHA-256. In allen acht Dateitests entsprach das erste tatsächliche
Sensorbild exakt dem zuvor geprüften Startbild. Der höchste Prozesswert
betrug 4 610 129 920 Byte. Die Übungen und Testläufe beginnen als getrennte Sitzungen. Die
Übergänge im Gesamtfilm sind markiert.

Der vorab festgelegte [Folgeversuch H102](H102.md) senkt ausschließlich
die Helligkeit des vollständigen Sensoreingangs. Die Originalbilder
und die Sensorbilder werden getrennt protokolliert. Der Eingriff
soll prüfen, ob der Motorik dadurch wieder unterschiedliche
Impulszahlen oder Zeitpunkte zur Verfügung stehen. Ein möglicher
Gewinn an Beweglichkeit allein wäre noch kein Lernerfolg.

## Reproduktion der Kontrollen

Aus research mit den privaten Aufnahmen und dem archivierten Programm,
unter denselben Ressourcengrenzen wie H100. Die erste Prüfung startet
an den jeweils echten Vorgängerzuständen. Die zweite vergleicht die
aufgezeichneten Bildschirmfolgen und Messfelder ohne neue Modellabfrage.

```bash
python -m intrinsic.class_audit "$H101" "$BIN"
python -m intrinsic.class_pixels "$H101" --blind
```
