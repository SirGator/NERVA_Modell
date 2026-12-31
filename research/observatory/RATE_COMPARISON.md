# Wie wirken Ratenkorrektur, Abbau und Motorzubau?

**Debian-Linie `free01` · 31. Dezember 2026**

[Ursachen des Aktivitätsrückgangs](ATTENUATION.md) ·
[Versuchsplan](RATE_COMPARISON_PLAN.md) ·
[Prüfer](rate_evidence.py)

## Beobachtung bis 42,38 Minuten Modellzeit

Abschnitt 5 ist vollständig gesichert. Mit freigegebener Motorik
liefert das Modell in 7.201 von 10.000 Fenstern eine Ausgabe.
In 2.753 Fenstern fehlen Motorimpulse. In 25 weiteren liefert
die Auslese keinen Vorschlag und in 21 entfernt der Desktopfilter
alle vorgeschlagenen Modifikatortasten. Die längste Ausgabepause
dauert 17 Fenster, also 850 ms.

| Abschnitt | Sensorimpulse je 50 ms | Kernimpulse je 50 ms | Motorimpulse je 50 ms | Motorstille |
|---|---:|---:|---:|---:|
| 4 | 795,74 | 105,31 | 7,30 | 203 / 10.000 |
| 5 | 713,38 | 58,39 | 1,71 | 2.753 / 10.000 |

Die Tabelle umfasst die fünf freigegebenen Phasen je Abschnitt.
In Abschnitt 5 entstehen 3.652 Kernkontakte und 3.527 verschwinden.
Am Ende sind 908 vorhanden. Die letzte Strukturaufnahme bei
Fenster 50.840 zeigt eine visuelle Gewichtssumme von 130,91.
In der letzten freien Phase kommen nur in 939 von 2.000 Fenstern
Aktionen an. Die Bildschirmhelligkeit und die erfahrungsabhängige
Belichtungsregel beeinflussen die Sensorimpulse. Der Abschnittsvergleich
misst die gemeinsame Entwicklung von Modell und Umwelt.

## Ratenkorrektur über 600 Sekunden

Aus demselben Stand bei 142,65 s liefen drei Kopien über denselben
aufgezeichneten Abschnitt. In der Kontrollexposition eines Zweigs
wurden die Regeln kurz eingefroren und wieder eingeschaltet.
Dadurch wird der zusätzliche Effekt dieser Umschaltung messbar.
Der dritte Zweig durchlief dieselbe Umschaltung mit der bereits
vorhandenen Ratenkorrektur und 2 s Zeitkonstante.
[Versuchsplan](RATE_COMPARISON_PLAN.md) · [Wiederholung](rate_comparison.py)

| Messung nach 600 s | Unverändert | Umschaltung ohne Korrektur | Umschaltung mit Korrektur |
|---|---:|---:|---:|
| Summe der 1.024 Sehgewichte | 358,42 | 358,19 | 587,78 |
| Sehgewichte unter 0,01 | 128 | 127 | 0 |
| Erregende Kernkontakte | 1.079 | 1.091 | 1.654 |
| Hemmende Kernkontakte | 407 | 405 | 390 |
| Neue / entfernte Kernkontakte | 43 / 601 | 41 / 589 | 0 / 0 |
| Kernimpulse je 50 ms mit freigegebener Motorik | 607,74 | 607,73 | 964,57 |
| Motorimpulse je 50 ms mit freigegebener Motorik | 126,55 | 126,76 | 261,18 |

Beim Start beträgt die Summe der Sehgewichte 692,54. Der Verlust
bis zum ersten Messpunkt beträgt 15,1 % mit Ratenkorrektur und
48,3 % bei derselben Umschaltung ohne Korrektur. Die Datei des unbehandelten
Zweigs stimmt bytegenau mit dem gespeicherten Zustand überein. Der Vergleich mit derselben Umschaltung kontrolliert die
Änderungen an den Zeitankern der Homöostase, die bei deren
Wiedereinschalten auftreten.

## Welche stillen Kontakte würde eine gemeinsame Abbauregel treffen?

An den Abschnitten 4 und 5 wurden die vollständigen gerichteten
Kontaktbestände rekonstruiert. Ein Kontakt kam als Kandidat infrage,
wenn er während der gesamten Rückschau vorhanden war und seine
Quelle keinen einzigen Impuls erzeugte. Dann wurde verfolgt, welche
Quellen der noch vorhandenen Kontakte in den folgenden 600 s
wieder feuerten. [Auswertung](pruning_candidates.py)

| Rückschau | Stille erregende Kontakte | Quelle wieder aktiv bei erregenden, die blieben | Stille hemmende Kontakte | Quelle wieder aktiv bei hemmenden, die blieben |
|---|---:|---:|---:|---:|
| 1 s | 43 / 127 | 7 / 10 | 210 / 650 | 202 / 210 |
| 10 s | 25 / 98 | 5 / 8 | 108 / 646 | 100 / 108 |
| 60 s | 12 / 65 | 4 / 7 | 65 / 634 | 57 / 65 |
| 300 s | 1 / 30 | 1 / 1 | 22 / 583 | 14 / 22 |
| 600 s | 0 / 29 | – | 8 / 509 | 0 / 8 |

Für jeden Nenner zählen nur ausreichend alte Kontakte. Mehrere
Kontakte können dieselbe Quelle haben. Bei den 65 hemmenden
Kandidaten nach 60 s handelt es sich um zehn Quellen, von denen
acht später feuern. Die acht über beide Abschnitte hinweg stillen
Kontakte stammen aus genau zwei beim Start vorhandenen Zellen.
Diese Zellen hatten im vorangegangenen Abschnitt 3 noch 2.910
und 8.458 Impulse emittiert. Die derzeitige Abbauregel entfernte
in Abschnitt 4 insgesamt 2.845 erregende und keinen hemmenden
Kontakt. Die Stillekriterien zeigen, wie stark eine für beide
Vorzeichen gleich formulierte Regel von der Rückschau abhängt.
Erneute Entladung an der Quelle erlaubt eine Übertragung. Die
Wirkung am Ziel und der Nutzen für eine Aufgabe sind gesonderte
Messgrößen.

### Was sich über hemmenden Nutzen beweisen lässt

Ein gepaarter Versuch kann für beide Vorzeichen dieselbe
Bewertung verwenden. Vorab wird eine binäre Antwort mit Frist
festgelegt. In gleich vielen Fällen soll sie auftreten und
ausbleiben. Auf identischen Kopien wird jeweils einmal mit
Kontakt und einmal mit Blockade gemessen. Der Gewinn an
korrekten Antworten ist zweimal die Zahl hilfreicher Wechsel
minus die Gesamtzahl geänderter Antworten.

Lean beweist die scharfen Grenzen, wenn nur die Richtung und
Häufigkeit der Wechsel bekannt sind. Bei den früher beobachteten
28 motorisch stillen Fenstern wären für einen positiven Nutzen
mindestens 15 berechtigte Unterdrückungen nötig. Bei 100
erwünschten und 100 unerwünschten Antworten erlauben die
tatsächlich beobachteten Wechsel eine Trefferdifferenz von
−14 bis +14 Prozentpunkten. In der freien Desktopbeobachtung
fehlen diese Sollwerte. Die Schwellenbedingung für lokal
verhindertes Feuern lässt sich separat prüfen.
[Definition und Beweise in Lean](https://github.com/SirGator/NERVA_Math/blob/42dad3f/research/validation/InhibitoryUtility.md)

## Können zusätzliche motorische Eingänge helfen?

Je 300 archivierte Bilder nach dem dritten und vierten gesicherten
Stand liefern eine Eingangsfolge von 15 s Modellzeit. Der Vergleich
rekonstruiert den Motorgraphen aus geklonten Zellen. Alle Eingriffe
erhalten dieselben Kernimpulse des eingefrorenen Referenzlaufs. Die unveränderte Kopie muss jede
Ankunft und jedes Motorereignis mit Zell-ID und Zeit reproduzieren.
Die Kopien messen die unmittelbare Integration der Eingänge.
Die entstehenden Motorimpulse werden in diesem Versuch nicht
in den Kern zurückgekoppelt.

Bei den Motorzellen mit Strukturantrieb über 0,5 liegt keine
erregende Kernzelle im bisherigen Suchradius von 0,25 um die
Motorzelle. Für die Diagnose wurde der bereits projizierende
Kernpartner als Mittelpunkt der Suche verwendet. Als neue
Quelle diente dessen nächster erregender Nachbar innerhalb
des Radius. Verwendet wurden 1 ms Verzögerung und ein
Geburtsgewicht von 0,25. Je nach Variante gilt je Ziel die
verfügbare Reserve bis zum Höchstgewicht 2 als Grenze oder
das ursprüngliche Gewicht wird gleichmäßig aufgeteilt.
[Motorversuch](../examples/motor_growth.rs) ·
[Aufruf und Quellenprüfung](motor_growth.py)

| Eingriff nach Stand 4 | Zusätzliche Kontakte | Motorimpulse | Stille Fenster von 300 | Aktive Motorzellen von 105 |
|---|---:|---:|---:|---:|
| Ursprüngliche Eingänge | 0 | 592 | 44 | 45 |
| Zweite Quelle mit Geburtsgewicht | 105 | 604 | 44 | 46 |
| Zweite Quelle mit begrenztem Zusatzgewicht | 53 | 604 | 44 | 46 |
| Gleiches Zusatzgewicht auf bestehende Wege | 0 | 1.541 | 1 | 53 |
| Bestehendes Gewicht auf jeweils zwei Quellen verteilt | 105 | 777 | 1 | 9 |

Die beiden Vergleiche mit gleichem Zusatzgewicht erhalten je
Ziel dieselbe Summe bis auf Rundung. Das tatsächlich eintreffende
Signal hängt von der Häufigkeit und den Zeiten der Quellimpulse ab.
Bei der Aufteilung ohne Zusatzgewicht liefert eine einzelne
Motorzelle 515 der 777 Impulse. Am früheren Stand erhöht die
Aufteilung die Stille ebenfalls nicht und senkt die Motorimpulse
von 4.883 auf 3.771. Die statisch ergänzte Quelle liefert daher
je nach Ausgangszustand sehr unterschiedliche Ergebnisse. Wie
sich lernfähige neue Wege entwickeln und ob sie Aufgaben besser
lösen, lässt sich an diesen festen Eingangsfolgen noch nicht
bestimmen.
