# Geschlossenes Replay intrinsischer Wahl an der Textsättigung

Das Replay verwendet den bereits verifizierten nativen
[kontextgebundenen Motortreiber](../adaptive_motor/PLAN.md). Ein Modell
erhält ausschließlich die tonischen Rezeptorimpulse des aktuellen
Vorbilds. Sein Vorschlag bestimmt die bestätigte Motoraktion und
wählt das zugehörige **wirklich aufgezeichnete** Differenzraster aus
dem [physischen Sättigungskorpus](../saturation/README.md) und dem
[Sensor-Audit](../saturation_detail/README.md). Gewebeschwellen und
Lernregeln bleiben für alle Abläufe und alle neuen Seeds fest.

[Vorabplan](PLAN.md) · [Primärentscheidung](results/decision.json) · [Je Seed und Kontext](results/seeds.csv) · [Kontextabschnitte](results/visits.csv) · [Wechselfenster](results/switches.csv) · [Gepaarte Effekte](results/paired.csv) · [Native Verlaufshashes](results/observations.json.gz)

## Ergebnis

Der lokale Lerner erfüllte das Pilotkriterium in beiden Kontextkalendern.
Er nutzte **790/1.152 Gelegenheiten (68,6 %)** im geblockten und
**909/1.152 (78,9 %)** im verschachtelten Ablauf. Jeweils **22/24**
Netzstarts übertrafen sowohl eingefrorenes Lernen als auch die
gleichverteilte A/B-Wahl.

| Arm | Geblockt wirksam | Verschachtelt wirksam |
| --- | ---: | ---: |
| Lokaler Erwerb | 790/1.152 | 909/1.152 |
| Eingefroren | 583/1.152 | 566/1.152 |
| Kopie unterbrochen | 583/1.152 | 566/1.152 |
| Früherer Rückweg | 551/1.152 | 548/1.152 |
| Gleichverteilt A/B | 561/1.152 | 589/1.152 |
| Gleichverteilt A/B/Warten | 410/1.152 | 399/1.152 |

Gegenüber der starken Zufallskontrolle erreichte der lokale Arm gepaarte
Zuwächse von +19,9 Prozentpunkten [15,5; 24,5] und +27,8 Prozentpunkten
[23,6; 31,7]. Der verschachtelte Ablauf lag für die lokale Regel um
10,3 Prozentpunkte [5,1; 15,6] höher. Die Zahl der wirkungslosen Tasten
sank von 333 auf 219 und Warten von 29 auf 24. Beide Kontextvarianten
profitierten. Alle Intervalle sind beschreibende 95%-Bootstrap-Intervalle
über die 24 gepaarten Seeds.

## Wechsel und Diagnose

Der erste Wechsel auf den bisher ungesehenen zweiten Kontext war im
geblockten Ablauf der schwächste Punkt. Bei Gelegenheit 17 waren
2/24 Vorschläge wirksam, gegenüber 10/24 bei eingefrorener
Plastizität. Bei der Rückkehr zum ersten Kontext in Gelegenheit 33
waren es 15/24 beziehungsweise 14/24. Unmittelbar nach den 32
verschachtelten Wechseln je Seed erreichte die lokale Regel
590/768 wirksame Entscheidungen, die eingefrorene Kontrolle 370/768.
Diese Gelegenheiten liegen an verschiedenen Stellen der beiden
Abläufe. Der direkte Ablaufvergleich verwendet deshalb alle 48
Gelegenheiten je Seed.

In der gekoppelten Teilreihe mit sechs Seeds erreichte local
205/288 beziehungsweise 237/288 nützliche Vorschläge. Frozen und
copy_off kamen bei exakt denselben zugestellten Erfahrungen auf
je 143/288 beziehungsweise 139/288. Die gekoppelten Vorschläge
änderten die Erwerbshistorie nicht. Der nachgeschaltete native
Beobachtungspfad antwortete im lokalen Arm auf alle 1.699 nützlichen
Fälle und keinen der übrigen 605 Slots. In den verworfenen
Licht-Terminalproben waren 39/48 beziehungsweise 47/48 Vorschläge
wirksam, bei frozen jeweils 23/48. Die Lichtprobe verändert den
Hintergrund bei denselben physischen Wirkungsformen.

Geblockt und verschachtelt verwenden pro Seed dieselben 48
Gelegenheiten, dieselbe Kontextdosis sowie dieselben Start- und
Endkontexte. Der feste Ablauf betrifft nur die ausgewählte Umgebung.
Jeder native Vergleich erhält die zu seinem eigenen Vorschlag
zugehörige Archivwirkung. Die zusätzlichen gekoppelten Kontrollen
der ersten sechs Starts erhalten pro Slot exakt die Erfahrung des
lokalen Arms. Deren eigene Vorschläge bleiben hypothetisch.

Die Tabellen führen Warten als eigenen Ausgang. Die
Unsicherheitsintervalle sampeln ganze Netzstarts. Die Bilder stammen
aus einem einzigen bereits ausgewerteten physischen Gast. Die neuen
Seeds prüfen neue neuronale Ausgangszustände, während beide
Abläufe dieselben aufgezeichneten Wirkungen wiederverwenden. Der
geschlossene Zusammenhang dieser Messung gilt zwischen freiem
nativem Vorschlag und archivierter Folge. Er stellt keine weitere
Ausführung in der laufenden VM dar. Die abschließenden Licht- und
Musterproben laufen auf verworfenen Zustandskopien.

## Reproduktion

Im Verzeichnis `research`:

```sh
PYTHONPATH=. python3 -m action_effect.debian_goal_choice.adaptive_policy.study verify
PYTHONPATH=. python3 -m action_effect.debian_goal_choice.adaptive_policy.study replay
```

Der zweite Aufruf vergleicht jeden vollständigen nativen Vorschlags-
und Rückmeldungstrace anhand seiner Prüfsumme, alle ausgegebenen
Handlungen und die verworfenen Terminalproben. Er verwendet
`target/release/nerva-contextual-motor` mit dem Fingerabdruck des
Messlaufs. Alle 228 nativen Historien mit zusammen 10.944
Erfahrungsgelegenheiten und 912 archivierten Terminalproben wurden
exakt reproduziert. Der Aufruf startet keine Debian-VM und benötigt
keine privaten Bilddateien. `run --yoked` war der Aufruf für die
ursprüngliche Archivmessung.
