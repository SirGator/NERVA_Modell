# LR-0081 · Masse, Grad und Anfangserregung

Festlegung vor den Läufen. Das frühere Ergebnis mit acht Eingängen
stammt aus einem anderen Modell. Erst im folgenden Paarvergleich
verändern wir den Grad allein. Wir vergleichen die Fähigkeit, bisher
fehlende **direkte und verkettete** Reaktionen gemeinsam zu erwerben
und aufrechtzuerhalten. Keine Rückgabe der Messwerte an die Zellen.

## Konstruktion und Reproduktion

Die stationäre, rekurrente Zufallsarchitektur, Lernfolge, Pausen,
leitungszeitbezogenen Ablesungen, Probenkopien, Unterbrechungen und
Kontrollen folgen [LR-0080](../link_learning/PLAN.md). Vier unabhängige
Ketten mit drei getrennten Lernblöcken und 16 Präsentationen jedes
Paares. 206 fortgesetzte Fenster à 32 ms, 133 Prüfkopien. Die
Laufzeit beträgt überall 1,5 ms. Die Aktualisierungen durch Paar-STDP,
+0,037, −0,041, Zeitkonstanten 3 ms, Paarfenster 2,2 ms und
Gewichtsobergrenze 0,82, bleiben identisch. Keine Geburt oder
Positionsänderung. Der Grad ist die Zahl verschiedener Eingänge eines
Ziels. Keine Schleifen und keine mehrfachen Kanten.

Für 256 Zellen und 64 Eingänge vergleichen wir die vollständige Ausgabe
mit dem früheren Rust-Lauf für 80501/8501 und 80511/8511 unter Lernen,
eingefroren und durchmischt. Frühere Sitzungen zählen nur zur Regression.
Innerhalb eines Netzstarts und N sind alle Eingangslisten nach Grad
geschachtelt. Die ersten 64 Ziehungen pro Ziel folgen vollständig
LR-0080, alle zusätzlichen Kontakte werden aus dem verbleibenden Pool
mit einem zweiten Zufallsstrom ergänzt. Vorzeichen, Positionen, Zeiten
und Aufgaben bleiben bei Gradwechsel gleich. Bei Änderung von N teilen
wir Generatorfamilie und Startzahlen. Ein Vergleich bei verändertem N
ist keine Wiederholung auf dem identischen Graphen. Physische Positionen
bleiben im selben Würfel, die Entfernung beeinflusst die Auswahl nicht.

## Vorab festgelegte Bedingungen

1. N = 128, 192, 256, 320, 384 und 512. k = 4, 8, 16, 32, 64 und 128.
   Die Kombination N=k=128 ist anatomisch ausgeschlossen und bleibt
   markiert. k=127 bei N=128 zusätzlich als vollständiger Graph.
2. Ausgangsbetrag je Kontakt 0,065 wie LR-0080 gegen gleichen
   **anfänglichen absoluten** Eingangsbetrag 32·0,065 = 2,08 je Ziel,
   also 2,08/k. Der Anker bei 32 hält beim kleinsten Grad jeden
   Kontakt unter der Feuerschwelle und unter der Gewichtsgrenze.
   Die k=32-Läufe zählen als gemeinsamer Vergleichspunkt. Diese
   Normalisierung fixiert weder das Verhältnis erregender und hemmender
   Zuflüsse noch die Aktivität oder die spätere Summe gelernter Gewichte.
3. Zusätzliche Familien mit exakt p=1/4 und mit genau E=8192 Kontakten.
   Im ersten Fall E=N(N−1)/4. Die Grade unterscheiden sich bei
   nichtganzzahligem Mittel um eins. Eine unabhängige zufällige
   Zielpermutation teilt den Rest zu. Grundgewicht 0,065. Bei
   identischer physischer Konfiguration eine einzige Messung.
4. Hauptreihe mit 16 gleich großen disjunkten Reizgruppen von
   je N/16 Orten. Ein Viertel fällt in der reduzierten Probe aus.
   Mindestens ein Viertel der Gruppe muss exklusiv im Sinne einer
   strikt größeren Rekrutierung als in jeder Alternativgruppe
   ansprechen. Die Gruppen sind disjunkt. Kontrollreihe mit je acht
   Orten bei k=64 und bei p=1/4, also unveränderter äußerer Ladung
   über N. Alle Gruppen liegen auf einer zufälligen Permutation.
   Identische Auswahl von Teilfolgen und Zeitpunkten über N.
5. Screening mit 81001–81004 × 8151–8152. Je 8 Sitzungen und 32
   Ketten je Konfiguration. Technischer Probelauf 81000/8150 ohne
   Auswertung im Screening. Kein Ausschluss wegen geringer Leistung.
   Erfasst werden auch eventuelle Ressourcenabbrüche. Laufzeitgrenze
   90 s und 2048 MiB je Prozess. Eine unvollständige Bedingung darf
   keine bestätigende Differenz liefern.
6. Zwei getrennte Bestätigungen mit 81101–81108 × 8161–8164 und
   81111–81118 × 8171–8174. N=256, k=8 und 64 bei beiden
   Anfangsbedingungen. Zusätzlich k=128 und k=32 im Naturzustand.
   Die beiden Hauptarme k=8,64 jeweils mit durchmischten Paarungen
   und eingefrorenen Gewichten, in beiden Anfangsbedingungen.
   Bei Durchmischung kommen alle vier Nachfolger gleich oft vor.

## Kriterium und Abgrenzung

Primär Anteil strenger Erfolge (`strict`) gemäß LR-0080. Alle drei
ursprünglich fehlenden Direktantworten und die jeweils komplette
Kette müssen vom Erwerb an auf beiden Eingangsvarianten bis nach
Ruhe erhalten sein. Die Erfolge je Sitzung werden über ihre vier
Zuordnungen gemittelt. Stille und Gleichstände scheitern.
In beiden Bestätigungen fordern wir für k=64 gegenüber k=8 bei
unveränderten Einzelgewichten mindestens +25 Prozentpunkte mit
positiver unterer 95-%-Grenze sowie ebensolche Vorteile gegenüber
eingefroren und durchmischt bei 64. Dieselben Bedingungen anschließend
bei identischer anfänglicher Summe. Nur wenn beides gelingt, ist der
Unterschied gegen diese Anfangsnormalisierung robust. Gekreuzter
Bootstrap über Graph und Belegung mit identischen Ziehungen je Arm,
4000 Ziehungen, Seed 8109, Perzentile 2,5 und 97,5. Zusätzliche
Vergleiche, auch zur oberen Grenze, sind explorativ.

Vor und nach Lernen Impulshäufigkeit, Kontaktzustellungen,
Gewichtsänderungen, Anfangs- und Endbeträge, volle und fehlende
Antworten, Mitaktivierung anderer Gruppen, Trennabstand und
Rekrutierung getrennt ausweisen. Als geometrische Diagnose erreichbare
erregende Kontakte je direktem Gruppenpaar und Zahl der Zielzellen
mit mindestens zwei solchen Quellen. Ein Kontakt allein reicht bei
0,82 Maximalgewicht aus Ruhe ohne weiteren Zufluss nicht. Dieser
bedingte Kontaktbefund ist kein Satz über die gesamte Dynamik.
Es wird keine notwendige Mindestmasse oder optimale biologische Dichte
aus dem endlichen Raster geschätzt.

## Technischer Nachtrag vor Serie zwei

Im ersten Screening endeten 23/680 Läufe am Zeitlimit oder an einer
noch belegten Synapse beim diagnostischen Eingriff. Alle lagen im
explorativen oberen Bereich k ≥ 127. Für die erste Bestätigung
lief zum Zeitpunkt der Diagnose dieselbe Implementierung. Ihre
Anfangsprotokolle und Abbrüche bleiben unter `results/initial` erhalten.

Der vollständige erneute Lauf erhält bei mittlerem Grad ab 127
bis zu 360 s. Ein Eingriff mit noch unterwegs befindlichem Signal
gilt als fehlende Interventionsmessung. Im Diagnostikzweig wird
dann die ganze Eingriffsprobe übersprungen. Laufende Hauptzustände
und alle ungestörten Proben bleiben unverändert. Spontane Entladungen
ohne Reiz werden separat registriert. Die Hauptvergleiche bei k=8
und 64, Kostenlimits dort und alle Erfolgskriterien bleiben gleich.
Keine Bestätigung des oberen Bereichs. Alle bereits vollständigen
Ereignisströme werden auf Identität geprüft.
