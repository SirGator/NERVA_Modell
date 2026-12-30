# Größe und Lernrichtung zweier Hemisphären

**Für eine Aufteilung 1 zu 3 bleibt der Nutzen offen.** Ob die Brücken
von der kleinen in die große Hälfte lernen oder umgekehrt, ändert den
Erhalt in diesem Versuch wenig. Wir finden keinen Grund, bei diesen
visuellen Zuordnungen ungleiche Hälften als Standard zu wählen.

[Vorabfestlegung][plan] · [Prüfung der Graphen](results/asymmetry-graphs.json.gz) ·
[Motorantworten](results/asymmetry.json.gz) · [Schätzungen je Start](results/asymmetry-estimates.json.gz)

![Erhalt in allen fünf Größenverhältnissen und beiden Hauptvergleichen](figures/unequal_sizes.svg)

## Was wurde erhalten?

NERVA übt erst ein Zeichenpaar, dann ein anderes. Ein Fall zählt,
wenn dasselbe Bild unter zwei gegensätzlichen motorischen Belegungen
beide Male die richtige Wahl auslöst, jeweils **vor und nach** der
zweiten Übung. Der Nenner umfasst alle getesteten Fälle des ersten
Paares auf neuen Darstellungen. Die [Aufnahmen](README.md) und die
[Aufgabe](development.md) entsprechen der früheren Untersuchung.

Bei **240 Brücken je Richtung** ergeben sich folgende Mittelwerte
über 32 Netzstarts. Alle lokalen Kontakte können lernen.

| Teilung und lernende Brücken | Zuerst erworben | Erhalten | Zweites Paar | Beide Paare im Mittel am Ende |
|---|---:|---:|---:|---:|
| 240 + 240, beide Richtungen | 77,34 % | 47,01 % | 69,14 % | 59,24 % |
| 120 + 360, beide Richtungen | 79,95 % | 47,85 % | 72,33 % | 61,04 % |
| 120 + 360, klein → groß | 79,82 % | 48,50 % | 72,14 % | 61,39 % |
| 120 + 360, groß → klein | 79,69 % | 48,76 % | 72,46 % | 61,62 % |

Die Differenzen werden vor dem Runden berechnet. Die
97,5-%-Intervalle beruhen auf 99.999 Ziehungen ganzer Starts.
Varianten, Reihenfolgen und motorische Belegungen bleiben
bei jeder Ziehung zusammen.

- **Größe** ergibt +0,85 Prozentpunkte [−3,65 bis +5,27]. 16 Starts
  zeigen einen Vorteil, 14 einen Nachteil, zwei keinen Unterschied.
  Die Obergrenze überschreitet die vorab gesetzten fünf Punkte knapp.
  Damit bleibt auch eine Einordnung als kleiner Effekt offen.
- **Lernrichtung** ergibt −0,26 Punkte [−2,02 bis +1,56]. Bei zehn
  Starts liegt klein → groß vorne, bei 14 die Gegenrichtung.
  Das gesamte Intervall liegt innerhalb von ±5 Punkten.

## Was begrenzt den Vergleich?

Die [Schaltung](../examples/sensory_organization/split.rs) hält die
Zahl der Brücken pro Richtung fest. Bei 120 und 360 Zellen sowie
240 Brücken je Richtung hat eine Zelle der kleinen Hälfte im Mittel
zwei solche Ausgänge, eine der großen zwei Drittel. Die Gesamtzahl
innerer Ausgänge bleibt zwölf. Bei 60 Zellen und 720 Brücken führt
jeder dieser zwölf Ausgänge nach außen. Der Größenversuch verändert
damit auch die lokale Vernetzung. Beim Richtungsversuch bleibt der
Graph bis auf die Lernfreigabe identisch.

Die Werte für 1 zu 2, 1 zu 5, 1 zu 7 sowie für null und 720 Brücken
sind beschreibend. Die vollständige Tabelle verhindert, dass ein
einzelner günstiger Wert aus dieser Suche als Bestätigung gilt.
Die Befunde betreffen die gezeigten Bildpaare und Lernregeln.
Eine Aussage zur Arbeitsteilung bei längeren Folgen bleibt offen.

## Nachrechnen

Für 33 Schaltungen, 32 Starts, zwei Übungsreihenfolgen und vier
Zuordnungen liegen 8.448 Simulationen vor. Die reine Simulationsserie
benötigte mit fünf Prozessen rund 890 s Wandzeit und 4.382 s CPU.
Die unabhängige [Auszählung](audit_confirmation.py) bestätigt alle
12.672 geprüften Werte aus den Zeiten der motorischen Spikes.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_organization/results
python3 -B -m sensory_organization.asymmetry "$p/asymmetry.json.gz" --estimates "$p/asymmetry-estimates.json.gz"
python3 -B -m sensory_organization.audit_confirmation "$p/asymmetry.json.gz" "$p/asymmetry-estimates.json.gz" --sizes
python3 -B -m sensory_organization.size_figure
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/1f1994af9294b76a80a4368db5d1631dfa557b07/research/sensory_organization/SIZE_PLAN.md
