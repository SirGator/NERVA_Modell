# Sensory · Hemisphären, Regionen und innere Verschaltung

Was trägt die Aufteilung eines NERVA-Netzes dazu bei, eine visuelle
Zuordnung zu lernen und während einer zweiten Übung zu behalten?
Die erste Messung bestimmt, welche Unterschiede den Graphen erreichen.

[Aufnahmen und bestehender Sensor](../sensory_field/README.md) ·
[Prüfer](inputs.py) · [Einzelwerte](results/inputs.json) ·
[Architekturauftrag][arch] · [Gewebeauftrag][tissue]

## Welche Bildwechsel sind wirklich neu?

Die beiden vorhandenen Debian-Aufzeichnungen enthalten je sieben
Ansichten mit neun Buchstaben und Warten. Die archivierten Impulse
wurden durch den [visuellen Sensor](../examples/sensory_field.rs)
und seine [Elektroden](../examples/generalization/electrodes.rs)
erzeugt. Für alle 140 Fälle stimmen die aus den Impulsen unabhängig
berechneten Adressen mit dem Archiv überein. Alle 14 Wartefälle sind
stumm. In jeder Ansicht erreichen die neun Buchstaben neun verschiedene
Mengen von jeweils 24 der 128 Elektroden. Die 24 Impulse treffen
gleichzeitig ein.

Für die erste Folge verwenden wir `i` und `m`, für die zweite `c`
und `x`. Die Referenz sucht je Buchstabe die größte gemeinsame
Elektrodenmenge mit den drei Übungsansichten `base`, `zoom` und
`font`. Nur ein eindeutiger Höchstwert beim richtigen Zeichen zählt.
Diese Rechnung benötigt beim Aufbau der Vergleichsliste die
Zeichennamen. Sie dient ausschließlich der Prüfung des Eingangs.

| Referenzbilder | Prüfaufnahmen | Exakte Wiederholungen | Strikte Treffer auf neuen Mustern | Gleichstand auf neuen Mustern |
|---|---|---:|---:|---:|
| Ruhender Cursor | Ruhender Cursor | 4 | 12/12 | 0 |
| Bewegter Cursor | Bewegter Cursor | 4 | 10/12 | 1 |
| Ruhender Cursor | Bewegter Cursor | 0 | 4/16 | 0 |
| Bewegter Cursor | Ruhender Cursor | 0 | 3/16 | 9 |

Die Verschiebung des Fensters (`move`) liefert innerhalb jeder
Aufnahme für alle vier Zeichen dieselbe Elektrodenmenge wie `base`.
Ein dortiger Erfolg belegt keine Übertragung auf neue neuronale
Eingaben. In `zoom2`, `joint` und `bold` unterscheidet sich jedes
der zwölf Muster von jeder der zwölf Übungseingaben. Beim Wechsel
des Cursors bricht schon die Referenz ein. In `base` teilen sich
`i` und `m` bei ruhendem Cursor sieben, bei bewegtem Cursor 18
von 24 Elektroden. Der Wechsel wird deshalb gesondert ausgewiesen.

Die Aufnahmen sind aus früheren Untersuchungen bekannt. Neue
Initialisierungen liefern weitere unabhängige Netze. Wiederholungen
derselben Bilder liefern keine neuen unabhängigen Bilder. Diese
Untersuchung verwendet die Offline-Archive ohne Zugriff auf den
laufenden Desktop.

## Nachrechnen

Alle Aufrufe erfolgen aus `NERVA_Modell/research`.

~~~sh
python3 -B -m sensory_organization.inputs --check sensory_organization/results/inputs.json
python3 -B -m unittest sensory_organization.test_inputs
~~~

[arch]: https://github.com/SirGator/NERVA/blob/e222342894f480a58a395eafdf49954e16548f5a/docs/architecture-research-goal.md
[tissue]: https://github.com/SirGator/NERVA/blob/afe96311a7f57a947e7fbf5961f6738950b5bef2/docs/tissue-research-goal.md
