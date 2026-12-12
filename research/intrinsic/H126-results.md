# H126 · Sieben Netzgrößen mit lokaler Motorregelung in Debian 13

**0 von 14 Aufträgen gelöst.** Bei 100 Millionen Kernzellen
blieben `klb` und `bmb` im Terminal stehen. Mit fünf Millionen
Kernzellen schickte das Netz einmal den gültigen Befehl `w` ab.
Debian zeigte die angemeldeten Benutzer. Die Datei verlangte die
Einträge des Ordners. Der Befehl erfüllte diese Aufgabe nicht.

[Vorabplan](H126.md) · [Gastlauf](regulate_scale.py) ·
[Aufnahme und Nachlauf](regulate_scale_audit.py) ·
[Motorprüfung](regulate_scale_motors.py) · [Folgefrage zu w](H127.md)

## Eingabe und tatsächliche Ausgabe

Das Labor stellte im isolierten Debian-13-Gast zwei bereits
geöffnete Ansichten von Aufgabe.txt aus [H105](H105.md) mit aktivem Terminal
wieder her. In `~/Desktop/Aufgabe.txt` stand „Display the entries
here.“ oder „Display the location here.“ Dieselben beiden Aufgaben
waren bereits Gegenstand von [H106](H106-results.md). Jeder
Versuch begann beim damaligen Stand aus [H103](H103-results.md)
nach der ersten Erkundung einschließlich der letzten eigenen Taste.
Die Netze erhielten keine Beispiele für Terminalbefehle.

Je Größe ein zusammenhängender Kern in acht Regionen mit vier
rekurrenten Quellen pro Zelle. Die erregenden rekurrenten Kontakte
lernten weiter durch lokale Paarplastizität. Der Aufbau der Kontakte
blieb fest. Das Netz auf dem Host sah das ganze Bild durch 16 × 16
Helligkeitskanäle nach fester Abschwächung und die Rückmeldung der
eigenen Taste. Kein Gesprächspartner und keine Bewertung als Eingang.
Ein externer Vergleich von Impulszahl, Zeitpunkt des ersten Impulses
und Zahl der Ankünfte gab höchstens eine von 29 Tasten pro Fenster
frei. Jede der 56 Entscheidungen führte zu einem eigenen Anschlag.

Die letzte Spalte zählt den ersten Unterschied der Wahl im
Aufgabenpaar ab eins. ⌫ ist die Rücktaste, ↵ die Eingabetaste
und ␣ ein Leerzeichen.

| Kernzellen | Inhalt | Pfad | Erste andere Wahl |
|---:|---|---|---:|
| 100.000 | p p k k | p k b j | 2 |
| 1 Mio. | x z e d | x z t v | 3 |
| 5 Mio. | ↵ w ↵ i | ↵ ␣ f j | 2 |
| 10 Mio. | a a y r | a z y r | 2 |
| 25 Mio. | ␣ l s l | ␣ l s l | keine |
| 50 Mio. | m t i b | m t q c | 3 |
| 100 Mio. | ⌫ k l b | ⌫ b m b | 2 |

In allen sieben Größen stimmte die erste Taste innerhalb des
Aufgabenpaars überein. Bis zur ersten abweichenden Wahl waren
alle Sensorpixel außerhalb der Aufgabenzeile gleich. Die ersten
Unterschiede in den Zahlen visueller Impulse, Kernimpulse und
Motorankünfte lagen durchgehend im neunten Takt. Bei 25 Millionen
erreichten Unterschiede sogar die Motorimpulse im selben Takt.
Das `ls` in der Mitte kam dennoch bei beiden Aufgaben vor. Am Ende
fehlte Enter. Das Muster belegt keine gezielte Reproduktion.

Dreimal schickte das Netz eine Zeile ab. Die Sichtprüfung bestätigt
zwei leere Eingaben und eine Ausführung von `w`. Das Netz sah die
Ausgabe vor seiner letzten Wahl. Die Eingaben bei 100 Millionen
begannen mit je einer wirkungslosen Rücktaste auf einer leeren
Zeile. Das belegt keine Korrektur. Einmal, beim kleinsten Netz und
der Pfadaufgabe, war der erste Buchstabe passend.

## Was ändert sich gegenüber H106?

Dieselbe Sensorik, dieselben Ausgangszustände, dieselbe Verdrahtung
und dieselbe Zahl von Gelegenheiten. Die neue Regel nutzt nur die
Geschichte jeder einzelnen Motorzelle. Bei Rate 1 passt sie den
Strom alle 100 ms nach der Integration an. Die Ströme bleiben
zwischen −25 und 25. Die folgende Tabelle fasst pro Größe beide
Versuche mit je vier Fenstern zusammen. „Andere Wahl“ vergleicht
einzelne Positionen mit dem jeweiligen H106-Original. Nach
der ersten Änderung können andere Erfahrungen dazu beitragen.

| Kernzellen | Motorimpulse H106 | Motorimpulse H126 | Andere Wahl von 8 | Mittlerer Endstrom |
|---:|---:|---:|---:|---:|
| 100.000 | 1.473 | 973 | 4 | −11,55 |
| 1 Mio. | 1.400 | 885 | 6 | −10,64 |
| 5 Mio. | 1.464 | 998 | 7 | −11,46 |
| 10 Mio. | 1.450 | 964 | 5 | −10,91 |
| 25 Mio. | 1.481 | 956 | 2 | −11,24 |
| 50 Mio. | 1.500 | 976 | 7 | −11,63 |
| 100 Mio. | 1.527 | 1.005 | 7 | −11,96 |

Insgesamt sanken die Motorimpulse von 10.295 auf 6.757 bei
weiterhin 56 Anschlägen. 38 Tasten waren anders. Die Zahl der
verwendeten Tastenarten stieg von 20 auf 24. Am größten Netz
gingen bei den beiden Aufgaben 169, 157, 104 und 73 bzw. 168,
154, 102 und 78 Impulse in die vier Entscheidungen ein. Der
Regler arbeitete hier bei einer anderen Sensorik und kürzeren
Vorgeschichte als in [H124](H124-results.md). Dort reagierte
er auf viele stille Fenster. Die Versuche isolieren keinen
Größeneffekt gegenüber H124.

### Wie weit stimmt die Vorhersage des abgetrennten Nachlaufs?

In [H123](H123-results.md) hatten die Motoren bei Rate 1
weiterhin die archivierten Ankünfte aus H106 erhalten. Im Gast
werden die eigene Taste und das nächste Bild tatsächlich wirksam.
Bis einschließlich der ersten geänderten Wahl gegenüber H106
stimmten in allen 14 Verläufen die Sensorbilder, eigenen Kopien
und Motorankünfte mit der jeweiligen Grundlage des Nachlaufs
überein. In diesen 23 Fenstern bestätigten sich sämtliche
vorhergesagten Impulse, Ströme und Entscheidungen.

In den 33 anschließenden Fenstern waren vier Tasten anders als in
der Rechnung mit festgehaltenen Ankünften. Bei der Pfadfrage mit
fünf Millionen lautete die vorhergesagte Fortsetzung W, Leerzeichen,
I. Im Gast folgten Leerzeichen, F, J. Beim Pfad mit 100 Millionen
ergab der Nachlauf nach der Rücktaste `bhb`, der Gastlauf `bmb`.
Die Übereinstimmung der übrigen 29 Wahlen bestätigt keine identische
innere Dynamik. Die neue Rechnung mit den Ankünften aus H126 selbst
reproduzierte alle 51.968 Proben der Motorströme und Impulse,
alle Wahlen und 406 gespeicherte Motorzustände. Die 168 Wartungen
änderten 4.872 Werte, keiner erreichte die Begrenzung.

## Kosten, Lernen und Wiederholung

Speicher in dezimalen MB. Je Größe sind die Spitzenwerte
für Modellprozess und Speicherdatei sowie die mittlere Kernzeit
über acht Entscheidungen angegeben. Eine Entscheidung umfasst
32 Takte zu je 10 ms Modellzeit. Die Kamera, Debian und die
Speicheroperationen sind in der Kernzeit nicht enthalten.

| Kernzellen | Prozessspitze MB | Datei MB | Sekunden je Entscheidung |
|---:|---:|---:|---:|
| 100.000 | 68,20 | 4,78 | 0,025 |
| 1 Mio. | 68,20 | 44,38 | 0,156 |
| 5 Mio. | 240,17 | 220,38 | 0,686 |
| 10 Mio. | 469,81 | 440,38 | 1,346 |
| 25 Mio. | 1.159,52 | 1.100,38 | 3,100 |
| 50 Mio. | 2.309,57 | 2.200,38 | 6,226 |
| 100 Mio. | 4.608,84 | 4.400,38 | 11,997 |

Bei 100.000 Zellen kann die Messung der Prozessspitze auch den
Start des Kindprozesses vor dem Laden des Modells enthalten.
Gleiche Spitzen bei den kleinen Größen sind kein Nachweis gleichen
Speicherbedarfs. Die Laufzeiten wurden unter wechselnder Systemlast
erhoben. Der Vergleich mit 12,87 Sekunden in H106 liefert keinen
gesicherten Geschwindigkeitsgewinn.

Im größten Netz gab es 100.000.314 Zellen einschließlich
Sensorik und Motorik und 500.011.136 Kontakte. Der Bedarf der
kompakten Kernzellen und ausstehenden Impulse lag vor dem Start
bei 4.600.000.000 Byte. Mit Reserve wurden 5.673.741.824 Byte
geprüft. Der Dienst war auf 8 GiB ohne Swap begrenzt. Die VM
lief separat. In den acht Fenstern des größten Netzes gab es
2.456.740.450 Kernimpulse, 4.268.502.932 Übertragungen zwischen
Regionen und 4.370.564.533 lokale Gewichtserhöhungen sowie
4.124.603.495 Absenkungen. Ein Kontakt kann mehrfach vorkommen.

Eine reale Prüfung pro Satz und Größe mit je 1,28 Sekunden
zusätzlicher Modellzeit reicht weder für Aussagen über das
Erlernen von Sprache noch über eine Intelligenzschwelle. Die
vier Gelegenheiten erlauben bei `pwd` mit Enter keine Fehler.
Das selbstständige Finden und Öffnen der Datei bleibt offen.

### Technische Prüfung

[Lean](https://github.com/SirGator/NERVA_Math/blob/abad781bd4e1f110d7cbae7175e81fb8f4937ba9/research/validation/CheckTerminalRegulationClock.lean)
beweist die Lage der Wartungen für die vier Fenster und die
Fortsetzung mit absoluter Uhr und vollständig übernommenem Zustand.
Ein Rücksetzen der Uhr nach Fenster eins würde trotz gleicher
Anzahl im zweiten Fenster erst in Takt 90 statt 88 regeln.
[Stromgrenzen](https://github.com/SirGator/NERVA_Math/blob/738c0bd46e42e54882bb7bbca9257b5e3fc847d6/research/validation/CheckTerminalRegulation.lean)
und [Schwellenentscheidungen](https://github.com/SirGator/NERVA_Math/blob/14c2f8b3588ca7352727e036cda8a6f7a9a6260a/research/validation/CheckTerminalMeanCurrent.lean)
sind getrennte Aussagen über das idealisierte Modell.

Vor dem Lauf bestanden je sechs Rust-Tests mit und ohne Regelung.
An den vier kleinen H106-Verläufen reproduzierte die abgeschaltete
Variante die Messwerte und den vollständigen Speicherinhalt bis auf
Formatkennung und Prüfsumme. Mit Regelung blieb auch beim Neustart
nach dem ersten Fenster der jeweilige Endzustand bytegleich.
Die vollständige Wiederholung aller 56 Fenster bestätigte die
neuronalen Messwerte und alle 14 Endzustände bytegenau. Die beiden kleinsten
Speicherstände wurden zusätzlich erneut geladen und gespeichert.
Die Kamera erfasste 2.651 Bilder und 180 Wiederholungen in 283,1
Sekunden. Der ungekürzte Film und die beiden zusammenhängenden
Versuche des größten Netzes bleiben lokal.

Aus `NERVA_Modell/research` mit den privaten Vorläuferarchiven,
dem isolierten Gast Q mit den Ansichten aus H105, dem Programm
M aus H123, neuem Archiv X neben H106 und privatem Ausgabeordner Y.
Die großen Prozesse benötigen wie in H106 einen getrennten Dienst
mit 8 GiB Speichergrenze und ausgeschaltetem Swap.

```bash
umask 077
python3 -B -m intrinsic.regulate_scale "$X"
python3 -B -m intrinsic.regulate_scale "$X" --guest "$Q"
python3 -B -m intrinsic.regulate_scale_audit "$X" --quick
python3 -B -m intrinsic.regulate_scale_motors "$X" "$M" "$Y"
python3 -B -m intrinsic.regulate_scale_audit "$X"
python3 -B -m intrinsic.regulate_scale_table "$X" "$Y/summary.json"
```
