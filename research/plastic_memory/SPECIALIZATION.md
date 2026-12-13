# Unterschiedlich schnelles Lernen im selben Netzwerk

Anschlussversuch nach den ersten 32 Folgen. Der pauschale Faktor
ein Viertel war im ersten Mittelwert stärker als die adaptive Regel.
Deshalb prüfen wir, was bei einer anderen Aufteilung desselben
nominellen Lernbetrags passiert. Die Idee unterschiedlicher
Lerngeschwindigkeiten greift eine Frage der
[komplementären Lernsysteme](https://pubmed.ncbi.nlm.nih.gov/7624455/)
auf. Dieser Versuch hat weder einen separaten episodischen Speicher
noch Replay und erlaubt keine Zuordnung zu bestimmten Hirnregionen.

## Vor der Auswertung

32 neue Folgen nach dem ersten [Versuchsplan](PLAN.md) mit Startwerten
6311 bis 6342. Vier aktive Einzelmerkmale und sechs aktive Paare.
Gleiche Verschaltung und gleiche Abfragen. Beim Eingang jedes
Ausgangsneurons ergibt sich je Folge die gleiche Summe der eingestellten
Faktoren. Die resultierenden Gewichtsänderungen können verschieden
sein, da die Gewichte selbst und ihre Begrenzung eine Rolle spielen.

| Zuteilung | Einzelmerkmal | Paar | Summe über zehn aktive Kontakte |
|---|---:|---:|---:|
| Gleich | 1/4 | 1/4 | 5/2 |
| Schnelle Paare | 1/16 | 3/8 | 5/2 |
| Langsame Paare | 7/16 | 1/8 | 5/2 |

Für jede der drei Zuteilungen prüfen wir zusätzlich, was geschieht,
wenn die bisherige lokale Schutzregel den jeweiligen Faktor bei
Widerspruch nochmals viertelt. Dabei wird nur die nominelle Summe
vor dem Eingreifen der Schutzregel konstant gehalten. Die Synapse
kennt die Art ihres Eingangs und ihre eigene Änderungsgeschichte.

Das Hauptmaß und die vier Einzelwerte bleiben unverändert. Primär
vergleichen wir schnelle Paare mit der gleichmäßigen Zuteilung,
jeweils ohne den zusätzlichen lokalen Schutz. Zweitens vergleichen
wir schnelle mit langsamen Paaren ohne Schutz. Dann vergleichen wir
innerhalb jeder Zuteilung die Varianten mit und ohne Schutz und
berichten die Differenz dieser Effekte zwischen schnellen Paaren und
Gleichverteilung. Bei jedem Vergleich werden die 32 vollständigen
Folgen 2 000 Mal paarweise gezogen, Startwert 6343. Angegeben werden
die Perzentile 2,5 und 97,5. Die zusätzlichen Vergleiche sind
explorativ und dienen zum Verständnis des Mechanismus.
