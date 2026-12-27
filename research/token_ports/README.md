# Feste Tokenports in Sensory

Der gemeinsame Architekturplan für Sensory und Token hat eine eigene Nummerierung. Die Bezeichnungen aus diesem Plan ändern die früheren Versuche unter `research/intrinsic` nicht.

Sensory bindet je Symbol genau eine Eingangs- und eine davon verschiedene Ausgangszelle im bestehenden Verarbeitungskern. Die geordneten ID-Listen liegen beim Besitzer des Vokabulars. Auch NERVA Token validiert sie mit [TokenPorts aus dem Framework](https://github.com/SirGator/NERVA/blob/383506b/src/ports/tokens.rs). Die Modelle teilen keine Gewichte oder laufenden Zustände. Für den Checkout das Framework mindestens in diesem Stand neben das Modell legen.

* `Model::bind_token_ports` prüft Existenz, Region, gleiche Breite und Eindeutigkeit. Die visuelle Netzhaut, Motorik und Aktionskopien bleiben erhalten.
* `schedule_token` plant einen einzelnen positiven Reiz relativ zum Beginn der nächsten Beobachtung. Die Ereigniswarteschlange des Modells ordnet ihn zusammen mit den anderen Eingaben ein. Ein kürzerer Simulationsabschnitt lässt spätere Ereignisse anhängig.
* `token_activities` liest die Spike-Spuren der Ausgangszellen zum **Ende des Beobachtungsfensters**. Zwischen letztem Ereignis und Fensterende kann die Spur weiter abfallen. Ein erster Test hat hier eine Abweichung von rund 0,00068 gefunden. Die Messzeit ist jetzt unabhängig vom letzten Ereignis. Wiederholte Beobachtung ändert den Zustand nicht.

Ein Checkpoint enthält die anhängigen Ereignisse und den Graphen. Beim Laden sind dieselben Portlisten in derselben Vokabularreihenfolge erneut zu binden. Das Speicherformat bleibt kompatibel. Ein bestandenes Portexperiment zeigt noch keine gelernte Assoziation.

## Reproduktion

```sh
cd Modell
cargo test --locked --release --test token_ports
```

Drei Tests mit synthetischen 8×8-Bildern prüfen Fehler ohne Nebeneffekte, gemeinsame Zeitachse mit zwei Symbolen und identische Fortsetzung nach einem Checkpoint. Es ist keine virtuelle Maschine erforderlich.
