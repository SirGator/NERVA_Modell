# EFR-01 · Entstehen funktionale Regionen?

**Die Verdrahtung verbessert die Auslese. Ein großer Teil der sichtbaren
Spezialisierung folgt dem Sensorzugang.** Die einfache
aktivitätsabhängige Variante B erreichte auf neuen Familienmitgliedern
96,29 %. Nach dem zufälligen Vertauschen der Übertragungsziele bei
gleichen Graden waren es 83,24 %. Über die Sinnesimpulse allein waren
schon 94,88 % erreichbar. Die gemeinsame Aufgabe lieferte keinen
Vorteil für Verbindungen zwischen den Gruppen.

[Versuchsplan](PLAN.md) · [Auswertung](ANALYSIS.md) ·
[Zeitkontrolle](CONTROL.md) · [Sensorzugang](INPUTS.md) ·
[Umweltwechsel](STABILITY.md) · [Schutz](PROTECTION.md) ·
[Reproduktion](RUN.md) · [Desktop-Vergleich](EFR1-results.md)

Die Literatur zu [aktivitätsabhängigem Umbau](https://pubmed.ncbi.nlm.nih.gov/32269235/)
motiviert die Strukturfrage. Wir verwenden lokale Impulskorrelationen
und suchen nach der Entwicklung mit [Leiden](https://www.nature.com/articles/s41598-019-41695-z)
auf dem Endgraphen nach Gruppen. Der Bezug zu biologischen Arealen
bleibt eine Hypothese. Dasselbe Ausfallmuster kann mit verschiedenen
internen Strukturen vereinbar sein. Darauf weist auch die Arbeit zu
[doppelten Dissoziationen](https://pubmed.ncbi.nlm.nih.gov/15708206/) hin.

## Was wird gelernt?

Eine Zelle erhält zwei zufällig gezogene, verschiedene Kanäle aus
256 Sensoren. Die Entwicklungsregel sieht für jede Zelle nur die
Impulse zweier aufeinanderfolgender Wellen. Zwölf Blöcke mit je 64
Reizen, gleiche Startkanten und zwölf Eingänge pro Zelle. Jede Zelle
kann pro Block höchstens eine Quelle tauschen. Der erste Eingang
ist Teil eines festen gerichteten Kreises. Alle Gewichte sind eins.

Vier Reizfamilien mit je neun gemeinsamen Merkmalen sind in der
Umwelt angelegt. Eine Zelle bekommt weder eine Familiennummer noch
eine Funktion. Nach der Entwicklung klassifizieren extern gelernte
lineare Prototypen die Impulse. Ihre Unterrichtsdaten und die
Kalibrierung zur Gruppenauswahl sind von der Messung getrennt.
Ein Gleichstand über der Auswahlgrenze zählt als Fehler. Die
Kennzahlen beschreiben diese feste Versuchsschaltung. Die Entwicklung
erhält keine Zielantwort und keine Belohnung. Es gibt keine autonome
Motorik und keine neuronale Rückkopplung des Klassifikationsergebnisses.

## Struktur, Abruf und Übertragung

Mittel der 40 Netze je Zeile. Bekannte Einzelmuster werden gestört,
neue Details gehören zu bekannten Familien. Bei Paaren müssen beide
verschiedenen Familien stimmen. Die drei Aufgaben haben je 64 Fälle
pro Netz. Die Trefferwahrscheinlichkeiten bei gleichverteilter Wahl
betragen 1/16, 1/4 und 1/6.

| Variante | Gruppen | Modularität | Interne Kanten | Einzelmuster | Neue Details | Paare |
|---|---:|---:|---:|---:|---:|---:|
| A fest | 9,55 | 0,189 | 31,8 % | 85,66 % | 86,72 % | 86,72 % |
| B mit Umbau | 4,08 | 0,490 | 74,2 % | 85,70 % | **96,29 %** | 97,27 % |
| C zusätzlich Konkurrenz und Feld | 4,28 | 0,485 | 73,6 % | **88,79 %** | 96,02 % | **97,66 %** |
| D zusätzlich Regulation, Schutz und verzögerter Kanal | 4,10 | 0,392 | 64,3 % | 88,44 % | 94,26 % | 96,17 % |

Das skalare Feld mittelt Aktivität entlang von Eingängen. Es gibt
weder eine konkrete chemische Substanz noch ein räumliches Gewebemodell.
Der verzögerte Kanal prüft entfernte Zellindizes. Die Zusatzregeln
kosten Rechenzeit. Gleich sind Kontaktzahl, Präsentationen und
Sensoranbindung innerhalb einer Größe. A bis D prüfen Kombinationen.

| Zellen | A neu | B neu | C neu | D neu | A Einzelmuster | B Einzelmuster |
|---:|---:|---:|---:|---:|---:|---:|
| 1.024 | 73,24 % | 93,75 % | 93,36 % | 91,02 % | 67,38 % | 75,20 % |
| 2.048 | 80,47 % | 94,73 % | 94,53 % | 93,16 % | 79,10 % | 82,42 % |
| 4.096 | 89,84 % | 97,07 % | 96,68 % | 95,70 % | 91,60 % | 87,11 % |
| 8.192 | 93,75 % | 98,05 % | 97,85 % | 95,70 % | 94,14 % | 91,21 % |
| 16.384 | 96,29 % | 97,85 % | 97,66 % | 95,70 % | 96,09 % | 92,58 % |

Bei 1.024 Zellen gewinnt B 20,51 Prozentpunkte auf neue Details
gegenüber A. Bei 16.384 bleiben 1,56 Punkte. Die Reihenfolge für
Einzelmuster dreht sich sogar um. Die Zellzahl skaliert hier auch die
Gesamtzahl der Sensor- und Netzverbindungen. Das Experiment identifiziert
keinen isolierten Effekt der Zellzahl bei gleichbleibender Synapsenzahl.

## Eingriffe und Gegenproben

Für jede Familie wählen wir höchstens eine strukturelle Gruppe anhand
der unabhängigen Kalibrierung. Wir unterdrücken ihre ausgehenden
Sinnesimpulse vor der zweiten Welle und vergleichen mit vier gleich
großen Fremdgruppen ähnlicher Aktivität und Ausgangszahl. Von der
zusätzlichen Einbuße für die Zielfamilie wird die mittlere zusätzliche
Einbuße der drei anderen Familien abgezogen. Fehlende Gruppen zählen
null. Der so definierte **Kontrast** kann zwischen −2 und +2 liegen.
Ein Wert über eins ist möglich, wenn die Kontrollgruppe andere
Familien stärker trifft. Er ist keine Trefferquote.

| Variante | Kontrast | Gruppenzuordnung vertauscht | Zeiten je Zelle gemischt | Wechselseitige Ausfälle | Bei Zeitmischung |
|---|---:|---:|---:|---:|---:|
| A | 0,0116 | 0,0023 | 0,0116 | 34/240 | 34/240 |
| B | 1,1063 | 0,0016 | 0,0106 | 240/240 | 18/240 |
| C | 1,1027 | 0,0060 | 0,0019 | 240/240 | 17/240 |
| D | 1,1356 | 0,0111 | 0,0109 | 240/240 | 29/240 |

In D kostet der gezielte Eingriff auf der bevorzugten Familie im
Mittel 94,22 Prozentpunkte. Die Kontrollstilllegung erhöht die
Trefferquote dort um 4,93 Punkte. Der Unterschied beträgt somit
99,15 Punkte. Bei den übrigen Familien liegt er bei −14,41 Punkten.
Beide Anteile ergeben gemeinsam den Kontrast von 1,1356. Beim paarweisen
Kriterium müssen beide Gruppen jeweils der eigenen Familie stärker
schaden als der anderen. Die sechs Paare je Netz sind abhängig.

Hauptvergleich D minus A für den Kontrast **+1,1240**. Die acht
über jeweils fünf Größen gemittelten Unterschiede betragen 1,111,
1,120, 1,133, 1,115, 1,128, 1,173, 1,111 und 1,101. Perzentilintervall
von 95 % über 4.000 Ziehungen ganzer Starts [1,112, 1,141].
Zweiseitiger Vorzeichenwechsel bei symmetrischer Nullverteilung
2/256. Wiederholte Reize und Netze verschiedener Größe zählen hier
nicht als unabhängige Starts. Zusatzvergleiche sind explorativ.

### Wie viel erklärt der Sensorzugang?

An der **ersten Welle allein** ergeben die in D gefundenen Gruppen
bereits den Kontrast 1,1102. Bei einer erneuten Prüfung mit exakt
denselben beiden Sensoren je Vergleichszelle sind viele Zellen
unpaarbar. Wir lassen sie in beiden Eingriffen aktiv. Die zusätzliche
Kontrolle verwendet dieselbe kleine Teilgruppe mit Abgleich von
Aktivität und Ausgangszahl. Anteile sind über Netze gemittelt.

| Variante | Paarbarer Teil | Kontrast der Teilgruppe mit Aktivitätsabgleich | Mit gleichen Sensoren | Neue Details nach Zieltausch |
|---|---:|---:|---:|---:|
| A | 14,76 % | 0,00137 | 0,00078 | 86,25 % |
| B | 6,96 % | 0,00221 | 0,00026 | 83,24 % |
| C | 6,82 % | 0,00143 | 0,00039 | 85,35 % |
| D | 7,03 % | 0,00293 | 0,00039 | 83,71 % |

Bei D umfasst das Intervall mit Sensorabgleich [−0,00052, 0,00143].
Schon der kleine Eingriff allein verringert die messbare Wirkung stark.
Die Unpaarbarkeit verbietet eine Hochrechnung auf die vollständige
Gruppe. Die präzisere Differenz zwischen Zielwert und stärkstem
Konkurrenten pro Zelle zeigt bei D noch einen kleinen Kontrast von
0,000262 [0,000221, 0,000308]. Die Ausgangszahlen unterscheiden sich
bei den Sensorpaaren um durchschnittlich 2,25 Kontakte.

Die letzte Spalte verändert in einem getrennten Versuch die Ziele der
Kontakte. Alle Eingangs- und Ausgangszahlen bleiben gleich, die
Prototypen werden neu bestimmt. B verliert 13,05 Prozentpunkte
[10,31, 16,25], D 10,55 [8,28, 13,24]. Der große Kontrast in D
bleibt dabei für die **ursprünglichen** Gruppen mit 1,0767 weitgehend
erhalten. Er belegt daher allein keine notwendige Aufgabenverteilung.
Der Gewinn der intakten Verdrahtung auf dem Gesamtproblem ist belastbarer.

### Zusammenarbeit

Bei D stimmen intakt 96,17 % der Paare, ohne gruppenübergreifende
Kontakte 96,02 %, bei gleich vielen zufällig entfernten Kontakten je
Ziel 94,62 %. Auch B und C zeigen keinen zusätzlichen Schaden der
gezielten Trennung. A fällt bei beiden Eingriffen auf rund 36 %.
Die externe Auslese kann zwei Familien getrennt erkennen. Die Aufgabe
verlangt keine zwingende Weiterverarbeitung des Ergebnisses einer
Gruppe in einer anderen.

## Stabilität und Umweltwechsel

Acht neue Starts, drei Größen, zwölf zusätzliche Entwicklungsblöcke.
Zwei externe Leser für die beiden Umwelten werden am ersten
Messpunkt mit getrennten Referenzen trainiert und bleiben eingefroren.
Der bereinigte Rand-Index (ARI) vergleicht Gruppen unabhängig von
ihrem Namen. Eins bedeutet gleiche Zuordnung, null entspricht etwa
zufälliger Übereinstimmung bei festen Gruppengrößen.

| Variante | Alte Familien vorher | Gleiche Umwelt | Nach Wechsel | Neue Familien nach Wechsel | ARI gleich | ARI Wechsel |
|---|---:|---:|---:|---:|---:|---:|
| A | 85,03 % | 85,03 % | 85,03 % | 88,74 % | 1,000 | 1,000 |
| B | 95,77 % | 95,70 % | 77,60 % | 84,18 % | 0,814 | 0,031 |
| C | 95,90 % | 95,90 % | 77,73 % | 85,61 % | 0,788 | 0,026 |
| D | 94,99 % | 95,77 % | 81,05 % | 89,19 % | 0,723 | 0,020 |

In B bleiben bei gleicher Umwelt 54,2 % der Kanten und fast die ganze
Familienleistung erhalten. Die Einzelmuster fallen trotzdem von 84,57 %
auf 60,87 %. Stabile Kategorien können mit Detailverlust einhergehen.
Nach Wechsel und Neuanpassung des D-Lesers erreichen alte Familien
82,62 % und neue 96,55 %. Der alte Verlust bleibt größtenteils bestehen.

### Längerer Schutz mit falscher Zuordnung als Gegenprobe

Weitere acht Starts, dieselben drei Größen. E verlängert den Schutz
wiederholt bestätigter Kontakte in D. F verschiebt nur den zusätzlichen
Bonus innerhalb der Zelle. Der verzögerte Kanal bleibt jeweils gleich.
Die Ausgangswerte der neuen Starts weichen von der vorigen Reihe ab.

| Variante | Alte Familien vorher | Alte Familien nachher | Neue Familien nachher | Alte Einzelmuster nachher | Mittel der kleineren Familienquote je Netz |
|---|---:|---:|---:|---:|---:|
| D | 95,83 % | 84,83 % | 86,39 % | 68,49 % | 82,16 % |
| E | 95,70 % | 92,19 % | 85,16 % | 79,69 % | 84,64 % |
| F | 95,83 % | 89,65 % | 86,52 % | 74,41 % | 84,70 % |

E gewinnt gegenüber D 7,36 Prozentpunkte auf alten Familien und
11,20 auf alten Einzelmustern. Neue Familien verlieren 1,24 Punkte.
Für das vorab gewählte Minimum ergibt sich +2,47 Punkte
[0,20, 4,82], beim Vorzeichenwechsel p = 0,102. Bei acht Starts
sind die Unsicherheitsverfahren hier uneinig. Gegen F beträgt der
Unterschied −0,07 Punkte [−1,30, 0,98]. Das gibt keinen belastbaren
Gesamtsieg für E. Der ARI nach dem Wechsel bleibt auch bei E mit
0,057 niedrig. Besserer Abruf erfordert hier keine weitgehend
unveränderte Einteilung der Zellen.

## Nächster entscheidender Versuch

Die Reizfamilien sind in allen bisherigen Versuchen vorgegeben.
Für eine Prüfung der Zusammenarbeit sollte ein späterer Reiz nur
im Zusammenhang mit einem früheren eindeutig sein. Der Leser darf
nur auf die letzte Welle zugreifen. Ein zeitlich vertauschter erster
Reiz und gradgleiche Kantentausche prüfen, ob Informationen zwischen
den Gruppen tatsächlich zum Ergebnis beitragen. Solange dieser Nachweis
fehlt, bleiben die Regeln im optionalen Entwicklungsteil.
