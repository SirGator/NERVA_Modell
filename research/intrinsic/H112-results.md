# H112 · Was geht bei hundert Millionen Zellen durch denselben Sensor?

[Plan](H112.md) · [Berechnung](change_budget.py) ·
[Sieben Größen im Terminal](H106-results.md) · [Grundlage](H111.md) ·
[Lean](https://github.com/SirGator/NERVA_Math/blob/3332ecde02922a00ee3ea32183e5359eeb11e1da/research/validation/CheckTerminalChange.lean)

**Alle sieben Größen von 100 000 bis 100 Millionen Kernzellen sahen
beim ersten Bild dieselben zwei Sensorfelder.** Unter den idealen
Rauschannahmen von H111 konnte selbst eine optimale Zweiwahl für diese
Aufträge bei 16 × 16 Helligkeiten in 320 ms höchstens 51,97 % erreichen.
Dafür dürfte der Empfänger sogar beide Alternativen kennen. Ein
größerer Kern kann die verfügbare Evidenz besser nutzen. Mehr
nachgeschaltete Zellen erhöhen nicht diese Eingangsgrenze.

Die Aussage gilt für einen einzelnen unbekannten idealen Impulsstrom,
gleiche Vorwahrscheinlichkeiten und keinen weiteren Hinweis auf die
Alternative. Die gepaarten deterministischen Bildschirmvergleiche in
H106 teilten den Start und Zufallszustand. Die Grenze ist keine
Trefferprognose für diese Paare oder ihre späteren Fenster.

## Drei Aufgaben für den Eingang

* L gegen P am selben Platz mit gleicher Aufgabe und identischem
  Restbild, durch Austausch der Schriftzelle im Nachlauf.
* „Display the entries here.“ gegen „Display the location here.“
  wie in H106. Alle 14 archivierten ersten Bildschirme wurden auf
  genaue Übereinstimmung mit den beiden Vorlagen geprüft.
* „Display the contents of this folder.“ gegen „Display the location
  of this folder.“ aus H108. Nur das Wort unterscheidet sich.

Die Tabelle zeigt obere Erfolgsgrenzen in Prozent allein für die
Helligkeit bei auf ein gemeinsames Gesamtbudget skalierten Raten.
Auf zwei Dezimalstellen nach oben gerundet.

| Raster | L / P | H106 | H108, einzelnes Wort |
|---|---:|---:|---:|
| 16 × 16 | 50,51 | 51,97 | 51,10 |
| 32 × 32 | 51,37 | 57,57 | 53,05 |
| 64 × 64 | 51,55 | 61,47 | 56,10 |
| 128 × 128 | 52,32 | 68,15 | 61,34 |

## Die Kosten eines neuen Bildes

Die Kalibrierung verwendet die ersten beiden Vorführungen von H105
mit je sechs Bildern ab einem Kaltstart. Das Referenzbudget beträgt
14 231 erwartete rohe Ereignisse **über alle zwölf Bilder zusammen**.
Der ON/OFF-Modus meldet Zunahme und Abnahme der mittleren Helligkeit
jedes Feldes getrennt. Verstärkung pro Kanal nach der nativen
120-Hz-Berechnung, als reelle Modellrechnung in doppelter Präzision.
Keine Abstimmung auf die jeweils betroffene Bildstelle.

| Raster | Ereignisse ON/OFF vor Skalierung | Faktor ON/OFF | Höchste Rate der zwölf Bilder in Hz nach Skalierung |
|---|---:|---:|---:|
| 16 | 6,71 | 2 120,65 | 4 015,41 |
| 32 | 27,82 | 511,54 | 2 784,94 |
| 64 | 111,97 | 127,09 | 1 290,49 |
| 128 | 552,79 | 25,74 | 556,07 |

Bei 64 Teilungen schwankt die erwartete Anzahl je Vorführbild nach
der Skalierung zwischen 0 und rund 7 040. Während des späteren
hypothetischen Einblendens der H108-Zeile über einem leeren Dokument
fallen sogar rund 14 700 Ereignisse innerhalb **eines** Fensters an.
Diese Vorgeschichte war kein Teil der unabhängigen Prüfung. Sie zeigt,
was eine visuelle Änderung bewirken kann.

Bei 16 Teilungen liegt das ideale Intervall für L gegen P im
unskalierten ON/OFF-Modus bei etwa 50,31 bis 51,53 %. Bei halbiertem
Helligkeitsbudget und dem verbleibenden halben Budget für ON/OFF
liegt die ideale Untergrenze nach der Skalierung über 99,9 %. Die
Gain-Wahl und eine ankommende Bildänderung sind für diesen Unterschied
entscheidend. Die reale Refraktärzeit, eine begrenzte Kanalrate und
das Verhalten des Empfängers sind hier noch unberücksichtigt.

**Bei Kaltstart und unbewegter Wiederholung ist reines ON/OFF
vollständig blind für den Text.** Die bedingten Verteilungen beider
Aufträge stimmen überein. In der Mischung halbiert sich in diesem
Fall der Helligkeitsbeitrag zum Exponenten D. Bei H106 verbleiben am
16er Raster maximal 51,40 % für die Mischung. Das betrifft auch eine
neue leere Terminalansicht, wenn sich die Aufgabenzeile darüber nicht
verändert. Für Lesen während eines Kaltstarts ist der reine
Änderungsmodus damit ungeeignet.

## Mathematik und Prüfung

Sei D die Summe der quadrierten Differenzen der Quadratwurzeln
beider Raten, gewichtet mit den Zeitintervallen. Die größere
Punktmasse zu wählen erreicht bei gleichen Priors mindestens
1 − exp(−D/2)/2. Die obere Grenze folgt aus [H111](H111.md).
Die Lean-Prüfung behandelt Identität, die optimale diskrete Wahl,
die Untergrenze, unbewegte Bilder und das Mischen. Bei gemeinsamem
Vorgänger und einer unveränderten Alternative kann der Betrag der
Änderung den Kontrast am selben Kanal verbessern. Verändert ein Cursor
beide Bilder, greift diese spezielle Voraussetzung nicht allgemein.

Ein separater Test gegen den nativen Rust-Encoder bestätigte alle
3 851 520 geprüften Raten vor der Skalierung. Die Reihenfolge
der zurückgegebenen ON/OFF-Paare und die Reihenfolge der Kanalnummern
sind verschieden. Die Auswertung ordnet nach Kanalnummer. Die
432 Vergleiche umfassen vier Raster, 18 Bildpaare einschließlich
Kontrollen und sechs Varianten. Gerundete 100 % garantieren keinen
fehlerfreien Empfänger. [H113](H113.md) prüft den realen Rezeptor.

```bash
umask 077
python3 -B -m intrinsic.change_budget "$I" "$D/changes.json"
```

Aufruf aus `NERVA_Modell/research` mit gemeinsamem privatem Archiv I
und separatem Ausgabeverzeichnis D. Es wurden weder ein neuer Gast
noch ein zweiter 100-Millionen-Kern gestartet.
