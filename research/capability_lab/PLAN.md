# Vorabfestlegung · Fortlaufendes Lernen

Vor Programmierung und Auswertung. Ein kontrollierter Versuch zur
Unterscheidung von Informationsverlust, fehlender Kombination und
Skalierung. Die neue Messung verwendet die lokale Paarregel und
ihre bereits vorhandene adaptive Variante aus dem
[Plastizitätsversuch](../plastic_memory/README.md).

## Aufgabe

Ein Reiz hat zwei unabhängige Komponenten mit je 16 Werten.
In jedem der 64 Quadrate aus je zwei aufeinanderfolgenden Werten
beider Komponenten liegt ein zufällig gedrehtes Schachbrett mit
zwei Ausgängen. Damit verlangt jedes Quadrat vier Antworten, die
durch eine Summe getrennter Merkmalsbeiträge gemeinsam nicht
erfüllbar sind. Für jedes der 16 Lose ab 12101 wird die Aufgabe
neu gezogen. Jede Architektur erhält pro Los denselben Unterricht,
dieselben Prüfungen und dasselbe anfängliche Gewicht 0,5.

1. Altbestand A mit 32 Quadraten und 128 Reizen. Ein oder vier
   Durchgänge mit eigener Reihenfolge. Erste Messung.
2. Neuer Bestand B mit weiteren 32 Quadraten, je einmal.
   Als Kontrolle nur die ersten acht dieser Quadrate, viermal.
   Das sind in beiden Fällen 128 Kontakte mit dem Unterricht.
3. Umkehr C auf den ersten acht Quadraten von A. Messung nach
   einem, vier und acht Durchgängen mit der neuen Zuordnung.
   Auch die übrigen 96 alten und alle gelernten B bleiben im Test.

Vergleiche von B mit unterschiedlicher Vielfalt beziehen sich auf
das Vergessen von A und dieselben ersten acht B-Quadrate. Zusätzliche
B-Quadrate tragen nur bei tatsächlichem Unterricht zur Erwerbsquote bei.
Jede Messung verwendet einen eingefrorenen Zustand und alle 256
Reize. Im Netz gibt es keine Phasenkennung und kein Erfolgssignal.
Zwei zeitlich geordnete Lehrerimpulse legen die Zuordnung fest.

## Schaltung und Faktoren

* Die 32 logischen Eingangskanäle liegen jeweils zweimal vor. Jedes
  Paar von Merkmalsgruppen aktiviert genau eine Zelle je Ebene.
  In der gemeinsamen Bedingung muss eine Gruppe der ersten mit einer
  Gruppe der zweiten Dimension zusammentreffen. In der getrennten
  Bedingung werden zwei Zerlegungen derselben Dimension kombiniert,
  abwechselnd für die erste und die zweite Dimension. Beide
  Schaltungen verwenden gleich viele physische Zellen, Kontakte,
  aktive Eingänge und auslösende Koinzidenzen je Reiz.
* Pro Ebene werden die 16 Werte zufällig auf b gleich große Gruppen
  verteilt. Jede der b² Zellen hat 32/b feste Eingänge und zwei
  plastische Ausgänge. Die getrennte Form verwendet Quotient und
  Rest bei Division durch b nach einer Permutation und gleichmäßiger
  Zuordnung zu den b² Kombinationen. Alle Zellen sind erreichbar.
* Hauptreihe mit 32, 64 und 256 Zwischenzellen, b gleich 2 oder 4,
  getrennter und gemeinsamer Verarbeitung, normaler und adaptiver
  Paarregel, einem und vier A-Durchgängen und beiden B-Varianten.
  Bei gleichem b wächst mit der Zellzahl die Zahl aktiver
  Parallelwege. Bei fester Zellzahl verändert b neben der Dichte
  auch die Zahl der gleichzeitig aktiven Wege.
* Zusatzkontrolle mit 256 Zwischenzellen und gemeinsamer Verarbeitung
  für b gleich 8 und 16. Bei b gleich 16 erhält jedes Paar genau
  eine eigene Zwischenzelle. Die getrennte Form wäre hier nur mit
  unbenutzten Zellen möglich und entfällt.
* Ausfallkontrolle mit b gleich 4 und 256 gemeinsamen Zwischenzellen.
  Die zweite Dimension liefert immer denselben Wert in Unterricht
  und Test. Beide Regeln, vier Durchgänge A, breite B-Bedingung.

## Auswertung

Wahl des höheren Potenzials aus der Summe der aktiven Kontakte
bei gleichzeitigem Eintreffen. Gleichstand geht an Ausgang null.
Wir prüfen diese Summe gegen echte NERVA-Ausgaben in eingefrorenen
Netzkopien. Hauptvergleich ist der Anteil richtiger alter Antworten
nach B bei b gleich 4, 256 Zwischenzellen, vier Durchgängen A,
breitem B und normaler Lernregel, gemeinsam gegen getrennt.
Alle anderen Vergleiche sind diagnostisch. Gesondert zählen wir
verlorene richtige Antworten, den Nettoverlust, Treffer auf B vor
und nach dem Unterricht, Übernahme der neuen Regel und Kosten
für nicht umgekehrte Aufgaben. Je 2 000 gepaarte Ziehungen ganzer
Lose mit Zurücklegen, Start 12131, zweiseitige Perzentile 2,5 und
97,5. Diese Intervalle beschreiben die Variation der Versuchswelten.

Die symbolischen Eingänge erlauben keine Aussage über die Größe
eines optimalen Sprachmodells. Als Integrationsprüfung soll ein
Ausgang eine Person und ein zweiter, unabhängig gelernter Ausgang
eine Jahreszahl für den Satzschreiber auswählen. Getrennt bewerten
wir richtige Fakten und richtige Sätze. Die Flächeneinteilung und
die zeitliche Lehranordnung sind vorgegeben.
