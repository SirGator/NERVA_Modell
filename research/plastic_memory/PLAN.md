# Wiederholte Erfahrungen, Störungen und dauerhafte Änderungen

Festlegung vor der ersten Messung. Die Aufgabe verbindet zwei von
Simon vorgeschlagene Mechanismen. Kann eine lokale Spur am Kontakt
einen kurzen Widerspruch abfangen, während eine nichtlineare
Vorverarbeitung die Interferenz zwischen ähnlichen Reizen verringert?
Welchen Preis kostet das beim Umlernen?

## Grundgedanke und Umfang

[Abraham und Bear](https://pubmed.ncbi.nlm.nih.gov/8658594/) beschreiben
die Abhängigkeit künftiger Plastizität von vorheriger Aktivität.
[Fusi, Drew und Abbott](https://pubmed.ncbi.nlm.nih.gov/15721245/)
untersuchen mehrere verborgene Zustände pro Synapse. Auch
[Laborieux et al.](https://www.nature.com/articles/s41467-021-22768-y)
prüfen das Prinzip in einem künstlichen Lernsystem. Unsere Regel
ist ein eigener, stark vereinfachter Versuch. Die Koinzidenzzellen
modellieren eine nichtlineare Teilverarbeitung mit eigenen Neuronen.
Die anatomische Organisation eines Dendriten wird dabei ausgelassen.

## Beobachtung, Lernregel und Abfrage

* Vier aktive Reizkanäle, einer je Gruppe mit acht Möglichkeiten.
  Insgesamt 4 096 Kombinationen. Eine Beobachtung beginnt mit einem
  der beiden Ausgangsimpulse. Die Reizimpulse treffen 1 ms danach
  ein. Nach einer weiteren Millisekunde folgt der andere Ausgang.
  Gesucht ist bei späterer Reizdarbietung der folgende Ausgang.
  Die Reihenfolge prägt die Zuordnung ein. Beim Unterricht kommen
  die Ausgangsimpulse von außen. Kein globaler Reward, keine
  Gradienten und kein nachträgliches Schreiben der gewünschten Antwort.
* NERVA-Simulation mit PairStdp. Symmetrische Amplituden 0,22 und
  Zeitkonstanten 20 ms, Paarfenster 6 ms. Beginn bei Gewicht 0,5,
  weiche Grenzen 0 und 1. Abstand zweier Folgen 50 ms.
* Vier Regeln. Unveränderte PairStdp, stets ein Viertel der bereits
  begrenzten Gewichtsänderung, dauerhaftes Sperren nach drei
  gleichgerichteten Nettoschritten und vorübergehender Schutz.
  Beim Schutz wird pro Kontakt die Richtung jeder von null
  verschiedenen vorgeschlagenen Gewichtsänderung zu einem Zähler
  im Bereich −3 bis +3 addiert, mit Sättigung. Bei bisherigem Stand
  von mindestens +2 wird eine negative Änderung geviertelt, bei
  höchstens −2 eine positive. Sonst bleibt der Schritt vollständig.
  Der Zähler wird auch bei gedämpftem Widerspruch fortgeschrieben.
* Drei Eingangsformen. Vier direkte Kanäle, dieselben Kanäle mit
  sechs Wiederholungen einzelner Merkmale und dieselben Kanäle mit
  sechs zusätzlichen Koinzidenzen je Reiz. Die letzten beiden haben
  identisch viele Zellen, Kontakte und aktive Impulse. Pro Paar von
  Eingangsgruppen gibt es 64 Zwischenzellen. In der Kontrollgruppe
  zündet pro Paar eine Zelle allein durch den ersten beteiligten
  Eingang. Bei Koinzidenz werden beide benötigt.
* Jede Abfrage erfolgt auf einer unabhängigen Kopie mit pausiertem
  Lernen. Der Reiz ist die einzige Eingabe. Gemessen wird, welches
  der beiden Membranpotenziale höher liegt. Gleichstand zählt als
  Fehler. Die Abfrage verändert die weitere Lerngeschichte nicht.

## Versuch und Auswertung

32 Reizfolgen mit den Startwerten 6231 bis 6262. Pro Startwert
128 unterschiedliche Reize und zufällig zugewiesene, in jeder
Gruppe ausgewogene Ausgänge. Jede Variante erhält dieselben Folgen.

1. Je vier zufällig gemischte Durchgänge über je 32 unberührte,
   zu störende und umzulernende Reize. Abfrage des Ausgangszustands.
2. Zweimal die entgegengesetzte Folge bei Störung und Wechsel sowie
   zweimal die vorgesehene Folge bei 32 neuen Reizen. Abfrage nach
   jedem Durchgang. Hier kann der Kontakt noch nicht wissen, ob die
   entgegengesetzte Folge nur vorübergehend ist.
3. Weiter vier Durchgänge nur über die Wechsel- und Neureize.
   Nach insgesamt drei, vier und sechs Durchgängen erneut prüfen.

Hauptmaß ist der Mittelwert aus vier Trefferquoten mit gleichem
Gewicht. Die alte Zuordnung nach zwei Störungen, die unveränderte
Zuordnung ohne weitere Darbietung nach sechs Durchgängen, die neue
Zuordnung nach zwei und die gewechselte nach sechs Durchgängen.
Wir berichten alle vier Werte auch getrennt und zeigen die
Umlernkurve. Primärer Vergleich ist vorübergehender Schutz gegen
normale PairStdp mit Koinzidenz. Zweiter Vergleich ist Koinzidenz
gegen Wiederholung bei vorübergehendem Schutz. Paarweise Differenz
je Startwert, 2 000 Ziehungen mit Zurücklegen über Startwerte,
Perzentile 2,5 und 97,5 mit Startwert 6263. Die übrigen Vergleiche
dienen der Diagnose. Keine Verallgemeinerung auf das Großmodell
oder auf Sprachverständnis.
