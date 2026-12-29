# Der richtige Kontakt allein garantiert keine brauchbare Bildantwort

Ohne direkte Anregung der Ausgänge finden 158 der 160
Ausgabeneuronen ihren eigenen Zeicheneingang. **5.185 von
7.680 Bildpositionen** gelingen anschließend vollständig,
gegenüber 6.582 mit vorgegebener Verbindung. Die
[Hauptprüfung](refinement-transfer-protocol.md) scheitert sowohl
an der geforderten Zahl 6.144 als auch am Abstand zur vorgegebenen
Verdrahtung. Die dünnere Anregung liefert mit 6.352 ein besseres
diagnostisches Ergebnis. Sie war kein zweiter Hauptversuch.

## Entstehung der Zeichenverbindungen

In jedem der 40 neuen Graphen 22701 bis 22740 waren zunächst alle
16 direkten Verbindungen zwischen vier Eingängen und vier Ausgängen
frei. In der [gewählten Bedingung](refinement-gain.md) regten wir
128-mal nur innere Zellen mit Wahrscheinlichkeit 1/8 an. Die
Umgebung meldete eine eindeutig erkennbare Ausgabe anschließend
über den zugehörigen Zeicheneingang zurück. Dies ist eine externe
Informationsquelle für die Zuordnung. Kein Prüfbild, kein
Ausgangsindex und kein Symbol gehen als Argument in die lokale
Partnerwahl ein.

Unter 370 bis 408 möglichen Quellen fanden 38 Graphen alle
vier richtigen Partner. Die beiden falschen Zuordnungen blieben
auch mit der Korrelationsregel stark. Die 3.900 eindeutigen
Ausgaben führten zu 101 richtigen Kontakten ab 0,25. Bei 1/32
entstanden aus nur 1.499 Ausgaben 159 richtige, darunter 156
starke Kontakte. Ein Ausgang bildete keinen Kontakt.

Die alte Steigung und die Korrelation erhalten dieselben
Quellen und denselben fortlaufenden Zustand. Eine konstante
Stärke von 0,35 hebt alle tatsächlich gewählten Kontakte auf
die Obergrenze. In den 38 Fällen ohne Auswahlfehler liefert
diese Kontrolle exakt die visuellen Verbindungen, Aktivitäten
und Entscheidungen der vorgegebenen Verdrahtung. Die fehlenden
299 Lösungen bei konstanter Stärke stammen also aus zwei
Graphen.

## Lernen mit Bildern

Vor dem ersten Bild endet die Erkundung nach 12,8 s Modellzeit.
Die anschließenden 64 Bild-Zeichen-Paare und 256 Übungen
benötigen die Ausgabe als Empfänger einer visuellen Lernregel.
Wir messen deshalb zusätzlich, welchen bereits verbundenen
Partner die [lokale Kovarianz](refinement-partner-current.md)
nach den ersten 64 Paaren wählt. Die vier Zuordnungen beginnen
jeweils am gleichen Erkundungsende. Der Test zeigt nur Bilder.
Ein vollständiger Treffer verlangt einen Spike und den höchsten
Ausgabewert am passenden Port bei jeder der vier Zuordnungen.

| Anregung und Kontaktstärke | Richtiger Vergleichspartner / 640 | Einzeln / 30.720 | Vollständig / 7.680 |
|---|---:|---:|---:|
| 1/8 Korrelation | 604 | 27.592 | 5.185 |
| 1/8 Steigung | 264 | 12.097 | 326 |
| 1/8 konstant | 632 | 28.922 | 6.283 |
| 1/8 vorgeschrieben | 640 | 29.261 | 6.582 |
| 1/8 ohne Zeichenkontakt | 0 | 85 | 0 |
| 1/8 entkoppelte Rückmeldung | 8 | 796 | 0 |
| 1/8 verschobene Rückmeldung | 0 | 41 | 0 |
| 1/8 zufällige visuelle Quellen | 604 | 7.989 | 40 |
| 1/32 Korrelation | 634 | 28.982 | 6.352 |
| 1/32 Steigung | 130 | 5.782 | 104 |
| 1/32 konstant | 636 | 29.113 | 6.444 |

Die Korrelation gewinnt gegenüber der Steigung 4.859 Positionen
auf 33 Graphen. Gegenüber konstanter Stärke verliert sie 1.098
und gewinnt nur auf 16 Graphen. Ein größeres relatives Gewicht
bei hohem Gleichlauf verbessert manche schwachen Antworten.
Diese Daten begründen keine Überlegenheit des zusätzlichen
Korrelationsfaktors gegenüber einem einheitlichen Anfangswert.

## Richtung und Polarität

Die verschobene Rückmeldung führt zu 160 um eins verschobenen
Verbindungen. Bei der vorhergesagten Gegenrichtung der Bildantwort
gelingen 5.329 Positionen statt null, mit einem Gewinn auf
36 Graphen. Die zeitgebundene entkoppelte Rückmeldung ist
bei spontanen Ausgaben nicht exakt ausgeglichen.

Die akute Sperre der neuen erregenden Bildkontakte senkt die
Hauptbedingung auf null vollständige und null einzelne Antworten.
Bei Sperre der hemmenden Bildkontakte sinkt die Zahl vollständiger
Treffer auf 4.975. Der Verlust von 210 auf 26 Graphen verfehlt
die Grenze von 384. Die Zahl konkurrierender Antworten,
gezählt als zusätzlich aktive Ausgänge je Darbietung, steigt von
420 auf 1.028. Dieser Befund zur Konkurrenz ersetzt das
verfehlte Kriterium nicht.

## Reproduktion

~~~sh
python3 -B research/token_ports/refinement_transfer.py
python3 -B research/token_ports/refinement_transfer.py --run /tmp/new-transfer --jobs 6
~~~

Die erste Zeile prüft die [Archive](refinement_transfer) einschließlich
der Impulse, Rückmeldungen, Gewichte, Portidentitäten, Stimuluszeiten,
Aktivitätsverläufe und Paarkontrollen. Die 40 Prozesse benötigten bei
sechs parallelen Läufen zusammen 3.027,80 s Laufzeit. Der höchste
gemeldete RSS betrug 22.484 KiB pro Prozess. Vier Zeichen und
synthetische Bildvarianten erlauben noch keine Aussage über freie
Sprachverwendung oder die Verallgemeinerung auf natürliche Bilder.
