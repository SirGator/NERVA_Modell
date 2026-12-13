# H178 · Eine stabile Antwort kann durchgehend falsch sein

[Versuch H176](H176.md) · [Vorläufer H175](H175-results.md) · [Nachrechnung](panel_stability.py) · [Tests](test_panel_stability.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/902939cdb8d187a518007be428d3206b7be13231/research/validation/CheckContextShift.lean)

**Nach einem Wechsel des Menüs reagiert die Abklingrate seltener
auf eine Verschiebung der Leiste. Die Trennung von Kopieren und
Warten verbessert sich dabei nicht.** Für p bleibt die Rate bei
allen vier Endständen, allen vier Aufträgen und allen Positionen
auf langsamem Abbau. Bei den Warteaufträgen wäre schneller Abbau
erwünscht.

Wir verwenden die vier aufgenommenen „Now“-Ansichten mit dem
Menü „Applications“. Die oberen 27 Pixelzeilen einschließlich
des unteren Schattens werden in der Auswertung zyklisch nach
rechts versetzt. Der übrige Desktop bleibt unverändert. Kein
verschobenes Bild und keine daraus errechnete Aktion erreichen
den Gast. Für die unverschobenen Ansichten stimmen alle 696
Ströme an den sechs Lernständen mit der H176-Vorhersage überein.
Für den Startzustand stimmen 116 mit der direkten Rechnung
überein.

## Wie oft ändert sich die lokale Rate?

Jede Zeile enthält acht Fälle aus vier Aufträgen und zwei
Vorlagen. Pro Fall vergleichen wir die 1 279 anderen Lagen mit
der Originalposition. Die letzte Spalte zählt die Lagen mit
vollständig passender Rate für z, einschließlich des Originals.
Bei p ist diese Zahl immer null.

| Lernstand | Beobachtungen | Betroffene Fälle /8 | Andere Rate /10 232 | Passende Vierer bei z /1 280 |
|---|---:|---:|---:|---:|
| Start | 192 | 5 | 1 403 | 0 |
| A | 240 | 3 | 472 | 0 |
| B | 240 | 2 | 135 | 0 |
| AA | 288 | 4 | 1 180 | 104 |
| AB | 288 | 1 | 250 | 0 |
| BB | 288 | 3 | 1 110 | 90 |
| BA | 288 | 1 | 299 | 0 |

Bei gleichem letztem Menü sind es in AB 860 Wechsel weniger als
in BB und in BA 881 weniger als in AA. Zusammen fallen die
Wechsel von 2 290 auf 549 bei jeweils 20 464 Vergleichen.
AB und BA wechseln nur beim Auftrag „Now wait. Do not copy.“
mit z. Gleichzeitig steigt die Summe der absoluten Stromänderungen
gegenüber der Ausgangslage in den gemischten Verläufen um
13 734 700 696 Einheiten. Auch Bewegungen weit von der Nullgrenze
zählen zur Stromänderung. Die Positionen bilden eine systematische
Prüfung an vier Bildern und sind voneinander abhängig.

Bei AA und z wechselt im dritten Auftrag der Strom schon zwischen
den Versätzen 1 und 640 von −2 396 360 auf +1 103 944. Beim
vierten Auftrag fällt er für dieselben Lagen von +2 517 088 auf
−1 472 046. Die gewünschte Zuordnung hängt damit von der Lage
einer Leiste ab, die für die Aufgabe keine Information liefert.

## Könnte eine andere feste Schwelle die Trennung retten?

Für eine von der Lage unabhängige Trennung muss der kleinste
Kopierstrom größer sein als der größte Wartestrom. Das gilt auch
dann, wenn diese beiden Werte an verschiedenen Positionen
auftreten. Die Bedingung aus Lean scheitert bei allen 56
Kombinationen aus einem Kopier- und einem Warteauftrag innerhalb
derselben Vorlage und desselben Lernstands. Keine der 14
Vierergruppen wäre mit einer eigenen festen Schwelle über alle
Lagen trennbar. Wir haben keine Schwelle am Netz verändert.

## Nachrechnung

Aus `research` mit dem H176-Archiv D und einem neuen privaten
Verzeichnis OUT außerhalb von D

```bash
OPENBLAS_NUM_THREADS=1 python -B -m intrinsic.panel_stability "$D" "$OUT/stability.json"
python -B -m unittest intrinsic.test_panel_stability
```

Zwei Durchläufe lieferten dieselbe Datei mit SHA-256
`a030bfacd360a448cbd133ebe05464b7fa935b92a07f645d41e5c731ad9d87ed`.
