# H130 · Was bleibt von einem Buchstaben nach der Impulserzeugung?

**38 von 160 Vorführungen richtig zugeordnet, zuvor acht.**
Das gelang dem externen Vergleich mit regelmäßigeren Impulsen
bei einem Viertel der bisherigen Verstärkung. Bei voller
Verstärkung sanken die Treffer von zehn auf acht. Die
Kombination beider Änderungen war in dieser Aufnahme wichtig.

[Plan](H130.md) · [Vorgeschichte und Poisson-Vergleich](H129-results.md) ·
[Versuch im Gast](H131.md) · [Rust](../examples/receptor_phase.rs) ·
[Python](phase_replay.py)

## Dieselben eigenen Anschläge und dieselben Vorführungen

Das Bild nach einem selbst gedrückten Buchstaben kann später
als Beispiel dafür dienen, welche Taste eine vorgeführte
Änderung hervorgerufen haben könnte. Ein passiver Beobachter
wählte unter den früheren eigenen Tasteneffekten den mit der
kleinsten Summe der Absolutdifferenzen. Bei mehreren Tasten
am Minimum enthielt er sich. Alle 8.192 Kanäle der beiden
Änderungsebenen gingen in den Vergleich ein. Bei Helligkeit,
Kernnetz und Motoren wurde in dieser Nachrechnung nichts
simuliert. Die physische Tastenidentität der Vorführung war nur
dem Auswerter für die Bewertung bekannt.

| Verfahren | Verstärkung | Richtig | Falsch | Enthaltung | Impulse über alle Fenster |
|---|---:|---:|---:|---:|---:|
| Poisson | voll | 10 | 129 | 21 | 372.445 |
| Mit Restphase | voll | 8 | 88 | 64 | 412.905 |
| Poisson | Viertel | 8 | 124 | 28 | 193.718 |
| Mit Restphase | Viertel | 38 | 73 | 49 | 208.127 |

Im Hauptvergleich mit geviertelter Verstärkung blieben vier
Treffer erhalten. Vier entfielen und 34 kamen hinzu. Bei voller
Verstärkung blieb einer, neun entfielen und sieben kamen hinzu.
Die Differenz beider Effekte beträgt 32 Treffer. Die Zahl der
Impulse änderte sich ebenfalls. Wir haben die zeitliche
Regelmäßigkeit und die Gesamtzahl hier nicht voneinander isoliert.

| Vorführung | Anfragen | Poisson voll | Restphase voll | Poisson Viertel | Restphase Viertel |
|---|---:|---:|---:|---:|---:|
| L | 32 | 0 | 0 | 0 | 0 |
| S | 32 | 7 | 3 | 7 | 10 |
| P | 32 | 3 | 5 | 1 | 5 |
| W | 32 | 0 | 0 | 0 | 23 |
| D | 32 | 0 | 0 | 0 | 0 |

23 der 38 Treffer entfallen auf W. Für L und D gelang
keine einzige Zuordnung. Beide Buchstaben
fehlten an der passenden Spalte in der eigenen Vorgeschichte.
Bei 90 der 160 Anfragen gab es überhaupt ein gleich positioniertes
Beispiel der richtigen Taste. Eine Beschränkung auf dieselbe
Eingabespalte änderte die Trefferzahlen nicht. Der Vergleich
mit geviertelter Verstärkung und Restphase erreichte in den vier
Verläufen von H128 je 7, 13, 8 und 10 von 40 Treffern.

Von 14.250.600 gemeinsamen Umbenennungen der 29 Ports auf den
fünf Zielbuchstaben erreichten 26.077 mindestens 38 Treffer
(0,183 Prozent). Der Mittelwert lag bei 3,83. Wiederholte Bilder
und eine gemeinsame Vorgeschichte verhindern eine Interpretation
als 160 unabhängige Versuche. Die Referenz permutiert die
Tastenzuordnung an den fertigen Daten. Ein eigener motorischer
Versuch mit veränderter Tastatur ist etwas anderes.

## Warum die Restphase zählt

Der vorhandene [Umwandler](https://github.com/SirGator/NERVA/blob/73c3e57c15924f7a71c0700c280e4bcb33578ba0/src/transduction/rate.rs)
integriert die momentane Rate jedes Kanals und löst bei jeder
ganzen Einheit einen Impuls aus. Der Bruchteil bleibt bei einem
Wechsel erhalten. Bei zwei Hertz ergeben zwei Abschnitte von
je 320 ms zunächst null und dann einen Impuls. Ein Zurücksetzen
nach dem ersten Abschnitt würde den Impuls verlieren.

[Lean](https://github.com/SirGator/NERVA_Math/blob/53b971eed3694d5588537a64ff9b63833a82c12f/research/validation/CheckExposurePhase.lean)
beweist im idealen Modell für ein zusammenhängendes Intervall
einen Zählfehler von weniger als einem Impuls je Kanal. Der
Fehler ist die Differenz der Restphasen am Anfang und Ende.
Wenn a die Zahl der Kanäle mit positiver integrierter Rate
bezeichnet, genügt bei der Anfrage q für das richtige Beispiel
i gegenüber jedem fremden Beispiel j ein Vorsprung von mehr als
2a(q) + a(i) + a(j) beim Abstand der integrierten Raten. Diese
hinreichende Bedingung wurde nicht zur Klassifikation verwendet.
Sie setzt exakte Arithmetik ohne nachträglichen Impulsverlust
voraus.

## Technische Kontrolle und Grenzen

Die Originalbilder begannen bei Takt 48 in H120 shift. Die
gemeinsame Vorgeschichte lief durch H124 fast, anschließend
übernahm jeder H128-Zweig den zugehörigen Zustand. Pro
Einstellung enthielten die 1.280 Fenster insgesamt 40.960
Takte. Eine getrennte Rechnung bestätigte die Zeitstempel in
Mikrosekunden, alle Impulszahlen und die Endzustände der
regelmäßigen Quellen und Eingangsneuronen. Bei diesen Raten ging
kein regelmäßiger Impuls während der Sperrzeit verloren.
Die Änderung der Impulse konnte die festgehaltenen Bilder
und Handlungen nicht beeinflussen. Die 38 Treffer sind daher
ein Befund zur Sensorik. Offen ist, ob das Netz die Information
für seine eigenen Tasten nutzen kann.

Aus `NERVA_Modell/research` mit H128 und den privaten
H129-Auswertungen in der gleichen Archivstruktur wie zuvor.

```bash
umask 077
export CARGO_TARGET_DIR="$F/setup-H130/target"
cargo test --release --locked --example receptor_phase
cargo build --release --locked --example receptor_phase
python3 -B -m unittest intrinsic.test_phase_replay
OPENBLAS_NUM_THREADS=1 python3 -B -m intrinsic.phase_replay "$F/H128" \
  "$CARGO_TARGET_DIR/release/examples/receptor_phase" \
  "$F/setup-H129/exposure.json" "$F/setup-H129/resample.json" \
  "$F/setup-H130/phase.json"
```
