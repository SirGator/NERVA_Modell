# LR-0090-H · Vorabplan für den Erwerb von Handlung und Wirkung

Ein kleiner Sensorimotorikversuch prüft, ob die
Efference-Kopie erlebter Handlungen eine spätere
sensorische Wirkung ohne tatsächliche Rückmeldung
vorwegnehmen kann. Die zwei Motorgruppen werden
technisch ausgelöst. Ausschließlich ihre tatsächlichen
nativen Spikes bewegen die einfache Umwelt. Sie
schalten je eine von zwei Lampen um. Das umgeschaltete
Licht erzeugt einen physischen Reiz aus 16
sensorischen Pulsen. Die Modellwelt kann abhängig
von einem der beiden Kontexte die Zuordnung zwischen
Motor und Lampe vertauschen. Ihr Gesetz bleibt pro
Welt während der Exposition gleich. Beide Kontextbits,
Motorports, Lampengruppen und die Grundverdrahtung
werden pro Reizbelegung auf zufällige physische
Anschlüsse gelegt. Die Zielauswertung bleibt extern.

## Native Signalwege

Das Gewebe umfasst 208 erregende Zellen und 5.648
aktive Kontakte. 16 Motorzellen senden über 16
feste native Kontakte je eine Kopie an ein
räumlich getrenntes Register. 128 Relais erhalten
je sechs zufällige Kontakte aus 16 Kontextports
und sechs zufällige Kontakte aus den 16 Kopiezellen.
Ein Eingangszweig kann die Relaisschwelle alleine
nicht erreichen. Relais→Sensorik verwendet Pair-STDP
mit lokal begrenzter eingehender Gewichtsmasse.
Es gibt keine Rückführung der Auswertung, keine
Belohnung und keinen gespeicherten Zuordnungscode.

Der visuelle Kontext beginnt bei 9.900 µs und die
Motoranregung bei 10.000 µs. Bei unversetzter
Kopie treffen beide Relaiszuflüsse bei 10.800 µs
ein. Die sensorische Wirkung der tatsächlichen
Motorentladung wird 1,60 ms nach dem Auslösezeitpunkt
als eigener physischer Reiz eingespeist. Motorische
Efference und Rückmeldung sind getrennte Signale.
Das vorab festgelegte Auslesefenster
[11.150, 11.599] µs liegt vor der frühesten regulären
sensorischen Rückmeldung. In der Probe wird die
Rückmeldung vollständig ausgelassen, auch wenn
die durch Motor-Spikes ausgelöste Handlung
weiterhin die Lampe in einer Kopie der Umwelt bewegt.

## Testfamilien und paarweise Kontrollen

In der Handlungsprobe wird die Wirkung bei
demselben neutralen Hintergrund erworben und
abgerufen. Hier bleibt der Kontextphysikzustand
für sämtliche Handlungen konstant. In der
kontextabhängigen Probe treten beide Kontexte
und beide Handlungen in allen vier Kombinationen
gleich häufig auf. Die Umwelt verdrahtet je
Kontext dieselbe Aktion mit einer anderen Lampe.
Pro Fall werden 16 Blöcke mit je einer Erfahrung
aus jeder zulässigen Kombination gemischt
dargeboten. Anschließend folgt mindestens
eine Sekunde Pause. Die maximale Episodendauer
bleibt 80 ms. Verschiedene Proben werden auf
unabhängigen Kopien des gelernten Zustands
und der Umwelt ausgeführt.

- `normal` lernt mit physischer Rückmeldung.
- `frozen` erlebt dieselben Motor- und
  Rückmeldepulse mit festen Gewichten.
- `late` verschiebt nur den Kopieweg während
  der Exposition um 10 ms nach hinten. Die
  tatsächliche Lampe und die Rückmeldezeit
  sind gleich. Beim Probeabruf wird die
  ursprüngliche Kopielaufzeit wieder eingestellt.
- `swapped` lernt eine umgekehrte physische
  Weltverdrahtung. Die Zuordnung wird
  anhand der tatsächlich dargebotenen
  sensorischen Wirkung bewertet.
- Ein Probe-Fork verschiebt die Kopieleitungen
  des trainierten Graphen um 10 ms bei
  unverändert ausgeführter Motoraktion, ohne
  die sensorische Wirkung einzuspeisen.
- Separat prüfen wir den Kontext ohne Motor,
  die Motoranregung ohne Kontext und
  ein leeres Eingangsfenster.

Alle Arme haben dieselbe Anzahl aktiver Kontakte,
dieselben Graphen und dieselbe physische
Reihenfolge der Aufrufe. Die verschobene Kopie
ändert ausschließlich ihre Laufzeit.
Probe-Forks lernen weder synaptisch noch motorisch
weiter. Das bedeutet feste Gewichte bei laufender
elektrischer Dynamik. Der passive Wahrnehmungs-
und Aktionskopiefall werden in der vorliegenden
Minimalwelt über Zeit und physische Leitung
interveniert. Eine generelle Unterscheidung
selbsterzeugter und identischer fremder Effekte
wird damit nicht geprüft.

## Vorab gesetzte Kriterien

Zwei unabhängige Serien kreuzen je sechs neue
Netzstarts (90411–90416 bzw. 90421–90426) mit
vier neuen Reizbelegungen (90461–90464 bzw.
90471–90474). Je Probe wird die Vorhersage
an mindestens vier verschiedenen Sensorzellen
mit mindestens zwei Zellen Vorsprung vor der
anderen Lampe gemessen. Eine richtige Sitzung
erfordert korrekte Antworten für alle beiden
beziehungsweise vier Kombinationen. Zusätzlich
darf bei den isolierten Komponenten und
beim leeren Eingang keine klare Antwort
entstehen. Die Auswertung zählt Stille bei
einer erwarteten Antwort als Fehler.

Ein bestätigter Erwerb erfordert in beiden
Serien wenigstens 12 von 24 strenge Sitzungen,
vor der Exposition keine Aufgabe-Lösung und
mindestens sechs zusätzliche Treffer gegenüber
`frozen` und `late`. Für alle paarweisen
Vergleiche muss die gekreuzt gepaarte
95-%-Intervalluntergrenze positiv sein. Das
Verschieben des Kopiewegs auf Probe-Forks soll
die strenge Quote um wenigstens 25
Prozentpunkte verringern. Die Umkehrprüfung
verlangt korrekte entgegengesetzte Antworten
in beiden physisch getrennt gelernten Armen.
Diese Prüfungen messen eng begrenzten
sensorimotorischen Erwerb. Eigenständige
Aktionswahl, RGB-Zugang und Debian-Wirkungen
werden gesondert behandelt.
