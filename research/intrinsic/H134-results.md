# H134 · Sichtbare Folgen eigener Tasten über verschiedene Positionen hinweg

**19 passende Einzelreaktionen bei 20 vorgeführten Buchstaben.**
Einmal blieb die Reaktion aus. Bei allen 28 zyklischen Verschiebungen
der Rückmeldungen war die Zahl der richtigen Einzelreaktionen null.
Diese Messung betrifft die lokale Kontaktregel an aufgezeichneten
Bildern. [H135](H135-results.md) prüft den Einbau in das tatsächlich
handelnde Netz.

[Plan](H134.md) · [Unabhängige Rechnung](local_pattern.py) ·
[Tests](test_local_pattern.py)

## Wie die Verbindung entsteht

Der frühere Sensor fasste viele Bildpunkte zusammen. In
[H133](H133-results.md) änderte der Austausch eines S durch W
bei gleicher Cursorbewegung keine der 16 Tastenwahlen. Für den
neuen Zweig löst jeder Wechsel der Summe der drei abgedunkelten
Farbwerte um mindestens 72 Einheiten ein helles oder dunkles
Ereignis aus. Beide Richtungen belegen je 512 Kanäle. Jeder
Kanal entspricht einem binären 3 × 3 Muster an einer beliebigen
Stelle des ganzen Bildschirms. Leere Muster bleiben still.

Ein Muster liefert höchstens einen Impuls pro Bildwechsel.
Der Filter ist vorgegeben. Er verliert Ort, Anzahl und Anordnung
der Teilmuster. Dieselbe lokale Form kann daher bei einer anderen
Schreibposition denselben Reiz auslösen. Auch ganz verschiedene
Bilder können übereinstimmen. Cursor, Löschungen, Gastantworten
und Wechsel zwischen Übungen wirken ebenfalls auf dieses Feld.

Jeder Eingang hat einen Kontakt zu jeder der 29 Zellen. Nur
der Impuls der zugehörigen eigenen Tastenrückmeldung öffnet die
Lernregel. Ein aktiver Eingang verstärkt seinen Kontakt um eine
Stufe, ein stiller schwächt ihn um eine Stufe. Die Grenzen sind
null und vier. Ein positiver Kontakt leitet. Das Netz wertet die
alten Kontakte aus, bevor es Änderungen veröffentlicht.

## Herleitung in Lean

Sei X die Menge aktiver Kanäle und C die Menge leitender
Kontakte einer Zelle. Jeder aktive leitende Kontakt liefert 32
Einheiten Erregung. Jeder aktive Kanal trägt 15 und jeder
leitende Kontakt 16 Einheiten Hemmung bei. Für den Antrieb gilt

```text
32 |C ∩ X| − 16 |C| − 15 |X| = |X| − 16 |C △ X|
```

[Lean](https://github.com/SirGator/NERVA_Math/blob/2adae885691c89bda743326c4207ec99a79ce1d7/research/validation/CheckLocalReentry.lean)
beweist diese Identität und die Schranke für die Schwelle acht.
Bei 8 bis 23 aktiven Kanälen muss die Übereinstimmung exakt
sein. Alle Änderungen um höchstens e Kanäle werden genau dann
toleriert, wenn C mindestens 8 + 17e Elemente enthält. Vier
übereinstimmende eigene Erfahrungen reichen aus, die alte
Kontaktbelegung vollständig durch X zu ersetzen. Der Beweis
bezieht sich auf die Reizmenge. Er setzt nicht voraus, dass
dieselbe Taste immer dieselbe Menge hervorruft.

## Daten und Grenzen

Die Nachrechnung umfasst alle 640 aufeinanderfolgenden Fenster
der gemeinsamen Vorgeschichte in H120 shift, H124 fast, H128
aligned und H131 poisson. Bei jedem Übergang stimmen Zustand,
Takt und ausstehende eigene Rückmeldung mit dem nächsten Abschnitt
überein. Das Verfahren begann mit leeren Kontakten und erhielt
keine Tastenidentitäten der Vorführungen. Die Prüfung umfasst die
20 Vorführbuchstaben des letzten Abschnitts.

| Taste | Aktive Kanäle | Eindeutig richtig | Keine Reaktion |
|---|---:|---:|---:|
| L | 78 | 4 | 0 |
| S | 97 | 4 | 0 |
| P | 106 | 4 | 0 |
| W | 105 | 4 | 0 |
| D | 111 | 3 | 1 |

Bei den 19 Treffern stimmten C und X exakt überein. Bei D in
Fenster 83 gab es 222 abweichende Kanäle. Die Kontrolle mit
leeren Kontakten blieb bei allen 20 Vorführungen still. Die
Verschiebungen lassen sich an den fertigen Ausgaben auswerten,
weil alle 29 Zellen dieselbe Regel verwenden und die Handlungen
im Archiv feststehen. Es sind keine zusätzlichen VM-Läufe.

Die fünf Buchstaben erschienen jeweils viermal unter ähnlichen
Bedingungen. Dies ist eine Prüfung der Zuordnung an einem
festen Bildschirm und einer Schrift. Ein erlerntes Lesen von
Text, eine motorische Handlung und ein Befehlserfolg sind aus
dem Ergebnis nicht ableitbar.

Aus `NERVA_Modell/research` mit F als privatem Archivordner.

```bash
umask 077
python3 -B -m unittest intrinsic.test_local_pattern
python3 -B -m intrinsic.local_pattern "$F/H131" "$F/setup-H134/report.json"
```
