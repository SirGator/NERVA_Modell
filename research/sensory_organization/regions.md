# Zwei zusätzliche Regionen als notwendiger Übertragungsweg

In der [ersten Untersuchung](confirmation.md) können alle Teile
die motorischen Gruppen direkt erreichen. Hier erhält nur noch
die Hälfte der inneren Zellen das visuelle Signal. In einer
Versuchsreihe haben ausschließlich die zwei anderen Regionen
einen Ausgang zu den motorischen Zellen. Welche Zellen auf welche
Zeichen reagieren, ergibt sich aus der Verschaltung, der Dynamik
und der bisherigen Übung.

## Wo das Signal entlangläuft

| Gruppe | Größe | Visuelle Eingänge je Zelle | Innere Eingänge | Motorische Ausgänge je Zelle in der Variante mit Weiterleitung |
|---|---:|---:|---|---:|
| Hemisphäre H0 | 120 | 16 | 6 lokal, je 3 aus R2 und R3 | 0 |
| Hemisphäre H1 | 120 | 16 | 6 lokal, je 3 aus R2 und R3 | 0 |
| Zusatzregion R2 | 120 | 0 | 6 lokal, je 3 aus H0 und H1 | 8 |
| Zusatzregion R3 | 120 | 0 | 6 lokal, je 3 aus H0 und H1 | 8 |

In der direkten Gegenprobe kommen alle motorischen Kontakte aus
H0 und H1. Dabei bleiben die visuellen und die inneren Kontakte
exakt gleich. Jede der 128 Elektroden erreicht 30 Zellen, jede
motorische Zelle besitzt 60 Eingänge, darunter zwölf hemmende.
Jede aktive Ausgangsquelle erreicht zweimal jede der vier
motorischen Gruppen, mit unterschiedlichen Zielzellen. Der
Umfang von **640 Zellen und 11.520 Kontakten** bleibt erhalten.
Die Verdopplung von Eingangsgrad und Ausgangsgrad einzelner
Zellen gegenüber der früheren verteilten Anordnung verhindert
einen Vergleich allein über die Zahl der Regionen.

Alle Teile laufen im selben NERVA-Graphen. Bei `pairs` verkehren
H0 und H1 nur untereinander und R2 und R3 nur untereinander.
Bei `separate` gibt es die beiden unabhängigen Schleifen H0 ↔ R2
und H1 ↔ R3. `cycle` verbindet H0 → R2 → H1 → R3 → H0. `via`
entspricht der Tabelle. Alle vier Anordnungen haben denselben
inneren Ein- und Ausgangsgrad pro Zelle. Die
[unabhängige Exportprüfung](graph_audit.py) zählt die tatsächlich
erreichbaren Wege und gleicht die Anschlüsse ab.

## Die erste Gegenprobe

Die [erste Serie](relay.py) umfasst sechs neue Starts 29034 bis
29039. Die Bildpaare, Reihenfolgen, vier Zuordnungen und der
[strenge Wechsel](development.md) bleiben gleich. Bei `low390`
gelingen nach der ersten Übung 45,8 % der Wechsel auf neuen
Darstellungen. Nach der zweiten Übung gelingen noch 4,2 % des
ersten und 59,7 % des zweiten Paars. Die direkte Ausgabe erreicht
unter denselben Lernparametern 65,3 % bei beiden Paaren.

Im getrennten Graphen feuern die motorischen Zellen bei der
Prüfung kein einziges Mal. Die ersten beiden Teile sind aktiv.
Die inneren Antwortzahlen und ihre Gewichtsänderungen stimmen
zwischen direkter Ausgabe und Weiterleitung bei sonst gleichen
Einstellungen überein. Das prüft, dass der reine Wechsel des
Ausgangsorts die Kernaktivität unbeeinflusst lässt.

## Wo entsteht die Lerninterferenz?

Die [zweite Serie](regional_learning.py) verwendet acht neue
Starts 29040 bis 29047. Eine Matrix legt fest, welche der
vorhandenen inneren Verbindungen lernen dürfen. Die Reihenfolge
der Indizes ist Quelle, dann Ziel. Die Plastizität zum motorischen
Ausgang bleibt eingeschaltet. „Hinweg“ meint H0/H1 → R2/R3.

| Einstellung und lernende innere Kontakte | Erstes Paar vor zweiter Übung | Erhalten auf allen Fällen | Zweites Paar am Ende | Stille | Gleichstand |
|---|---:|---:|---:|---:|---:|
| Schwach, alle | 37,5 | 0,0 | 63,0 | 1,4 | 20,7 |
| Schwach, nur Hinweg | 37,5 | 0,0 | 62,0 | 1,4 | 21,0 |
| Schwach, außer Hinweg | 7,3 | 4,2 | 4,2 | 87,8 | 0,3 |
| Empfindlich, alle | 5,2 | 0,0 | 0,0 | 0,0 | 97,5 |
| Empfindlich, nur Hinweg | 6,2 | 0,0 | 0,0 | 0,0 | 98,0 |
| Empfindlich, außer Hinweg | 61,5 | 37,5 | 39,1 | 4,6 | 23,3 |
| Empfindlich, keine | 61,5 | 37,0 | 40,1 | 4,7 | 23,7 |

Prozentwerte über beide Reihenfolgen. Die ersten drei Spalten
messen Wechsel auf neuen Ansichten, die letzten beiden einzelne
Wahlen am Ende. Die schwache Einstellung braucht hier das Lernen
auf dem Hinweg, damit überhaupt viele Antworten ausgelöst werden.
Bei empfindlicherem Ausgang ist der Hinweg schon anfangs kräftig.
Lernt er weiter, kommt es zu sehr vielen Gleichständen. Die zwei
Einstellungen unterscheiden sich in mehreren Parametern. Für
die Wirkung des Lernorts zählt jeweils der Vergleich innerhalb
eines Parameterblocks.

## Zeitliche Gruppierung und inneres Gewebe

In der [dritten Serie](regional_survey.py) verwenden wir acht neue
Starts 29054 bis 29061. Die schwache Einstellung bleibt `low390`.
Als kräftigere Variante nehmen wir `firm-local` mit festem Hinweg
und lernenden lokalen und rückkehrenden Kontakten. Auch sie hat
lernende motorische Verbindungen. Bei gleichmäßiger Übertragung
benötigt jeder innere Kontakt 600 µs. Bei ungleichen Laufzeiten
benötigen 720 Kontakte zu den Zusatzregionen 240 µs, 720 benötigen
960 µs. Die übrigen 4.320 behalten 600 µs. In der gemischten
Anordnung hat jede Zusatzregion 60 schnelle und 60 langsame
Empfänger. Bei regionaler Trennung hat jede Region nur eine
Laufzeit auf dem Hinweg.

| Zeitlage | Schwach | Kräftig | Kräftig mit Innenfeldern in R2 und Dreierzyklus in R3 |
|---|---:|---:|---:|
| Alle gleich | 28,4 | 45,8 | 49,5 |
| R2 schnell, R3 langsam | 33,3 | 46,6 | 49,0 |
| R3 schnell, R2 langsam | 28,1 | 52,9 | 51,3 |
| Beide Zeitlagen in beiden Regionen | 22,7 | 26,6 | 30,5 |

Die Werte messen Wechsel in Prozent über beide Paare nach der
zweiten Übung. Die ersten zwei Spalten verwenden gemischtes Gewebe.
Gegenüber den beiden regional getrennten Varianten ist die gleiche
Mischung der Laufzeiten innerhalb beider Regionen auffällig schwach.
Die mittlere Laufzeit allein kann diese Differenz nicht erklären.
Ob lokale Kontakte zwischen frühen und späten Zellen dazu beitragen,
muss ein Eingriff zeigen. Die regionale Trennung besitzt bisher
keinen deutlichen Vorteil gegenüber lauter gleichen Laufzeiten.

Bei gleicher Laufzeit und dem kräftigeren Ausgang ergeben sich
folgende Werte, wenn nur das Gewebe einer der Zusatzregionen
wechselt. Alle äußeren Kontakte sind identisch.

| Gewebe | Nur R2 verändert | Nur R3 verändert |
|---|---:|---:|
| Gemischte Referenz | 45,8 | 45,8 |
| Sechs Felder | 46,9 | 49,7 |
| Nachbarschichten | 47,7 | 47,4 |
| Dichte Gruppen | 48,2 | 47,4 |
| Dreistufige Schleife | 46,9 | 49,0 |
| Zwei gemeinsame Innenfelder | 46,1 | 48,2 |
| Auffächerung mit Rückweg | 47,4 | 48,4 |

In der Variante mit zwei getrennten Schleifen und im großen
Zyklus erreichen beide Paare im Mittel jeweils 47,9 %. Die
direkte Ausgabe mit denselben kräftigen Parametern endet bei
99,5 % Gleichständen, die direkte Ausgabe mit den schwächeren
Parametern erreicht hingegen 66,4 % Wechsel. Der Vergleich zeigt,
wie stark die Eignung des Ausgangs von seiner Anbindung abhängt.
Er belegt keine allgemeine Überlegenheit der Zusatzregionen.

## Daten und Aufwand

Alle Serien sind Entwicklung. Jedes Ergebnis beruht auf einer
neuronalen Wahl ohne vorgegebenes Ziel während der Probe.
Das Netz steuert hier keine reale Tastatur. Die Funktionsnamen
„Weiterleitung“ und „Seitenschleife“ bezeichnen Verbindungen,
keine bestätigte biologische Entsprechung.

| Serie | Netzläufe | Wandzeit | CPU der Kindprozesse | Spitzenwert je Kindprozess |
|---|---:|---:|---:|---:|
| [Weiterleitung](results/relay.json.gz) · [Graphen](results/relay-graphs.json.gz) | 1.152 | 137,93 s | 543,84 s | 35.228 KiB |
| [Lernorte](results/regional-learning.json.gz) | 1.792 | 196,96 s | 779,15 s | 37.856 KiB |
| [Zeit und Gewebe](results/regional-survey.json.gz) · [Graphen](results/regional-graphs.json.gz) | 2.432 | 166,61 s | 986,40 s | 41.164 KiB |

Die native Schaltung ist für die erste Serie `5484201`,
für die weiteren `49ba176`. Ab `research` sind alle drei
Einzelarchive ohne erneute Simulation prüfbar.

~~~sh
p=sensory_organization/results
python3 -B -m sensory_organization.relay "$p/relay.json.gz"
python3 -B -m sensory_organization.regional_learning "$p/regional-learning.json.gz"
python3 -B -m sensory_organization.regional_survey "$p/regional-survey.json.gz"
python3 -B -m sensory_organization.measures "$p/relay.json.gz"
python3 -B -m sensory_organization.measures "$p/regional-learning.json.gz"
python3 -B -m unittest sensory_organization.test_relay
~~~
