# C→D · Vorabplan für Dosis, Träger und Spikezeit

Der erste C→D-Anschluss variierte Dosis, Träger und
Zeitfolge gemeinsam. Wir prüfen diese Einflüsse nun im
unveränderten LR-0090-D-Simulator mit synthetischen
Kontextpulsen. Alle Bedingungen verwenden 256 Zellen und
16.384 aktive Kontakte. Der Graph kennt keine Kennung der
synthetischen Reize oder Zielgruppen. Er erhält Pulse und
den festgelegten Plastizitätszustand.

## Paarung und Faktoren

Sechs neue Netzstarts 92041–92046 werden mit vier
Reizbelegungen 92201–92204 vollständig gekreuzt.
Pro Kombination sind Cue-Adressen, Ausgangsadressen,
Zuordnungspermutation, Reihenfolge beim Lernen und
Verschaltung für sämtliche Bedingungen identisch.
Die Kontextadressen stammen aus drei disjunkten, zufällig
gewählten Reserven für gemeinsame und exklusive Träger.
Innerhalb jeder Reserve werden bei mehr Pulsen zusätzliche
Adressen aus derselben Reihenfolge hinzugenommen.

- Dosis 8, 16 oder 24 Pulse pro Kontext. Jede aktive
  Kontextzelle erhält genau einen äußeren Puls.
- Trägerüberlappung 0, 50 oder 100 Prozent der je Kontext
  aktiven Eingangsadressen.
- Zeitstruktur synchron bei 16.000 µs, hälftig gesplittet
  zwischen 15.500 und 16.500 µs oder mit vertauschten
  frühen und späten Adressen im zweiten Kontext. Beide
  Splitbedingungen haben dieselbe Anzahl von Spikes pro
  Zeit und Kontext. Gemeinsame und exklusive Adressen
  verteilen sich gleichmäßig auf beide Zeitpunkte.
- Pair-STDP aktiv oder eingefroren. Beide erleben
  dieselben 12 Darbietungen je Kontext mit derselben
  Cue bei 17.250 µs und der extern dargebotenen Folge
  bei 18.850 µs. Bei der Probe wird die Folge ausgelassen.

In jeder Kombination werden Cue, Kontext und Leerreiz
über unabhängige Kopien getrennt geprüft. Eine zusätzliche
Reproduktion derselben Probe verschiebt jeden Kontextpuls
um deterministische, portabhängige ±50 µs. Diese Störung
wird in der Grundauswertung ausgelassen und getrennt
berichtet. Sie kennt die Einordnung des Kontexts nicht.

## Auswertung

Primär zählt die strikte richtige Ausgabe in beiden
Kontexten des gleichen Netz- und Reizpaars gemäß dem
bestehenden D-Auslesefenster. Mindestens vier verschiedene
Zellen der Zielgruppe müssen reagieren und die rivalisierende
Gruppe um mindestens zwei übertreffen. Einzelantworten,
Enthaltung und Fehlausgaben werden mitgezählt. Eine strengere
Zusatzprüfung verlangt außerdem Enthaltung ohne Cue, ohne
Kontext und bei leerer Probe.

Die extern prüfbare Verschiedenheit zweier Pulse wird
zuerst exakt über die Listen der Zeit-Adress-Paare bestimmt.
Volle Trägerüberlappung bei vertauschter Phase isoliert
zwei unterscheidbare Zeitcodes mit gleichem Trägersatz,
gleicher Pulszahl und gleichem Zeithistogramm. Die synchrone
und die unvertauscht gesplittete Vollüberlappung dienen als
Kontrollen mit vollständig gleichen Kontextpulsen.
Ein biphasig vertauschter Code gilt in dieser Screening-Aufgabe
als funktional nutzbar, wenn mindestens die Hälfte der 24
Netz- und Reizpaare beide Ausgaben richtig auslöst und
gegenüber der eingefrorenen Kontrolle ein Vorteil mit
positiver unterer Intervallgrenze vorliegt.

Vorab ausgewertete Kontraste sind der Dosisvergleich 24
zu 8 bei jeweils festem Überlappungsgrad und Zeitmodus,
der Vergleich 100 zu 0 Prozent Überlappung bei fester
Dosis und Zeitstruktur sowie das Vertauschen der Phase
bei gleicher Dosis, gleichen Trägern und gleicher zeitlicher
Verteilung. Die Effekte verwenden gekreuzte gepaarte
95-%-Bootstrapintervalle über Netzstarts und Reizbelegungen.
Das Screening besitzt keine Anpassung nach Testtreffern.
Die Intervalle dienen der Eingrenzung von Hypothesen
über diese Versuchsreihe.
