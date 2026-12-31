# Warum wird NERVA bei weiterem Lernen stiller?

**Debian-Linie `free01` · 31. Dezember 2026**

[Längerer Vergleich und motorische Gegenproben](RATE_COMPARISON.md) ·
[Verlauf und frühere Kontrollen](LINE_RESEARCH.md) ·
[Versuchsplan](ATTENUATION_PLAN.md) · [Tabellen](attenuation.json.gz) ·
[Nachprüfung](attenuation.py) · [Mathematik der Abbauregel](https://github.com/SirGator/NERVA_Math/blob/ae921f7/research/validation/SensoryPolarity.md)

**Der stärkste getestete Einfluss auf die Kernaktivität sind die
visuellen Eingangsgewichte.** Die Paar-STDP schwächt sie über
1.800 Sekunden Modellzeit netto um 79,14 % ab. Auf dem späten
Netz lassen sich bei denselben Bildern allein durch Rückgabe der
früheren Sehgewichte wieder viele Entladungen auslösen. In umgekehrter
Richtung dämpfen die späten Gewichte schon den frühen Kern.

Zwei weitere Effekte verstärken den Rückgang bis zur Motorik.
Hemmende Kernkontakte bleiben während des Umbaus erhalten, während
viele erregende wegfallen. Außerdem feuern vor allem die Quellen,
deren Verbindungen zur Motorik besonders schwach geworden sind.
Die Eingriffe unten trennen diese Effekte an identischen Ausgangszuständen.
Sie liefern keine addierbaren Prozentanteile und sagen noch nichts
über die Zweckmäßigkeit der zusätzlichen Aktionen aus.

## Was an der Motorik tatsächlich ausbleibt

Die ersten 4.000 Fenster des laufenden fünften Abschnitts umfassen
zwei Phasen mit freigegebener Motorik und 200 s Modellzeit.
In **297 Fenstern (7,43 %)**
schweigen die Motorzellen. In jedem Fenster kommt mindestens ein
Signal bei ihnen an. [Die Rekonstruktion](motor_path.py) überprüft
alle 105 direkten Wege, die Verzögerung von 1 ms und die Ausgabe
mit 1 µs Laufzeit über die Abschnittsgrenzen hinweg. Die Kamerabilder
und die Aktionsfolgen bleiben lokal.

**Spätere Zwischenablesung.** In den Fenstern 6.001–8.000 des
fünften Abschnitts bleiben 541 von 2.000 Fenstern ohne Motorimpuls.
In den folgenden 1.000 Fenstern bis 2.392,65 s sind es 441. Bei diesem
Phasenwechsel sinkt auch die Zahl der visuellen Entladungen von
836,04 auf 634,23 pro Fenster. Der aktuelle Ausschlag lässt sich
deshalb nicht allein dem Alter zuschreiben. Die Strukturaufnahme
13 Fenster vor dem Ende dieses Ausschnitts zeigt eine visuelle
Gewichtssumme von 130,88. Diese zusätzliche Ablesung ist separat
von den kontrollierten Versuchen und dem kompakten Archiv. Sie
verwendet die ersten 9.000 Zeilen von `guarded/segment-0005/journal.jsonl`
mit SHA-256 `8cf7c716b0d1e9f25d502727463497f45d7b8e5ec2f082e62522716f00c4dfb8`.
Gezählt wurden die Nullen in `regions[9][0]`. Die externe Motorsperre
in den Fenstern 4.001–6.000 ist in diesen Vergleichen ausgelassen.

In den beiden Hälften der freien Schlussphase von Abschnitt 4
steigt der Anteil stiller Fenster von 5,9 auf 12,1 %. Bei gleicher
Verteilung der Kernimpulszahl verbleiben 7,84 gegenüber 9,06 %.
Dafür erhalten die beiden Hälften pro exakter Impulszahl das kleinere
der beiden beobachteten Vorkommen als gemeinsames Gewicht, zusammen
692 je Hälfte. Beim Vergleich der Abschnitte 3 und 4 bei gleicher
Phase und Kernimpulszahl beträgt das Überlappungsgewicht dagegen
nur zwei. Dieser Vergleich ist kaum aussagekräftig. Im fünften
Abschnitt verläuft der kurzfristige Trend je nach Phase in
unterschiedliche Richtungen.

Bei gleicher Verteilung der Kernimpulszahl in der Schlussphase von
Abschnitt 4 unterscheiden sich die 180 stillen Fenster von Fenstern
mit Motoraktivität in drei Punkten.

| Mittel je 50 ms | Still | Mit Motorimpuls |
|---|---:|---:|
| Impulse im Kern | 70,38 | 70,38 |
| Aktive Kernzellen mit direktem Motorweg | 6,53 | 8,57 |
| Ankünfte bei Motorzellen | 18,82 | 20,26 |
| Summe der eintreffenden Amplituden | 6,61 | 10,27 |

Diese Gegenüberstellung ist beobachtend. Zur Prüfung der Ursachen
dienen die folgenden Eingriffe.

## Gleicher Ausgangszustand, gleiche Eingangssignale

Vier vollständige neuronale Sicherungen derselben Linie. Jeweils die
ersten 200 danach protokollierten Fenster, also zehn Sekunden reale
Bilderfahrung in Modellzeit. Der [Leser](attenuation_replay.py)
prüft Bilder, Zeit, Modellstand und ursprüngliche Rückmeldungen.
Die [Wiederholung](../examples/observe/attenuation.rs) vergleicht
alle externen visuellen Ereignisse innerhalb eines Alters nach
Zeit, Empfänger und Amplitude. Die unberührte Kopie muss unter
anderem die Kernimpulszahl, alle 105 Ausgabekanäle, Tastenauswahl
und Strukturänderungszahlen der Aufzeichnung reproduzieren.
Jede Kopie erhält immer die aufgezeichnete physische Rückmeldung.
Ihre eigene Ausgabe gelangt nie an die VM.

Für die folgenden Kontraste ruhen Gewichtslernen, Homöostase und
Strukturumbau auf den Kopien. Die neuronale Dynamik einschließlich
der visuellen Belichtungsregel und der internen Rückkopplung läuft
weiter. Vergleichsbasis ist jeweils die ebenso eingefrorene Kopie.
Die Bildfolgen unterscheiden sich zwischen den Altersstufen. Alle
Kausalaussagen vergleichen Zweige innerhalb derselben Altersstufe.

### 1. Was die Sehgewichte bewirken

Nur die 1.024 Gewichte vom Sensor zum Kern wechseln. Identische IDs,
Endpunkte und Verzögerungen sind Voraussetzung. Bereits versandte
Impulse behalten ihre Amplituden. Die mittlere Stufe liegt bei jedem
einzelnen Kontakt genau zwischen beiden Gewichten, bis auf Rundung.

| Empfänger in s | Spender in s | Ursprüngliche Gewichtssumme | Kernimpulse unverändert | Halber Austausch | Vollständiger Austausch |
|---|---:|---:|---:|---:|---:|
| 142,65 | 1.942,65 | 692,545 | 734,92 | 365,30 | 47,95 |
| 742,65 | 142,65 | 358,424 | 393,63 | 780,79 | 1.024,14 |
| 1.342,65 | 142,65 | 204,637 | 154,45 | 626,43 | 924,51 |
| 1.942,65 | 142,65 | 144,456 | 71,39 | 498,92 | 829,63 |

Alle Impulszahlen sind Mittelwerte je 50 ms. Der Effekt besteht in
beiden Richtungen und bleibt in der zweiten Hälfte der Wiederholung
bestehen. Das späte Netz mit frühen Sehgewichten kann sogar stärker
feuern als die frühe Referenz. Die [frühere Untersuchung der
Bildinformation](LINE_RESEARCH.md#was-verändern-stdp-und-ältere-gewichte)
zeigt, warum eine solche Zunahme allein kein Erfolgskriterium ist.

### 2. Warum die Sehgewichte abnehmen

Die [unabhängige Nachrechnung](visual_drift.py) beginnt mit den
ursprünglichen 1.024 Kontaktgewichten. Sie übernimmt aus allen 38.853
Fenstern die aufgezeichneten Impulszeiten, berücksichtigt 1 ms
Laufzeit und führt die jeweilige letzte Ankunft und den letzten
Zielimpuls auch über Fenstergrenzen fort. Die Regel verwendet eine
Zeitkonstante von 20 ms, eine obere Zeitgrenze von 100 ms mit
abfallendem Rand und weiche Gewichtsgrenzen. Die
[Amplituden](../../Modell/src/model.rs#L436-L443) betragen 0,00010
für Verstärkung und 0,00012 für Abschwächung. Bei gleichem Abstand
ist der negative Beitrag damit 20 % größer. Die Paarhäufigkeiten
und Zeitabstände sind ebenfalls entscheidend.

| Abschnitt | Positive Beiträge | Negative Beträge | Bilanz vor Begrenzung | Bilanz nach Begrenzung | Gewichte unter 0,01 am Ende |
|---|---:|---:|---:|---:|---:|
| 2 | 1.853,64 | 2.202,76 | −349,12 | −334,12 | 128 |
| 3 | 717,99 | 952,22 | −234,23 | −153,79 | 451 |
| 4 | 334,64 | 440,88 | −106,24 | −60,18 | 565 |

Alle Sehkontakte bleiben strukturell vorhanden. 293 erreichen in der
Nachrechnung am vierten Stand den numerischen Wert null. An 1.950
verglichenen Strukturständen liegt der größte absolute Fehler einer
räumlichen Gewichtssumme unter 0,000005. Die vier Endwerte stimmen
auch mit den Gewichten aus den vollständigen Checkpoints bis auf
weniger als 0,0001 überein.

Zwei Kontrollen halten die Impulszahlen rechnerisch fest. Bei
gleich großen positiven und negativen Amplituden läge die Bilanz
vor Begrenzung bei +18,01, −75,53 und −32,76. Die Asymmetrie der
Schrittweiten erklärt den Verlust daher nur teilweise. Eine zyklische
Verschiebung der Kernimpulse um 25 ms innerhalb jedes 50-ms-Fensters
ergibt −575,34, −337,56 und −156,22. Die echte zeitliche Kopplung
wirkt dem Verlust im Vergleich zu dieser Verschiebung entgegen.
Beide Rechnungen lassen die spätere Dynamik unverändert und sind
keine Simulation einer neu gelernten Entwicklungslinie.

### 3. Warum das Wachstum den Rückgang nicht ausgleicht

Das Modell erlaubt neue Kernkontakte beider Vorzeichen. Zur
[Nutzenmessung](../../Modell/src/model.rs#L508-L519) verwendet es
`ExcitatoryCausalUtility`. Diese Regel kann ein Feuern nach einer
erregenden Ankunft bewerten. Der Nutzen einer Hemmung lässt sich
damit nicht feststellen. Die [Abbauregel](https://github.com/SirGator/NERVA/blob/4f2a8de084ebab9c90eb8ce10b8d6f9ae9946d51/src/development/pruning.rs#L269-L295)
schützt deshalb alle hemmenden Kontakte vor dieser Art von Abbau.

| Gesicherter Stand | Erregend | Hemmend | Anteil hemmend | Neu erregend / hemmend im Abschnitt | Abgebaut |
|---|---:|---:|---:|---:|---:|
| 1 | 1.654 | 390 | 19,1 % | 0 / 0 | 0 |
| 2 | 1.079 | 407 | 27,4 % | 26 / 17 | 601 |
| 3 | 232 | 509 | 68,7 % | 882 / 102 | 1.729 |
| 4 | 133 | 650 | 83,0 % | 2.746 / 141 | 2.845 |

Die Zählung betrifft nur Verbindungen zwischen Kernzellen.
Von Stand 1 bis 4 entstanden 3.654 erregende Kontakte und 5.175
verschwanden. Alle 390 früheren hemmenden Kontakte und alle 260
neu hinzugekommenen waren am vierten Stand vorhanden. Die Summe
von 783 verdeckt diese entgegengesetzten Verläufe.

**Formal bewiesen.** Bei fester Zellzuordnung und Polarität und
ausschließlich diesem Abbau kann die absolute Zahl hemmender
Kontakte nur steigen oder gleich bleiben. Der Anteil hängt zusätzlich
von der erregenden Population ab. [Lean](https://github.com/SirGator/NERVA_Math/blob/ae921f7/research/validation/CheckSensoryPolarity.lean)
beweist die Bilanz und die genaue Bedingung für einen steigenden
Anteil. Das ist ein Satz über das Zählmodell mit diesen Annahmen.
Die Wirkung auf die Entladungen wurde separat getestet.

| Blockierte Kernkontakte am vierten Stand | Anzahl | Kernimpulse je 50 ms | Motorimpulse je 50 ms | Fenster ohne Motorimpuls | Fenster ohne Vorschlag |
|---|---:|---:|---:|---:|---:|
| Keine | 0 | 71,39 | 2,02 | 28 | 28 |
| Nur nach Stand 1 hinzugekommene hemmende | 260 | 85,70 | 6,45 | 0 | 1 |
| Nur schon bei Stand 1 vorhandene hemmende | 390 | 105,02 | 10,91 | 0 | 0 |
| Alle hemmenden | 650 | 132,35 | 19,07 | 0 | 0 |
| Alle erregenden | 133 | 66,62 | 1,62 | 37 | 38 |
| Alle | 783 | 115,89 | 16,20 | 0 | 0 |

Die Blockade aller Kernkontakte dämpft am ersten Stand die
Kernaktivität von 734,92 auf 620,94. Am vierten Stand kehrt sich
die Richtung um. Die getrennten Blockaden nach Vorzeichen und
Alter sind explorative Anschlussprüfungen. Beim Abschalten der
260 neuen hemmenden Kontakte wird kein bereits unterwegs befindlicher
Impuls abgebrochen. In der zweiten Hälfte der Wiederholung steigt die
Motoraktivität durch diese Blockade von 1,87 auf 6,38. Die bei
Stand 1 leere Kontrollblockade ändert keine Messwerte.
Der Versuch prüft die jetzige Wirkung dieser Kontakte. Wie sich
das Netz ohne ihre frühere Bildung entwickelt hätte, bleibt offen.

### 4. Warum eine höhere Motorgewichtssumme nicht schützt

Jede der 105 Motorzellen erhält genau einen direkten Eingang aus
dem Kern. Die 105 verschiedenen Quellen feuern sehr unterschiedlich.
Bei einem Gewicht wᵢ und nᵢ Impulsen der Quelle i beschreibt
`Σ nᵢ wᵢ / Σ nᵢ` das mittlere Gewicht je gesendetem Impuls.
Die Rechnung hält die Impulszahlen des eingefrorenen Empfängers
konstant und lässt räumliche Dämpfung und Laufzeit außen vor.

| Stand | Mittel aller 105 Gewichte | Mittel je Impuls | Im ganzen Versuch aktive Quellen von 105 |
|---|---:|---:|---:|
| 1 | 1,231 | 1,231 | 105 |
| 2 | 1,535 | 1,199 | 105 |
| 3 | 1,623 | 0,888 | 94 |
| 4 | 1,644 | 0,561 | 58 |

Die häufig aktiven Quellen nutzen am späten Stand überwiegend
schwache Wege. Mit den ersten Gewichten ergäbe sich bei denselben
Quellimpulsen ein Mittel von 1,256. Die folgenden Eingriffe lassen
auch die neuronale Rückwirkung auf den Kern zu.

| Eingriff am vierten Stand | Kernimpulse je 50 ms | Motorimpulse je 50 ms | Stille Fenster von 200 | Ohne Vorschlag |
|---|---:|---:|---:|---:|
| Keiner, eingefrorene Referenz | 71,39 | 2,02 | 28 | 28 |
| Motorischer Eigenstrom von −10 auf 0 | 71,52 | 2,98 | 16 | 17 |
| Frühe Motorgewichte | 72,65 | 9,00 | 0 | 0 |
| Jedes Motorgewicht auf den späten Mittelwert | 74,80 | 17,24 | 0 | 1 |
| Frühe Sehgewichte | 829,63 | 211,37 | 0 | 0 |
| Frühe Sehgewichte und motorischer Eigenstrom 0 | 832,94 | 222,93 | 0 | 0 |

Die gleichmäßige Verteilung erhält die Gewichtssumme bis auf Rundung.
Sie steigert die Motoraktivität am vierten Stand, während sie am
ersten Stand die Aktivität von 157,78 auf 130,60 senkt. Diese
Gegenprobe belegt die Bedeutung der Gewichtsverteilung. Sie ist
keine Empfehlung, die Gewichte dauerhaft gleichzusetzen.

**Warum greift die Homöostase nicht stärker ein?** Bei Stand 4 haben
alle 105 Motorzellen einen Eigenstrom von −10. Bei 102 liegen sowohl
die lokale Schätzung des Eingangs unter 50 als auch die
Feuerratenschätzung unter 8 Hz. In diesem Fall fordert die
[Regel](https://github.com/SirGator/NERVA/blob/4f2a8de084ebab9c90eb8ce10b8d6f9ae9946d51/src/learning/homeostasis.rs#L154-L197)
mehr strukturellen Eingang an. Der Eigenstrom wird bei zu geringem
Eingang auch bei niedriger Feuerrate nicht erhöht.
[Neue Eingänge sucht das Modell nur für Kernzellen](../../Modell/src/model.rs#L1462-L1478).
Die Motorzellen können diese Anforderung daher nicht direkt über
den Strukturumbau erfüllen. Die Schätzwerte sind Momentaufnahmen.
Das Anheben des Eigenstroms allein reicht im Versuch nicht aus.

In den Wiederholungen zählen Motorimpulse am Ausgang nach 1 µs
Laufzeit. Der Desktopfilter kann bei vorhandenen Impulsen alle
Vorschläge verwerfen. Die Beobachtungsanalyse oben zählt die
Entladungen an der Zelle selbst.

## Was die vorhandene Ratenkorrektur leisten kann

In der nächsten Kontrolle bleibt der Graph fest und die Homöostase
ruht. Auf zwei Kopien wird Paar-STDP mit derselben Umschaltung
aktiviert. Die vorhandene [Ratenkorrektur](https://github.com/SirGator/NERVA/blob/4f2a8de084ebab9c90eb8ce10b8d6f9ae9946d51/src/learning/pair_stdp.rs#L636-L656)
zieht bei einer Kopie einen aus lokalen Raten geschätzten
Hintergrundbeitrag ab. Die Schätzung beginnt bei der Umschaltung,
mit 2 s Zeitkonstante. Sie wirkt auf das gesamte Paarlernen.

| Änderung der visuellen Gewichtssumme in 10 s | Stand 1 | Stand 2 | Stand 3 | Stand 4 |
|---|---:|---:|---:|---:|
| Unberührte Wiederholung mit allen Mechanismen | −1,133 | −5,947 | −1,390 | −0,456 |
| Nur Paar-STDP | −1,138 | −5,918 | −1,388 | −0,460 |
| Paar-STDP mit Ratenkorrektur | +0,616 | −1,437 | −0,035 | +0,061 |

Die Korrektur verschiebt in allen vier kurzen Vergleichen die
Gewichtsbilanz nach oben. Sie stellt am vierten Stand die schon
verlorene Aktivität nicht wieder her. Ohne und mit Korrektur
liegen die Motorimpulse je 50 ms bei 1,98 und 2,02.
Die Wirkung über Lernphasen und auf auslesbare Information bleibt
ungeprüft.

**Eine wichtige Einschränkung früherer Vergleiche.** Die gewöhnliche
Abschaltung des Lernens bei weiterlaufender Entwicklung beeinflusst
auch die Aktualisierung der synaptischen Nutzenwerte. Auf der frühen
Kopie verschwinden dabei in den ersten 2,5 s alle 1.654 erregenden
Kernkontakte. Auf der unberührten Kopie verschwindet in den gesamten
zehn Sekunden kein Kontakt. Dieser Vergleich vermischt Lernen und
Abbau. Für die isolierte Wirkung des Paarlernens ist der Vergleich
auf festem Graphen aussagekräftiger.

## Konsequenz für die nächste Prüfung

Auf Kopien eines frühen Zustands die vorhandene Ratenkorrektur
über eine längere identische Bildfolge testen. Prüfen, ob mehr
erregende Kontakte überleben und bei gleicher Reizverteilung
mehr Information auslesbar bleibt. Die Dunkel- und Rückkehrproben
sowie die Zahl blockierter Bewegungen als unabhängige Kontrollen
beibehalten. Die Vermutung, schwächerer visueller Antrieb fördere
über weniger Zielimpulse weiteren Abbau, ist plausibel. Für einen
Nachweis muss der längere Vergleich die zeitliche Rückkopplung
zwischen den beiden Prozessen direkt prüfen.

Die Hauptlinie bleibt unverändert. Kein Eingriff rechtfertigt bisher
eine dauerhafte Änderung der Architektur, des Lernens oder der
Ausgabe. Die Mehrfachmessungen stammen aus einer einzigen Linie.

## Nachprüfung

Aus `NERVA_Modell/research` mit NumPy und Pillow. Die öffentlichen
Tabellen enthalten Summen, Messblöcke und Quellgewichte. Der
[Prüfer](attenuation.py) gleicht die vier Modellstände mit den
früheren Archiven ab und kontrolliert unter anderem Gewichtsbilanzen,
Blockaden, Ausgangsgewichte und die nach Aktivität gewichteten Mittel.

```bash
python3 -B -m observatory.attenuation
python3 -B -m unittest discover -s observatory -t .
```

Eine vollständige Wiederholung erfordert die [lokalen Aufzeichnungen
und Build-Voraussetzungen](LINE_RESEARCH.md#fortführung-und-nachprüfung).
Beide Ausschnitte von Abschnitt 5 bleiben auf die vorgegebenen
ersten 200 bzw. 4.000 Fenster begrenzt. Die Abschnitte überlappen
einander und sind keine unabhängigen Stichproben. Für die
Wiederholung ein neues Ausgabeverzeichnis angeben.

```bash
OUT="$PWD/../../.nerva-runs/free01"
export OPENBLAS_NUM_THREADS=1
python3 -B -S -m sensory_model.build --observer --offline --test
python3 -B -m observatory.visual_drift "$OUT"
python3 -B -m observatory.motor_path "$OUT"
python3 -B -m observatory.attenuation_replay "$OUT" target/attenuation-replica
python3 -B -m observatory.attenuation --assemble target/attenuation-replica \
  --archive target/attenuation-replica/measurements.json.gz
```
