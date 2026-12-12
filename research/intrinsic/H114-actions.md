# H114 · Erreicht die sichtbare Änderung die Zellen mit der Tastenkopie?

**Bei sechs von 17 eigenen Tasten im Mischarm kamen Kopie und
Änderungsimpulse im selben 10-ms-Takt an mindestens einer gemeinsamen
Kernzelle an.** Bei einer weiteren Taste traf der erste Änderungsimpuls
im zweiten Takt ein. Für die übrigen zehn Anschläge fehlte bereits der
direkte Kontakt von den aktiven Änderungsfeldern zu den 128 Empfängern
der jeweiligen Tastenkopie. Der Arm mit festen Gewichten zeigte bei
denselben Handlungen und Folgebildern dieselben sensorischen Impulsfolgen.

Diese [Nachauswertung](pool_actions.py) betrifft nur das Training aus
[H114](H114.md). Sie untersucht eine mögliche Voraussetzung für eine
direkte lokale Verknüpfung. Sie misst weder eine Änderung der Kernzelle
durch die Kopie noch die Zuordnung einer Taste zu einem Schriftzeichen.

## Auswahl und Messung

Von 320 freigegebenen Fenstern blieben 201 ohne Anschlag. Für alle
119 gesendeten Tasten stimmen Entscheidung, physischer Druck und
Loslassen im Steuerprotokoll überein. Acht enden mit der Episode.
Bei den übrigen 111 stimmt das reale Bild nach der Taste pixelgenau
mit der folgenden Beobachtung der gleichen Episode überein. Das
Folgefenster enthält die zugehörige Kopie ausschließlich im ersten
Takt. Die Vorführungen zählen nicht mit.

Ein Treffer erfordert mindestens eine gemeinsame Empfängerzelle.
Jeweils links steht die Zahl der Treffer im ersten Takt, rechts die
Zahl über alle 32 Takte einschließlich des ersten. Nur im ersten Takt
kommt die Kopie an. B umfasst alle Helligkeitskanäle. B geändert
beschränkt die Zählung auf Felder mit veränderter Helligkeitsrate.
Ein Impuls dort kann auch durch die Hintergrundhelligkeit entstehen.

| Arm | Tasten | Auswertbar | B | B geändert | ON | OFF | ON oder OFF |
|---|---:|---:|---:|---:|---:|---:|---:|
| light | 78 | 70 | 70 / 70 | 1 / 11 | 0 / 0 | 0 / 0 | 0 / 0 |
| dim | 7 | 7 | 7 / 7 | 0 / 1 | 0 / 0 | 0 / 0 | 0 / 0 |
| mixed | 17 | 17 | 17 / 17 | 0 / 0 | 4 / 5 | 2 / 2 | 6 / 7 |
| frozen | 17 | 17 | 17 / 17 | 0 / 0 | 4 / 5 | 2 / 2 | 6 / 7 |

Der einzige frühe B-Treffer auf einem veränderten Feld folgte auf
Enter. In den beiden Mischarmen trafen jeweils 16 ON/OFF-Ankünfte
im ersten Takt auf zusammen sieben Empfänger, über das Fenster
434 Ankünfte auf neun. Empfänger zählen pro Handlung einmal,
wiederholte Ankünfte an derselben Zelle einzeln.

## Kontrollvergleich im Mischarm

Für dieselben realen Impulse wurden zusätzlich die gleich großen
Empfängergruppen aller jeweils 28 anderen Tasten geprüft. Die 476
Vergleiche teilen sich 17 Bildfolgen und dieselbe feste Verschaltung.
Sie sind keine unabhängigen Versuche.

| Kriterium für ON oder OFF | Eigene Gruppe | Andere Gruppen |
|---|---:|---:|
| Kontakt zu mindestens einem Feld mit positiver Rate | 7 / 17 | 275 / 476 |
| Mindestens eine Ankunft im ersten Takt | 6 / 17 | 244 / 476 |
| Mindestens eine Ankunft im ganzen Fenster | 7 / 17 | 274 / 476 |

* Achtmal wurde `b` gesendet. In den dabei beobachteten Positionen
  erreichte kein direkter Kontakt von einem Feld mit veränderter
  Helligkeit oder positiver ON/OFF-Rate die `b`-Empfänger. Auch für
  `i` und `l` fehlte der direkte ON/OFF-Kontakt in der jeweiligen
  Ansicht. Für `s` kam der erste Impuls erst im zweiten Takt.
* Von den 17 Tasten waren 16 Buchstaben und eine die Rücktaste.
  Auf die Buchstaben allein entfielen fünf frühe und sechs Treffer
  insgesamt. Zählt man jede Kombination aus Taste, vorherigem und
  folgendem Sensorbild nur beim ersten Auftreten, bleiben 13 Fälle
  mit sechs frühen und sieben Treffern insgesamt. Die Wiederholungen
  und der identische Verlauf bei festen Gewichten begrenzen die Aussage.
* Bei allen 111 Bildpaaren blieben die oberen 135 Zeilen einschließlich
  der Uhr unverändert. Bei allen 99 Buchstaben lagen die veränderten
  Pixel im Eingabebereich. Nimmt man alle Rasterfelder aus der
  Auswertung, die den vorigen oder folgenden Blockcursor berühren,
  bleibt bei keinem dieser Buchstaben ein geändertes Eingabefeld übrig.
  Das schließt auch Schriftpixel aus. Der Cursor und das Zeichen sind
  hier räumlich gekoppelt. Eine isolierte Schriftwirkung bleibt offen.

Die [Eingangsprüfung](pool_check.py) rekonstruiert die Sensorimpulse.
Hier werden die tatsächlich protokollierten Impulszahlen nach der
Refraktärzeit auf die [4 × 4 Kontakte jeder Ebene](../examples/hundred/pool.rs)
der [Kopieempfänger](../examples/hundred/terminal.rs) abgebildet.
Eine exakte Zeitgleichheit einzelner Rezeptorimpulse innerhalb
eines Taktes ist damit nicht gemeint. Mögliche indirekte Wege,
fortwirkende Zellzustände und selektive Effekte der eigenen
Tastenwahl bleiben ungemessen.

## Reproduktion

Aus `NERVA_Modell/research` mit dem abgeschlossenen H114-Archiv und
einer neuen privaten Zieldatei außerhalb des Archivs.

```bash
python3 -B -m intrinsic.pool_actions "$ARC" "$Z/actions.json"
```

In `samples` stehen die einzelnen Anschläge mit nullbasiertem
Journalindex. `geometry` zählt erreichbare Kontakte und Zellen.
`panels` enthält je Kanalgruppe die Zahl erreichter Zellen und
Ankünfte nach Tastenport, zuerst für Takt null, dann für das
gesamte Fenster. `first` ist der erste Takt in der eigenen Gruppe.
Die Cursorprüfung sucht auf dem [bekannten Zellraster](H109-optics.md)
im Bereich x = 381–480, y = 264–643 einen eindeutigen weißen Block
von 10 × 19 Pixeln. Dieser Filter wird nur offline ausgewertet.
