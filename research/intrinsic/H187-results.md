# H187 · Wann verhindert ein Kontextsignal die erste Taste?

[H183](H183-results.md) · [H186](H186.md) · [Motorprüfung](wait_intervention.py) · [Tests](test_wait_intervention.py)

**In allen 47 Versuchen mit einer Pause bei der ersten freien Wahl
hatte der Motor beim Einblenden der Vorlage bereits den passenden
Buchstaben vorgeschlagen.** In diesem frühen Fenster sperrte das
Labor die Ausgabe. Die betreffende Motorzelle feuerte dreimal.
Im ersten freien Fenster feuerte dann keine Motorzelle mehr.

Wir setzten in der Gegenrechnung nur den negativen Kontextstrom
der angeregten Bahn beim Einblenden auf null. In allen 47 Fällen
wählte der Motor daraufhin im ersten freien Fenster die passende
Taste. **34 der ursprünglichen Pausen waren verlangt. 13 verhinderten
eine geforderte Kopie.** Der Mechanismus kann also auch Fehler erzeugen.

## Erste freie Wahl

Jeder Verlauf umfasst acht Warte- und acht Kopieraufträge.
Die ersten beiden Zahlenspalten zeigen die tatsächlichen Pausen
bei der ersten Wahl. Die letzte Spalte zählt die Wechsel zu einer
Taste im Nachlauf.

| Verlauf | Pause bei Warten | Pause bei Kopieren | Wechsel zur passenden Taste |
|---|---:|---:|---:|
| H183 AA | 4/8 | 3/8 | 7/7 |
| H183 MM | 8/8 | 4/8 | 12/12 |
| H186 NN | 8/8 | 2/8 | 10/10 |
| H186 WW | 8/8 | 2/8 | 10/10 |
| H186 RR | 6/8 | 2/8 | 8/8 |

## Warum der Zeitpunkt zählt

Die einzige beim Einblenden feuernde lokale Zelle bestimmt die
untersuchte Bahn. Aufgabenkennung, Ziel und Buchstabenname bleiben
außerhalb der Motorrechnung. Das Kontextsignal bestimmt, wie schnell
eine erregende Spur abklingt. Bei negativem Strom bleiben pro Schritt
56/64, sonst 63/64 der Ladung, jeweils abgerundet. Beim Übergang
zur freien Wahl blieben mit dem auf null gesetzten Strom 40 209
statt 1 041 von ursprünglich 65 536 Einheiten erhalten.

- Bei den 33 tatsächlichen ersten Tasten führte der umgekehrte
  Eingriff zu 33 Pausen. Dafür setzten wir den Strom beim Einblenden
  auf −1 und schalteten dadurch auf schnelles Abklingen.
- Setzten wir beim Einblenden nur die negativen Ströme der übrigen
  Bahnen auf null, blieb die gesamte freigegebene Tastenfolge
  in allen 80 Versuchen unverändert.
- In den vier freien Fenstern gab es insgesamt 287 Pausen. In 142
  davon war der Strom der untersuchten Bahn im jeweiligen Fenster
  negativ. Darunter war nur eine der 47 ersten Pausen. Setzten wir
  ihn erst in diesem Fenster auf null, entstand in keinem der 142
  Fälle eine Taste. Jede Probe begann am tatsächlich erreichten
  Zustand vor diesem Fenster.

## Reichweite des Befunds

Das zeigt eine kausale Unterdrückung über schnelleres Abklingen in
der untersuchten Motorik. Es belegt weder ein eigenes Wartekommando
noch eine bewusste Entscheidung. Die geänderten Ströme wurden nur
offline geprüft. Es gab keine neuen Gasttasten. Die Rechnung hält
die gemessenen Ankünfte, lokalen Impulse und bisherigen
Tastenrückmeldungen fest. Sie endet bei der ersten abweichenden
freigegebenen Wahl. Für H183 stimmt die Umschaltung aller 32 ersten
Entscheidungen auch mit der [Ratenprüfung H184](H184-results.md) überein.

[H188](H188.md) fragt anschließend, wie wiederholte lokale Erfahrung
die Kontakte festigen könnte. Auch eine negative Richtung kann sich
bestätigen. Eine Pause allein liefert dafür keine Evidenz. RR prüft
mit umgekehrten Demonstrationen, ob sich auch eine irreführende
Zuordnung verfestigt.

## Nachrechnung

Beide Originalserien stimmen in allen 15 360 Motortakten und
80 Motorendständen mit dem archivierten [Motor](../examples/tail_motor.rs)
überein. `INTR` bezeichnet den privaten Archivordner. Die Ausgaben
müssen neue Dateien außerhalb der jeweiligen Versuchsordner sein.

```bash
python -B -m unittest intrinsic.test_wait_intervention
python -B -m intrinsic.wait_intervention "$INTR/H183" "$INTR/setup-H187/wait183.json"
python -B -m intrinsic.wait_intervention "$INTR/H186" "$INTR/setup-H187/wait186.json"
```

| Private Auswertung | SHA-256 |
|---|---|
| wait183.json | `bf7e3814c33f0ac0e443d7b6544d085e8dc271a51b8085934b1d3f78d69d76cf` |
| wait186.json | `13fe7ec64d410d48ed8c953dbd572ac75fe4fa22411fb6671f79cfb29ae2baf3` |
