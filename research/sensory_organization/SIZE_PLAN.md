# Vorabfestlegung · Größe der Hemisphären und Lernrichtung

Die [bisherige Untersuchung](confirmation.md) vergleicht gleich
große Teile. Hier testen die neuen Starts 29500 bis 29531 zwei
Hemisphären mit 240 + 240, 160 + 320, 120 + 360, 80 + 400 und
60 + 420 inneren Zellen. Bei ungleichen Größen werden die beiden
Seiten auch vertauscht. Äußere Eingänge und motorische Anschlüsse
bleiben je Start identisch.

## Was wird konstant gehalten?

Alle Bedingungen verwenden denselben [Generator][source] für die
beiden Hälften. Pro Richtung gibt es 0, 240 oder 720 Brücken.
Jede der 480 inneren Zellen behält zwölf innere Ein- und Ausgänge.
Die [Graphprüfung](graph_audit.py) zählt beide Richtungen und
Vorzeichen je Kontaktplatz unabhängig. Genau ein Fünftel der
Brücken wirkt hemmend. Pro Richtung unterscheiden sich die
Brückenzahlen der Zellen innerhalb derselben Hälfte höchstens
um eins.

In einer kleineren Hälfte hat jede Zelle dadurch mehr Kontakte
zur anderen Seite. Im Grenzfall mit 60 Zellen und 720 Brücken
pro Richtung führen alle zwölf inneren Kontakte nach außen.
Das Experiment prüft die Aufteilung bei gleicher Gesamtmenge
an Austausch. Eine Trennung von Populationsgröße und lokaler
Kontaktzahl pro Zelle bleibt offen.

## Zwei Hauptfragen

1. Bewahrt eine Aufteilung 1 zu 3 gegenüber 1 zu 1 mehr von
   der ersten Aufgabe? In beiden Fällen gibt es 240 Brücken pro
   Richtung. Alle inneren Kontakte können lernen.
2. Ist bei 1 zu 3 und demselben Austausch die erste Aufgabe
   besser erhalten, wenn nur die Brücken **von klein nach groß**
   statt nur die Brücken **von groß nach klein** lernen?
   Alle lokalen Kontakte und jeweils genau 240 Brücken lernen.
   Die 240 festen Brücken der Gegenrichtung übertragen weiter
   die ursprüngliche Stärke. Die Topologie bleibt identisch.

Die [Auswertung](asymmetry.py) misst die nach der ersten und nach
der zweiten Übung richtigen Wechsel des ersten Paares geteilt durch
alle Fälle des ersten Paares auf neuen Darstellungen. Sie entspricht
der [Erhaltungsmessung](PLAN.md) der früheren Untersuchung. Stille
und Gleichstände bleiben Fehler. Beide Übungsreihenfolgen, die vier
motorischen Zuordnungen und beide Orientierungen der Größen werden
innerhalb eines Starts zusammengefasst.

Für die zwei gerichteten Differenzen gelten zweiseitige
97,5-%-Perzentilintervalle mit 99.999 Ziehungen ganzer Starts,
NumPy `default_rng(20261230)` in aufsteigender Startreihenfolge.
Eine Untergrenze über fünf Punkten gilt als deutlicher Vorteil,
sofern die beschreibenden 95-%-Untergrenzen für Erwerb und
Neulernen jeweils über −5 Punkten liegen. Ein Intervall innerhalb
±5 Punkten spricht für einen kleinen Effekt. Eine Obergrenze
unter −5 Punkten spricht für einen Nachteil. Andere Ergebnisse
bleiben offen. Alle übrigen Vergleiche sind beschreibend.
Es werden keine Starts nachgezogen.

32 Starts × 33 Varianten × 2 Reihenfolgen × 4 Zuordnungen
ergeben 8.448 Simulationen. Start dieses Versuchs erst nach
Veröffentlichung des Plans.

~~~sh
export OPENBLAS_NUM_THREADS=1
python3 -B -m sensory_organization.asymmetry /tmp/asymmetry.json.gz \
  --binary target/release/examples/sensory_organization \
  --folder /tmp/nerva-asymmetry --jobs 5 --estimates /tmp/asymmetry-estimates.json.gz
~~~

[source]: https://github.com/SirGator/NERVA_Modell/tree/fbf2aad9923ef853110e4c4ba453992a40d1364d/research/examples/sensory_organization
