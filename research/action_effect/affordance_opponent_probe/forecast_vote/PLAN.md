# Vorabfestlegung · Ein schneller Motoreingang nach erlernter Vorhersage

Der [erste Vierkanalversuch](../PLAN.md) fand eine Verzögerung von
16 ms allein auf dem Rückweg in allen 144 Originalrichtungen. In 81
von 96 Entscheidungen mit genau zwei Ausgängen gewann dennoch eine
unwirksame Taste. Die [Prioritätskontrolle](../PRIORITY.md) ergab in
allen 72 Paaren einen exakten Gewinnerwechsel genau dann, wenn die
beiden verlangten Ausgänge schon vorher die ersten beiden Plätze
belegten. Dieser Befund motiviert einen getrennten Versuch mit einer
neuen optionalen Schaltung.

## Intervention

Alle Graphen erhalten dieselben 11.165 Zellen und 1.208.092 Kontakte.
Bei direktem früherem Zugang regt jeder vorbereitete Kanal seinen
Motor nach 4 ms an. Im Vorhersagearm leitet an seiner Stelle die
Koinzidenz aus Vorbereitung und einer von der eigenen Vorhersage
angeregten Bereitschaftszelle die frühe Anregung weiter. Ein später
Impuls nach 20 ms bleibt in allen Varianten verfügbar. Eine dritte
Bedingung nutzt den Vorhersagepfad bei eingefrorenem Lernen. Das
Gewebe erhält weder eine Liste wirksamer Kandidaten noch eine
Rückweginformation von der Auswertung. Der Host hat die SHA-256-Summe
`3ab6834b476ebc2bda2c37c84f0cbddf54a94605d782f8c327569d1c4cf5946d`.

## Feste Eingaben

Sechs neue gekoppelte Starts 95411–95416, alle zwölf Zentren des
[ersten Vergleichs](../results/topology.csv), acht permutierte
Viererblöcke pro separat trainiertem Zentrum, physische Impulse und
identische Bindung wie im ursprünglichen Protokoll. Die aktive
Intervention verändert allein die frühe Motoranregung. Direkt und
vorhersageabhängig müssen identische Erwerbsquittungen, Vorhersagen
und vorgelagerte Vergleichssignale erzeugen. Das eingefrorene Gewebe
darf keine Gewichte ändern. Alle Bilder der Prüfvarianten bleiben
vom Erwerb getrennt.

Die aktiven Arme erhalten nach dem Erwerb unverändert die Originalproben
mit bestätigten Ankünften, abgetrennter Hemmung, fehlender Sensorfolge,
gekreuzten Ankunftsimpulsen und innerhalb der Motoren vertauschten
Folgen. Hinzu kommen Übertragungsproben für die separate Palette und
den Versatz. Beim eingefrorenen Arm genügen die intakten
Originalproben. Vor Erwerb, nach Warten und an der unveränderten
Wiederholungsprobe gelten die bisherigen Prüfungen. Die erste reguläre
Sitzung ist die technische Vorprüfung und bleibt im Datensatz.

## Neue Entscheidung vor der Messung

Pro Start zählen die acht Zentren mit genau zwei Ausgängen. Ein
exaktes Paar erfordert zwei korrekte, entgegengesetzte Entscheidungen
mit den im [ursprünglichen Plan](../PLAN.md) verlangten früheren
Vorhersage- und Vergleichsimpulsen. Ein positiver Start verlangt
gleichzeitig mindestens vier zusätzliche solche Paare gegenüber
dem anatomisch gleich großen direkten Arm und einen strikten Vorteil
dieser Paarzahl gegenüber den exakten Entscheidungen aller Kontrollen
des Vorhersagearms. Dazu gehören die unterbrochene Hemmung, fehlende
Spur, beide Vertauschungen und eingefrorener Erwerb. Das neue Kriterium
verlangt mindestens fünf positive Starts von sechs. Alle Ausfälle,
auch wirkungslose Tasten und Warten, bleiben im Nenner.

Zusätzlich berichten wir für die Vorhersagewahl das frühere kombinierte
Kriterium unverändert, einschließlich der mindestens zwei exakten
produktiven Wiederholungspaare im Median aus vier Paaren mit drittem
Ausgang. Hier kann trotz geeigneter Hemmung ein anderer nützlicher
Weg die direkte Fortsetzung verdrängen. Sichtbare Wirkungen, tatsächliche
Rückkehr, ungeeignete Tasten, spätes Feuern ohne Vorhersage, alle
Übertragungsproben und die sieben Zentren außerhalb des ursprünglichen
Vorhersageversuchs werden separat berichtet.

Das Ergebnis betrifft bekannte Zentren auf unabhängigen Netzstarts.
Ein gerichteter Erfolg darf keine Schlussfolgerung über gemeinsame
Gewichte aller Ansichten oder eine eigenständig erkundete Umgebung
begründen. Ein eventueller kontinuierlicher Test erhält einen eigenen
Versuchsplan.
