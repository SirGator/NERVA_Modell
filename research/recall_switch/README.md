# LR-0080 · Wann wirkt lokale Hemmung?

**Erhöhte Hemmung auf den Abrufkopien verbessert die mittlere Trennung
leicht. Ein früherer stabiler Zugang zur zweiten Reihenfolge ließ sich
damit nicht zeigen.** Die vorab festgelegten Anforderungen an den
Gesamteffekt wurden in beiden Serien verfehlt. Besonders aufschlussreich
war die Wiederholung der ersten Erfahrung. Selbst dort verloren viele
Zellen ihre ursprüngliche Exklusivität, indem sie auf beide
Reihenfolgen antworteten.

[Plan vor dem Datenlauf](PLAN.md) · [Rust-Versuch](../examples/recall_switch.rs) ·
[Auswertung](analyze.py) · [Kriterien](results/gates.csv) ·
[Übersicht](results/summary.csv) · [Intervalle](results/effects.csv)

## Was der Eingriff isoliert

Wir kreuzten pro Serie acht neue Netzstarts mit vier neuen Belegungen
der Eingänge. Alle 32 Kombinationen erhielten alle Eingriffe. Das
Gewebe bestand aus 256 stationären Zellen mit 2.048 Kontakten. Es lernte
lokal durch Paar-STDP wie im Vergleich ohne Energiedeckel von
[LR-0079](../separation/). Die hier verwendete native Simulation führt
keine AESM-Konten. Die Übertragbarkeit auf den damaligen Hauptarm mit
begrenztem Nachschub bleibt offen.

Die erste Ziffer steht für die Hemmung während der gesamten
Vorgeschichte, einschließlich Ruhe und Störung, die zweite für den
Abruf. 0 bedeutet Gewicht 0,48 und 1 bedeutet 0,84 auf vorhandenen
hemmenden Kontakten bis Abstand 0,9 zwischen den 192 Zellen außerhalb
der Eingänge. Für jeden fortgesetzten Lauf erzeugte Rust an 22 Stellen
isolierte Kopien für beide Stärken und Reizrichtungen. Gemessen wurde,
welche der 192 Zellen mindestens einmal in 32 ms feuerten. Beide
Richtungen starteten mit demselben vorherigen Zustand. Die Kopien
lernten nicht. An keiner Messgrenze standen Zustellungen der ausgewählten
Kanten aus. Ein Rust-Test prüft die Bytegleichheit des gesamten
fortgesetzten Zustands vor und nach den Kopien.

01 gegen 00 isoliert die akute Wirkung beim Abruf. 10 gegen 00 erfasst
alle Folgen der stärkeren Hemmung in der Vorgeschichte, darunter
veränderte Spikes, Restaktivität und Gewichte. Dieser Kontrast isoliert
keine einzelne synaptische Ursache. Die Auswertung erhält die
Ereignisse nach Abschluss des Laufs. Sie beeinflusst weder Impulsfolge
noch Plastizität.

## Trennung und Neuerwerb

S ist der Anteil der ausschließlich auf A oder ausschließlich auf B
antwortenden Zellen an der Vereinigung. Bei Stille einer Richtung ist
S null. Die Tabelle gibt nach acht simultanen Störreizen Mittelwerte in
Prozent an. Gemeinsamer Erfolg verlangt mindestens je eine neue
A- und B-Kennung, beide robust bis zur Auslassungsprobe. Die Kriterien
lassen vor Ende des zweiten Blocks vorübergehende Verluste zu.

| Eingriff A/B | S Serie 1 | S Serie 2 | Gemeinsam Serie 1 | Gemeinsam Serie 2 |
|---|---:|---:|---:|---:|
| 00 | 21,97 | 28,46 | 9/32 | 11/32 |
| 01 | 23,65 | 29,29 | 10/32 | 11/32 |
| 10 | 22,79 | 28,58 | 7/32 | 11/32 |
| 11 | 23,68 | 29,04 | 8/32 | 11/32 |

Gepaarte Differenzen in Prozentpunkten mit 95-%-Perzentilintervallen
aus 4.000 gekreuzten Bootstrapziehungen über Netzstarts und
Eingangsbelegungen. Die wenigen Quellen begrenzen die Aussagekraft.
Alle zusätzlichen Kontraste sind explorativ.

| Differenz | Serie 1 | Serie 2 |
|---|---:|---:|
| S, 01 gegenüber 00 | +1,68 [0,42 bis 2,82] | +0,83 [−0,04 bis 1,80] |
| S abzüglich S vor A, gleicher Kontrast | +1,09 [−0,65 bis 2,49] | +0,58 [−0,61 bis 1,79] |
| S, 10 gegenüber 00 | +0,82 [−0,82 bis 2,26] | +0,12 [−0,89 bis 0,99] |
| S, 11 gegenüber 10 | +0,89 [−0,02 bis 1,76] | +0,46 [−0,49 bis 1,32] |
| Wechselwirkung 11 − 10 − 01 + 00 | −0,79 [−1,65 bis 0,09] | −0,37 [−1,14 bis 0,49] |
| Anteil robuster an neuen A-Kennungen, 01 gegenüber 00 | +0,40 [−1,00 bis 2,11] | −0,39 [−1,69 bis 0,42] |

S lag bereits vor A bei 52,60 bzw. 51,26 % in 01 und fiel im Laufe
der Erfahrung ab. Das vorab geforderte Plus von drei Prozentpunkten
gegenüber 00 wurde verfehlt. Die Toleranz beim A-Erhalt wurde in beiden Serien
eingehalten. In 01 blieben 30/408 bzw. 33/320 neue A-Kennungen robust,
in 00 waren es 29/417 bzw. 35/327. Das sind Summen von Zellfällen
innerhalb von Sitzungen. Die wenigen erhaltenen Kennungen begrenzen
die praktische Bedeutung der kleinen Anteilsdifferenz.

Beim gemeinsamen Erfolg erreichten A/A, eingefrorene Gewichte und
zufällige Hemmung in 01 jeweils 3, 0 und 8 von 32 Sitzungen der ersten
Serie und 1, 0 und 9 der zweiten. Nur gegenüber eingefrorenen Gewichten
war die untere Intervallgrenze in beiden Serien positiv. Die
eingefrorenen Netze hatten keine neuen A-Kennungen und damit einen
undefinierten Erhaltungsanteil. Ihre mittlere Trennung nach Störung
lag dennoch bei 52,52 bzw. 51,35 %. Die Zufallskontrolle stärkte
genauso viele hemmende Kontakte. 2.432 von 5.619 bzw. 2.576 von 6.030
dieser Kontaktfälle gehörten auch zur lokalen Auswahl. Länge,
Quellaktivität und Nähe zu Eingängen waren nicht angeglichen.

## Wo die A-Exklusivität erstmals verloren ging

[Verlauf pro Fenster](results/course.csv). Jede Kennung zählt beim
ersten Verlust genau einmal. Eine spätere Rückkehr kann vorübergehend
sein. Die letzten beiden Spalten beziehen sich auf die 16 Fenster des
zweiten Blocks, vor der anschließenden Ruhe.

| Serie und Verlauf | Neu A | Beide | Still | Nur B | Durchgehend A | Später erneut nur A |
|---|---:|---:|---:|---:|---:|---:|
| 1 · A/B 00 | 417 | 224 | 46 | 1 | 146 | 47 |
| 1 · A/B 01 | 408 | 219 | 43 | 1 | 145 | 41 |
| 1 · A/A 00 | 417 | 234 | 14 | 0 | 169 | 25 |
| 2 · A/B 00 | 327 | 148 | 18 | 3 | 158 | 18 |
| 2 · A/B 01 | 320 | 135 | 18 | 3 | 164 | 23 |
| 2 · A/A 00 | 327 | 117 | 22 | 4 | 184 | 28 |

In der ersten B-Probe von 00 verloren bereits 27/417 bzw. 17/327
Kennungen ihre Exklusivität. Die häufigste Verlustart blieb die
Doppelantwort, auch nach weiterem A-Training. Ein gemeinsames
Antwortmuster allein erlaubt daher keinen Schluss auf eine spezifische
Überschreibung durch B.

Der Abruf beeinflusst bereits die Auswahl neuer Kennungen. Für die
390 bzw. 312 Kennungen, die in 00 **und** 01 die A-Vorbedingungen
erfüllten, blieb die A-Exklusivität in 00 bei 138 bzw. 153 und in 01
bei 144 bzw. 160 durchgehend erhalten. Diese kleine Differenz im
zweiten Block überstand die späteren Prüfungen im Gesamtkollektiv
nicht verlässlich.

## War B früher stabil verfügbar?

Die strengere Diagnose verlangt eine bis zur letzten Prüfung
durchgehend erhaltene neue A-Kennung. Hinzu kommt eine neue B-Kennung,
die ab dem angegebenen Fenster bis einschließlich Auslassung
durchgehend exklusiv blieb. Die Zahlen sind kumulative Sitzungen je
32. Die Zeit wird rückblickend aus den Proben bestimmt.

| Serie und Eingriff | Bis 4 | Bis 8 | Bis 12 | Bis 16 | Nicht erreicht |
|---|---:|---:|---:|---:|---:|
| 1 · 00 und 01 jeweils | 2 | 3 | 7 | 9 | 23 |
| 1 · 10 | 3 | 4 | 6 | 7 | 25 |
| 1 · 11 | 3 | 4 | 7 | 8 | 24 |
| 2 · alle vier jeweils | 2 | 5 | 10 | 11 | 21 |

In nur einer Sitzung unterschieden sich die exakten Zeiten von 00
und 01. Mit stärkerem Abruf verschob sich der Zeitpunkt von Fenster
10 auf 11. Auch ein früherer Abruf hätte nur eine Veränderung der
Sichtbarkeit gezeigt, da beide Proben dieselbe Lernhistorie haben.

[Akuter Wechsel nach Störung](results/switch.csv). Bei 28/32 bzw.
27/32 Sitzungen von 00 zu 01 waren die Antworten für jede Richtung
Teilmengen der vorherigen Antworten. Darunter verbesserte sich S in
23 bzw. 14 und verschlechterte sich in 4 bzw. 10 Sitzungen. Die
übrigen Teilmengen hatten unverändertes S. Bei 4 bzw. 5 Sitzungen kam
in mindestens einer Richtung Aktivität hinzu. Auch stärkere Hemmung
kann in diesem rekurrenten Netz eine andere aktive Gruppe erzeugen.
Bei gültigen Teilmengen stimmt das Vorzeichen der Änderung von S immer
mit der im Plan angegebenen ganzzahligen Bilanz überein.

**Folgeversuch.** Ab derselben Kopie nach der ersten Ruhephase die
Paarregel ausschließlich im zweiten Block ein- oder ausschalten,
gekreuzt mit B, A und gleicher Hintergrundanregung ohne Richtungspulse.
Nach jedem Fenster neben der sofortigen Probe eine Kopie nach
festgelegter Abklingzeit auswerten. Falls Doppelantworten bei
eingefrorenen Gewichten nach dem Abklingen verschwinden, spricht das
für einen Beitrag des kurzfristigen Zustands. Bleiben sie überwiegend
bei aktiver Paarregel bestehen, ist ein Eingriff in die zeitliche
Plastizität gezielter begründet. Externe Richtungspräferenzen belegen
weder eine eigenständige Handlung noch semantische Generalisierung.

## Reproduktion

Ab `NERVA_Modell/research` auf Linux, mit benachbartem `NERVA`,
lokalem Cargo-Cache, Python und NumPy. Der optionale Ausgabeordner muss
neu sein.

```bash
PYTHON=python3 WORKERS=4 bash recall_switch/verify.sh /tmp/nerva-recall-switch
```

Der vollständige Vergleich prüft zwei Rust-Tests, 512 Verlaufshashes
und alle deterministischen Tabellen. Er prüft die Ausgangsgeometrie,
Hemmungsstärken und Zeitfenster, die Übereinstimmung der A/A- und
A/B-Vorgeschichten bis vor B sowie die technische Wiederholung von
00 bei zufälliger Kantenauswahl. Alle Verläufe wurden ausgewertet.

Die [Daten](results/) umfassen 25.600 fortgesetzte Fenster in
`windows`, 22.528 Probe-Paare in `probes`, 11.264 akute Vergleiche in
`acute` und 1.024 Auswertungen in `runs`. `identities` und `losses`
verwenden hexadezimale Masken mit Bit i für Zellkennung i. `own`
verwendet die Kennungen des jeweiligen Abrufs, `common` die bei beiden
Abrufen derselben Vorgeschichte neuen A-Kennungen. `post` ist die 16.
Probe im zweiten Block. `first` bleibt leer, falls die strengere
Bedingung unerreicht blieb. `summary` summiert Zählwerte und mittelt
S und dessen Veränderung. `effects` enthält Differenzen pro Sitzung
bzw. der Quotienten aus Summen. Undefinierte Bootstrapziehungen sind
gesondert gezählt.

Das Manifest dokumentiert die drei Basiscommits, zusätzliche Quellhashes,
Build, Ausführungsgrenzen und sämtliche Eingaben. Laufzeiten, Speicher
und Buildumgebung sind vom deterministischen Vergleich ausgenommen.
Die lokalen Rohdaten mit Start- und Endgraphen sowie Spikezeiten liegen
unter `Messungen/Beobachtung/20261212/DebianEntwicklung/RecallSwitch-01`.
Der Erstlauf `study` und das dokumentierte Replay `final/raw` liefern
dieselben 512 Ausgabehashes. Vor dem Replay wurden die Auswertung
um Verlaufstabellen und technische Prüfungen sowie das Manifest um
Prüfsummen ergänzt. Das Reiz- und Versuchsprotokoll blieb unverändert.
Für das Replay wurden insgesamt 104,8 CPU-Sekunden und maximal
71.712 KiB pro Rust-Prozess gemessen.
