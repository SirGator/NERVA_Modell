# LR-0088 · Vorabplan zur lokalen Rezeptoradaptation

Basis sind NERVA 6080dca, NERVA_Modell 5393e50 und NERVA_Math eb8bed7.
LR-0087 liefert die vermessene Kosinusschwelle 0,85 und die
Gegenprobe mit gemeinsamem Helligkeitsanteil.

## Aufbau

Jedes Rezeptorfeld mittelt seine RGB-Samples pro Kanal und gibt
absolute Anregung, signierte Ein-Schritt-Differenz, signiertes Residuum
zur lokalen Spur und signierten Nachbarschaftskontrast getrennt aus.
Der erste gültige Wert initialisiert Spur und letzten Wert. Danach
gilt nach dem Lesen des Residuums die Aktualisierung mit α = 1/16.
Der räumliche Kontrast ist der Mittelwert der Differenzen zu den
existierenden orthogonalen Nachbarn desselben Kanals. Er verwendet
keine Bildgrenzen außer den tatsächlichen Rasterrändern, keine
Segmentierung und keine Information über Bedienaktionen.
Im Hauptversuch sind die Rezeptorfelder auf 16 × 16 angeordnet.

Der externe Beobachter vergleicht sechs gleich dimensionierte
Darstellungen. Absolutwert, Ein-Schritt-Differenz, Spurresiduum,
räumlicher Kontrast, Kontrast plus 1/4 Spurresiduum und Kontrast
plus 1/4 räumlich zentriertes Spurresiduum. Der letzte Term verwendet
denselben Nachbarschaftsoperator auf dem Residuum. Die absoluten
Anregungen werden auch bei der letzten Darstellung weiterhin ausgegeben.
Die Mischung dient der Diagnose und ist später kein vorgeschriebener
neuronaler Rezeptortyp. Alle Arme verwenden dieselben RGB-Eingaben.

## Rasterproben

Acht Layouts aus Seeds 8801 bis 8808. Vier Zustände besitzen
48 gemeinsame und je 16 exklusive 4 × 4-Blöcke in einem 64 × 64-Bild.
Drei Kontraststärken 4, 24 und 90 RGB-Pegel. Basispegel 24 und 165.
Die erste Helligkeit liefert die Referenzen. In der zweiten wird
dasselbe Motiv nach einem Reiz mit anderer Geometrie und gemeinsamem
Grundpegel präsentiert. Ablesung nach einem, 16 und 128 Takten.
Ablesung im stabilen Zustand bei Pegel 24 als Gleichhelligkeitskontrolle.
Zwei separate Kontrollproben verwenden einfarbige Bilder mit
unterschiedlicher Leuchtdichte und mehrere physisch verschiedene
Pixelmuster mit gleichem Mittelwert pro Rezeptorfeld.

Primär zählt die strikte Zuordnung der hellen, seit 128 Takten
sichtbaren Muster zu je vier Referenzen. Ein zu schwacher Vektor
(RMS unter 0,001 des normierten RGB-Bereichs) oder ein Gleichstand
(mindestens zwei Kosinuswerte innerhalb 0,000001 des Bestwerts)
sind Fehlschläge. Zur Überprüfung des bekannten LR-0087-Problems
kommt ein separates Kriterium hinzu. Der eigene Kosinus muss
mindestens 0,85 betragen und jeder Gegenkandidat muss darunter
liegen. Das ist eine Auswertung tatsächlicher Vektoren ohne
Zweiglernen. Jede Layoutfamilie ist eine Einheit. Einzelne
Entscheidungen und Beleuchtungsstufen teilen sich Reize. Deskriptive
gepaarte Differenzen je Layout, keine Schlussfolgerung aus
scheinbar unabhängigen Einzelbildern.

Technisches Rasterkriterium für die räumlich zentrierte Kombination
bei 24 und 90 Kontrastpegeln je mindestens 28/32 strikte Zuordnungen
und mindestens 24/32 getrennte Fälle an der Schwelle 0,85.
Zusätzlich Ablesung nach einem Takt, Statik, Grundhelligkeitsverlust
ohne Absolutkanal und Vergleich zu den anderen Armen ausweisen.
Die 4-Pegel-Bedingung prüft die Messgrenze ohne eigenes Erfolgsgate.

## Frische Debian-Aufnahmen

Vier isolierte Debian-Gäste mit der bestehenden Baby-0-GTK-Oberfläche.
Die Kameraproben stammen aus getrennten Neustarts. Jeder Gast liefert
die Anfangsszene und fünf weitere Zustände. Die fünf Funktionen
Farbe, Zählen, Formen, Folge und Licht werden je einmal physisch
ausgelöst. Die Reihenfolge und zwei von drei vorgegebenen
Zeigerpositionen variieren je Gast. Die erste Position liefert die
Referenz, eine andere liefert den Testreiz für denselben Zustand.
Die Ansichten werden aus der Gastaufnahme gelesen und auf wiederholte
Bildgleichheit geprüft. Keine Interaktion mit dem Langlauf.

Primär auf den unmanipulierten Testaufnahmen mindestens 20/24
strikte Zuordnungen und mindestens 12/24 getrennte Fälle bei
0,85 für die räumlich zentrierte Kombination. Außerdem muss
der Schwellenvorteil gegenüber der absoluten Darstellung in
mindestens drei der vier Starts positiv sein. Bei knapp
überschwelligen Vektoren wird keine Trennung behauptet.
Zusätzlich werden identische RGB-Daten rechnerisch in 0 bis 127
abgebildet und anschließend um 96 Pegel verschoben. Diese
gezielte Beleuchtungsstörung betrifft die Wiedergabe. Sie ist
keine geänderte Bildschirmbeleuchtung des Gasts. Numerische
Beleuchtungsgleichheit und Unterschiede zur natürlichen
Zeigeraufnahme werden getrennt berichtet.

Stille, Gegenkandidaten, instabile Aufnahmen und sämtliche
Gateverletzungen werden erfasst. Der Plan prüft die Eingangsrepräsentation.
Verhalten, neuronale Kontextbildung und Exploration sind eigene
nachfolgende Prüfungen.
