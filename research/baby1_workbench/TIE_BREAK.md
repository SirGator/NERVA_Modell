# Gleichstände bei der Motorentscheidung

In der ersten Mehrfunktionsprobe wartete der plastische
Host in 58 von 144 Schritten. In 52 Fällen erreichten
mehrere Gruppen gleichzeitig das früheste Quorum. Nur
sechs Warteentscheidungen entstanden ohne ein Quorum.
Alle 39 Warteentscheidungen in den zweiten Hälften waren
Gleichstände. Der eingefrorene Host wies dagegen
65 Fälle ohne Quorum und sieben Gleichstände auf.
Da sich die Aktionen der Arme auf die nächsten Bilder
auswirken, vergleicht diese Auswertung unterschiedliche
Rückkopplungsverläufe. Sie isoliert keine Ursache für
die Entstehung der Gleichstände.

[Diagnose nach Netzstart und Sitzungshälfte](results/motors.csv)

Der Folgearm `joint-tie-break` zieht bei gleichzeitig
frühesten Quoren aus den betreffenden Motorgruppen.
Er führt eindeutige Entscheidungen direkt aus und wartet
bei fehlendem Quorum. Die Ausgabe `native` protokolliert
die strenge Quorumregel, `action` die tatsächlich
angewandte Entscheidung. Das Journal prüft, dass jede
Losentscheidung in der Menge der frühesten Gruppen liegt.
Der Zufallszustand für die Loswahl wird zusammen mit
dem Modell gespeichert und wiederhergestellt.

[Versuchsplan](TIE_BREAK_PLAN.md)

Aus `research` lässt sich die Diagnose des ursprünglichen
Versuchs direkt aus dem archivierten Journal wiederholen.

```sh
python3 -B -m baby1_workbench.motors \
  baby1_workbench/results/observations.json.gz /tmp/baby1-original-motors.csv
```

Der Folgelauf nutzt dieselben Aufrufe wie die
[Arbeitsflächenprobe](README.md) mit den Armen `joint`,
`joint-tie-break` und `random`. Für Seed 90601
findet der Wiedereinstieg diesmal im Losentscheidungsarm
nach 36 Schritten statt. Beim Export wählt
`--tie-break-study` diese Paarung.

## Ergebnis

Sechs Offline-VM-Sitzungen mit je 72 Schritten deckten
zwei Netzstarts und drei Entscheidungsregeln ab. Die
Losregel löste 28 Gleichstände auf. Der Arm mit Losregel
wartete in 6 von 144 Schritten, der strenge Arm in 58.
Die Zahl sichtbarer Funktionsaufrufe stieg von 14 auf 21.
Auch der Zufallsarm erreichte 21.

Die beiden Starts mit Losregel erzielten 4 und 17
Funktionsaufrufe. Kein Start verwendete in der zweiten
Hälfte eine Funktion erneut, die er in der ersten
Hälfte entdeckt hatte. Ein Start bewegte den Zeiger
in 48 von 72 Schritten nach rechts, der andere in vier.
Der erste Start setzte nach Schritt 36 den VM- und
Modellcheckpoint in neuen Prozessen fort. Der Export
prüfte die Entscheidungen anhand des nativen Replays.

Die Messung umfasst 1,728 Sekunden Modellzeit je Sitzung.
Sie zeigt, dass die Losregel einen konkreten Grund für
Warteentscheidungen behebt. Ein Vorteil gegenüber Zufall,
gezielte Wiederverwendung und Gedächtniserhalt über die
geplanten Zeiträume bleiben offen.

[Sitzungsergebnisse](tie_break_results/sessions.csv) ·
[Motordiagnose](tie_break_results/motors.csv) ·
[Beobachtungsjournal](tie_break_results/observations.json.gz)
