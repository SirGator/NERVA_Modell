# Wann helfen getrennte schnelle und langsame Eingänge?

**Mit getrennten Zwischenzellen gelingen 21 von 288 vollständigen
neuen Ansichten, mit gemischten Eingängen 8 von 288.** Der Unterschied
tritt besonders dann auf, wenn die Bewegungskopie später eintrifft.
Die bisherige Schaltung mit einer einheitlichen Laufzeit erreicht
12 von 288. Gegenüber dieser Referenz bleibt der Vorteil unsicher.

Das ist ein kontrollierter Versuch mit lernenden NERVA-Netzen
in einer simulierten Welt mit zwei Lampen. Er untersucht einen
zeitlichen Aspekt einer kleinhirnähnlichen Region. Ob er sich
auf die laufende Debian-VM übertragen lässt, bleibt offen.

[Vorabplan](CEREBELLUM_TEST_PLAN.md) ·
[Versuchsprogramm](cerebellum_test.py) ·
[Archiv aller 480 Läufe](results/cerebellum-test.jsonl.xz) ·
[Ergebnisse je Start](results/cerebellum-test-estimates.json.gz) ·
[Kontrolle der Zwischenzellen](cerebellum_test_relay.py) ·
[Tests](test_cerebellum_test.py)

## Was sich zwischen den Armen verändert

Im [NERVA-Lampenversuch](../sensory_organization/effects.md) löst das
erste Bild eine eigene Bewegung aus. Der sichtbare Kontext bestimmt,
welche von zwei Lampen daraufhin aufleuchtet. In der zweiten Welt
sind die Folgen vertauscht. Das Netz muss die Lampe **vor** ihrer
Rückmeldung vorhersagen. Die Signale laufen über 128 Zwischenzellen.
Jede erhält 16 visuelle Eingänge und sechs Kontakte von Kopien
derselben Bewegung. Damit lässt sich eine Teilfrage aus der
[Kleinhirnforschung](../KLEINHIRN_MATHEMATIK.md) untersuchen.
Soll jede Zelle mehrere Ankunftszeiten mischen oder sollen
verschiedene Zellen zu verschiedenen Zeiten reagieren?

Die [neue Verdrahtungsoption](../examples/sensory_organization/forecast/graph.rs#L72-L120)
ändert ausschließlich die Laufzeit zwischen Bewegungskopie und
Zwischenzelle. Die 948 Zellen, alle 18.480 Kontakte, die anfänglichen
Gewichte und die Lernregel bleiben erhalten. Die beiden wichtigsten
Arme haben dieselbe Verteilung der Laufzeiten, auch innerhalb jedes
der beiden Bewegungskanäle.

| Arm | Verteilung innerhalb einer Bewegung mit 64 Zwischenzellen |
|---|---|
| Getrennt | 32 zufällig gezogene Zellen bekommen alle sechs Kopien nach 100 µs, die übrigen 32 nach 700 µs |
| Gemischt | Jede Zelle erhält drei Kopien nach 100 µs und drei nach 700 µs |
| Mitte | Alle Kopien nach 400 µs, reguläre Lampenreferenz |
| Früh | Alle Kopien nach 100 µs |
| Spät | Alle Kopien nach 700 µs |

**Eine zweite Laufzeit** betrifft den Weg vom Bewegungsauslöser bis
zur Kopie. Nach 36 Bewegungsübungen lernt das Netz während 48
Lampenversuchen mit dieser Laufzeit bei 400 µs. Bei der Prüfung
eingefrorener Kopien verschieben wir sie separat auf 100 oder 700 µs,
lassen sie bei 400 µs oder setzen die Kopie als Negativkontrolle
auf 10.400 µs. Der Ausgang muss bis 3.300 µs vorliegen. Die
Lampenrückmeldung beim Üben kam erst zwischen 3.450 und 4.050 µs.
In den gewerteten Prüfungen bleibt diese Rückmeldung aus.

Jeder der 24 neuen Starts 32300 bis 32323 durchläuft fünf Arme,
zwei Motorbelegungen und beide Welten. Das ergibt 480 trainierte
Netze mit identischen Bildfolgen und Rückmeldungen zwischen den
gepaarten Armen. Der Prüfer kontrolliert die 768 Kopiekontakte je
Netz sowie den Verlauf vor den Zwischenzellen einschließlich der
ersten Bewegungen.

Ein **Einzelfall** verlangt die richtige Bewegung und die jeweils
richtige Vorhersage in beiden Welten. Es müssen mindestens vier
Zellen der Zielgruppe und zwei mehr als in der Gegengruppe feuern.
Für eine **vollständige Ansicht** müssen alle vier Kombinationen
von Handlung und Kontext stimmen. Pro Arm und Abrufzeit ergeben
sich auf neuen Bildern 24 × 2 × 3 = 144 Ansichten oder 576
Einzelfälle. Fehlende Bewegungen und Stille zählen als Misserfolg.

## Ergebnisse

Der [vorab festgelegte Hauptvergleich](https://github.com/SirGator/NERVA_Modell/blob/a410e7c6782e862c8a86d72a633a25b7e4793749/research/sensory_model/CEREBELLUM_TEST_PLAN.md)
fasst die beiden verschobenen Abrufzeiten 100 und 700 µs zusammen.
Die getrennte Variante erreicht 7,29 % vollständige neue Ansichten,
die gemischte 2,78 %. Der gepaarte Unterschied von **+4,51
Prozentpunkten** hat ein 95-%-Bootstrapintervall von **+1,04 bis
+8,68**. Damit ist das geplante Kriterium erfüllt.

Wir berechneten zuerst je Netzstart die Differenz der Erfolge unter
zwölf Möglichkeiten. Anschließend zogen wir 100.000-mal 24 dieser
Startdifferenzen mit Zurücklegen und werteten die 2,5- und
97,5-Perzentile der Mittelwerte aus. Die 288 Ansichten wären
als unabhängige Stichproben ungeeignet.

**Wie stabil ist der Befund?** Sieben Starts gewinnen mit Trennung,
15 enden gleich und zwei verlieren. Ein nachträglicher zweiseitiger
Vorzeichentest berücksichtigt nur die Richtung bei den neun
ungleichen Starts. Unter gleicher Gewinn- und Verlustchance ergibt
sich $p=0{,}180$. Dieser Test lässt die Anzahl zusätzlicher Erfolge
je Start außer Betracht. Die Evidenz für einen Vorteil *bei den
meisten Starts* bleibt damit schwach. Gegenüber der einheitlichen
Mitte beträgt die Differenz nachträglich +3,13 Punkte mit einem
95-%-Intervall von −1,74 bis +7,99.

### Neue Darstellungen

Die erste Zahl jeder Zeile pro Abrufzeit zählt vollständige
Ansichten von 144, die zweite richtige Einzelfälle von 576.

| Laufzeit zur Zwischenzelle | Kopie 100 µs | Kopie 400 µs wie im Training | Kopie 700 µs | Beide verschobenen Zeiten, von 288 bzw. 1.152 |
|---|---:|---:|---:|---:|
| Getrennt | 10 · 281 | 9 · 278 | 11 · 257 | **21 · 538** |
| Gemischt | 8 · 266 | 8 · 230 | 0 · 37 | **8 · 303** |
| Mitte | 5 · 277 | 8 · 300 | 7 · 268 | 12 · 545 |
| Früh | 1 · 159 | 15 · 305 | 11 · 301 | 12 · 460 |
| Spät | 3 · 264 | 9 · 274 | 7 · 257 | 10 · 521 |

Bei 700 µs bleibt die gemischte Schaltung in 1.071 von 1.152
einzelnen Weltprüfungen unter der Mindestzahl von vier
Lampenzellen je Gruppe. Mit Trennung sind es 556. Die Bewegung
selbst ist über sämtliche Bedingungen hinweg in 466 von 576
neuen Fällen richtig. Die Unterschiede liegen in der Vorhersage.
Bei den Einzelfällen über beide verschobenen Zeiten liegt die
einheitliche Mitte mit 545 von 1.152 sogar leicht vor der Trennung.

### Geübte Darstellungen und Leerproben

| Laufzeit zur Zwischenzelle | Kopie 100 µs | Kopie 400 µs | Kopie 700 µs |
|---|---:|---:|---:|
| Getrennt | 93 · 511 | 97 · 519 | 85 · 496 |
| Gemischt | 90 · 513 | 98 · 515 | 0 · 131 |
| Mitte | 79 · 492 | 97 · 521 | 84 · 499 |
| Früh | 16 · 326 | 106 · 527 | 92 · 512 |
| Spät | 54 · 452 | 88 · 512 | 93 · 507 |

Auf geübten Bildern stimmen 570 von 576 Bewegungen. Die
Negativkontrolle mit 10.400 µs liefert in allen Armen null
richtige gemeinsame Fälle auf geübten wie neuen Bildern. Hier
kann die aktuelle Kopie die Lampenauslese bereits rechnerisch
nicht rechtzeitig erreichen. Bei den unvollständigen Eingaben
entsteht in keinem Arm und bei keiner Laufzeit eine eindeutige
Lampenantwort, jeweils 0 von 384. Die Leerproben sind dieselben
für geübte und neue Darstellungen und werden nur einmal gezählt.

## Warum trifft die späte Kopie den gemischten Arm besonders?

Nach Sichtung der ersten Läufe prüften wir die Zwischenzellen
zusätzlich. Dazu rekonstruierten wir ihre 16 visuellen Eingänge
aus dem Startwert und die sechs Kopieeingänge aus den
aufgezeichneten Kontakten. Räumliche Abschwächung und zeitlicher
Abfall gehen getrennt in die Rechnung ein. Bis 2.950 µs muss
ein Impuls die Zwischenzelle verlassen, damit er nach weiteren
350 µs eine Lampenzelle noch vor oder an der Frist erreicht.

Für die [Schaltung](../examples/sensory_organization/forecast/graph.rs)
mit 3.600 µs Membranzeitkonstante werden gleichzeitig eintreffende
Signale addiert. Solange die Zelle unter ihrer
Schwelle eins liegt, lautet die Rechnung zwischen den Ankunftszeiten

$$
V_j=V_{j-1}\exp\!\left(-\frac{t_j-t_{j-1}}{3600}\right)
+\sum_{e\text{ bei }t_j}w_e\exp(-r_e/5).
$$

$r_e$ ist der Abstand zwischen Quelle und Ziel im Modell. Die
Nachrechnung beginnt beim Ruhewert null. Sie reproduziert alle
335.909 rechtzeitigen Impulse einschließlich Zellnummer und
Zeitpunkt sowie alle stillen Fälle bei 2.949.120 Prüfungen
einzelner Zwischenzellen. Die Zahl ergibt sich aus 240 gepaarten
Läufen, vier Zeiten, 24 Bildpaaren und 128 Zellen. Für die
Zwischenschicht genügt jeweils die erste Welt, da die
Impulsfolgen vor den Lampenzellen zwischen beiden Welten
auf Gleichheit geprüft wurden.

In einer zweiten Rechnung summierten wir die bis zur Frist
verfügbaren positiven Eingänge ohne zeitlichen Abfall. Sie dient
als obere Schranke für Zellen, die mit diesen Eingängen überhaupt
die Schwelle erreichen könnten. Die Tabelle gilt für neue
Darstellungen und 700 µs Kopielaufzeit, je 73.728 Zellprüfungen.

| Schaltung | Ausreichende Summe ohne Abfall | Tatsächlich rechtzeitige Impulse | Durch Abklingen unter der Schwelle |
|---|---:|---:|---:|
| Getrennt | 11.879 | 10.608 | 1.271 |
| Gemischt | 11.499 | 5.236 | 6.263 |
| Mitte | 12.373 | 10.515 | 1.858 |

**Rechenbeispiel.** Bei einer Bewegung nach 991 µs erreichen die
ersten drei Kopien der gemischten Schaltung mit 700 µs Kopielaufzeit
und 100 µs Weiterleitung die Zelle bei 1.791 µs. Das fällt mit dem
Kontext zusammen. Die übrigen drei Kopien erreichen sie 600 µs
später. Bei nur drei gleichzeitig aktiven visuellen Eingängen
beträgt die obere Schranke der ersten Gruppe
$3\cdot0{,}13+3\cdot0{,}115=0{,}735$. Beim zweiten Eintreffen sind
es selbst ohne räumliche Abschwächung höchstens
$0{,}735\exp(-600/3600)+0{,}345\approx0{,}967$.
Ein Impuls ist unter diesen Voraussetzungen ausgeschlossen.
Kämen alle sechs Bewegungseingänge gleichzeitig mit diesem Kontext
an, läge die obere Schranke bei 1,08 und die tatsächliche Stärke
hinge von den Abständen ab.

Diese Diagnose erklärt einen Teil des Weges bis zur
Zwischenaktivität. Die Kopiezeiten unterscheiden sich auch beim
**Lernen**. Deshalb lässt sich der gesamte Unterschied in der
späteren Lampenwahl noch nicht zwischen Erwerb und Abruf aufteilen.
Dazu wäre als Nächstes auf identischen trainierten Zuständen nur
die Laufzeit der sechs Kontakte beim Abruf zu wechseln.

## Nachprüfen

Im Verzeichnis `NERVA_Modell/research` mit Python und der
Standardbibliothek ausführen. Die erste Auswertung vergleicht
alle Werte mit dem veröffentlichten Ergebnis. Die zweite rechnet
die frühe Aktivität der Zwischenzellen nach.

~~~sh
python3 -B -S -m unittest sensory_model.test_cerebellum_test
python3 -B -S -m sensory_model.cerebellum_test
python3 -B -S -m sensory_model.cerebellum_test_relay
~~~

Für eine eigene Wiederholung einen frischen Ausgabepfad benutzen.
Die [native Versuchsschaltung](https://github.com/SirGator/NERVA_Modell/tree/36b7d1e5c33636a83880dbdfa3729aefd3e78ebb/research/examples/sensory_organization/forecast)
wird gegen den im [Bauprogramm](build.py) fixierten Framework-Stand
gebaut. `revision` im Archiv bezeichnet diesen Framework-Stand.
Der Fingerabdruck des ausführbaren Programms steht je Datensatz
im Feld `engine`.

~~~sh
mkdir -p target
dest=$(mktemp -d "$PWD/target/region-cb-replay.XXXXXXXX")
CARGO_TARGET_DIR="$dest" python3 -B -S -m sensory_model.build --offline --test
python3 -B -S -m sensory_model.cerebellum_test \
  --binary "$dest/release/examples/sensory_organization" \
  --folder "$dest/simulations" --jobs 5 \
  --archive "$dest/repeat.jsonl.xz"
~~~
