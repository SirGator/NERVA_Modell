# Gelerntes Vorwegnehmen und die Rolle der Sperrzeit

**740 von 1.536 neuen Fällen** erfüllen alle fünf geforderten
Handlungsverläufe bei beiden Lampenbelegungen. Das Netz kann eine
zweite Bewegung auslösen, bevor es die wirkliche Folge seiner ersten
Bewegung sieht. Ob es danach dieselbe Bewegung wiederholt, hängt
jedoch unmittelbar von der Sperrzeit des Auslösers ab. Für einen
eigenständig erlernten Vergleich zwischen Erwartung und Wirklichkeit
reicht der Befund deshalb nicht aus.

![Einzelne Auslösungen auf neuen Bildern mit und ohne veränderte Sperrzeit](figures/return.svg)

Das Beispiel zeigt eine erfolgreiche Eingabe aus der Hauptserie.
Der erste Auslöser feuert nach 991 µs. Zellen der erwarteten Lampe
feuern nach 2.141 µs, der erste Antwortauslöser nach 3.641 µs.
Wird bei 5.200 oder 7.000 µs die gegenteilige Lampe angeregt,
folgt die andere Bewegung bei 6.700 bzw. 8.500 µs. Unten ändert
sich allein die Sperrzeit der beiden Antwortauslöser.

## Woher kommt die zweite Handlung?

Nach [36 Bildübungen und 48 Begegnungen mit den Lampen](effects.md)
übt das Netz achtmal eine isolierte Zuordnung von einer Lampe zu
einer der zwei bisher freien Motorgruppen. Die 32 Lampenzellen
projizieren vollständig auf die 16 Motorzellen. Der Rückweg erhält
512 lernfähige Kontakte. Der Graph enthält nun 948 Zellen und
18.992 Kontakte. Die letzte Lernphase enthält Zielimpulse an den
Motorzellen. Während der Prüfung erhält das Netz ausschließlich
Bilder und gegebenenfalls den Lampenreiz. Das Modell bestimmt beide
Bewegungen über Spikes an realen Auslösern im simulierten Graphen.

In der [Vorserie](results/return-estimates.json.gz) gelingen mit vier
Verläufen 31 von 72 neuen Fällen. Die [Vorabfestlegung][plan] ergänzt
die erwartete Lampe bei 7.000 µs und verlangt die **gesamte** Folge
der beiden Antwortauslöser über 64 ms. Gezählt wird ein Bildpaar nur,
wenn zehn Verläufe stimmen, fünf je Lampenbelegung.

* Ohne Rückmeldung muss auf die passende erste Handlung bis 3.300 µs
  genau eine passende zweite Handlung vor 5.200 µs folgen.
* Mit der erwarteten Lampe bei 5.200 oder 7.000 µs gilt dieselbe Folge.
* Mit der jeweils entgegengesetzten Lampe muss zusätzlich genau der
  andere Auslöser innerhalb von 2.500 µs nach dem Reiz feuern.

## 32 weitere Netzstarts

Pro Start werden zwei erste Motorbelegungen, zwei Belegungen der
Antwort, drei Ansichten, zwei Handlungsbilder und zwei Zustände
gekreuzt. Das ergibt je 48 Fälle mit geübten und neuen Bildern.
Alle Bedingungen erreichen dieselbe erste Bewegung in 1.508 bzw.
1.172 dieser 1.536 Fälle. Die letzte Spalte verlangt für eine neue
Ansicht alle vier Kombinationen der beiden Bilder und Zustände.

| Bedingung | Vollständige Folge geübt | Vollständige Folge neu | Späte Antwort neu | Alle vier neu von 384 |
|---|---:|---:|---:|---:|
| Konsistente Übung | 1.400 | **740** | 936 | 32 |
| Hälfte der Lampenfolgen vertauscht | 148 | 119 | 492 | 0 |
| Hälfte der Zielbewegungen vertauscht | 0 | 0 | 0 | 0 |
| Rückweg im Test unterbrochen | 0 | 0 | 0 | 0 |
| Bewegungskopie verspätet | 0 | 0 | 1.172 | 0 |
| Lernen der Vorhersage blockiert | 0 | 0 | 779 | 0 |

Die späte Antwort verlangt die richtige erste Bewegung und die
Antwort auf die unerwartete Lampe bei 5.200 µs. Sie kann auch
gelingen, wenn das Netz vorher schweigt. Die verspätete Kopie
löst alle 1.172 Fälle mit richtiger erster Bewegung auf diese Weise.
Bei konsistenter Übung sind es 236 weniger. Vorwegnehmen kann
die Reaktion auf die tatsächliche Umwelt also auch behindern.

Gegenüber den vertauschten Lampenfolgen gewinnt die vollständige
Folge auf neuen Bildern **40,43 Prozentpunkte** (97,5-%-Intervall
36,00 bis 44,86), gegenüber den vertauschten Zielbewegungen **48,18**
(43,75 bis 52,60). Beide Unterschiede sind in allen 32 Starts positiv.
Auf geübten Bildern gelingen alle vier Kombinationen in 283/384
Fällen, auf neuen in 32/384. Bei frühen Reaktionen auf neue Bilder
gab es in den 3.072 einzelnen Umgebungen 1.009 stille und 485
konkurrierende Antworten. Bei 76 weiteren war die einzelne Antwort
falsch. Es gab in den 1.024 Prüfungen mit nur einem Bild keine
eindeutige frühe Antwort.

## Warum bleibt die erwartete Wiederholung aus?

Nach der Hauptserie prüften wir auf den ersten acht Starts gezielt
eine einfachere Erklärung. Die Sperrzeit beträgt 2.500 µs an den
Lampenzellen, 4.900 µs an den Motorzellen und **32.000 µs an den
Auslösern**. Wir verkürzten allein die letzte Zeit an den zwei
Antwortauslösern auf 1.200 µs. Zusätzlich gaben wir beiden Varianten
dieselbe Folge späterer Lampenreize auf getrennten Kopien. Die
Übung, die gelernten Gewichte und sämtliche aufgezeichneten Spikes
der übrigen Zellen stimmten überein.

Die Stichprobe umfasst genau die 194 ursprünglich erfolgreichen
neuen Fälle. Sie bleibt auch bei verändertem Verhalten gleich.
Die Zahlen verlangen jeweils eine Wiederholung oder einen Wechsel
bei **beiden** Lampenbelegungen.

| Rückmeldung nach Bildbeginn | Erwartet, Wiederholung bei 32 ms Sperre | Erwartet, Wiederholung bei 1,2 ms Sperre | Unerwartet, Wechsel bei beiden Sperren |
|---|---:|---:|---:|
| 5.200 µs | 0 | 0 | 194 |
| 7.000 µs | 0 | 0 | 194 |
| 12.000 µs | 0 | 194 | 194 |
| 34.140 µs | 0 | 194 | 194 |
| 34.141 µs | 194 | 194 | 194 |
| 40.000 µs | 194 | 194 | 194 |

Bei kurzer Sperre wiederholen zwei Fälle bereits bei den beiden
frühesten Zeiten die Bewegung **in einer** der zwei Umgebungen.
Deshalb bestehen nur noch 192/194 das ursprüngliche Kriterium.
Bei Start 30206 feuern nach dem Lampenreiz weitere Zellen derselben
Motorgruppe, die beim Vorwegnehmen still waren. Die lange Sperre
verhindert den erneuten Ausschlag am gemeinsamen Auslöser.

Die scharfe Grenze folgt aus den Zeiten des Graphen. Ein neuer
Lampenreiz benötigt 1.300 µs bis zur Motorzelle und 200 µs bis zum
Auslöser. Nach einem ersten Ausschlag bei 3.641 µs ist dieser erst
bei 35.641 µs wieder verfügbar. Der früheste ausreichende Reiz
trifft daher bei **34.141 µs** ein. Bei acht der 346 erfolgreichen
geübten Fälle liegt die Grenze wegen der späteren ersten Antwort
bei 34.741 µs. Die [Nachrechnung](audit_period.py) prüft 1.080
Verläufe direkt an der jeweiligen Grenze und dieselbe Anzahl genau
eine Mikrosekunde davor. Sämtliche 25.920 nachträglich untersuchten
späten Verläufe der ursprünglich erfolgreichen Fälle lassen sich
aus erster Antwort, Lampenreiz, Leitungszeit und Sperrzeit ableiten.

Das Experiment trennt zwei Fragen. Die Vorhersage erfordert Lernen
in beiden Phasen. Die scheinbar selektive Unterdrückung einer
Wiederholung folgt hier bereits aus der Dynamik der Ausgänge.
Eine lernfähige Hemmung müsste sich auch nach vollständiger
Erholung dieser Zellen bewähren.

## Reproduktion

[Vorserie](motor_return.py) mit [180 Simulationen](results/return.json.gz) ·
[Hauptserie](return_confirmation.py) mit [1.536 Simulationen](results/correct.json.gz)
und [Intervallen](results/correct-estimates.json.gz) ·
[Nachversuch](trigger_period.py) mit [128 Simulationen](results/refractory.json.gz)
und [Einzelfällen](results/refractory-estimates.json.gz)

Die [unabhängige Auswertung](audit_return.py) zählt anhand der
Auslöserzeiten sämtliche 18.432 gepaarten Aufgaben der Hauptserie
nach. In 147.456 Vergleichen bleibt die Aktivität bis zur jeweiligen
Rückmeldung identisch. Bei der Kontrolle tatsächlich ausgelöster
Lampenspikes wird die Sperrzeit seit dem letzten Vorhersagespike
derselben Zelle berücksichtigt. Der [Nachversuch][engine] folgt
demselben Aufruf wie die Hauptserie mit dem Modul `trigger_period`
und eigenen Zielpfaden. Aus `research` lassen sich alle Archive
ohne neue Simulation prüfen.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_organization/results
python3 -B -m sensory_organization.audit_return "$p/return.json.gz" "$p/return-estimates.json.gz"
python3 -B -m sensory_organization.audit_return "$p/correct.json.gz" "$p/correct-estimates.json.gz" --confirmation
python3 -B -m sensory_organization.audit_period "$p/correct.json.gz" "$p/refractory.json.gz" "$p/refractory-estimates.json.gz"
python3 -B -m sensory_organization.return_figure
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/b997067fca42a329bffe0d043ea8f5e1f797336d/research/sensory_organization/RETURN_PLAN.md
[engine]: https://github.com/SirGator/NERVA_Modell/tree/36854c9a7de4757ce701d7ed2634c4308b0332ef/research/examples/sensory_organization/forecast
