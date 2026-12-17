# Zwei Schrittweiten bei identischer Vorgeschichte

Die Kamera soll nach identischen Beobachtungen A und B und identischem ersten Motoranschluss in derselben Richtung unterschiedlich weit fahren. Gemessen wird, ob die Eingaben einen solchen Vergleich der Vorhersagen überhaupt erlauben. Die früheren [Parallaxenbilder](../README.md) und die [erste Übertragungsstudie](../family_transfer/README.md) bleiben ausschließlich Referenzen für Überschneidungen. Beide neuen Familien werden vor dem ersten Lauf erstellt. Die vorliegende Studie enthält keinen trainierbaren Beobachter.

## Aufbau

Vier frische, netzlose Debian-Gäste, höchstens zwei gleichzeitig. Dieselben beiden schreibgeschützten Medien sowie Blender 4.5.3 und die beiden Rezeptorprogramme aus dem ersten Parallaxenversuch. Je eine Sitzung für jede Kombination aus Erscheinung und Tiefenfolge. `source` ist für einen späteren Erwerb bestimmt. `heldout` bleibt davon ausgenommen. In `near_left` steht die linke Fläche bei Z=4 und die rechte bei Z=8, in `near_right` umgekehrt. Seitenlänge je 0,16·Z, zwei neue Farben und unregelmäßige 6×6-Muster pro Familie. Blickrichtungen im mittleren Ausgangsbild in Einheiten (x/Z, y/Z).

| Familie | Links | Rechts |
|---|---|---|
| `source` | Cyan (−0,162, −0,049) | Bernstein (+0,162, +0,049) |
| `heldout` | Bernstein (−0,177, +0,085) | Cyan (+0,177, −0,085) |

Die horizontale Kameraposition ist 0,10·p mit ganzzahligem p zwischen −6 und +6. Alle Tasten lösen bei jedem Druck genau einen Schritt aus, begrenzt auf diese Endpunkte. Der Tastenweg verändert ausschließlich die x-Koordinate der Kamera. Die Anzeige bleibt vor der Auswahl dieselbe. Die Steuerung übergibt keine Schrittweite, Rangfolge, Tiefenangabe, Bildmaske oder Positionszahl an das spätere neuronale Modell. Die vier Anschlussnummern sind ungeordnete Kennungen.

| Kennung | Tatsächliche Taste | Änderung von p | Verschiebung nah bei f=882,5 px | Fern bei f=882,5 px |
|---:|---|---:|---:|---:|
| 0 | rechts | +2 | 44,13 px | 22,06 px |
| 1 | unten | −3 | 66,19 px | 33,09 px |
| 2 | links | −2 | 44,13 px | 22,06 px |
| 3 | oben | +3 | 66,19 px | 33,09 px |

Die nominellen Beträge sind f·|Δx|/Z aus der Brennweite der vorangegangenen Versuche. Die tatsächliche Brennweite wird für jede Sitzung wie zuvor aus dem gemessenen Mittenabstand und der vorgegebenen Differenz der horizontalen Blickrichtungen bestimmt. Es geht um zwei räumliche Schrittweiten. Das Bewegungsgesetz beschreibt keine kontinuierliche Geschwindigkeit. Die reale Zeit bis zur stabilen Anzeige wird separat erfasst.

## Fester Ablauf

Jede Sitzung enthält acht Blöcke (i,j,s) mit allen Paaren i,j aus {2,3} in lexikographischer Reihenfolge und je Blockpaar Richtung s zuerst +1 und dann −1. Jeder Block beginnt in der Mitte mit Warten. Die sechs Bewegungen führen in der Reihenfolge

```text
0 → −si → 0 → sj → s(j+i) → sj → 0
```

durch drei unmittelbar aufeinanderfolgende Tasten in Richtung s. Falls i=j=3, kommen am äußeren Ende vor der Rückkehr zwei weitere Anschläge in Richtung s mit beiden Schrittweiten hinzu. Alle Bewegungen und Rückwege sind echte Pfeiltasten in demselben fortgesetzten Gast. Pro Sitzung also 48 Bewegungen, vier Randanschläge und acht Wartefenster. Alle Handlungen müssen Druck, Freigabe und eine passende Meldung der Blender-Anwendung zeigen. Warten muss ohne diese Empfänge bleiben.

* Die innere Folge A, B, C umfasst −si → 0 → sj mit Anschlussweiten i und j.
* Die äußere Folge A, B, C umfasst 0 → sj → s(j+i) mit Anschlussweiten j und i.

Je Familie, Tiefenfolge, Richtung, Folgenart und erster Schrittweite gibt es damit zwei physische Folgen mit gleicher Vorgeschichte und verschiedener zweiter Schrittweite. Bei fester Richtung und Folgenart vergleichen wir 2→2, 2→3, 3→2 und 3→3. Keine Folge wird aus unabhängig aufgezeichneten Bildern zusammengesetzt. Die Folgen überlappen und sind abhängige Vergleiche.

## Vorabprüfungen

1. Alle 240 Fenster vollständig aufzeichnen. Die erste und zweite Taste müssen tatsächlich ausgeführt und quittiert sein. Bei jeder Bewegung darf die horizontale Schwerpunktverschiebung je Fläche um höchstens 1,5 px von der geometrischen Vorhersage abweichen und die Querbewegung muss unter zwei Pixeln bleiben. Verhältnis nah/fern zwischen 1,8 und 2,2. Bei Warten und am Rand bleibt jede Achsenänderung unter einem Pixel. Die kalibrierte Differenzantwort soll alle 192 Bewegungen und keine der 48 Kontrollen anzeigen.
2. Im zentralen Anfangsbild einer Familie sollen beide Tiefenlagen bytegleich sein, die scheinbaren Breiten und Höhen sich um höchstens zwei Pixel unterscheiden. Für die Textur gelten die Grenzen der ursprünglichen Parallaxenstudie.
3. Je späterem Wahlpaar müssen die **vollständigen Zeitfolgen** in A und B bei beiden Auflösungen und die erste kalibrierte Differenzantwort exakt übereinstimmen. Die beiden C-Antworten sollen sich in der Tonik beider Auflösungen und im kalibrierten Differenzkanal unterscheiden. Für beide Flächen muss der größere Folgeschritt die größere gemessene Verschiebung bewirken. Identische RGB-Bytes, Adressmengen und die frühere Differenzantwort werden separat berichtet.
4. Über den Tiefentausch soll bei gleicher Anschlussfolge innen ausschließlich B und außen ausschließlich A tonisch übereinstimmen. Frühere Studien und beide neuen Familien sollen keine RGB-Bilder oder tonischen Zeitfolgen teilen. Überlappungen der bloßen Adressmengen werden gesondert ausgewiesen.
5. Alle Messungen, abweichenden Beobachtungen und technischen Unterbrechungen bleiben dokumentiert. Keine Wiederholung, andere Kameraeinstellung oder Auswahl aufgrund der Resultate. Die Rohbilder bleiben privat. Die Vollbildsensoren werden separat vom externen Geometriebeobachter ausgewertet. Für Vorhersagen ist C bis zur Abgabe der Antwort zurückzuhalten. Die Auswertung der späteren Lernversuche erhält eigene Kriterien.
