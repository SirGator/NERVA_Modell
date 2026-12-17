# LR-0090-H · Motorische Konkurrenz auf festen Bildfolgen

**Das Screening verfehlte sein primäres Ziel.** Mit schnellerer
und früher ausgelöster Hemmung erreichten in 370 von 384 Schritten
mindestens zwei Gruppen ihr Quorum innerhalb von 390 µs. Bei der
Referenz waren es 383. Die Differenz von 3,39 Prozentpunkten blieb
unter den im [Plan](PLAN.md) geforderten 20. Die Bestätigung auf
den vier neuen Netzstarts wurde daher nicht begonnen.

## Gepaarter Vergleich

Die vier Bildfolgen stammen aus den plastischen
[Baby-1-Sitzungen von LR-0090-G](../README.md). Je zwei Netzstarts
und zwei Startdarstellungen lieferten 96 Schritte pro Sitzung.
Für jede dieser Kombinationen erhielten vier neu gestartete,
durchgängig plastische Netze exakt dieselben RGB-Eingaben. Die
während des Replays neu ausgewählten Aktionen erreichten keinen
Gast. Das darauf folgende Bild stammt immer von der ursprünglichen
G-Aktion. Dies isoliert Unterschiede im Motorausgang bei identischer
Bilderfahrung. Die Gewichte können sich zwischen den Armen dennoch
unterschiedlich entwickeln.

Der [Rust-Host](../../examples/baby1_native.rs) variiert die Laufzeit
von der Motorzelle zum lokalen Interneuron und von dort zur
Konkurrenz sowie die Schwelle des Interneurons. Alle Varianten
behalten 1.539 Zellen und 26.852 Kontakte. Zwei verschiedene
Motorzellen derselben Gruppe bilden ihr Quorum. Eine eindeutig
früheste Gruppe bestimmt den Ausgang. Bei Gleichstand oder
fehlendem Quorum wartet das Modell.

| Arm | Laufzeiten in µs | Schwelle | ≥2 Quoren binnen 390 µs | Alle 7 Quoren im Schritt | Warten | Davon Gleichstand |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Referenz | 210 / 180 | 1,00 | 383 | 374 | 22 | 21 |
| Kurzer Weg | 20 / 20 | 1,00 | 381 | 166 | 16 | 15 |
| Frühe Auslösung | 210 / 180 | 0,50 | 379 | 371 | 21 | 19 |
| Kombination | 20 / 20 | 0,50 | 370 | 128 | 40 | 36 |

Die [Summen](results/screen/summary.csv) beziehen sich jeweils
auf 384 Schritte. Zeitabstand null und genau 390 µs zählen im
ersten Maß mit. Volle Rekrutierung wird über den gesamten
24-ms-Schritt gezählt. Der Warteanteil stieg bei der Kombination
um 4,69 Prozentpunkte. Alle vier Sitzungen ergaben mindestens
drei verschiedene aktive Ausgänge. Beide Nebenkriterien des
[Screenings](results/screen/gates.json) waren damit erfüllt.
Die [Einzelverläufe](results/screen/sessions.csv) zeigen vier
gepaarte Sitzungen mit gemeinsam genutzten Netzstarts. Die Schritte
sind keine unabhängigen Wiederholungen.

Bei der ersten sichtbaren Aktionsfolge ab Schritt 12 aus G erhielten
zwei Kopien des jeweiligen aktuellen Lernzustands das wirkliche
Folgebild oder nochmals das vorige Bild. In der Referenz und beiden
Einzelvarianten unterschieden sich die Aktionen in je einem von
vier Vergleichen, bei der Kombination in keinem. Das erlaubt keine
belastbare Aussage über die Sensitivität gegenüber Bildänderungen.

## Explorative Diagnose

Bei der Kombination konnte ein neuer hemmender Impuls in 240
Schritten eine Gruppe spätestens zu ihrem zweitplatzierten Quorum
erreichen, in der Referenz in keinem. Für diese Zeitprüfung muss
ein anderes Interneuron im gleichen Schritt gespikt haben. Seine
erste Spikezeit plus Rücklaufzeit muss höchstens der zweiten
Quorumzeit entsprechen. Bei simultanen Quoren genügt eine passende
Gruppe. Das Kriterium ist nur in Schritten mit mindestens zwei
Quoren erfüllbar. Eine rechnerisch rechtzeitige Ankunft belegt
keine wirksame Unterdrückung.

Die ergänzende strengere Prüfung ergab 163 Schritte mit möglicher
Hemmung einer frühesten Gruppe **vor** ihrem ersten Quorum. Die
Kombination änderte die gewählte Aktion gegenüber der Referenz in
239 Schritten. Zugleich sank die Zahl der Schritte mit sieben
Quoren von 374 auf 128. Die Veränderung betraf damit besonders die
weitere Rekrutierung. Häufig blieb die schnelle Konkurrenz mehrerer
Gruppen bestehen. Der geschlossene Handlungserfolg und ein
spezifischer Lernvorteil sind hier offen.

Als Folgeversuch bietet sich an, die Plastizität der direkten
Projektion zum Motor unabhängig von der vorgelagerten Plastizität
zu schalten. Dies kann prüfen, ob eine gemeinsame Erregungszunahme
das frühe Quorum mehrerer Gruppen begünstigt. Dafür wären
Gewichtssummen je Ziel, die frühesten Spikeabstände, Stille und
Gleichstände gemeinsam zu verfolgen.

## Reproduktion

Aus `NERVA_Modell/research` prüft der folgende Aufruf den Versuchsplan,
die Zuordnung zu den alten G-Folgen, Zeitwerte, Aktionen und alle
Tabellen aus dem [öffentlichen Messarchiv](results/screen/observations.json.gz).

```bash
bash baby1_native/competition/verify.sh
```

Das Archiv enthält je Schritt und Bildfork die gewählte Aktion,
sieben Quorumzeiten, die je Gruppe erste erregende Spikezeit und
die erste Spikezeit des zugehörigen Interneurons. Zeiten sind
Mikrosekunden ab Schrittbeginn. Fehlende Ereignisse sind `null`.
Die Reihenfolge ist links, rechts, oben, unten, Klick, A und B.
Die beiden Forks stehen in der Reihenfolge Folgebild und Vorbild.

Mit dem privaten G-Archiv aus der ursprünglichen Gastmessung
prüft derselbe Aufruf zusätzlich den Rust-Host, die historischen
Antworten und Neustarts und wiederholt das Screening in einem
temporären Verzeichnis. Es startet keine VM.

```bash
bash baby1_native/competition/verify.sh "$G_GUEST_RUNS"
```

`G_GUEST_RUNS` zeigt auf das Verzeichnis mit den zwölf G-Sitzungen,
einschließlich `frames/`, `restart.ndm`, `branch.ndm` und `final.ndm`.
Im Standardmodus stimmten alle 1.152 Antworten, 36 Checkpoints und
24 Antworten der alten Bildforks exakt überein. Das Screening
reproduzierte sämtliche aufgezeichneten Zeiten und Aktionen.
Die optionalen Parameter `--competition` und `motor_timing`
lassen das alte Anfrage- und Checkpointformat im Standardmodus
unverändert.
