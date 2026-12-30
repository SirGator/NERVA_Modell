# Wenn die beiden visuellen Wege einander hemmen

Mit gegenseitiger Hemmung gelingen **630 von 648** vollständigen
Entscheidungen bei neuen Darstellungen der Frage und der Zeichen.
Bei identischen Lernverläufen mit abgeschalteten hemmenden Ausgängen
gelingen 101. Selbst wenn die Kontrolle für jeden Netzstart anhand
der Testergebnisse die beste von sieben Schwellen wählen darf,
kommt sie auf 533.

![Vollständige Entscheidungen mit verschiedenen Kontrollen und sieben Schwellen](figures/competition.svg)

## Was die Schaltung leisten muss

Die [Positionsaufgabe](temporal.md) zeigt eine Frage und danach zwei
Bilder. Die beiden sichtbaren Fragen w und g fordern je nach Übung
das erste oder das zweite Bild an. Das Netz übt an einzeln besetzten
Stellen. Im Test sind beide besetzt. Für eine vollständige Entscheidung
müssen die Bewegungen bei beiden Reihenfolgen, beiden Fragen und
entgegengesetzten Bedeutungen gelingen. Die Frage erscheint jeweils
in derselben Ansicht wie die beiden Zeichen. Alle drei Bilder wechseln
also gemeinsam in eine bisher ungeübte Darstellung.

In jedem der beiden Wege erregen acht Zellen die Weiterleitung des
eigenen Bilds. Acht weitere Zellen hemmen die Weiterleitung des
anderen Bilds. Die Zellen beider Gruppen besitzen dieselbe abgestufte
Schwellenverteilung von 1,04 bis 1,12. Wir behalten 640 Zellen und
15.904 Kontakte. Die [Vorserie](results/competitive.json.gz) umfasst
40 Varianten und sechs Starts. Nach der [Vorabfestlegung][plan] folgen
**36 weitere Netzstarts**, 16 Bedingungen und zwei Welten, insgesamt
1.152 Simulationen. Die Aufnahmen sind aus der Vorserie bekannt.

## Acht richtige Entscheidungen pro Fall

| Bedingung | Bewegung richtig / 5.184 | Bewegungen vollständig / 648 | Muster vollständig / 648 | h, r, y vollständig / 324 |
|---|---:|---:|---:|---:|
| Gegenseitige Hemmung | 5.151 | 630 | 594 | 295 |
| Ohne Hemmwirkung, gleiche Schwellen | 3.726 | 101 | 26 | 10 |
| Ohne Hemmwirkung, mittlere Schwelle 1,12 | 4.962 | 490 | 359 | 173 |
| Einheitliche Schwelle mit Hemmung | 5.097 | 603 | 543 | 271 |
| Frühere Schaltung mit Schwelle 1,09 | 4.666 | 333 | 264 | 133 |
| Nur erregende Auswahlzellen, neue Stärken | 4.364 | 259 | 159 | 90 |
| Hemmung des eigenen Wegs | 0 | 0 | 0 | 0 |
| Motorlernen aus | 0 | 0 | 594 | 295 |
| Fragelernen aus | 0 | 0 | 0 | 0 |
| Umgekehrte Bedeutung im ersten Block | 842 | 0 | 0 | 0 |
| Umgekehrte Bedeutung im zweiten Block | 1.482 | 4 | 0 | 0 |

Bei der Weitergabe zählen nur vollständig erhaltene Elektrodenmuster
ohne jede zusätzliche Aktivität im gemeinsamen Feld. Für h, r und y
gibt es keine geübten Bewegungen. Die beiden Leistungsmaße lassen
sich trennen. 32 von 36 Netzen lösen alle 18 neuen Paarentscheidungen.
Eine richtige Bewegung ist auch bei unvollständiger Weitergabe möglich.

| Hauptvergleich mit gegenseitiger Hemmung | Differenz in Prozentpunkten | 98,33-%-Intervall | Starts mit mehr als 5 Punkten Gewinn |
|---|---:|---:|---:|
| Bewegungen gegenüber ausgeschalteter Hemmung | +81,64 | +71,45 bis +90,59 | 36/36 |
| Bewegungen gegenüber bester Schwelle je Netz | +14,97 | +9,41 bis +20,22 | 26/36 |
| Weitergabe unbekannter Zeichen gegenüber ausgeschalteter Hemmung | +87,96 | +81,48 bis +93,83 | 36/36 |

Alle drei Vergleiche erfüllen das festgelegte Kriterium. Im zweiten
beträgt die obere Binomialsumme 0,00567 bei einer Grenze von 0,01667.
Zwei Starts verlieren gegenüber der für sie besten Schwelle, acht
erreichen dieselbe Zahl. Die Referenz umfasst genau die sieben
geprüften Einstellungen. Andere Schaltungen ohne Hemmung können
leistungsfähiger sein.

## Wo die Hemmung wirkt

In allen 72 Weltverläufen stimmen bei aktiver und ausgeschalteter
gegenseitiger Hemmung während der Übung sämtliche Spikezeiten,
Zelladressen, Änderungszahlen und Endgewichte überein. In den
einzeln geübten Zeichen blieb die Wirkung unterhalb der messbaren
Spikeschwelle. Erst die gemeinsam gezeigten Bilder
legen die Wirkung offen. Wenn die Hemmung den eigenen Weg trifft,
ändern sich in allen 72 Verläufen bereits die motorischen Endgewichte.
Dieser Vergleich vermischt Lernen und Abruf.

Die Streuung der Schwellen ist ein eigener, kleinerer Effekt.
Gegenüber einheitlichen Schwellen bei gleicher Hemmung gewinnen
neun Starts, 26 liegen gleichauf und einer verliert. Dieser Vergleich
war beschreibend. Die Schaltung kennt weiterhin die Bildzeiten.
[Andere Zeitabstände und Cursorbewegungen](visual_limits.md) sind
eigene Prüfungen.

## Nachrechnung

[Versuch](competition_confirmation.py) · [Daten](results/lateral.json.gz) ·
[Schätzungen](results/lateral-estimates.json.gz) ·
[Prüfer](audit_competition.py) · [Schaltung][engine]

Die unabhängige Rechnung prüft 86.685.331 Spikes in 443.520 Übungen
und Tests, 30.452.904 Gewichtsänderungen nach Weg und Übung,
9.437.184 Endgewichte sowie die Schwellenwahl und alle drei Intervalle.
Für die Vorserie genügt der [allgemeine Prüfer](audit_temporal.py).
Aus `research` ausführen.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_organization/results
python3 -B -m sensory_organization.audit_temporal "$p/competitive.json.gz" "$p/competitive-estimates.json.gz"
python3 -B -m sensory_organization.audit_competition "$p/lateral.json.gz" "$p/lateral-estimates.json.gz"
python3 -B -m sensory_organization.competition_figure
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/e8935ae4aad6aa3d582ed852ec72f1d1033d4ba7/research/sensory_organization/COMPETITION_PLAN.md
[engine]: https://github.com/SirGator/NERVA_Modell/blob/1a73a73b28c1c97263aa63e50527d4f8fd6b3515/research/examples/sensory_organization/timed_visual/graph.rs
