# LR-0090-C → LR-0090-D · Vorabplan für Spike-Replay

Wir testen, ob die zwei Repräsentationen eines aufgezeichneten
C-Ensembles als Kontext für den D-Graphen ausreichen. Geprüft
werden die unabhängig aufgenommenen C-Rasterbelegungen
90911–90915 und die ersten beiden C-Netzstarts 91011–91012.
Auswahlgrund ist ihre Position in der Bestätigungsmatrix.
Verwendet werden die vorab festgelegten Rasterzustände 0 und 1
im einfachen Fall ohne konkurrierenden Hintergrund.

Ein gelernter C-Arm mit Konkurrenz und seine Kontrolle mit
eingefrorenen C-Gewichten liefern die **nativen Spikes** der
24 Ausgabezellen. Die Liste jedes Ensembles wird bis 3.250 µs
nach dem Reizbeginn aufgenommen. Der D-Port pro C-Zelle wird
auf 24 verschiedene, zufällig gewählte Zelladressen festgesetzt.
Zuordnung und acht gemeinsame Cue-Adressen bleiben für dasselbe
Netz- und Reizpaar in sämtlichen Armen identisch. Jede Spikezeit
im Fenster wird in D genau um 13.900 µs verschoben. So bleiben
alle Spikezeitabstände, Adressidentitäten und Pulse erhalten.
Die gemeinsame Cue folgt bei 17.250 µs. Das Antwortfenster und
die Erfolgskriterien der Ausgangsgruppen folgen LR-0090-D.

Der Lernabschnitt wiederholt je Bild zwölfmal die Folge aus
aufgezeichneter C-Referenzantwort, derselben Cue und entsprechend
dargebotener D-Folgegruppe (18.850 µs). Im Test erhält D die
C-Antworten auf separat erzeugte visuelle Probevarianten.
D-Frozen erlebt dieselben Pulse. Graph und Kontaktzahl bleiben
in sämtlichen D-Armen gleich (256 Zellen, 16.384 Kontakte).
Der Auswahlalgorithmus erhält keine Information über
die Unterscheidbarkeit oder die Klassenzuordnung der C-Spikes.
Eine identische Replayliste für beide erwarteten Ausgaben ist
eine Negativkontrolle mit genau derselben Portzuordnung.
In einer weiteren Probe werden die Originalzeiten vor der
Verschiebung auf 500-µs-Bins abgerundet. Eingangsorte und
Pulszahlen bleiben dabei erhalten. Cue allein und Leerreiz
dienen der Erkennung spontaner beziehungsweise unspezifischer
Ausgaben.

Primär zählt die strikte beidseitige Wahl der D-Folge bei
unbekannten visuellen Probevarianten. Als Machbarkeitskriterium
gelten mindestens fünf von zehn erfolgreichen Paaren bei
trainiertem D mit C-Konkurrenz und mindestens zwei zusätzliche
Treffer gegenüber denselben Trials mit D-Frozen.
Der Vergleich mit C-Frozen bewertet, ob die Wahl der
C-Gewichte einen Vorteil bringt. Die Stichprobe ist explorativ.
Die Zahl der Fälle misst Netz- und Reizpaare und ersetzt
keine unabhängige statistische Bestätigung.

Das Replay ist eine externe Verbindung zweier Experimente.
Die Ausgabe des D-Observers wirkt auf keine NERVA-Zelle
zurück. Die Architektur im selben Graphen und Handlungen
mit beobachteten Auswirkungen werden separat geprüft.
