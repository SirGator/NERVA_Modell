# Von der Cursorbewegung zur richtigen Handlung

Mit lokal gelernter Vorhersage des Hintergrunds und gegenseitiger
Hemmung gelingen **418 von 432** Paarentscheidungen unter sämtlichen
acht Kombinationen von Cursorbewegungen. Ohne gelernte Vorhersage
bleiben bei ruhigem Cursor ebenfalls 418 Erfolge. Sobald alle
Kombinationen gefordert werden, übersteht kein einziger Fall den
Wechsel. Das Experiment verbindet zwei getrennt überprüfbare Stufen.

## Wie die Prüfung aufgebaut ist

Die [sensorische Vorstufe](foreground.md) übt in jeder Ansicht mit
den unbeschrifteten Änderungen durch h, r und y. Aus den übrigen
Bildern erzeugt sie gemessene positive und negative Impulse. Der
vorhandene Sensor fasst sie zu den aktiven Elektroden zusammen.
Dieses archivierte Feld ist die Eingangsgrenze zum zweiten Netz.
An der Grenze werden weder Zeichenidentität noch Antwort oder
Entscheidungswert übertragen. Die beiden NERVA-Simulationen laufen
zeitlich getrennt. Es gibt hier keine Rückprojektion vom zweiten Netz
in die Vorstufe und keinen gemeinsamen Lernlauf über beide Stufen.

Die [Auswahl zwischen zwei Wegen](competition.md) lernt wie zuvor an
96 Einzelübungen in den drei ruhigen Trainingsansichten. Im Test sind
die beiden Bilder zusammen zu sehen. Die Belegung der Frage wechselt
mit der Welt. Alle Bewegungsziele werden je Start neu verteilt.
Vorstufe und Auswahl erhalten während der Prüfung keine Lernsignale.

Die 24 Starts 30500–30523 verwenden drei Schaltungen mit je zwei
Bedeutungen. Das ergibt 144 Simulationen. Es gibt je Start sechs
Paare in drei neuen Ansichten. Wir prüfen die beiden Fragen, beide
Reihenfolgen und beide Bedeutungen. Zusätzlich darf bei Frage,
erstem Bild und zweitem Bild jeweils unabhängig der Cursor ruhen
oder sich bewegen. Ein vollständig robuster Fall verlangt **64
passende Entscheidungen**. Diese 64 Varianten sind abhängig. Bei
erfolgreicher Vorhersage des Hintergrunds sind ihre Elektroden sogar
teilweise identisch. Jede physisch verschiedene Folge wird daher
pro Netz nur einmal simuliert. Über die Haupt- und Nebenprüfungen
sind es 697 Folgen sowie die Leerkontrolle.

| Vorbereitung und Auswahl | Durchgehend ruhig / 432 | Durchgehend bewegt / 432 | Alle acht Cursorvarianten / 432 |
|---|---:|---:|---:|
| Vorhersage gelernt, gegenseitige Hemmung | 418 | 418 | 418 |
| Vorhersage gelernt, einheitliche Schwellen | 394 | 394 | 394 |
| Vorhersage gelernt, Hemmwirkung aus | 46 | 46 | 46 |
| Vorhersage eingefroren, gegenseitige Hemmung | 418 | 0 | 0 |
| Vorhersage eingefroren, einheitliche Schwellen | 394 | 0 | 0 |
| Beide Wirkungen ausgeschaltet | 46 | 0 | 0 |

## Warum Trefferquote und Wiederherstellung getrennt zählen

Im bewegten Test mit gegenseitiger Hemmung ergeben sich folgende
Ergebnisse. Die letzte Spalte verlangt nach der internen Auswahl
jeweils die genaue **ruhige** Referenz, achtmal pro Fall.

| Vorbereitung | Richtige Bewegungen / 3.456 | Vollständige Bewegungen / 432 | Vollständige Referenz / 432 |
|---|---:|---:|---:|
| Lernen aus | 6 | 0 | 0 |
| Nur h | 1.318 | 58 | 0 |
| h und r | 3.453 | 429 | 285 |
| h, r und y | 3.432 | 418 | 403 |
| h, r und y ohne Nachbarwege | 3.393 | 414 | 285 |

Zwei Übungen liefern hier mehr richtige Bewegungen als drei.
Dabei sind alle sechs Elektrodensätze der Ansicht `bold` noch
verändert. Eine bessere Bewegung kann also mit einem weniger
genau rekonstruierten Reiz zusammenfallen. Die übrigen zwei Ansichten
werden schon nach zwei Übungen exakt getroffen. Diese Teilprüfung
beschreibt durchgehend bewegte Bilder. Sie bestimmt keine optimale
Zahl von Übungen für einen beliebigen Cursorwechsel.

## Wie stark die drei Vorbilder das Ergebnis beeinflussen

In einer getrennten [vollständigen Prüfung](triples.py) durchlaufen wir
alle 84 Möglichkeiten, drei der neun Zeichen auszuwählen. Die Reihenfolge
innerhalb jeder Gruppe bleibt fest. Je Gruppe und Ansicht werden die
anderen sechs Zeichen geprüft. Die Auswertung reicht bis zu den
Elektroden der Vorstufe. Einige Gruppen enthalten bisherige Fragebilder.
Daher geht es hier allein um die sensorische Wiederherstellung.

| Ansicht | Alle sechs Muster mit Nachbarn / 84 | Alle sechs ohne Nachbarn / 84 |
|---|---:|---:|
| Grundansicht | 84 | 57 |
| Einfacher Zoom | 83 | 22 |
| Geänderte Schrift | 84 | 45 |
| Reine Verschiebung | 84 | 57 |
| Zweifacher Zoom | 78 | 16 |
| Schrift und Zoom | 83 | 24 |
| Fettdruck | 78 | 3 |
| Gesamt | 574 / 588 | 224 / 588 |

Mit Nachbarwegen treffen 3.447 von 3.528 bewegten Bildern exakt die
ruhigen Elektroden. Auf Pixelebene stimmen davon 3.444. Ohne Nachbarn
sind es 1.690 bzw. 1.344. Bei ruhigem Cursor werden in beiden Bedingungen
sämtliche Muster erhalten. 73 von 84 Übungsgruppen erreichen mit
Nachbarwegen in allen Ansichten sechs richtige Bilder. Die Gruppe
i, x und w scheitert in drei Ansichten. Die 588 Kombinationen verwenden
dieselben Aufnahmen mehrfach. Die Zahlen beschreiben den gesamten
Bestand und lassen sich nicht als 588 unabhängige Stichproben lesen.

Der [Folgeversuch](spread.md) trennt schnelle Rückverbindungen beim
Üben von solchen beim Abruf und reduziert die Übung auf ein Bild.

## Prüfen

[Auswahl](integrated.py) · [Daten](results/joined.json.gz) ·
[Schätzungen](results/joined-estimates.json.gz) ·
[Alle Dreiergruppen](results/rotated.json.gz) ·
[Ergebnisse je Ansicht](results/rotated-estimates.json.gz)

Die [Nachrechnung der Auswahl](audit_integrated.py) verknüpft die
Bildadressen über ihre tatsächlichen Zeitfolgen neu. Sie reproduziert
23.281.170 Spikes in 114.336 Übungen und Prüfungen und kontrolliert
1.179.648 Gewichte. Die [sensorische Nachrechnung](audit_foreground.py)
prüft in 1.176 Schaltungen 23.996.179 Spikes. Die Auswertung aus
`research` benötigt keinen Desktop.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_organization/results
python3 -B -m sensory_organization.audit_integrated "$p/joined.json.gz" "$p/joined-estimates.json.gz"
python3 -B -m sensory_organization.audit_foreground "$p/rotated.json.gz" "$p/rotated-estimates.json.gz" --rotated
~~~
