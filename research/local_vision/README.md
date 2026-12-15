# LR-0080 · Selektivität bei konkurrierenden Nachbarzeichen

**Kein belastbarer Neuerwerb.** Bei gleicher Position und
unveränderten Zielpixeln konnten die Netze zwei Zeichen oft einzeln
und auch in Gesellschaft von `qs` unterscheiden. Die jeweils
selektiven Zellen und Spikezeiten stimmten aber selten überein.
In beiden Serien verfehlten alle zwölf Bedingungen den primären
Endpunkt. Auch ein zweiter Versuch mit zeitlich verteilter
Eingangsladung zeigte keinen belastbaren Lernvorteil.

[Vorabplan](PLAN.md) · [Tabellen](results/summary.csv) ·
[Aktivität](results/activity.csv) · [Vergleiche](results/effects.csv) ·
[Gates](results/gates.json) · [Reproduktion](results/replay.json)

## Was das Gewebe erlebte

Die [physisch aufgenommenen Debian-Reize](../fixed_vision/README.md)
aus LR-0079 wurden aus dem Archiv erneut projiziert. Es gab keinen
neuen VM-Lauf. Jede der beiden Serien verwendet sechs frische
Netzstarts und alle sechs archivierten Paare. Die zwölf Identitäten
und die Projektionen pro Netzstart sind über die Vergleichsarme
gepaart. Jede Sitzung besitzt ihren eigenen Zustand. Der Test
untersucht die Übertragung bekannter Zeichen auf andere Darstellungen.
Er betrifft weder ihre Benennung noch selbstständige Handlungen.

Die [Eingabeprüfung](study.py) weist pixelweise nach, dass beim
Übergang vom Einzelzeichen zu einer zusätzlichen Leerstelle und q
und weiter zu qs dieselben Zielpixel und RGB-Werte erhalten bleiben.
Gegenüber LR-0079 ist damit der Positionswechsel aus dem primären
Vergleich entfernt. Fremdpixel und Gesamtladung nehmen weiterhin
gemeinsam zu. Das Gewebe bekommt alle Unterschiede über
`TiledBranches` bei 1280 × 800 und dreifacher Dosis. Konstante
Rezeptorgewichte, keine Auswahl nach Motiv oder Position.

Der [Rust-Lauf](../examples/local_vision.rs) verwendet die vorhandene
Kette mit 256 Zellen und 2048 Kontakten. S ist das sensorisch
angeregte Viertel, C das für die Hauptmessung gewählte Viertel.
I und T werden ebenfalls vollständig beobachtet. Geometrie, Polarität
und Verzögerungen bleiben gleich. Die drei Varianten vergleichen

- normale Übertragung mit Anfangsgewicht 0,48,
- lokale Kurzzeitdepression an erregenden Kontakten mit anfänglicher
  Freisetzung 1 und 20 ms Erholung,
- verstärkte Hemmung mit Anfangsgewicht 0,64 an hemmenden Kontakten.

Die Freisetzung an der Synapse wirkt erst nach der präsynaptischen
Entladung. Sie kann deren ursprüngliche Auslösung durch einen
starken äußeren Impuls nicht verhindern. Die Wiederholung derselben
Anordnung innerhalb des Gewebes bleibt von der Rückwirkung betroffen.

Die 24 Lernfenster zeigen beide Zeichen allein und mit q
(`varied`). Kontrollen verwenden dieselbe Folge bei eingefrorenen
Gewichten (`frozen`), nur eine der beiden Identitäten bei gleichen
Darstellungen (`repeat`) oder beide Zeichen ausschließlich einzeln
(`solo`). Nur synapsenlokales Pair-STDP verändert die Gewichte.
Die schnelle Freisetzungsdynamik bleibt auch bei eingefrorenen
Gewichten aktiv. Vorher, unmittelbar nach Erfahrung, nach 384 ms
Ruhe und nach zwölf Erfahrungen mit dem nächsten Paar plus weiteren
384 ms Ruhe erfolgen Prüfungen auf isolierten Kopien. Das zugehörige
Lerngewebe erhält währenddessen kein Testbild, keinen Score und
keine Zuordnung. Der Zusatz `qs`, die Streifenmaske, die ältere
Basisposition und die alternative Schrift erscheinen nur in Proben.

## Was als Erwerb zählt

Ein Merkmal ist eine Zelle mit Spike in einem bestimmten 4-ms-Bin.
Bei jeder Probe wird separat bestimmt, welche Merkmale nur bei X bzw.
nur bei Y auftreten. In beiden Richtungen müssen bei der Testansicht
mehr dieser exklusiven Merkmale ihre Zuordnung behalten als wechseln.
Gemeinsame Aktivität, Stille und Gleichstände reichen nicht aus.

Für **Neuerwerb mit Erhalt** muss die Zuordnung vorab scheitern, nach
Ruhe und nach zusätzlicher Erfahrung jeweils bestehen. Mindestens ein
exklusives Merkmal je Richtung muss über Referenz, Testbild und beide
späten Zeitpunkte identisch bleiben. Die strengere Diagnose verlangt
zusätzlich zuvor in beiden Ansichten völlig unbelegte Merkmale.
Die [Auswertung](analysis.py) ist rein extern.

### Geplanter Vergleich

Die Tabelle zeigt C nach der ersten Pause im variierenden Lernarm,
je 36 Kombinationen aus Netzstart und Zeichenpaar. Die Spalte
„beide“ ist eine nachträgliche [Schnittmengenanalyse](results/joint.csv).
Sie zählt Fälle mit beidseitig exklusiven Merkmalen innerhalb
**jeder** Ansicht. Transfer verlangt darüber hinaus die passende
Zuordnung zwischen den Ansichten.

| Serie | Mechanismus | Einzeln trennbar | Mit qs trennbar | Beide | Transfer | Neuerwerb mit Erhalt |
|---|---|---:|---:|---:|---:|---:|
| 1 | regulär | 27 | 19 | 13 | 1 | 0 |
| 1 | Kurzzeitdepression | 21 | 22 | 11 | 0 | 0 |
| 1 | stärkere Hemmung | 27 | 20 | 16 | 0 | 0 |
| 2 | regulär | 18 | 13 | 10 | 0 | 0 |
| 2 | Kurzzeitdepression | 20 | 15 | 10 | 0 | 0 |
| 2 | stärkere Hemmung | 16 | 13 | 9 | 0 | 0 |

In den beiden Serien mit Kurzzeitdepression erreichten mit qs
je 72/72 S-Antworten die Sättigungsgrenze von 58/64 rekrutierten
Zellen. Bei C blieben jeweils 0/72 stumm und 0/72 gesättigt.
Trotzdem kollidierten in C 9/36 bzw. 15/36 Paare exakt. Bei
isolierten Zeichen war C in 2/72 bzw. 12/72 Fällen stumm.
Der Ausfall der Zuordnung lässt sich somit nicht allein durch fehlende
tiefe Aktivität beim Doppelreiz erklären. Alle Vergleiche des primären
Erwerbs ergeben null Prozentpunkte. Identische Nullen in kleinen
Stichproben beweisen keine Gleichwertigkeit.

### Bereits vertrauter Hintergrund

Bei der weniger anspruchsvollen Zuordnung von `q` zu `qs` wurden
unter Kurzzeitdepression in der variierten Erfahrung 4/36 bzw.
1/36 neue und erhaltene Zuordnungen beobachtet. Bei Wiederholung
eines Zeichens waren es 5/36 bzw. 0/36, bei beiden Einzelzeichen
ohne q 2/36 bzw. 0/36, eingefroren jeweils 0/36.
Gegen Wiederholung betragen die Differenzen −2,8 Punkte
[−16,7 bis 0] und +2,8 Punkte [0 bis 16,7]. Keiner der fünf
Fälle des variierten Arms erfüllte die strengere Anforderung an
unbesetzte Merkmale. Auch das vertraute q ist in beiden Ansichten
vorhanden. Die Beobachtung trägt keinen spezifischen Nachweis
erlernter Generalisierung.

Unmittelbar nach Erfahrung waren im Arm mit Kurzzeitdepression und
beiden Varianten nur 2/36 bzw. 0/36 Einzelpaare trennbar, nach
Ruhe 21/36 und 20/36. Die geringste vorausberechnete Freisetzung
bei Probebeginn lag zunächst je Sitzung zwischen 0,699 und 0,760.
Nach beiden Ruhephasen war sie in allen Sitzungen wieder 1 bei
der verwendeten Rechengenauigkeit. In den eingefrorenen Armen
stimmten alle 5184 späten Aktivitätsmasken über sämtliche Schichten
mit ihren Vorproben überein. Das trennt kurzfristige Zustände von
dauerhafteren Änderungen im Messfenster.

## Explorative Zeitdiagnose

Nach dem negativen Hauptbefund wurde ein
[separater Versuch](PULSES.md) mit sechs weiteren Netzstarts
festgelegt. Zwei gleich große Pulse bei 1 und 9 ms ersetzen einen
Puls bei 1 ms. Der Rust-Lauf prüft die exakte Halbierbarkeit jedes
Kanals. Die Gesamtladung bleibt identisch. Der spätere Puls hat
weniger Zeit für die Ausbreitung. Es gibt keine Aufteilung nach
Zeichen oder Relevanz.

| Kurzzeitdepression, variierte Erfahrung, nach Ruhe | Ein Puls | Zwei Pulse |
|---|---:|---:|
| S gesättigt mit qs im ersten Bin | 70/72 | 12/72 |
| S gesättigt mit qs im gesamten Fenster | 72/72 | 72/72 |
| C stumm beim Einzelzeichen | 9/72 | 56/72 |
| Einzelpaar in C trennbar | 20/36 | 2/36 |
| Paar mit qs in C trennbar | 14/36 | 27/36 |
| Beide Ansichten intern trennbar | 9/36 | 1/36 |
| Neuerwerb mit Erhalt | 0/36 | 0/36 |

Die frühe Sättigung sinkt um 80,6 Punkte [59,7 bis 97,2].
Gleichzeitig steigt die Stille der Referenzantworten um 65,3 Punkte
[41,7 bis 86,1]. Bei normaler Freisetzung beträgt dieser Anstieg
5,6 Punkte [−13,9 bis 27,8]. Nur das erste von drei
[Zeitkriterien](results/pulse/gates.json) wird erfüllt.
Ein einziger stabiler Neuerwerb im Zusatzversuch trat bei zwei
Pulsen mit normaler Freisetzung im Wiederholungsarm auf.
[Zeitkontraste](results/pulse/timing.csv) ·
[Trennung und Transfer](results/pulse/joint.csv)

## Daten, Grenzen und Wiederholung

Die Intervalle sind gepaarte 95-%-Perzentilintervalle mit 4000
gekreuzten Ziehungen über Netzstarts und Paargruppen. Störpaare sind
zyklisch gekoppelt, die Serien teilen Bildmaterial. Die Tabellen
enthalten daher auch Intervalle mit ausschließlich neu gezogenen
Netzstarts. Dies beseitigt die geringe Zahl unabhängiger Quellen
nicht. Alle weiteren Ansichten und Mechanismen sind explorativ.
Eine Verallgemeinerung auf unbekannte Schriftzeichen oder langfristige
Retention über diesen kurzen Zeitraum hinaus ist offen.

[Hauptdaten](results/) und [Zusatzdaten](results/pulse/) umfassen
864 bzw. 576 Sitzungen ohne Ausschlüsse. 155520 Fenster einschließlich
Prüfkopien. Pro fortgesetzter Sitzung 1,92 simulierte Sekunden.
In den nativen Erstläufen summierten sich die CPU-Zeiten auf
151,75 und 99,50 Sekunden. Höchster RSS je Prozess 46840 bzw.
51652 KiB. Der [vollständige Replay](results/replay.json) mit der
abschließenden Binärdatei reproduzierte beide Reihen einschließlich
aller nativen Ausgabehashes. Die optionale Pulsteilung kam erst nach
dem Hauptversuch hinzu. Der unveränderte Standard reproduziert ihn.

- `manifest.json.gz` und `replay_manifest.json.gz` enthalten Seeds,
  Buildangaben sowie Quell- und Binärhashes. `runs.csv.gz` enthält
  Zustands-, Eingabe- und Antworthashes und Freisetzungsdiagnostik.
- `windows.csv.gz` enthält Einzelzähler und Masken mit Bit
  64 × Zeitbin + lokaler Zellnummer. Zeiten in µs, Ladung in
  Simulationseinheiten. `costs.csv.gz` erfasst Prozessorzeit,
  Wandzeit und Speicher.
- `trials.csv.gz` enthält die Merkmalszählungen pro Paar.
  `summary.csv` summiert 36 Paarungen pro Zeile. `activity.csv`
  zählt einzelne Antworten mit Nenner 72. `effects.csv` gibt
  die Differenz von `depress/varied` zum angegebenen Kontrollarm an.

Ab `NERVA_Modell/research` mit der Python-Umgebung aus LR-0074.
Die Kurzprüfung wiederholt die externe Auswertung. Der zweite Befehl
erzeugt beide Reihen aus den archivierten Reizen vollständig neu.

```bash
PYTHON=python3 bash local_vision/verify.sh --quick
PYTHON=python3 WORKERS=6 bash local_vision/verify.sh
```

Der nächste Versuch sollte die Wirksamkeit des zweiten Pulses
direkt an erregenden Kontakten messen und die Erholungszeit gegen
den Pulsabstand variieren. Beide Ansichten müssen dabei gleichzeitig
trennbar bleiben. Erst danach ist ein Zuordnungsgewinn interpretierbar.
