# LR-0076 · Welche Folgen hat räumliches Wachstum für die Übertragung?

## Primärer Befund

Der vorab erwartete Verlust an zeitlicher Trennung bei konstanter Dichte
**trat im Primärvergleich nicht auf**. Bei 1.024 Zellen, 16 Eingängen je
Zelle und einem Viertel weiten Kanten wurden in beiden Raummodellen
36 von 36 Prüfungen richtig zugeordnet. Die gepaarte Differenz D minus V
betrug null Prozentpunkte. Alle 4.000 Bootstrap-Ziehungen ergaben null.
Dieser Deckeneffekt lässt eine Aussage über Gleichwertigkeit auf
schwierigeren Reizen offen.

V hält das Volumen auf 8, D die mittlere Dichte auf 32 Zellen je
Volumeneinheit. Bei 1.024 Zellen wächst die Seite unter D von 2 auf
rund 3,175. D und V haben für denselben Netzstart identische
Kontaktpartner, Reizorte in normierten Koordinaten und Polaritäten.
Die erste distale Entladung erfolgte im Median bei 3.773 gegenüber
2.759,5 µs. Die reine Menge aktiver Zellen trennte 29 gegenüber 14
von 36 Folgen. Diese Differenz von +41,67 Prozentpunkten hat ein weites
gepaartes 95-%-Intervall von 0 bis +77,78 Punkten. 34 beziehungsweise
36 der 36 Prüfungen waren gesättigt. Schon die Änderung der Sättigung
um 5,56 Punkte überschreitet die im [Plan](PLAN.md) festgelegte Toleranz.

## Was tatsächlich gemessen wurde

Die beiden Eingangsfolgen vertauschen die zeitliche Reihenfolge gleich
großer Impulsgruppen. Die Referenzen verwenden 600 µs, die Prüfungen
750 µs Abstand. Die externe Auswertung vergleicht ausschließlich
Antworten im entfernten Viertel des Würfels. Sie erhält dieselben
12 ms entweder als Zellmenge oder als zwölf binäre Zeitabschnitte pro
Zelle. Ein Erfolg zeigt robuste Lesbarkeit gegenüber dieser einen
Zeitänderung. Es gibt keine Lernphase und keinen gelernten Decoder.

Jede Zeile fasst sechs Netzstarts × drei Aufteilungen × zwei
Prüfreihenfolgen zusammen. Die 36 Prüfungen sind gepaart. Die
Unsicherheitsintervalle resampeln getrennt die sechs Netzstarts und
drei Aufteilungen. Die zwei Reihenfolgen bleiben zusammen. Diese
kleine Stichprobe erlaubt nur eine erste Eingrenzung.

| Zellen | Grad | Kopplung | Raum | Zeittreffer / 36 | Zellmengentreffer / 36 | Still / 36 | Gesättigt / 36 |
|---:|---:|---|---|---:|---:|---:|---:|
| 256 | 8 | nah | V = D | 22 | 24 | 6 | 0 |
| 512 | 8 | nah | V | 13 | 0 | 18 | 0 |
| 512 | 8 | nah | D | 9 | 4 | 20 | 0 |
| 1.024 | 8 | nah | V | 0 | 0 | 31 | 0 |
| 1.024 | 8 | nah | D | 0 | 0 | 36 | 0 |
| 1.024 | 8 | 25 % weit | D | 0 | 0 | 36 | 0 |
| 1.024 | 16 | nah | V | 36 | 35 | 0 | 8 |
| 1.024 | 16 | nah | D | 36 | 35 | 0 | 0 |
| 1.024 | 16 | 25 % weit | V | 36 | 14 | 0 | 36 |
| 1.024 | 16 | 25 % weit | D | 36 | 29 | 0 | 34 |

Die [Gesamttabelle](results/summary.csv) enthält alle 44 Bedingungen.
Der Vergleich über N hält die stimulierte Fraktion konstant. Die absolute
Impulszahl, Anzahl der Messstellen und Verdrahtung ändern sich. Zusätzliche
Kontakte erhöhen bei festem Einzelgewicht auch die maximal verfügbare
Eingangsstärke. Ein isolierter Effekt der Zellzahl oder der Kontaktzahl
lässt sich aus dieser Tabelle nicht bestimmen.

## Drei Diagnosen

**1. Frühe Ankünfte können ohne Entladung bleiben.** In D bei 1.024
Zellen und Grad 8 erreichten bei reiner Nachbarschaft in 11 von 36
Prüfungen Impulse eine distale Zelle. Der bedingte Median der ersten
Ankunft lag bei 10.736 µs. Mit einem Viertel weiten Kanten hatten
36 von 36 Prüfungen eine Ankunft, Median 3.023 µs. Über alle Prüfungen
gab es 10.408 distale synaptische Ankünfte. Beide Bedingungen blieben
distal vollständig still. Die Zählung umfasst auch hemmende Impulse.
Höhere Leitungsgeschwindigkeit allein ließ die gemischte Variante
ebenfalls still. Eine proportional verlängerte Dämpfungslänge ermöglichte
in vier Prüfungen Entladungen. Ungünstige Summation, Hemmung und
Schwellen bleiben mögliche Erklärungen.

**2. Der Auslesehorizont könnte die beobachtete Rekrutierung begrenzen.**
Bei 1.024 Zellen, Grad 16 und reiner Nachbarschaft waren die zeitlichen
Treffer in allen vier Varianten am Maximum. Daher wurde nach erster
Sichtung zusätzlich das Intervall für den Anteil aktiver distaler Zellen
berechnet. Pro Variante liegen 36 × 256 Zellbeobachtungen vor.

| Bedingung | Distale Zellen mit Spike / 9.216 | Anteil | Differenz zu D in Prozentpunkten mit 95-%-Intervall |
|---|---:|---:|---:|
| D | 5.653 | 61,34 % | Referenz |
| V | 7.713 | 83,69 % | +22,35 [18,04 bis 26,51] |
| D mit mitskalierter Geschwindigkeit | 7.662 | 83,14 % | +21,80 [17,69 bis 25,74] |
| D mit mitskalierter Dämpfungslänge | 5.799 | 62,92 % | +1,58 [0,23 bis 2,97] |

Der Geschwindigkeitseingriff reproduzierte in diesem Fall einen großen
Teil des Rekrutierungsunterschieds. Veränderte Leitungszeiten verschieben
sowohl Ankünfte relativ zur Frist als auch die zeitliche Integration und
die Wirkung der Sperrzeit. Ob allein ein längeres Messfenster genügt,
ist offen. Beim selben N und d führte der Wechsel von lokaler zu gemischter
Verdrahtung in D zu +94,44 Punkten Sättigung [83,33 bis 100].
Die gemischte Variante besaß im Mittel 468,67 direkte Eingangsverbindungen
zu distalen Zellen, die lokale Variante keine. Frühere Ankunft allein
belegt damit keine verbesserte mehrstufige Weiterleitung.

**3. Ungleicher räumlicher Zuwachs ist messbar.** Bei 1.024 Zellen
lag die mittlere Masse des rechten Feldes bei gleichförmiger Ergänzung
bei 518,09. Mit links beziehungsweise rechts konzentrierten neuen
mittleren Zellen betrug sie 453,48 beziehungsweise 580,92. Eingang und
Messorte blieben fest. Bei lokalen Kontakten in D und Grad 16 erreichten
alle drei Konstruktionen 36 von 36 Zeittreffern. Die Mediane der ersten
distalen Entladung lagen bei 7.381,5, 7.106 und 8.088,5 µs.
Die weichen Felder dienen nur der Bilanz. Die verschobene Platzierung
verändert auch Nachbarschaften. Die Bedingungen bilden Querschnitte mit
vorgegebener Zellverteilung ab. Sie liefern keine Evidenz für spontane
Spezialisierung oder einen optimalen regionalen Anteil.

## Reichweite und Wiederholung

Die geometrische Streckung, der konstante Eingangsgrad, die positiven
Verzögerungen und die normierten Feldgewichte geben den Bezug zu den
Modellen in `NERVA_Math/research/investigations/LR-0076.md`. Die
Messung prüft die Massen- und Kontaktbilanzen sowie Partnergleichheit
über die Raumvarianten. Die mathematischen Schranken entscheiden
weder über die tatsächlich erreichte Schwelle noch über die Treffer.

Erster Durchgang mit vier Arbeitern, 264 native Prozesse ohne Abbruch,
60,08 CPU-Sekunden in Summe und maximal 28.280 KiB pro Prozess. Die
3.168 Fenster entsprechen zusammen 38,016 simulierten Sekunden aus
getrennten Zustandskopien. Das vollständige [Replay](README.md) ergab
identische SHA-256-Werte aller 264 nativen Ausgaben und identische
Versuchs- und Ergebnistabellen. Das prüft die Reproduzierbarkeit auf
denselben Seeds. Eine unabhängige Bestätigung mit neuen Netzen,
Reizarten oder Debian-Aufnahmen steht aus.

## Vorgemerkter Folgeversuch

Bei 1.024 Zellen und lokalen Kontakten die vier Raumbedingungen mit
Grad 12 und 16 auf neuen Starts vergleichen. Jede Folge einmal bis
24 ms ausführen. Die ersten 12 ms und die gesamten 24 ms aus derselben
Spikefolge auswerten. Vorab als primäre Zielgröße bei Grad 16 die
Verringerung des Rekrutierungsabstands zwischen V und D innerhalb
derselben Paare festlegen. Pro Zelle nur die erste Entladung zählen.
Wiederholte Entladungen nach der Sperrzeit getrennt ausweisen, da sie
weitere Zellen aktivieren können. Bleibt der Abstand bei längerer
Beobachtung bestehen, im nächsten Eingriff die Beiträge erregender und
hemmender Ankünfte vor der ersten Entladung vergleichen.
