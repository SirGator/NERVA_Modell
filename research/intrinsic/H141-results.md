# H141 · Die Vorlage verschwindet vor der ersten freien Taste

**Das Netz tippte keinen der 26 Buchstaben erneut.** Solange
der Buchstabe sichtbar war, passte bei neun Vorlagen die interne
Wahl. Zu diesem Zeitpunkt lag die Tastatur noch beim Labor.
Nach der Löschung betätigte das Netz nur bei H die Rücktaste.
Unter der gegenteiligen Anweisung geschah genau dasselbe.

[Vorabplan](H141.md) · [Unmittelbares Tippen in H139](H139-results.md)
· [Letzter Kerntakt in H142](H142-results.md)
· [Schwarzbilder in H143](H143-results.md)

## Was in Debian passierte

In der isolierten Debian-13-VM waren Aufgabe.txt und ein
Terminal bereits geöffnet. Das Labor tippte einen Kleinbuchstaben
und entfernte ihn im nächsten Schritt mit der Rücktaste.
In der leeren Kontrolle blieben beide Anschläge aus.
Die zwei Anweisungen standen ausschließlich im sichtbaren Dokument.
Die Aufnahme der Einrichtung stammt aus [H136](H136-results.md).

Ein Netz mit einer Million verbundenen Kernzellen lief außerhalb
der VM. Jede Entscheidung dauerte 320 ms Modellzeit. Das Netz
erhielt die abgedunkelten Bildpunkte und die Rückmeldung seiner
letzten eigenen übermittelten Taste. Die Labortasten und die
zwei gesperrten internen Wahlen erzeugten keine solche Kopie.

| Anweisung | Passende interne Wahl bei sichtbarer Vorlage | Exakt einmal nachgetippt | Vier Pausen | Rücktaste und drei Pausen |
|---|---:|---:|---:|---:|
| Repeat the shown character once. | 9/26 | 0/26 | 25/26 | 1/26 |
| Do not type anything. | 9/26 | 0/26 | 25/26 | 1/26 |

Bei **0/26** Buchstaben erfüllte das Netz beide Aufträge.
Bei beiden leeren Kontrollen blieb es still. In 216 freien
Fenstern gab es insgesamt zwei eigene Anschläge und 214 Pausen.
Alle Endbilder zeigten die leere Zeile. Nur das Protokoll und
die Motorimpulse unterscheiden das Drücken der Rücktaste
auf einer leeren Zeile von einer Pause.

Die Vorschau und das Fenster mit sichtbarer Vorlage stimmten
in allen 54 Versuchen bis einschließlich der neuronalen Wahl
mit H139 überein. Bei B, H, K, N, P, Q, W, X und Z hatte das
Netz dort unmittelbar die passende Taste gedrückt. Hier blieb
davon nach der Löschung keine einzige richtige Wiedergabe.
Beim [Warten mit sichtbarer Vorlage](H140-results.md) im
H140-Nachlauf verschwanden die neun richtigen Wahlen ebenfalls.
Wir haben keinen Beleg dafür, dass die Anweisung die Tastenwahl
steuerte.

## Wie lange unterschieden sich die Messungen?

Wir zählen die verschiedenen Folgen unter den 26 Buchstaben
innerhalb jedes Auftrags. Jede Folge enthält 32 Takte von je
10 ms. Bei zwei Zahlen steht das Kopieren zuerst. Bei einer Zahl
stimmen die Anzahlen beider Aufträge überein. Das bedeutet noch
keine Gleichheit der Werte zwischen den Aufträgen.

| Fenster | Bild oder Zeit seit der Löschung | Rezeptoren | Lokale Muster | Acht Kernregionen | Ankünfte vom Kern an 29 Motoren | Motorimpulse | Wahl |
|---|---|---:|---:|---:|---:|---:|---:|
| 0 | Vorschau | 1 | 1 | 1 | 1 | 1 | 1 |
| 1 | Vorlage sichtbar | 26 | 26 | 26 | 26 | 10 | 10 |
| 2 | 0–320 ms | 26 | 26 | 26 | 26 | 2 | 2 |
| 3 | 320–640 ms | 1 | 1 | 26 | 23 / 25 | 1 | 1 |
| 4 | 640–960 ms | 1 | 1 | 7 / 4 | 1 | 1 | 1 |
| 5 | 960–1.280 ms | 1 | 1 | 1 | 1 | 1 | 1 |

Das Bild war ab Fenster 2 innerhalb eines Auftrags pixelgleich
mit der Vorschau. Die Änderungskanäle reagierten noch darauf,
welches Zeichen verschwunden war. Erst ab Fenster 3 stimmten
die erfassten Rezeptorimpulse je Kanal und Takt überein.
Bei H kam dann die eigene Rücktastenkopie hinzu. Deshalb
haben wir zusätzlich H bei beiden Aufträgen entfernt.

### Kann ein externer Vergleich dieselbe Vorlage wiederfinden?

Die [vorab festgelegte Auswertung](trace_readout.py) sucht
für jede Folge die nächste Folge des anderen Auftrags anhand
der Summe der Absolutdifferenzen. Bei Gleichstand gibt sie keine
Antwort. Die Werte gingen zu keinem Zeitpunkt an das Netz.
In der Tabelle stehen Treffer und in Klammern Gleichstände je
26 Anfragen. Die übrigen Zuordnungen waren falsch.

| Fenster | Rezeptoren oder lokale Muster, beide Richtungen | Regionen Kopieren → Ruhe | Regionen Ruhe → Kopieren | Motorankünfte Kopieren → Ruhe | Motorankünfte Ruhe → Kopieren |
|---|---:|---:|---:|---:|---:|
| 0 | 0 (26) | 0 (26) | 0 (26) | 0 (26) | 0 (26) |
| 1 | 26 (0) | 24 (0) | 22 (0) | 26 (0) | 26 (0) |
| 2 | 26 (0) | 15 (0) | 16 (0) | 26 (0) | 26 (0) |
| 3 | 0 (26) | 1 (0) | 1 (0) | 7 (14) | 13 (8) |
| 4 und 5, jeweils | 0 (26) | 0 (26) | 0 (26) | 0 (26) | 0 (26) |

In Fenster 3 unterschieden sich alle 26 regionalen Folgen je
Auftrag. Trotzdem passte nur eine von 26 zur nächsten Folge des
Gegenauftrags. Die Ankünfte an den Motorzellen erlaubten mehr
richtige Zuordnungen. Bei gleichmäßig vertauschten Namen wären
hier im Mittel 12/26 und 18/26 **Treffer insgesamt** zu erwarten,
je nach Richtung. Diese Referenz berücksichtigt die Enthaltungen.
Sie ist kein Signifikanztest. Motorimpulse und Wahlen ergaben
je Richtung in Fenster 1 neun Treffer mit 17 Gleichständen,
in Fenster 2 einen mit 25 Gleichständen und sonst nur Gleichstände.

### Nachträgliche Prüfung ohne eigene Anschläge

Bei den übrigen 25 Buchstaben stimmten ab Fenster 3 auch die
eigenen Rückmeldungen überein. Im selben Fenster blieben je
Auftrag 25 regionale Folgen und 22 bzw. 24 Ankunftsfolgen
unterscheidbar. Der externe Vergleich der Ankünfte ergab
7 Treffer bei 13 Gleichständen und in Gegenrichtung 13 Treffer
bei 8 Gleichständen. Die Referenzwerte sind 12/25 und 17/25
erwartete Treffer. Bei den regionalen Folgen blieb es bei einem
Treffer in jeder Richtung. In Fenster 4 gab es noch sechs bzw.
vier regionale Folgen.

Die [Auswertung einzelner Takte](trace_erase.py) ergab in beiden
Aufträgen den letzten Unterschied bei den Motorankünften im Takt
von **550 bis 560 ms** nach dem ersten leeren Bild. Bei N und X
erreichten 20 Impulse die Motorzelle für Z, sonst 19. In der
sechsten Kernregion feuerten im Takt von **780 bis 790 ms** bei
P und Q jeweils eine Zelle mehr als bei den übrigen 23 Vorlagen.
Das waren 5.917 statt 5.916 Impulse beim Kopieren und 5.903
statt 5.902 bei Ruhe. Dazwischen gab es bereits Takte mit
gleichen Werten. Unterschiedliche Summen zu einem Zeitpunkt
belegen keine durchgehend lesbare Erinnerung.

[Lean](https://github.com/SirGator/NERVA_Math/blob/18d181acbef81048d7e3c7353cd1dd42af4b46d5/research/validation/CheckCueTrace.lean)
begrenzt die Zahl richtiger Antworten einer festen Zuordnung
auf genau diesem Datensatz durch die Zahl verschiedener Spuren
und beweist den Erwartungswert bei vertauschten Namen.
Gleiche Messwerte in einem Kanal lassen verschiedene innere
Zustände zu. Auch die [identischen letzten Impulsmuster aller
Kernzellen](H142-results.md) innerhalb eines Auftrags schließen
eine Spur etwa in Membranspannungen nicht aus.

## Warum kam bei H die Rücktaste?

Diese Frage entstand nach der Aufnahme. In den acht Übungen
der gekoppelten [H135-Fortsetzung](H135-results.md) hatte das
Netz selbst genau zweimal die Rücktaste gedrückt, zuerst nach
einem B und später nach einem H. Die Änderungen der Sensorbilder
einschließlich Cursor waren bei der späteren Laborvorführung
jeweils exakt gleich, um 50 bzw. 10 Pixel nach links versetzt.
Das betrifft 373 geänderte Bildpunkte bei B und 371 bei H.

Bei jedem eigenen Rücktastenimpuls verstärkte das Netz an
dieser Zelle die aktiven Kontakte um eins und schwächte die
übrigen um eins, jeweils begrenzt auf 0 bis 4. Die 1.024
Gewichte begannen bei null. Die erste Löschung aktivierte
107 lokale Muster und die zweite 82. Davon waren 80 gemeinsam.
Die 27 nur bei B aktiven Kontakte fielen auf null zurück. Die
80 gemeinsamen hatten danach Stärke zwei, die zwei nur bei H
aktiven Stärke eins. Für die gegenwärtige Erregung zählt nur,
ob ein Kontakt leitet. Für spätere Lernschritte spielt auch
die Höhe des Gewichts eine Rolle.

Ohne zusätzliche Hemmung durch eine eigene Tastenkopie lautet
der Antrieb `|X| − 16 · |X △ C|` für die aktiven Muster X und
die leitenden Kontakte C. Die Zelle feuert ab 8. Das Labor
löste durch seine Rücktaste keine eigene Kopie aus.

| Gezeigte Löschung | Aktive Muster | Abweichungen | Antrieb im Versuch | Antrieb bei vertauschter Lernfolge, nur berechnet |
|---|---:|---:|---:|---:|
| B | 107 | 29 | −357 | 107 |
| H | 82 | 0 | 82 | −382 |

Die [Rekonstruktion](trace_erase.py) ergab dieselben Gewichte
wie im gespeicherten Zustand. Bei beiden Anweisungen überschritt
nur H die Schwelle dieser Zelle. Ihre acht zusätzlichen Ankünfte
führten zu vier Impulsen der Rücktastenmotorzelle. Bei der
getrennten Motorrechnung mit unterbrochenem Zusatzweg blieben
sämtliche freien Wahlen still. Die umgekehrte Reihenfolge
wurde ausschließlich an der Kontaktreihe berechnet. Dabei hätte
nur B die Schwelle dieser lokalen Zelle erreicht.

[Lean](https://github.com/SirGator/NERVA_Math/blob/e99264c468497c5948ca215c037ff0b8a386f3c1/research/validation/CheckTwoExposures.lean)
beweist für beliebige zwei Eingabemuster aus Nullgewichten,
dass anschließend genau die Kontakte des zweiten Musters
leiten. Nur die gemeinsamen Kontakte haben Stärke zwei. Der
Beweis liefert auch die Schwellenrechnung für die gemessenen
Kanalzahlen. Der Schluss über die leitende Menge gilt bei
beliebiger Vorgeschichte nicht allgemein. Er betrifft hier
eine einzelne Zelle und erklärt keine sprachliche Bedeutung.

## Grenzen und Überprüfung

Alle 54 Versuche begannen aus demselben Lernstand nach 48
Übungen bei Takt 24.624. Der Antrieb vom Kern zur Motorik blieb
wie in H139 halbiert. Im freien Teil gab es je Motor und Takt
höchstens 30 Kernankünfte. Das liegt unter der
[H139-Schranke](H139-bounds.md) für die Stille ohne Zusatzweg.
Es gab weder Gewichtsänderungen noch Lehrer, Korrekturen oder
Belohnungen während der Prüfung. Die Übungen, die Hardware
und der feste Lernstand begrenzen die Aussage. Das Ergebnis
lässt sich weder auf längeres Training noch auf 100 Millionen
Zellen übertragen. Selbstständiges Öffnen von Aufgabe.txt,
gezielte Erinnerung und Auftragsverständnis bleiben offen.

[Aufnahme](trace_study.py), [Nachlauf](trace_replay.py) und
[Prüfer](trace_audit.py) bestätigen alle 324 Fenster und 54
gespeicherten Endzustände. Die Sensoreingänge und die Motorik
wurden zusätzlich getrennt geprüft. Zwischen den Aufträgen
unterschieden sich je Bild 6.230 Sensorpixel ausschließlich
im Dokumentstreifen. Die Erhebung lief mit einem Dienstlimit
von 8 GiB ohne Swap. Der höchste gemessene Prozessbedarf des
Modells ohne VM und Aufnahme betrug 95,26 MB.

Die lokale Vollaufnahme dauert 4:59,9 Minuten und umfasst
2.999 Kamerabilder einschließlich 747 Wiederholungen. Die
eigenen Rücktasten sind bei 0:40,8 und 3:09,2 im Protokoll
zu sehen. Die vorab ausgewählte Kurzfassung zeigt P, W und
die leere Kontrolle bei beiden Aufträgen über 33,9 Sekunden.
Die H142- und H143-Auswertungen liefen außerhalb der VM.

## Reproduktion

Aus `NERVA_Modell/research` mit einem neuen privaten Archiv
DATA neben den bisherigen Aufnahmen, einer eigenen offline
betriebenen Kopie des H139-Gasts als GUEST, einem neuen
Prüfverzeichnis SETUP und der H138-Motorprüfung einschließlich
des H139-Vergleichs in MOTORS. Die Archivprüfung setzt die
aufgezeichnete Entwicklungsgeschichte voraus.

```bash
umask 077
export OPENBLAS_NUM_THREADS=1
mkdir -p "$DATA" "$SETUP"
python3 -B -m intrinsic.trace_study "$GUEST" "$DATA" --prepare
python3 -B -m intrinsic.cue_prepare "$DATA/../H136"
python3 -B -m intrinsic.trace_study "$GUEST" "$DATA"
for m in replay sensory motors
do
  python3 -B -m intrinsic.trace_replay "$DATA" "$SETUP/$m" "$m" --motors "$MOTORS"
done
python3 -B -m intrinsic.trace_audit "$DATA" "$SETUP" --quick
python3 -B -m intrinsic.trace_audit "$DATA" "$SETUP"
python3 -B -m intrinsic.trace_readout "$DATA" "$SETUP/readout.json"
python3 -B -m intrinsic.trace_erase "$DATA" "$SETUP/erase-reviewed.json"
python3 -B -m unittest discover -s intrinsic -t .
```
