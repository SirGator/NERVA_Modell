# H117 · Eine gemeinsame Ankunft genügt selten

**Im aufgezeichneten Netz brauchte nur eine Zelle bei einem der
17 Anschläge beide Eingänge zum Feuern.** Das war nach der Rücktaste.
Die vollständig abdeckenden Gruppen aus [H116](H116-coverage.md)
hätten in derselben Rechnung bei je drei Anschlägen einen solchen
Impuls erzeugt. Die unstrukturierte Vergleichsgruppe erreichte neun.
Sieben dieser neun Fälle betreffen die oft wiederholte Taste B.

[Plan](H117.md) · [Untersuchung](pool_coincidence.py) ·
[Zellrechnung](../examples/hundred/coincidence.rs) ·
[Lean](https://github.com/SirGator/NERVA_Math/blob/fff503d2ec373d1ecc1652d96d1dee43d20eb2f9/research/validation/CheckTerminalCoincidence.lean)

## Wann war die Kopie der eigenen Handlung entscheidend?

In jeder der folgenden Zeilen stehen dieselben 17 eigenen Handlungen
des plastischen Mischarms aus [H114](H114-results.md). Wir vergleichen
in jeder Empfängerzelle den unmittelbar folgenden Takt. Ein gemeinsamer
Treffer verlangt, dass beim Weglassen entweder der Kopie oder der
Änderungsimpulse der ausgelöste Zellimpuls ausbleibt. Helligkeit,
hemmende und erregende rekurrente Eingänge und Vorgeschichte bleiben
gleich. Jede Zelle zählt pro Anschlag höchstens einmal.

| Anschluss | Anschläge mit gemeinsamer Ankunft | Anschläge mit gemeinsam nötigem Impuls | Zellfälle mit diesem Impuls | Verschiedene Zellen | Zellfälle mit anderer Gewichtsentwicklung |
|---|---:|---:|---:|---:|---:|
| Bisher | 6 | 1 | 1 | 1 | 1 |
| Zufall | 15 | 9 | 10 | 4 | 9 |
| Gleiche Phase | 17 | 3 | 3 | 3 | 3 |
| Versetzt | 17 | 3 | 3 | 2 | 1 |

Die letzte Spalte zählt Fälle, in denen mindestens ein lokales rekurrentes
Gewicht im selben Takt gegenüber **beiden** Einzelweglassungen
anders ausfällt. Die Tastenkopie und die visuelle Verbindung selbst
besitzen hier feste Stärken. Die 17 Vergleiche bei festen Gewichten
im Kontrollarm frozen ergeben dieselben gemeinsamen Treffer und keine
Gewichtsdifferenzen. Ein Effekt eines früheren Unterrichts ist für
diese lokalen Treffer demnach nicht erforderlich.

Im Original betraf der eine Treffer Kernzelle 875447 in Journalfenster
328 nach einer Rücktaste. Dort kamen ein OFF-Impuls und die Kopie
an. Die übrigen sechs Zellfälle mit Ankunft feuerten auch ohne die
Kopie. In drei davon reichte bei gegebenem Hintergrund ebenso die
Kopie allein. Für keinen der 16 Buchstaben benötigte in diesem Takt
ein Impuls der tatsächlichen Empfängergruppe beide Eingänge.

## Die Rolle der Impulszahl

Nachträgliche Aufteilung im plastischen Arm nach Anzahl der
ON/OFF-Ankünfte an einer Zelle. Für die Zähler sind beide Eingänge
nötig, für die Nenner sind beide angekommen.

| Empfänger | Ein Änderungsimpuls | Mindestens zwei |
|---|---:|---:|
| Bisher | 1 / 2 | 0 / 5 |
| Zufall | 10 / 18 | 0 / 21 |
| Gleiche Phase | 3 / 9 | 0 / 13 |
| Versetzt | 3 / 8 | 0 / 15 |

Im idealisierten Schwellenmodell mit Hintergrund x, Schwelle θ,
Kopie K und Änderung V gilt ohne Sperre genau dann ein gemeinsamer
Treffer, wenn **max(K,V) < θ−x ≤ K+V**. Zu viel visueller Antrieb
kann den Beitrag der Kopie zum Auslösen des Impulses verdecken.
Das Ergebnis von Lean betrifft diese Bedingung sowie die Abhängigkeit
einer lokalen Aktualisierung vom nachgeschalteten Impuls. Die
konkreten Tabellen beruhen auf der tatsächlichen Gleitkommarechnung.
Es ist offen, ob eine geringere Stärke die Zuordnung im geschlossenen
Versuch verbessert oder die Motorik weiter abschwächt.

### Wie weit trägt der Vergleich?

Die drei Alternativen ändern die Kopie ausschließlich an lokalen
Rechenkopien einzelner Zellen. Sie behalten den Hintergrund des
Originalnetzes. Ein Umbau aller Kopieempfänger würde auch die
künftige Aktivität verändern. In der Zufallsgruppe treten zehn
gemeinsame Impulse an nur vier verschiedenen Zellen auf, davon
sechs an Zelle 805729. Zusätzlich erhalten die neuen Gruppen insgesamt
die doppelte Kopiestärke durch die Verdoppelung der Kontakte.
Ein Vergleich mit gleicher Gesamtsumme und weiteren Ausgangswerten
ist nötig, bevor eine Variante bevorzugt wird.

Beide privaten Programme bestanden je acht Tests. Alle 256 Fenster
und vier Endstände stimmten mit dem Original überein. Für jede der
34 tatsächlichen Kopien wurden 128 + 3 × 256 lokale Prüfungen mit
je vier Eingangsvarianten durchgeführt. Die jeweils tatsächlich
geltende Rechnung stimmt bei allen 30.464 Zielprüfungen einschließlich
der Plastizitätszustände mit dem Zellzustand des Nachlaufs überein.
Die Zahl der betroffenen Zellen und Ankünfte stimmt mit H116 überein.
Die übrigen 31 Takte und indirekte Wege wurden nicht auf gemeinsame
Notwendigkeit geprüft.

### Reproduktion

Aus `NERVA_Modell/research` mit privatem H114-Archiv, den vier Tabellen
von H116, lokalem Cargo-Cache und freiem Ausgabepfad im Verzeichnis L.

```bash
umask 077
python3 -B -m intrinsic.pool_coincidence "$ARC" "$ARC/../setup-H116" "$L/response.json"
```
