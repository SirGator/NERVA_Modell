# Sensory · Offene Suche nach einer hilfreichen Aufteilung

Acht Starts (29026 bis 29033), je 61 Strukturvarianten und fünf
Lernkontrollen, je mit und ohne Gewichtsänderungen. Jede Variante
durchläuft auf getrennten Netzen beide Übungsreihenfolgen und vier
Zuordnungen. Die **8.448 Durchläufe** dienen der Auswahl. Die
[anschließende Prüfung](PLAN.md) verwendet andere Starts.

![Anzahl der Hemisphären und innere Verschaltung](figures/survey.svg)

## Wie viele Hemisphären und Brücken?

Die Tabelle zeigt den Anteil strenger [Wechsel](development.md)
auf neuen Darstellungen nach beiden Übungen, gemittelt über beide
Paare und beide Übungsfolgen. Jede Zelle des Netzes hat zwölf
innere Eingänge. Bei einer Brücke stammt eine Quelle davon aus
der vorigen Hemisphäre, bei sechs Brücken die Hälfte. Alle Werte
sind Prozentangaben.

| Teile | Innere Zellen je Teil | 0 Brücken | 1 Brücke | 3 Brücken | 6 Brücken |
|---:|---:|---:|---:|---:|---:|
| 1 | 480 | 61,7 | – | – | – |
| 2 | 240 | 63,5 | 62,0 | 64,3 | 62,5 |
| 3 | 160 | 63,0 | 64,1 | 62,2 | 60,7 |
| 4 | 120 | 59,4 | 63,8 | 60,2 | 65,4 |
| 6 | 80 | 64,1 | 62,0 | 64,3 | 66,7 |
| 8 | 60 | 60,7 | 63,0 | 61,2 | 62,2 |
| 16 | 30 | 63,3 | 64,6 | 69,3 | 62,2 |

Der höchste Wert in diesen 25 Vergleichen liegt beim Ring mit
16 Teilen und drei Brücken. Vom ersten Paar sind 59,4 % aller
möglichen Wechsel unmittelbar nach der ersten Übung und am Ende
richtig. Im zusammenhängenden Kern sind es 52,6 %. Der Vorsprung
beträgt 6,8 Punkte. Das zweite Paar erreicht 77,1 % gegenüber
69,8 %. Mehr Teile helfen hier nicht durchgehend.

Bei derselben Kopplung erreicht die wechselseitige Ringvariante
mit 16 Teilen 67,4 %, die Kopplung in acht isolierten Paaren
64,6 %, eine Verteilung über drei Vorgänger 62,0 %. Bleiben die
regelmäßigen Verschiebungen innerhalb jedes Teils unverändert,
erreicht die erste Ringvariante 62,2 %.

## Was ändert die innere Anordnung?

Bei zwei und vier Teilen bleiben drei Brücken je Zelle bestehen.
In jedem Teil gilt jeweils die gleiche Form.

| Innere Form | 1 Teil | 2 Teile | 4 Teile |
|---|---:|---:|---:|
| Gemischt | 61,7 | 64,3 | 60,2 |
| Sechs Felder | 66,4 | 60,9 | 61,2 |
| Nachbarschichten | 57,0 | 65,6 | 68,0 |
| Dichte Gruppen | 65,6 | 64,8 | 64,1 |
| Dreistufige Schleife | 63,8 | 59,6 | 63,5 |
| Zwei gemeinsame Innenfelder | 64,3 | 64,1 | 63,0 |
| Auffächerung mit Rückweg | 62,5 | 60,4 | 65,1 |

Bei vier Teilen erhöhen die Schichten die beidmals richtigen
Wechsel des ersten Paars von 42,7 auf 56,2 % aller ersten Fälle.
Bei einem Teil fallen sie von 52,6 auf 45,8 %. Diese unterschiedliche
Richtung motiviert die zweite Prüfung. Acht Starts und viele
Auswahlmöglichkeiten lassen eine zufällige Spitze zu.

## Einfache Kontrollen und Grenzen

Ohne wirksame innere Verbindungen erreicht das ungeteilte Netz
70,3 % über beide Paare, bei unveränderten inneren Gewichten
68,2 %. Das erste Paar behält in der ersten Variante sogar 69,3 %
aller möglichen Wechsel. Dem besten Ring fehlt deshalb bisher ein
Vorteil gegenüber der einfacheren Schaltung. Ohne Plastizität zum
motorischen Ausgang gelingen null Wechsel. Ohne gemeinsamen
Vorimpuls gelingen 21,9 %. Ohne Abschwächung sind es 49,7 %.

Alle vollständig eingefrorenen Gegenstücke behalten auf jeder
Prüfung ihren Ausgangszustand. Die sechs lediglich beschrifteten
Varianten stimmen mit dem ungeteilten Kern bei motorischen Zeiten,
Gewichtsänderungen, Übungswerten und über die Teile summierten
Spikezahlen überein. Jede Gruppe kann auch ohne Brücke visuelle
Impulse empfangen und an der motorischen Wahl mitwirken. Die
Aufteilung ist daher kein Nachweis notwendiger Zusammenarbeit.

## Schaltung und Kosten prüfen

Der [unabhängige Prüfer](graph_audit.py) zählt bei allen 488
Exporten Kontakte, Vorzeichen, Richtungen, Sensor- und
Motoranschlüsse. Die [Graphdaten](results/survey-graphs.json.gz)
enthalten die gerichtete Kontaktmatrix zwischen den Teilen,
die Zahl erreichbarer geordneter Gruppenpaare einschließlich
Eigenverbindungen, angenommene Tauschvorschläge, die Zahl der
Kanten mit Gegenrichtung und Prüfsummen der Anschlüsse.
Kleine Teilgruppen können mehr Gegenrichtungen erzwingen.
Beispielsweise besitzen beim Start 29026 von 5.760 inneren
Kontakten im ungeteilten Kern 126 eine Gegenrichtung, bei
16 unverbundenen Teilen 2.506. Ein Vergleich verändert mehrere
Struktureigenschaften zugleich.

Die [Antworten](results/survey.json.gz) enthalten auch die
Wandzeiten aller 2.112 Gruppen mit je vier Zuordnungen.
Ihre Summe beträgt 3.245,04 Sekunden bei paralleler Ausführung.
Der erste Prozess endete nach 792 vollständigen Gruppen mit
Signal 15. Die Fortsetzung prüfte den unveränderten Programmhash
und alle Gruppen. Nur für die weiteren 1.320 Gruppen liegt eine
vollständige Prozessabrechnung vor. Sie benötigten mit fünf
Arbeitern 417,80 Sekunden Wandzeit und 2.059,32 CPU-Sekunden
der Kindprozesse, maximal 40.100 KiB je Kindprozess. Für den
ersten Abschnitt fehlt diese CPU-Summe.

Ab `research` mit der Schaltung [fd93745][net] und dem
[Arbeitspunkt decay140](recruitment.md) lässt sich die
[gesamte Suche](survey.py) wiederholen.

~~~sh
python3 -B -m sensory_organization.graph_audit /tmp/survey-graphs.json.gz \
  --binary target/release/examples/sensory_organization
python3 -B -m sensory_organization.survey sensory_organization/results/survey.json.gz
python3 -B -m sensory_organization.survey /tmp/survey.json.gz \
  --binary target/release/examples/sensory_organization --folder /tmp/nerva-survey --jobs 5
~~~

[net]: https://github.com/SirGator/NERVA_Modell/tree/fd937458df55cf91198e53bcee73e04622809cbb/research/examples/sensory_organization
