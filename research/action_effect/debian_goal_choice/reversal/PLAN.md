# Vorabplan · Umlernen bei widersprechenden sensorischen Folgen

Kann die bereits erworbene inverse Zuordnung im selben fortgesetzten
Netz umgelernt und nach Wiederherstellung der alten Zuordnung erneut
genutzt werden? Der bisherige vertauschte Erwerbsarm startete mit frischen
Gewichten. Hier startet jede Umschaltung mit bereits erworbenen Erfahrungen.

## Geplanter Ablauf

- Zwölf neue unabhängige Netzstarts 93601–93612. Je Seed dieselben
  Motorgruppen und je Block dieselbe permutierte Reihenfolge von A, B und
  Warten in beiden Armen. Die sechs archivierten Debian-Szenen besitzen
  dieselben Rezeptorimpulse; nur das erste kanonische Tripel wird verwendet.
- Beide Arme erwerben zunächst 24 Blöcke der alten Zuordnung. Der
  Umkehrarm erhält danach 48 Blöcke mit A/B-Folgen an den jeweils anderen
  Motoranschlüssen. Danach folgen 48 Blöcke mit der alten Zuordnung. Die
  chronologische Kontrolle lernt 120 Blöcke lang mit der alten Zuordnung.
  Jeder Block erhält dieselbe Multimenge der beiden sensorischen Folgen
  und Warten sowie dieselbe Zahl motorischer Ereignisse pro Anschluss.
  In der Umkehrphase tauschen A und B ihre jeweilige sensorische Dosis.
- Nach dem gemeinsamen Erwerb und nach 1, 4, 12, 24 und 48 Blöcken jeder
  weiteren Phase wird ein separat rekonstruierter kumulativer Batch am
  jeweiligen Ende mit stummgeschalteter Lernregel geprüft. In jedem Batch
  läuft der gesamte Erwerb über einen fortgesetzten nativen Zustand.
  Die kanonisch serialisierten Spuren aller kürzeren Batches müssen
  bytegleich zu den beobachteten Präfixen des längsten Batches sein. Auch
  beide Arme müssen im gemeinsamen Erwerb übereinstimmen. Dieser Vergleich
  prüft ausgegebene Spikes und Änderungszähler. Der bisherige Host exportiert
  keinen Checkpoint mit sämtlichen internen Zuständen.
- Jede Probe erhält das ursprüngliche A-Rezeptorziel, B-Rezeptorziel oder
  Warten. Phase, Sollzuordnung und Bewertung bleiben im Python-Ausleser.
  Der unveränderte native Host erhält die zeitgeordneten Ports und Pulse.

## Entscheidung

Ein strenger Treffer erfordert je Ziel das gewünschte exklusive Quorum von
mindestens sechs der acht verschiedenen Motorzellen und ein stummes
Warteziel. Die drei Endpunkte sind 24, 72 und 120 Blöcke. Bestätigung
erfordert mindestens 9/12 gemeinsame strenge Treffer für ursprünglichen
Erwerb, exakte Umkehr und danach Wiederherstellung desselben Netzstarts.
Die chronologische Kontrolle muss an allen drei Endpunkten in mindestens
9/12 gemeinsam korrekt sein. Jede Warteprobe bleibt ohne Planmotor-Spike.
Zwischenwerte werden deskriptiv berichtet. Beide Quoren und fehlende
Quoren werden getrennt gezählt. Der Versuch enthält nur zwei bekannte
Zuordnungen und eine Warteprobe. Ein davon unabhängiges altes Können wird
hier nicht geprüft.

[Archiv der Rezeptortripel](../../../baby1_copy/sensory_effect/README.md) ·
[Unveränderter Host und ursprünglicher Erwerb](../native/README.md)
