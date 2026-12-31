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

## Ratenkorrektur über 1.200 Sekunden

Aus demselben Stand bei 142,65 s liefen drei Kopien über denselben
aufgezeichneten Abschnitt. Im Vergleichszweig wurden die Regeln
kurz eingefroren und wieder eingeschaltet. Dadurch wird der Effekt
dieser Umschaltung messbar.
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
48,3 % bei derselben Umschaltung ohne Korrektur. Der unbehandelte Zweig trifft den ursprünglichen Speicherstand
bytegenau. Dasselbe gilt auch am zweiten Messpunkt. Der Vergleich mit derselben Umschaltung kontrolliert die
Änderungen an den Zeitankern der Homöostase, die bei deren
Wiedereinschalten auftreten.

Nach weiteren 600 Sekunden halten alle Zweige ihre bisherigen
Zustände und Lernspuren. Die Ratenkorrektur setzt ihre Schätzung
aus Abschnitt 2 fort. Sie schützt die Sehgewichte teilweise und
erhält in diesem Verlauf den gesamten anfänglichen Kernbestand.

| Messung nach insgesamt 1.200 s | Unverändert | Umschaltung ohne Korrektur | Umschaltung mit Korrektur |
|---|---:|---:|---:|
| Summe der 1.024 Sehgewichte | 204,64 | 205,52 | 398,93 |
| Sehgewichte unter 0,01 | 451 | 453 | 103 |
| Erregende Kernkontakte | 232 | 233 | 1.654 |
| Hemmende Kernkontakte | 509 | 517 | 390 |
| Neue / entfernte Kernkontakte im zweiten Abschnitt | 984 / 1.729 | 935 / 1.681 | 0 / 0 |
| Kernimpulse je 50 ms mit freigegebener Motorik im zweiten Abschnitt | 239,37 | 239,00 | 1.048,04 |
| Motorimpulse je 50 ms mit freigegebener Motorik im zweiten Abschnitt | 33,92 | 33,50 | 295,60 |

Die Summe der Sehgewichte verliert über beide Abschnitte 42,4 %
mit Korrektur und 70,3 % bei derselben Umschaltung ohne Korrektur.
Strukturentwicklung blieb im korrigierten Zweig eingeschaltet.
Trotzdem erschienen in 24.000 Fenstern weder Zugänge noch
Abgänge im Kern. Dies beobachteten wir bei festen Bildfolgen und
Rückmeldungen. Das Verhalten in einer durch die eigenen
Handlungen tatsächlich veränderten Umwelt wurde hier nicht gemessen.

## Ist die hellere Bildhälfte im Kern besser auslesbar?

Die Auslese wird mit 24 Bildpaaren aus Abschnitt 2 kalibriert.
24 weitere Paare aus Abschnitt 4 dienen der Prüfung. Jedes Paar
enthält ein reales Bild und die Variante mit vertauschten Hälften.
Die Klassen sind gleich groß. Beide Orientierungen fehlen als
exakte RGB-Dateiinhalte bis einschließlich Abschnitt 3. Ähnliche
Szenen kommen vor. Die Prüfungen beginnen nach derselben Folge
von 96 älteren Bildern. Die Reizmessung selbst friert alle
Lernregeln ein.

Am ersten Messpunkt unterscheiden sich die Ergebnisse mit
und ohne weiteres Gewichtslernen während der 96 Hintergrundbilder.
Mit aktivem Gewichtslernen im Hintergrund erkennt der unveränderte
Zweig das Merkmal in 29 von 48 Fällen. Der Vergleichszweig
erreicht 24, die Ratenkorrektur 31. Vor den 48 Einzelprüfungen
sind in diesen Zweigen 207.658, 206.930 und 1.162.517
Gewichtsänderungen aufgetreten. Es gelangt kein Prüfungssignal
in die Hintergrundfolge. Die hellere Seite ist das Merkmal des
externen Auslesers und wird dem Modell nicht als Sollwert vorgegeben.

Wird das Gewichtslernen für den Hintergrund ausgeschaltet,
während Entwicklung und Homöostase weiterlaufen, sind es
28, 28 und 25 richtige Zuordnungen. Dadurch ändern sich neben
STDP auch die Aktualisierungen der Nutzenwerte für den Abbau.
Mit der festen Kalibrierung des Vergleichszweigs liegt die
Ratenkorrektur in beiden Varianten bei 24. Am Sensor beträgt
die Trefferzahl bei allen Zweigen 42. Die Form der Auslese und
der Zustand unmittelbar vor dem Reiz beeinflussen folglich bereits
diesen einfachen Vergleich. [Experiment](rate_information.py)

Die zusätzliche Kontrolle friert Gewichtslernen, Homöostase und
Strukturumbau auch während der 96 Hintergrundbilder in beiden
Kopien ein. Alle Testbilder und die anfängliche Rückmeldung
bleiben gleich. Die beiden Kontrollarme dieser Messung liefern
identische Daten ohne Gewichts- oder Kontaktänderungen. Bei
14.853 Fenstern ergeben sich 26, 23 und 28 Kern-Treffer. Sechs
Bildpaare verbessern sich und zwei verschlechtern sich gegenüber
dem Zweig mit derselben Umschaltung. Der zweiseitige Anteil der
Paarvertauschungen mit mindestens gleich großem Unterschied
beträgt 0,234. Der fremde, festgehaltene Ausleser erzielt für
den korrigierten Zweig 24 Treffer. Die Resultate stammen aus
24 Bildpaaren mit teils ähnlichen Szenen.

| Weitere Lernphase | Hintergrund der Bildprobe | Unverändert | Umschaltung ohne Korrektur | Umschaltung mit Korrektur |
|---|---|---:|---:|---:|
| 600 s | Lernen und Entwicklung aktiv | 29 | 24 | 31 |
| 600 s | Gewichtslernen aus | 28 | 28 | 25 |
| 600 s | Vollständig eingefroren | 26 | 23 | 28 |
| 1.200 s | Lernen und Entwicklung aktiv | 31 | 28 | 32 |
| 1.200 s | Gewichtslernen aus | 27 | 27 | 25 |
| 1.200 s | Vollständig eingefroren | 29 | 29 | 31 |

Die Tabelle zählt Kern-Treffer von 48 nach eigener Kalibrierung pro
Zweig. Bei vollständig eingefrorenem Hintergrund nach 1.200 s
feuert der korrigierte Kern während der Reizprüfung 48.904-mal und
der Vergleichszweig 6.732-mal. Der Zuwachs beträgt zwei Treffer.
Der Anteil der Paarvertauschungen mit mindestens gleich großem
Trefferunterschied beträgt 0,754. Er ist eine deskriptive Referenz
für diese Aufzeichnung. Die feste Kalibrierung des Vergleichszweigs
erzielt mit Ratenkorrektur in allen sechs Bedingungen 24 von 48
Treffern. Ein stabiler Vorteil bei der Auslesbarkeit bleibt offen.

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

### Verhalten nach einer blockierten Zeigerbewegung

Die früheren Blockadeversuche in je 200 Fenstern lassen sich
nach der aufgezeichneten Rückmeldung über Zeigergrenzen auswerten.
Gezählt wurden Vorschläge für dieselbe Richtung unmittelbar nach
einer blockierten Bewegung. Andere Bewegungen und fehlende
Richtungsvorschläge bilden getrennte Kategorien. Nur die
Rückmeldung der Aufzeichnung wird an alle Kopien weitergereicht.
Die Änderung der nächsten Zeigerposition durch einen Vorschlag
wird in diesem Vergleich nicht simuliert.
[Rekonstruktion](pruning_candidates.py)

| Messpunkt | Fenster mit Rückmeldung | Referenz | Neue hemmende blockiert | Alle hemmenden blockiert | Alle erregenden blockiert |
|---|---:|---:|---:|---:|---:|
| 1 | 23 | 1 | 1 | 0 | 2 |
| 2 | 33 | 3 | 6 | 9 | 5 |
| 3 | 43 | 9 | 22 | 0 | 0 |
| 4 | 12 | 1 | 1 | 0 | 0 |

Jede Zelle in den letzten vier Spalten zählt Wiederholungen
derselben geblockten Richtung. Am dritten Messpunkt ergeben
die 43 Fenster in der Referenz 9 Wiederholungen, 3 andere
Richtungen und 31 ohne Richtungsvorschlag. Bei Blockade aller
hemmenden Kontakte schlägt der Zweig in allen 43 Fenstern eine
andere Richtung vor. Bei Blockade aller erregenden Kontakte
sind es dagegen 5 andere Richtungen und 38 ohne Richtung.
Eine fehlende Wiederholung kann also aus unterschiedlichen
Verhaltensweisen entstehen. Das nachträglich gewählte Merkmal
und die kleinen, aufeinanderfolgenden Stichproben erlauben einen
Vergleich dieser Verläufe. Mehr sinnvolle Handlungen in einer
reagierenden Umgebung müssten separat geprüft werden.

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

## Nachprüfen und wiederholen

Die kompakten Tabellen lassen sich aus einem Checkout ohne
Gastdateien auswerten. Enthalten sind die beiden Versuchsendpunkte,
die Bildtest-Ergebnisse, die Motorversuche, die geprüften Fallzahlen
zum Synapsenabbau und der gesicherte Beobachtungsverlauf.
[Ergebnisarchiv](rate-results.json.gz)

```bash
python3 -B -m observatory.rate_evidence
```

Eine vollständige Wiederholung benötigt die lokalen Debian-Aufnahmen,
die gespeicherten Zustände, die ursprüngliche Beobachterdatei und
die in der [Bauanleitung](LINE_RESEARCH.md#fortführung-und-nachprüfung)
genannten Abhängigkeiten. Die folgenden Befehle laufen aus
`NERVA_Modell/research`. Neue Ausgabeverzeichnisse verwenden.
`target/line-05.json.gz` ist die Zusammenführung aus dem
geschützten Lauf und den separaten Dunkel- und Bildproben.

```bash
OUT="$PWD/../../.nerva-runs/free01"
RUN=target/rate-comparison-replica
export OPENBLAS_NUM_THREADS=1
python3 -B -S -m sensory_model.build --observer --offline --test
python3 -B -S -m sensory_model.build --line-information --offline --test
python3 -B -m observatory.rate_comparison "$OUT" "$RUN"
python3 -B -m observatory.rate_information "$OUT" "$RUN"
python3 -B -m observatory.rate_information "$OUT" "$RUN" --frozen-background
python3 -B -m observatory.motor_growth "$OUT" --build
python3 -B -m observatory.line_series target/line-05.json.gz --assemble "$OUT" --through 5
python3 -B -m observatory.attenuation_replay "$OUT" target/attenuation-rate-replica
mkdir -p target/pruning-candidates
python3 -B -m observatory.pruning_candidates "$OUT" \
  --boundary-replay target/attenuation-rate-replica >target/pruning-candidates/boundary.json
python3 -B -m observatory.rate_evidence --assemble "$RUN" --archive "$RUN/results.json.gz"
```

Die Programme schreiben vollständige Modellkopien und private
Bilddateien nur lokal. Der vollständige Zustand des unbehandelten
Zweigs wird am Ende jedes Abschnitts mit der Aufzeichnung verglichen.
Die Prüfung der eingefrorenen Bildproben bestätigt identische
Antworten beider Hintergrundzweige. Ein Wechsel der Werkzeugkette
kann die Prüfsumme der ausführbaren Programme verändern.
