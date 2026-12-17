# Zeitlicher Transport bei gleicher Dosis · Vorabplan

## Bezug und Reichweite

Der [Sensorversuch](../sensory_effect/README.md) lieferte auf sechs
physisch gepaarten A/B/Warten-Tripeln an zwei Rezeptoradressen
reproduzierbare frühe Latenzunterschiede. Bei B trat zusätzlich
ein später Impuls auf. Die sechs Hintergründe und Zeigerpositionen
lieferten beim verstärkten Zeitrest dieselben Impulse. Geprüft wird,
welcher Anteil bei gleicher Dosis durch das eingefrorene Baby-1-Gewebe
bis zu den Empfängern gelangt. Die Diagnose untersucht exakte Zeiten
und gestörte Eingänge. Keine Aktion wirkt auf eine Umgebung zurück.
Keine Auswertung steuert die neuronale Dynamik.

## Zustand und technische Kontrolle

Die drei Netzstarts 92041, 92042 und 92043 und sechs Ausgangsbilder
der [Weiterleitungsprüfung](../paired_debian/RELAY_PLAN.md) liefern
18 gemeinsame Vorzustände des Baby-1-Copy-Graphen. Alle Messarme
bleiben bei 1.951 Zellen, 38.372 Synapsen, 24 ms Messfenster,
eingefrorenen Gewichten und ohne Aktionsquittung. Das Vorbild bleibt
wie im Vorgängerversuch räumlich kodiert. Im zweiten Bild werden
Eingangspakete direkt an denselben Sensoren experimentell ersetzt.
Das ist kein Dauerbetrieb des Zeitrezeptors.

Alle Vorzustände müssen anhand der historischen Prüfsummen
übereinstimmen. Zur Kontrolle müssen die unveränderten
Kontrastpakete von A, B und Warten exakt die alten regionalen
Spikehashes, Zählungen und Quorumzeiten ergeben. Ein technischer
Fehler bricht die Messung ab. Aufnahmen und Modellzustände
bleiben unter Verschluss.

## Gleiche Adressen und getrennte Dosisbedingungen

Nur die Messleitung ordnet die physisch aufgezeichneten Pakete
A und B zu. Die Simulation erhält ausschließlich Zeiten, Adressen
und Amplituden. Der gemeinsame zweiteilige Zeitreiz ist

| Eingang | Adresse 342 | Adresse 344 |
| --- | ---: | ---: |
| A | 1.175 µs | 1.248 µs |
| B | 1.129 µs | 1.217 µs |

Jeweils drei Kontrollen werden gekreuzt.

1. Nur die beiden frühen Impulse mit je 1,125 Amplitude.
2. Dieselbe zusätzliche Dosis wie der beobachtete späte B-Impuls
   als Erhöhung der ersten Amplitude an Adresse 342 auf 2,25.
3. Zusätzlicher Impuls an Adresse 342 nach 2.329 µs, jeweils 1,125.

Damit bleibt die Gesamtanregung innerhalb jedes A/B-Paars identisch.
Vergleich 2 zu 3 erhält auch die Gesamtdosis je Adresse. Der
späte A-Impuls ist eine kontrollierte Ergänzung. Der frühe B-Arm
lässt den dritten Impuls kontrolliert weg. Der erste A- und dritte
B-Arm entsprechen den vollständigen physischen Zeitcodes ohne
zusätzliche Störung. Warten liefert keine Zeitimpulse und dient
als gemeinsame Nullkontrolle.

## Störungen und Kriterien

Unveränderte Zeiten sind die Vorlagen. Zusätzlich acht Durchläufe
mit ganzzahligen, gleichverteilten und unabhängig je Impuls
gezogenen Störungen von höchstens 8 µs sowie acht mit höchstens
40 µs. Die beiden Schlüssel haben unabhängige Störungen. Die
frühen Störungen werden über alle Dosisarme gepaart. Zwei weitere
Kontrollen verschieben sämtliche Zeiten gemeinsam um −40 und
+40 µs. Das prüft, ob der zeitliche Abstand robuster als die
absolute Latenz ist. Die gesonderte Auswertung des ursprünglichen
Paares mit ungleicher Impulszahl erfolgt nur ohne Zeitstörung.

Die primäre Messung verwendet die ersten Spikezeiten der
homologen Empfängerzellen 768+342 und 768+344 im Arm mit zwei
frühen Impulsen. Je Netzstart und Ausgangsbild sind beide
unveränderten A/B-Vorlagen erforderlich. Richtige Auslese verlangt
streng kleineren absoluten Summenabstand zum eigenen Zeitvektor
als zur anderen Vorlage. Fehlende erste Spikes in einer Vorlage
oder der Probe, identische Vorlagen und Gleichstände zählen als
Fehler. Für einen Hinweis auf robusten zeitlichen Transport
fordern wir bei ±8 µs mindestens 75 % über alle Entscheidungen
und wenigstens zwölf der 18 Ausgangszustände mit mindestens
75 % richtigen Entscheidungen. Auch Stille und Nichterreichen
der Sensoradresspaare gehen in alle Nenner ein.

Sekundär prüfen wir den Abstand zwischen beiden ersten
Latenzen, die Zahl und Menge antwortender Zellen, die Reihenfolge
in 250-µs-Bins und die exakten regionalen Zeiten. Die beiden
frühen Impulse haben in A und B einen Abstand von 73 bzw. 88 µs.
Bei ungleicher Impulszahl müssen Ladung und Latenz ausdrücklich
getrennt bleiben. Die Vorlage ist rein extern. Selbst perfekte
Zuordnung belegt weder internen Abruf noch eine erlernte
Handlungswirkung. Die drei Netze und eine einzige physische
Zeitpaarform erlauben keine allgemeine Leistungsprognose.
