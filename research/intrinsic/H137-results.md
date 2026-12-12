# H137 · Eine andere Ausgangsposition verändert 17 von 26 Wahlen

Bei neun Buchstaben reagierte genau die zugehörige Assoziationszelle.
**Alle neun Buchstaben blieben acht Spalten weiter rechts richtig.**
Bei den 17 übrigen Vorlagen feuerte keine Assoziationszelle. Hier
wählte das Netz im Gast neunmal L und achtmal S. In der verschobenen
Simulation wählte es alle 17 Male M. Auch die leere Kontrolle ergab
an beiden Orten M.

[Vorabplan](H137.md) · [Gastversuch H136](H136.md) ·
[Nachlauf](cue_shift.py) · [Lokale Muster](H134.md)

## Erste freie Wahl

Die Originaltasten des gekoppelten Verlaufs wurden in der Debian-VM
wirklich gesendet. Bei jedem Originaltreffer erschien auf dem
Bildschirm ein zweites Exemplar des Buchstabens. Die Gegenprobe
endete mit der Wahl des Netzes. Keine simulierte Taste erreichte die
VM. Die Tabelle gibt die Anzahl passender erster Wahlen an.

| Reaktion nach der Vorlage | Vorlagen | Original im Gast | Verschoben, simuliert |
|---|---:|---:|---:|
| Passende Assoziationszelle feuerte | 9 | 9 | 9 |
| Keine Assoziationszelle feuerte | 17 | 2 | 1 |
| Gesamt | 26 | 11 | 10 |

B, H, K, N, P, Q, W, X und Z blieben richtig. L und S gingen verloren.
M kam hinzu. Der M-Treffer rechts steht damit neben 16 identischen
Fehlentscheidungen. Die fast gleiche Trefferzahl verbirgt die
Veränderung bei fast zwei Dritteln der Buchstaben. Beide Bedingungen
lieferten bei jeder Vorlage eine Wahl.

## Was bleibt gleich?

Beim Wechsel von der Vorschau zum Buchstaben lagen beide
Terminalbilder am jeweils gleichen Ort. Die Änderung der Sensorpixel
war deshalb eine reine Verschiebung. Der zusätzliche lokale Filter
erfasst jedes auftretende 3 × 3 Muster nach Richtung getrennt,
unabhängig von seinem Ort und seiner Häufigkeit. Alle betrachteten
Muster lagen weit innerhalb des Bildrandes. Je Buchstabe waren 76
bis 124 der 1.024 lokalen Kanäle aktiv. Bei jedem Paar war die
Schnittmenge die gesamte aktive Menge. Der Antrieb aller 29
Assoziationszellen blieb identisch. Bei der leeren Kontrolle war die
Menge an beiden Orten leer.

Die Vorschau verglich das neue Terminal mit dem unveränderten
letzten Übungsbild aus dem gespeicherten Zustand. Am ursprünglichen
Ort waren dabei 372 lokale Kanäle aktiv, am neuen Ort 355. Die
Schnittmenge umfasste 347. Keine Assoziationszelle feuerte. Die
gesperrte Wahl wechselte von P zu D. Dieser Vorschauvergleich ist
bei allen Vorlagen identisch, einschließlich der leeren Kontrolle.

## Was erreicht die Motoren?

Über die 26 ersten freien Fenster sank die Zahl der Motorimpulse
von 417 auf 348. In allen 26 Paaren änderte sich die Verteilung der
Impulse auf die Motorzellen. Der erste Unterschied bei den
Motorimpulsen trat bereits im dritten Takt der Vorschau und erneut
im ersten Takt des freien Fensters auf. Ein Takt dauert 10 ms.

| Messgröße je Fenster | Original | Verschoben |
|---|---:|---:|
| Aktive Rezeptoren im ortsabhängigen Sehweg der Vorschau | 638 | 642 |
| Aktive Rezeptoren desselben Weges bei Buchstaben | 538–539 | 536–537 |
| Motorimpulse bei der Vorschau | 360 | 361 |
| Motorimpulse bei der leeren Kontrolle nach der Vorschau | 5 | 6 |

Als aktiv zählt hier ein Rezeptor mit mindestens einem Impuls im
Fenster. Diese 12.288 Rezeptoren für Helligkeit und Änderungen
arbeiten parallel zu den 1.024 lokalen Musterkanälen.

## Was die Kontrolle isoliert

Wir tauschten auf dem abgedunkelten 1280 × 800 Bild in der Vorschau
und im ersten freien Fenster je zwei Ausschnitte von 20 × 19 Pixeln
ab x = 381 und x = 461 bei y = 264. Die Zielstelle war schwarz.
Der Cursor rückte bei einem Buchstaben jeweils um zehn Pixel nach
rechts. Die Bilder enthalten dieselbe Aufgabe, Schrift, Zeichenform
und Helligkeit. Die Verschiebung beginnt bereits in der Vorschau.
Sie verändert den Ort des Cursors gegenüber der früheren
Bildgeschichte und auch die Eingänge des ortsabhängigen Sehwegs.

Für neun Vorlagen blieb die jeweilige Zellreaktion mit der passenden
Wahl verbunden. Der Vergleich variiert weder
die Kopplung der Assoziationszellen noch die Cursorposition für sich.
Er prüft eine feste Verschiebung, eine Schrift, einen Auftrag und
einen gespeicherten Zustand. Spätere Eingaben, das Aufhören und eine
neue Gastwirkung wurden in H137 nicht simuliert.

## Herkunft und Kontrolle

Der [Plan](H137.md) lag lokal am 12. Dezember 2026 um 19:38:30 Uhr
MEZ vor. Der Nachlauf begann um 19:41:02 Uhr.
Der [Commit](https://github.com/SirGator/NERVA_Modell/commit/36011b09e2f7738dd0487f4187c6392bc74b3286)
entstand um 19:41:25 Uhr, der Push folgte danach. Beim Start lag
der Plan somit nur lokal vor.

Das Programm las die ersten 54 vollständig gespeicherten Versuche
und verglich nach Ende der Aufnahme die ursprünglichen 270
Journalzeilen sowie die Prüfsummen des Gesamtmanifests. Die
Vorschau- und Vorlagenbilder der ersten 27 stummen Versuche stimmten
vor und nach Abdunklung mit den 27 gekoppelten Originalen überein.
Für jede Bildfolge und jeden Ort startete der unveränderte
`coupled/hold`-Prozess bei Takt 24.624 aus `start.nvm`. Nur die zwei
vollen Sensorbilder und die ursprünglichen Handlungskopien gelangten
in das Modell. Die lokalen Muster und Reaktionen wurden unabhängig
nachgerechnet. Alle 54 unveränderten Ausgabefenster stimmen abgesehen
von den Laufzeitmessungen mit dem gekoppelten Original überein.

Aus `NERVA_Modell/research` mit H136 als DATA und einem privaten
Zielordner SETUP außerhalb des Archivs. Die CPU-Liste gegebenenfalls
anpassen.

```bash
umask 077
systemd-run --user --wait --collect --pipe -p WorkingDirectory="$PWD" \
  -p MemoryMax=4G -p MemorySwapMax=0 -p LimitAS=4G -p Nice=15 \
  -p CPUQuota=285% --setenv=OPENBLAS_NUM_THREADS=1 \
  taskset -c 0-2 python3 -B -m intrinsic.cue_shift "$DATA" "$SETUP/shift.json"
```
