# LR-0090-E · Auflösung, Verarbeitungskapazität und Zeit

Wir unterscheiden adressierbare Rezeptorwerte, realisierte
neuronale Antwortcodes, stabile Zuordnung neuer Darstellungen und
Nutzbarkeit in einem nachgeschalteten Gewebe. Eine reine
Verdopplung von Eingangsadressen kann dieselben Reize transportieren.
Beispiele mit zusätzlichen Subzellmustern prüfen einen tatsächlichen
Zuwachs unterscheidbarer Eingänge. Alle Zuordnungsdaten bleiben
außerhalb des neuronalen Simulators.

## Aufbau

Eine feste Kontrast-zu-Latenz-Transduktion liefert Ereignisse aus
8×8 oder 16×8 RGB-Bildern. Die grobe Einstellung hat 384
Vorzeichenadressen, die feinere 768. Die feinere Probe wird entweder
aus derselben groben Bildinformation dupliziert oder mit
mittelwertneutralen Subzellkontrasten ausgestattet. Die
nominale Gesamtladung des Bildencoders bleibt pro physischer Szene
gleich. Im LR-0090-B-Relay erhält ein adressierter Rezeptor einen
festen überschwelligen Puls. Die feinere Aktivität kann daher
mehr physische Ereignisse und Ladung im Relay erzeugen. Separate
Kontrollen gleichen die effektive Cortex-Eingangsmasse pro Zielzelle
ab und verdoppeln entweder den Grad oder behalten ihn fest.

Der Relay bei 16×8 besteht aus zwei unabhängigen, identisch
initialisierten Kopien des LR-0090-B-Feldes, eine für jede
Subposition des groben Bildrasters. Die festen Empfängerschwellen
liegen in beiden bei 0,73. Die Relays liefern exakt aufgezeichnete
Spikes an die nachgelagerte Population. Der Replay-Pfad ist eine
Versuchsgrenze für den einseitigen Signalweg. In den
Bestätigungsläufen werden die nachgespielten Zeiten und Adressen
vollständig geprüft. Die Cortex-Kreise aus je sechs erregenden
Zellen und einer Hemmungszelle wachsen im selben Volumen.
Jede erregende Zelle erhält vier hemmende Eingänge. Eine
Hemmungszelle erhält sechs lokale Eingänge. Damit ändern
sich bei größerem Gewebe auch Dichte und Abstände.

| Arm | Rezeptororte | Erregende Cortexzellen | Afferenter Grad pro Zelle | Layout | Entwicklungsfolge |
|---|---:|---:|---:|---|---|
| A | 64 | 24 | 48 | breit | isoliert, wiederholt |
| B | 128 | 24 | 96 | breit | isoliert, wiederholt |
| C | 64 | 96 | 48 | breit | isoliert, wiederholt |
| D | 128 | 96 | 96 | breit | isoliert, wiederholt |
| E | 128 | 96 | 96 | räumlich bevorzugt | isoliert, wiederholt |
| F | 128 | 96 | 96 | räumlich bevorzugt | kontinuierlich, variabler |
| G | 128 | 384 | 96 | räumlich bevorzugt | kontinuierlich, variabler |

Die dichte Referenz mit 24 Zellen und Grad 384 ergänzt A, das
den kontrollierten Größenvergleich abbildet. C erhält eine
zusätzliche Stufe mit Grad 12 und exakt derselben Gesamtzahl
afferenter Kontakte wie A. B und D erhalten den
zusätzlichen Grad 48, um Auflösungs- und Gradeffekt auseinanderzuhalten.
Die voll duplizierte feine Eingabe benutzt bei proportionalem
Grad paarweise dieselbe Gewichtsmasse, dieselben Laufzeiten
und dieselbe im Modell approximierte Rezeptorposition wie
der einfach abgetastete grobe Reiz. Eine rein optische Kopie
kann dadurch dieselbe Cortex-Anregung bis auf numerische
Rundung erzeugen.

E und F werden zusätzlich mit je nur einer geänderten
Entwicklungsvariable geprüft. Isoliert bedeutet 24 ms Abstand
zwischen den Frame-Anfängen. Kontinuierlich bedeutet 4 ms
ohne Zurücksetzen des Zustands zwischen Frames. Jede Episode
hat vier aufeinanderfolgende Kontraststufen. Alle Arme
erleben 64 Frames. G vergrößert bei gleicher Folge den
Cortex bei festem Grad und damit größerer Kontaktzahl.
Die einfachere Folge wiederholt dieselben schwachen
Störorte einer Reizfamilie. Die variablere Folge enthält
vier verschiedene Störortbelegungen für dieselben vier
Szenen. Die Reihenfolge und der nominale Reizantrieb
bleiben entsprechend gepaart. Die Bedingung untersucht eine
begrenzte, kontrollierte Form zusammenhängender Erfahrung.

Verglichen werden eingefrorene Projektionsgewichte und
native lokale Pair-STDP. Alle Probeantworten kommen aus
einem jeweils frischen Anfangszustand mit dem zu prüfenden
Gewichtszustand. Kurzzeitige Aktivität aus der Exposition
kann den Test so nicht direkt beantworten. Es gibt keine
externen Klassensignale, Belohnung oder Gewichtsregel
aus Messergebnissen. Die effektive Anfangsmasse pro
afferent angeregter Zielzelle ist in A–G gleich.
In der Kontrolle mit fixer Gesamtkontaktzahl sinkt die
Masse pro Zielzelle proportional zum Grad. So ist dort
auch die gesamte afferente Gewichtsmasse dieselbe wie in A.
Änderungen der Masse durch Plastizität werden separat
erfasst. Die eingefrorenen Bedingungen tragen die
anatomischen Haupteffekte.

## Messung und Entscheidung

Ein technischer Pilot mit anderen Seeds prüft Laufzeit,
aktive Kontakte, gleiche nominelle Reizladung und tatsächliche
Pulswiederholung. Der Pilot vergleicht als effektive
Anfangsmasse 10,5, 21, 31,5 und 42. Verwendet wird der
kleinste Wert, bei dem die eingefrorenen Hauptarme A–E
jeweils mindestens 80 Prozent aktive Proben und im
Mittel höchstens 85 Prozent rekrutierte Cortexzellen haben.
Falls keiner die Grenzen erfüllt, maximieren wir die
schlechteste aktive Quote unter den Stufen, die die
Rekrutierungsgrenze einhalten. Bei Gleichstand wird
der kleinere Wert gewählt. Falls es keine solche Stufe
gibt, fällt die Wahl auf die kleinste Stufe und das
verfehlte Aktivitätskriterium wird ausgewiesen.
Zuordnungslabels gehen in die Wahl nicht ein.
Danach werden vier Netzstarts und vier
Reizbelegungen vollständig gekreuzt. Eine Hauptserie
nutzt mehrere gemeinsame und je zwei exklusive Merkmale.
Eine zweite Diagnoseserie verwendet vier Szenen mit
demselben Grobbild. Ausschließlich Subzellkontraste können
dort im feinen Raster die Szene unterscheiden. Trainierte
und geprüfte Störorte werden je Familie disjunkt
erzeugt. Gepaarte Effekte werden über Netz- und Reizachse
resampelt. Alle acht physikalischen Bedingungen und
Kontaktkontrollen werden unabhängig von ihrer Güte berichtet.

Pro Stufe messen wir exakte Codes aus Zellmengen,
Spikezählung und 250-µs-Zeitbins. Außerdem erfassen wir
Rekrutierung, Stille und strikte Zuordnung der
Prüfvarianten zu einer aktiven Referenzbank mit
Kosinusähnlichkeit. Für den Architekturvergleich ist die
strikte Zuordnung der Spikezählung primär. Zeitbins und
die feste 0,85-Trennschwelle sind vorab definierte weitere
Messungen. Ein Zugewinn wird nur als bestätigt bezeichnet,
wenn er mindestens zehn Prozentpunkte beträgt, das
gepaarte 95-%-Intervall oberhalb null beginnt und
die stille Quote um höchstens fünf Prozentpunkte steigt.
Zusätzliche beobachtete Codes bei schwacher Zuordnung
werden als zusätzliche Unterscheidbarkeit erfasst.

Die funktionale Nutzung wird in einer [separaten
Faktordiagnose](../native_context_factors/README.md) am
unveränderten LR-0090-D-Graphen geprüft. Der gemeinsame
Vergleich untersucht wiedergegebene visuelle Pulse.
Audio, Eigenbewegung und fortgesetzte Handlungsauswahl
im Debian-Gast sind getrennte Entwicklungsstufen.
