# Was trägt die entstandene Vernetzung zum Abruf bei?

**Die lokale Umverdrahtung verbessert in dieser Aufgabe den Abruf.
Für die vermutete Aufgabenteilung zwischen Gruppen fehlt der Nachweis.**
Am deutlichsten zeigt das die vierte Reihe. Beim regulierten Netz
bewirkt die Begrenzung auf Verbindungen zwischen Gruppen einen großen
Gewinn. Fast derselbe Gewinn gelingt mit gleich vielen zufällig
ausgewählten Eingängen je Zelle.

[Demo und Reproduktion](README.md) · [Daten](data) · [Ausgangspunkt EFR-01](../regionalization/RESULTS.md)

## 1. Was die Aufgabe unterscheidet

Ein Beispiel verwendet die Werte 0 und 2. Zu Beginn sieht das Netz
beide. Nach der Pause sieht es nur den Hinweis links oder rechts.
Der Test stellt die beiden Fragen auch nach umgekehrter Reihenfolge.

| Frühe Werte | Später Hinweis | Richtige Ausgabe |
| --- | --- | --- |
| 0 2 | links | 0 |
| 0 2 | rechts | 2 |
| 2 0 | links | 2 |
| 2 0 | rechts | 0 |

Jede Zeile zählt einzeln. Eine **vollständige Vierergruppe** verlangt
alle vier eindeutigen Antworten. Ein Leser, der ausschließlich den
Hinweis oder ausschließlich die Vorgeschichte sieht, kann höchstens
zwei lösen. Addiert er getrennte Beiträge beider Eingaben vor der
Auswahl des Maximums, sind höchstens drei möglich. Das folgt aus
den vier Vorzeichen für den Unterschied der beiden relevanten
Ausgangssummen. Der [Lean-Beweis](../../../NERVA_Math/research/lean/Research/Model/RegionalRecall.lean)
sagt auch, unter welchen Voraussetzungen eine wechselnde Quelle aus
einer anderen Gruppe nötig ist. Die Treffer allein erlauben diese
Zuordnung nicht.

Die Trennung einer rekurrenten Dynamik und einer nachgelagerten
Auslese orientiert sich an [Maass, Natschläger und Markram](https://pubmed.ncbi.nlm.nih.gov/12433288/).
Die Interaktionsfrage knüpft an [Rigotti und Kollegen](https://www.cns.nyu.edu/wanglab/publications/pdf/rigotti_2013.pdf)
und [Mante und Kollegen](https://www.nature.com/articles/nature12742)
an. Die Reihenfolge von Hinweis und Werten, die Schwellenregel und
der hier geprüfte notwendige Kontrast sind eigene Modellentscheidungen.

### Aufbau und Zählweise

* Vier Reihen mit je acht neuen Starts, drei Größen und drei
  Varianten liefern 288 Netzläufe. Ein Start bestimmt Reizfamilie,
  zurückgehaltene Paare und Verkabelung. Größe und Variante teilen
  sich im Vergleich die Umwelt. Je Größe und Start beginnen alle
  Varianten mit denselben zwölf Eingängen pro Zelle. Die Zahl der
  Kontakte und der Beispiele ist gleich. Die Rechenkosten variieren.
* A behält die Zufallsverbindungen. B ersetzt Eingänge nach lokaler
  Koaktivität. D kombiniert Umbau, Konkurrenz, Feld, Schutz,
  gelegentliche Fernkandidaten und Schwellenanpassung. Diese Auswahl
  aus [EFR-01](../regionalization/PLAN.md) lässt die Zwischenstufe C
  aus. Die Unterschiede von B und D isolieren daher keine einzelne
  Zusatzregel.
* 1.024 Entwicklungsreize zeigen nur einzelne Zeichen plus je
  einen Störimpuls. Es gibt 128 Kanäle. Zehn Zeichen besitzen
  disjunkte Mengen aus zwölf Kanälen. Ein Zeichen aktiviert neun.
  Jedes Sensorbit erreicht gleich viele Zellen. Die Positionen sind
  schon im Reiz getrennt. Es gibt keine vorab zugewiesenen Zellgruppen.
* Nach dem Einfrieren lernen die vier Ausgänge an 768 gezeigten
  Antworten zu 24 Kombinationen aus Werten und Hinweis, gleich viele
  pro Antwort. Zwei disjunkte Wertepaare bleiben in beiden Reihenfolgen
  ohne Demonstrationsimpulse. Die 16 Testdarstellungen jedes Zeichens
  fehlen in Entwicklung und Unterricht. Alle 16 Vorgeschichten einer
  Darstellung erhalten pro Seite denselben Hinweis. Geprüft werden
  je Netz 128 Antworten zu neuen Paaren, entsprechend 32 Vierergruppen.
  Daneben gibt es 384 Antworten zu bekannten Paaren mit neuen
  Darstellungen. Gleichstand zählt als Fehler. Gleichverteiltes
  Raten unter vier Werten hätte einen Erwartungswert von 25 %.
* Einheit der Unsicherheitsrechnung ist der **Start**. Pro Start
  zählen die drei Größen gleich. 95-%-Intervalle aus 4.000
  Bootstrap-Stichproben ganzer Starts. Zweiseitiger Test über alle
  256 Vorzeichenwechsel der gepaarten Differenzen unter angenommener
  Vorzeichensymmetrie. Acht Starts begrenzen die Aussagekraft.
  Keine Korrektur für die vielen Nebenvergleiche. Die Pläne sind
  lokale Festlegungen je Reihe, keine externe Präregistrierung.

## 2. Ein Schritt ohne Reiz, dann die Frage

Jeweils Prozent der richtigen Antworten. Die letzte Spalte zählt
vollständig gelöste Vierergruppen über alle Größen.
[Plan](PLAN.md) · [Messwerte](data/baseline.csv) · [Vergleiche](data/stats.json)

| Variante | 1.024 | 4.096 | 16.384 | Zusammen | Vierergruppen |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 49,90 | 74,61 | 94,04 | 72,85 | 37,24 |
| B | 65,33 | 95,41 | 100,00 | 86,91 | 66,15 |
| D | 34,18 | 38,87 | 43,75 | 38,93 | 0,00 |

B löste 2.670 von 3.072 Abfragen und 508 von 768 Vierergruppen.
Der Unterschied B minus A beträgt 14,06 Prozentpunkte, Intervall
11,20 bis 16,21. Bei 16.384 Zellen gelangen B alle 1.024 Antworten.
In der unabhängigen vierten Reihe lag B über die Größen bei 85,58 %.
Diese Befunde betreffen neue Kombinationen bekannter Werte.
Größere Netze haben hier zugleich mehr Kopien pro Sensor und mehr
Kontakte am Ausgang. Die Skalierung isoliert keinen dieser Effekte.

Die zeitliche Kombination ist entscheidend. Beim letzten Schritt
verlangt die Koinzidenzregel einen lokalen Hinweisimpuls und mindestens
einen eintreffenden Impuls. Bei einfacher Addition können genügend
eingehende Impulse allein feuern. Damit erreicht B nur 66,70 %.
Ohne Pause erreicht B mit Koinzidenz 97,20 %, mit zwei Schritten
82,42 %, mit vier 79,20 %. A und D erreichen bei vier Schritten
0 %. Die neue Darstellung **bekannter** Paare nach einem Schritt
gelingt B zu 97,36 %. Ein getrennt trainierter Leser, der alle
Paare lernen durfte, erreicht auf der sonst zurückgehaltenen
Teilmenge 95,44 %.

### Prüfung der Arbeitsteilung

Die Gruppierung verwendet allein den eingefrorenen Graphen.
Für jedes Ziel vertauschen wir auf gleich vielen internen oder
externen Kontakten die Übertragung zwischen den beiden Reihenfolgen.
Hinweis und Gesamtsumme jedes Kontakts bleiben erhalten. Die
Auslese bleibt unverändert. Vier Kontaktziehungen je Netz.
[Einzelwerte und Kontrollgruppierungen](data/controls.csv)

| B | Nach internem Tausch | Nach externem Tausch | Vorteil in erwarteter Richtung |
| --- | ---: | ---: | ---: |
| Früh, vor der Zwischenantwort | 84,97 % | 82,40 % | −2,57 Punkte |
| Spät, vor der Auslese | 85,05 % | 34,62 % | +50,43 Punkte |

Das Hauptmaß ist je Netz der kleinere der beiden gerichteten
Vorteile. B minus A ergibt **+0,08 Prozentpunkte**, Intervall
−3,04 bis +2,99, p = 0,938. Die gemeinsame Vorhersage ist damit
nicht gestützt. Ein später Effekt allein reicht dafür nicht.
Beim Tausch sämtlicher späterer Eingänge sinkt B auf 4,49 %
gemessen am ursprünglichen Ziel. Die Ausgangswerte entsprechen
dann exakt den vertauschten Vorgeschichten.

Ein Teil der Gruppenstruktur entspricht bereits dem Sensorzugang.
Beim Mischen der Gruppenlabels nur zwischen Kopien desselben Sensors
bleiben im Mittel 89,49 % der Labels in B gleich. Der späte Vorteil
beträgt dann immer noch 37,75 Punkte. Außerdem bedeutet gleiches
Kontaktbudget nicht gleich viele geänderte Impulse. Früh änderten
sich in B pro Netz und Ziehung zusammen im Mittel 502.907 interne
bzw. 452.544 externe Übertragungen über die 128 Fälle, spät 682.877
bzw. 670.242. Ein fehlender Gruppenbeitrag ist damit ebenfalls
nicht bewiesen.

### Welche Verbindungen reichen aus?

Bei keiner der 508 vollständig gelösten Vierergruppen von B galt
die starke Voraussetzung von `crossing_needed`. Auch nach Entfernen
der äußeren Eingänge aus dem letzten Schritt verblieb stets
mindestens ein Merkmal mit Wechselwirkung. Dass ein solches Merkmal
existiert, garantiert noch keine vier richtigen Antworten.

Wir haben anschließend die Übertragung in **beiden** Schritten
beschränkt und die Ausgänge für jede Bedingung neu gelernt.
Die Zahl gelöster Vierergruppen pro 768 zeigt, dass die
Kontrollfrage praktisch relevant ist. [Signalwege](data/paths.csv)

| Variante | Alle | Nur innerhalb | Nur zwischen Gruppen |
| --- | ---: | ---: | ---: |
| A | 286 | 19 | 370 |
| B | 508 | 233 | 467 |
| D | 0 | 173 | 405 |

Von den 233 intern gelösten Vierergruppen in B waren 227 auch mit
allen Verbindungen gelungen. Die Auslese summiert weiterhin über
alle Zellen. Die Empfangszahlen unterscheiden sich zwischen diesen
Bedingungen stark. Dieser explorative Befund führte zur vierten Reihe.

## 3. Bleibt der Abruf bei längerer Pause möglich?

Die zweite Reihe kalibriert jede Schwelle am **eigenen Sinnesimpuls**
auf den bisherigen 1.024 Entwicklungsreizen. Bei festem Graphen
wählt jede Zelle die Schwelle mit den kleinsten lokalen Kosten.
Ein Fehler zählt vier Punkte. Ein weiterer Punkt entsteht, wenn
die Antwort falsch ist oder eine Änderung des Eingangsstroms um
eins sie kippen kann. Zusätzlicher Rechenaufwand, keine neuen
Zeichen oder Aufgabeninformationen.
[Plan](CALIBRATION.md) · [Daten](data/delay.csv)

| B nach 16 Schritten | Auslese bei 16 gelernt | Auslese bei 1 gelernt | Fixpunkt | Vollständig gelöst und stabil |
| --- | ---: | ---: | ---: | ---: |
| Ursprüngliche Schwellen | 71,32 % | 80,79 % | 90,49 % | 33,33 % |
| Lokal angepasst | 83,66 % | 90,46 % | 97,72 % | 49,74 % |
| Angepasste Schwellen vertauscht | 63,38 % | 78,97 % | 86,98 % | 29,17 % |

Die ersten beiden Spalten beziehen sich auf einzelne Antworten.
Fixpunkt heißt, dass jede Zelle im nächsten Schritt gleich bleibt.
Die letzte Spalte verlangt für jede Vierergruppe beide unveränderten
Vorgeschichten und alle vier korrekten Ausgaben der bei 16 gelernten
Auslese. Bei B mit lokaler Schwelle und 16.384 Zellen sind dies
89,45 %. Die früh gelernte Auslese trifft dort 99,61 % der
Einzelantworten. Ein exakter Fixpunkt bleibt unter derselben
deterministischen Fortschreibung ohne weitere Eingriffe beliebig
lange erhalten. Für neues Lernen, zusätzliche Eingaben oder das
große Netz folgt daraus keine solche Garantie.

**Der geplante Hauptvergleich bei D scheiterte.** Die bei 16
gelernte Auslese erreicht mit ursprünglicher wie lokal angepasster
Schwelle null Treffer. Die ursprüngliche Dynamik endet in vollständiger
Aktivität, die angepasste in Stille. Beides sind Fixpunkte ohne
Unterscheidung der beiden Reihenfolgen. A verstummt ebenfalls.
Die Vorteile der lokalen Schwellenwahl bei B sind eine Nebenanalyse.

## 4. Welche Fehler nimmt die Dynamik zurück?

[Plan](DISTURBANCE.md) · [Einzelwerte](data/perturbations.csv) ·
[Gepaarte Vergleiche](data/perturbation_stats.json)

Nach Schritt acht tauschen aktive und inaktive Zellen die Zustände.
Die Angabe 20 % bezieht sich auf die kleinere der beiden Populationen.
Aus jeder Seite werden so viele Zellen gewählt. Die Gesamtaktivität
bleibt gleich. Für beide Hinweise gilt derselbe Eingriff. Als
Kontrolle kopieren wir den ersten Zustand unverändert bis zum Abruf,
abgesehen von der Störung. Diese Kontrolle hat eine eigene ungestörte
Basis und kann eine andere Zahl veränderter Zellen aufweisen. Alle
Ausgänge wurden nach einem Schritt gelernt und blieben danach fest.

| B mit lokaler Schwelle | Regulärer Abruf | Unveränderte Kopie |
| --- | ---: | ---: |
| Ohne Eingriff | 90,53 % | 92,51 % |
| Tausch 5 % | 90,56 % | 88,28 % |
| Tausch 20 % | 90,63 % | 69,86 % |
| Zusätzliches Zeichen | 50,62 % | 72,95 % |

Hauptmaß ist die relative Abnahme des Hamming-Abstands zum
ungestörten Verlauf derselben Regel, vom Eingriff bis zum Abruf.
Bei 20 % Tausch in B sinkt der Abstand im Mittel um **98,65 %**,
Intervall 97,68 bis 99,45 %, p = 0,0078125 gegenüber der Kopie.
Die Kopie hat definitionsgemäß null Erholung. Direkt nach dem
Eingriff änderten sich über 128 Fälle im Mittel 70.283 Zellzustände
bei regulärer Fortschreibung und 63.267 bei der Kopie. Nur 72,79 %
der Zustände sind beim Abruf exakt wiederhergestellt. Eine geringe
Restdistanz ist daher von einer vollständigen Wiederherstellung zu
unterscheiden. Das Verhalten erinnert an die Frage nach
[Fehlerkorrektur durch kollektive Dynamik](https://pmc.ncbi.nlm.nih.gov/articles/PMC346238/).
Für die asymmetrischen NERVA-Graphen ist keine globale Energiefunktion
oder allgemeine Konvergenz bewiesen.

Ein eingeblendetes drittes Zeichen wirkt anders. Es schaltet weitere
Zellen ein. Die nachträgliche [Kontrolle](MATCH.md) verteilt jeweils
gleich viele zusätzliche Impulse auf ein einzelnes oder drei fremde
Zeichen derselben Position. Bei beiden Bedingungen kommen im Mittel
491,64 zusätzliche Impulse pro Abfrage hinzu.

| Störung der ersten Position | Antwort links | Antwort rechts | Zusammen |
| --- | ---: | ---: | ---: |
| Ein fremdes Zeichen | 24,74 % | 76,51 % | 50,63 % |
| Über drei Zeichen verteilt | 23,68 % | 27,28 % | 25,48 % |

Der verteilte Reiz stört auch die Auskunft über die zweite Position.
Die bloße Zahl zusätzlicher Impulse erklärt diesen Unterschied nicht.
Die betroffenen Zellen ändern sich mit dem Eingriff. Aussagen zu
Semantik oder selbstständiger Aufmerksamkeit bleiben offen.
[Messwerte](data/matched.csv) · [Vergleiche](data/matched_stats.json)

## 5. Bringt die Gruppengrenze mehr als weniger Eingänge?

Die vierte Reihe verwendet acht frische Starts. Ein äußerer Eingriff
bestimmt durchgängig, welche Kontakte Impulse übertragen. In der
Zufallskontrolle behält **jede Zelle** dieselbe Zahl übertragender
Kontakte und denselben Zustand der geschützten Ringverbindung wie
bei gruppenübergreifender Übertragung. Die Ausgänge lernen unter der
jeweiligen Bedingung von vorn. Die Tabelle zeigt vollständige
Vierergruppen in Prozent.
[Plan](BUDGET.md) · [Messwerte](data/budget.csv) · [Vergleiche](data/budget_stats.json)

| Variante | Alle zwölf | Nur gruppenübergreifend | Zufall bei gleicher Anzahl | Mittlere Anzahl bei Beschränkung |
| --- | ---: | ---: | ---: | ---: |
| A | 38,80 | 45,83 | 45,18 | 8,19 |
| B | 58,20 | 59,51 | 53,91 | 2,59 |
| D | 0,39 | 58,07 | 56,74 | 5,61 |

Der geplante Unterschied bei D ist **+1,33 Prozentpunkte**,
Intervall −4,85 bis +8,33, p = 0,711. Bei den Einzelantworten
erreicht D 35,55 %, 85,51 % und 85,88 %. Die Zwischenaktivität
sinkt von 27,87 % auf 11,91 % bzw. 12,56 %. Ein erheblicher Teil
der Verbesserung ist somit ohne Auswahl nach Gruppenzugehörigkeit
erreichbar. Die Daten lassen noch Vorteile oder Nachteile der
Gruppenauswahl zu. Der sekundäre Unterschied bei B beträgt +5,60
Punkte, Intervall −0,49 bis +11,13.

## 6. Was die Ergebnisse für die Bibliothek bedeuten

Die aussichtsreichste nächste Prüfung ist eine lokale Begrenzung
des übertragenen Stroms anhand **unbeschrifteter** Aktivität.
Die vierte Reihe verwendete eine extern berechnete Maske. Auch
ihre Zufallskontrolle übernahm die Zahl der gruppenübergreifenden
Kontakte je Ziel. Offen bleibt, ob eine Zelle den passenden Wert
selbst finden kann und ob derselbe Mechanismus mit neuen Zeichen,
neuer Belegung und konkurrierenden Hinweisen zurechtkommt.

Die JSON-Dateien enthalten je Vergleich die acht Startdifferenzen,
Mittelwert, Intervall und p-Wert. Bei `hits` zählen sie Treffer
von 128, bei `perfect` oder `quartets` Vierergruppen von 32,
bei `left` und `right` Treffer von 64. `early`, `late`, `joint`
und `recovery` sind bereits Anteile. Negative Erholung bedeutet,
dass der Abstand während des Weiterlaufens gewachsen ist. Die
unveränderte Kopie und die zustandsabhängige Schwelle in der
Störreihe sind ausschließlich Rechenkontrollen in Python.
