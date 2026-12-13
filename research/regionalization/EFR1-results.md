# EFR1 · Welche Zellgruppen tragen zur Bildverarbeitung bei?

[Versuchsplan](EFR1.md) · [Gegenprobe EFR1b](EFR1-balance.md) · [Alle 72 Läufe](EFR1-runs.md) · [Versuchsschaltung](https://github.com/SirGator/NERVA_Modell/blob/add67b41853efb87d6d4e7d309a0b06f93d4bb69/research/examples/retinal_regions.rs) · [Auswertung](https://github.com/SirGator/NERVA_Modell/blob/6a40be79456b6c52547cc94d2e30edd293fad900/research/intrinsic/retinal_summary.py)

**Beim lokalen Umbau in B und C entstanden Gruppen mit einem kleinen,
wiederkehrenden Beitrag zur Ergänzung vertrauter Schriftbilder.**
Mit gleich vielen Rezeptoren für Frage und Liste betrug ihr zusätzlicher
selektiver Ausfalleffekt 1,73 und 1,42 Prozentpunkte gegenüber einer
möglichst wenig überlappenden Kontrolle mit denselben Eingängen.
Die Richtung blieb in je neun Vergleichen erhalten. Bei der festen
Vernetzung A waren es 0,16 Punkte und fünf von neun Vergleichen.
Die deutlich größeren Gruppen in D sind schwerer zu kontrollieren.

Ein Befund über die Motorik oder über selbstorganisierte Sprachregionen
steht aus. Wir untersuchten einen getrennten Nachlauf mit kleinen
Netzen. Die Gruppen erhielten weder Wörter noch Aufgabenkennungen.
Ihre Bezeichnungen, die Wahl einer besonders selektiven Gruppe und die
Ausfälle gehören zur externen Messung.

## Was das Netz sah

Auf 16 verschiedenen Debian-Bildern aus [H268](../intrinsic/H268-results.md)
standen zwei wiederkehrende Fragen über einer Ordnerliste. Wir verwendeten
jeweils das erste Sensorbild nach dem sichtbaren Fragewechsel. Für die
Prüfung kamen die 16 Bilder aus [H269](../intrinsic/H269-results.md) mit
neuen Namen hinzu. Die Bilder sind aus realer Bedienung aufgezeichnet.
Im Nachlauf gab es keine Gastverbindung. Diese Schaltung hat die Tasten
der beiden Versuche nicht erzeugt.

Jeweils ein Viertel der 256 Bildstellen und **alle** ihre neuronalen
Kopien blieben in einer Probe ohne Eingang. Vier getrennte Abdeckungen
prüften jede Stelle einmal. Als Schätzung des verdeckten Bits zählte
der Impuls jeder zugeordneten Zelle im letzten, rein rekurrenten Schritt.
Wir mittelten die Trefferquoten für beide Bitwerte mit gleichem Gewicht.
Eine konstante Ausgabe erreicht 50 %. Eine Trefferquote von 75 % bedeutet
hier keine Quote gelöster Aufgaben.

**Der größte Störfaktor war die Wiederholung der Frage.** Von 3 495
variablen Stellen liegen 3 240 im Fragetext. In der vorab festgelegten
Zufallsstichprobe EFR1 entfielen 235 von 256 Stellen darauf. Im
nachträglichen Vergleich EFR1b wählten wir je 128 Stellen aus Frage und
Liste, mischten sie und behielten alle Netzparameter bei. Die konkrete
Stichprobe änderte sich dabei ebenfalls. Die Bandgrenzen waren nur
dem Labor bekannt.

| Stichprobe | Arm | H269 gesamt | Frage | Liste | Tatsächlich veränderte Listenbits |
|---|---|---:|---:|---:|---:|
| EFR1 | A | 59,72 % | 60,39 % | 49,93 % | 50,36 % |
| EFR1 | B | 89,10 % | 92,20 % | 52,45 % | 43,65 % |
| EFR1 | C | 91,70 % | 95,28 % | 50,73 % | 47,31 % |
| EFR1 | D | 92,84 % | 96,57 % | 50,43 % | 49,03 % |
| EFR1b | A | 50,61 % | 49,93 % | 51,26 % | 50,21 % |
| EFR1b | B | 63,07 % | 71,71 % | 53,60 % | 48,67 % |
| EFR1b | C | 70,86 % | 85,79 % | 54,73 % | 48,67 % |
| EFR1b | D | 75,11 % | 93,24 % | 56,08 % | 52,57 % |

Jede Zahl ist das Mittel über neun Läufe mit drei Größen und drei
Initialisierungen. Die letzte Spalte beschränkt sich auf Stellen mit
anderem Bit bei gleicher Frage und Durchgangsnummer. Das betraf 140
von 336 Listenbeobachtungen in EFR1 und 898 von 2 048 in EFR1b. Kein
ausgewähltes Fragebit änderte sich bei diesem Vergleich. Würde man
in EFR1b für D die bisherigen H268-Ausgaben auf den geänderten Stellen
einfach fortschreiben, ergäben sich 36,11 %. Das neue Bild bewirkt
also eine Änderung. Die 52,57 % liegen dennoch nahe der konstanten
Vergleichsausgabe. Der Schwerpunkt dieser Messung ist das bekannte
Fragebild.

## Aufbau und Austausch

In jedem Netz liegen 1 024, 4 096 oder 16 384 gleichartige erregende
NERVA-Zellen auf einem Ring. Die örtliche Ordnung ist unabhängig von der
vermischt zugeteilten Bildstelle. Je Sensor gibt es 4, 16 oder 64 Kopien.
Jede Zelle hat acht verschiedene Eingänge ohne Selbstkante. Die feste
erste Kante gehört zu einem zufällig permutierten gerichteten Zyklus.
Die Erreichbarkeit ist vorgegeben. Die 8 192, 32 768 oder 131 072 Kontakte
bilden jeweils ein verbundenes Netz.

Der synchrone Versuchsrahmen verwendet die LIF-Zellen, gerichteten
Bestätigungsspuren und den chemischen Einheitsimpuls aus
[NERVA](https://github.com/SirGator/NERVA/tree/b4f8fff1225ca80003b0cdf8163cae77b7f1d20e/src).
Er setzt die gemeinsame Eingabe zweimal mit 20 ms Abstand und
beobachtet nach weiteren 20 ms die rekurrente Antwort. Zwischen
Bildern liegen 1 000 ms. Der Treiber berechnet die Ankünfte synchron.
Er ist eine experimentelle Schaltung außerhalb des allgemeinen
Ereignisplaners. Die Gewichte 2,6, 3,4 und 4,2 ergeben sich aus null,
einer oder zwei lokalen Bestätigungen zwischen erster und zweiter Welle.

* A behält alle zufälligen Kontakte. Auch hier lernen die Gewichte.
* B vergleicht alle vier Bilder die jüngsten 16 Aktivitätsbits eines Ziels
  und seiner Quellen. Ein Kandidat aus den nächsten 16 Zellen auf jeder
  Seite braucht mindestens zwei gemeinsame Impulse. Seine Übereinstimmung
  muss die des schwächsten austauschbaren Kontakts übertreffen. Bei
  Gleichstand bleibt dieser erhalten. Neue Kontakte starten ohne Bestätigung.
* C ergänzt lokale Hemmung durch die beiden direkten Nachbarn und ein
  kurzreichweitiges Feld. Das normierte Profil stammt aus der
  Acetylcholinantwort nach 20 ms, abgeschnitten auf vier Nachbarn je Seite.
  Die Wirkung ist im Versuch unterdrückend. Das ist eine entworfene
  Näherung eines Feldes, keine biologische Kalibrierung.
* D passt die Schwelle anhand der örtlichen Aktivität an. Bestätigte
  Kontakte erhalten beim Austausch eine zusätzliche Schutzeinheit.
  Ein Viertel der Vorschläge wird aus dem ganzen Netz gezogen. D prüft
  diese Kombination gemeinsam.

## Struktur, Abruf und Störung

Der Louvain-Algorithmus sieht nach zwölf Wiederholungen ausschließlich die
symmetrisierte Kantenliste. Die beiden Richtungen zählen einzeln. Der
Mittelwert der Modularität nach Durchmischung der Gruppenzuordnung lag
betragsmäßig je Arm unter 0,002. Die Suche selbst kann bereits im
zufälligen Graphen einen höheren Wert erzielen. Auch die räumlich
beschränkte Kandidatensuche begünstigt Gruppen.

| EFR1b | Gruppen im Mittel | Modularität Q | Veränderte Eingänge | Binnenkanten vor / nach Störung | H269 nach 1 / 12 Durchgängen | H268 nach 12 | H269 nach Störung |
|---|---:|---:|---:|---|---|---:|---:|
| A | 13,0 | 0,206 | 0 % | 32,2 / 32,2 % | 50,80 / 50,61 % | 50,55 % | 50,35 % |
| B | 38,3 | 0,632 | 67,9 % | 67,1 / 68,9 % | 55,55 / 63,07 % | 65,73 % | 62,18 % |
| C | 39,8 | 0,625 | 66,8 % | 66,2 / 67,0 % | 60,51 / 70,86 % | 74,07 % | 70,05 % |
| D | 11,9 | 0,496 | 65,2 % | 73,6 / 70,4 % | 60,65 / 75,11 % | 79,48 % | 74,65 % |

Veränderte Eingänge zählen Plätze mit einer anderen Quelle als am
Anfang. Ein Platz kann mehrfach gewechselt haben. Nach 192
Darbietungen lernten die Netze an 16 Bildern mit zufällig vertauschten
Bildstellen weiter. Die Grenzen der vorher gefundenen Gruppen blieben
für die Messung fest. Der kurze Eingriff erlaubt keine Aussage über
Langzeitgedächtnis. In D lagen die H269-Werte vor der Störung bei
74,95 %, 75,15 % und 75,22 % in aufsteigender Größenfolge.
Die Neuronenzahl erhöhte vor allem die Anzahl der Kopien derselben
256 Stellen. Ein qualitativer Größensprung ist hier nicht erkennbar.

## Wie aussagekräftig ist ein gezielter Ausfall?

Unter Gruppen ab der Median-Größe bestimmten wir anhand der H268-Proben
die Gruppe mit der größten Differenz der Impulsanteile zwischen den
beiden Fragen. Die bevorzugte Frage war in allen 72 Fällen auf H269
dieselbe, auch in A. Das passt zum identischen Fragebild.

Wir unterbrachen die ausgehenden synaptischen Übertragungen der Gruppe
auf den gespeicherten H269-Proben. Konkurrenz und Feld bleiben aktiv.
Vom Leistungsverlust auf der bevorzugten Frage ziehen wir den Verlust
auf der anderen Frage ab. Von dieser Differenz ziehen wir dieselbe
Differenz der Kontrollausfälle ab. Positive Werte bedeuten eine stärkere
selektive Wirkung. Jede Kontrollart enthält vier Ziehungen pro Lauf.
Alle Kontrollen außer der gleich großen Zufallsgruppe wurden nach den
ersten Befunden ergänzt.

| EFR1b | Anteil der ausgewählten Zellen | Zufallsgruppe | Gleiche Eingänge | Gleiche Eingänge, kleinste Überschneidung | Mindestüberschneidung | Positiv im letzten Vergleich |
|---|---:|---:|---:|---:|---:|---:|
| A | 8,92 % | +0,37 | +0,11 | +0,16 | 0,48 % | 5/9 |
| B | 4,07 % | +2,04 | +1,27 | +1,73 | 3,43 % | 9/9 |
| C | 4,43 % | +2,52 | +1,11 | +1,42 | 3,69 % | 9/9 |
| D | 29,53 % | +20,08 | +0,08 | +0,71 | 59,94 % | 8/9 |

Die drei Effektspalten sind Prozentpunkte. Für D lagen die
Einzelwerte im letzten Vergleich zwischen −0,0044 und +1,23
Prozentpunkten. Schon in EFR1 sank der Eindruck eines sehr großen
D-Effekts von +43,02 auf +0,21 Punkte bei Eingangsabgleich.
Die mindestens erforderliche Überschneidung betrug dort 89,09 %.

[Lean zur Überlappung](https://github.com/SirGator/NERVA_Math/blob/e9ca01df479c9a0cdde41c473230cd9e0c14e16e/research/validation/CheckRegionalOverlap.lean)
beweist die scharfe Untergrenze. Sind von n Kopien eines Sensors k
in der Zielgruppe, teilen beide Ausfälle mindestens max(0, 2k − n)
Zellen dieses Sensors. Wir summierten diese Schranken und erreichten
sie in jeder Gegenprobe. Die Prozentangabe bezieht sich auf die
ausgewählte Gruppe. Bei D ist ein großer Teil der Kontrolle damit
zwangsläufig derselbe Eingriff. Ein kleiner Unterschied kann dort
auch an der schwachen Trennbarkeit liegen.

Beim Abschalten aller gruppenübergreifenden Kanten verglichen wir
je Zielzelle dieselbe Anzahl zufällig abgeschalteter Eingänge.
Der zusätzliche Verlust in EFR1b betrug in A +0,03, B −0,49,
C −0,90 und D −0,73 Prozentpunkte. In allen 27 Läufen mit Umbau
schadete der Zufallseingriff stärker. Eine besondere Zusammenarbeit
der Gruppen ist damit offen. Kantenstärke, Ausgangsgrad und räumliche
Nähe waren nicht vollständig abgeglichen.

[Lean zum Graphen](https://github.com/SirGator/NERVA_Math/blob/2e5486ade206eff21564c23126a8835c1dabb94b/research/validation/CheckRegionalization.lean)
beweist Erreichbarkeit über den geschützten Zyklus und den Erhalt des
Kantenbudgets. Eine Binnenuntergrenze bleibt erhalten, wenn kein
Außenkandidat einen inneren Eingang über die Austauschmarge verdrängt.
Die Schaltung erhält keine Gruppenkennungen und erzwingt diese Bedingung
nicht. Ein Gegenbeispiel mit 16 Zellen, sieben von acht Binnenkanten,
gleichem Reiz und identischer Summation zeigt dauerhaft gleiche Aktivität.

## Nächste Prüfung

B und C verdienen eine Wiederholung mit bisher ungesehenen
Fragebildern, einer räumlich gleich beschränkten Zufallsverdrahtung
und Kontrollen für den Ausgangsgrad. Die bisherigen drei Startwerte
teilen sich die Bilder. Die neun Vergleiche sind keine neun
unabhängigen Bildstichproben. Vor einer Übernahme in die Motorbahn
muss der Effekt auf neuen Bildern erhalten bleiben. Erst danach
lässt sich im Gast prüfen, ob der Ausfall einer Gruppe gerade die
passende eigene Handlung stört.
