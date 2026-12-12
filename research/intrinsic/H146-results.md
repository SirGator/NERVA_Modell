# H146 · Sechs passende interne Wahlen nach einer zusätzlichen Pause

**N, P, Q, W, X und Z** waren auch nach einem weiteren
vollständigen leeren Bild noch die jeweils passende erste
mögliche Motorwahl. Die Buchstaben wurden in diesem Versuch
nie an einen Gast gesendet. Bei einem zweiten zusätzlichen
leeren Bild blieb keine passende Wahl übrig.

[Festlegung](H146.md) · [Nachlauf](tail_delay.py) ·
[Motorrechnung](tail_motor.py) · [Versuch in Debian](H145.md)

## Zeitverlauf

Die Wahlen stammen aus einem kontinuierlichen Nachlauf mit
dem langsamen H145-Netz. Die Uhr beginnt mit dem ersten
wieder leeren Bild. Die Spalten zeigen die Wahl am Ende des
jeweiligen 320-ms-Fensters. Im ersten Fenster enthalten die
Änderungskanäle noch die Löschung. In jedem späteren Fenster
sind die gemessenen Rezeptorimpulse je Kanal und Takt innerhalb
eines Auftrags für alle Vorlagen einschließlich leer identisch.
Es kamen keine neuen lokalen Assoziationsimpulse hinzu.

| Eingriff an der lokalen Übertragung | 0–320 ms | 320–640 ms | 640–960 ms | 960–1.280 ms |
|---|---:|---:|---:|---:|
| Unverändert | 8 | 6 | 0 | 0 |
| Beim Erscheinen der Vorlage unterbrochen | 0 | 0 | 0 | 0 |
| Beim Löschen unterbrochen | 9 | 7 | 0 | 0 |

Jede Zahl zählt passende interne Wahlen je 26 Buchstaben
und gilt für jeden Auftrag einzeln. B und K passten nur
im ersten Fenster. Bei den sechs oben genannten Buchstaben
passte die Wahl im ersten und im zweiten Fenster.
Die leeren Kontrollen blieben bei allen drei Rechnungen
still. Die Unterbrechungen betreffen jeweils die gesamte
Übertragung der 29 Zellen in einem Fenster und fanden nur
in der getrennten Motorrechnung statt.

Der frühere Impuls beim Erscheinen der Vorlage war für alle
beobachteten Treffer in dieser Gegenprobe nötig. Ein Impuls
beim Löschen ist keine notwendige Voraussetzung. Eine lokale
Ladung kann nach einem einzelnen Impuls über mehrere Sekunden
positiv bleiben, obwohl sie keine passende Wahl mehr auslöst.
Das ist eine kurze Nachwirkung der vorgeschlagenen Leitung.
Es gibt keine Evidenz für eine erlernte Entscheidung darüber,
wann die Information abzurufen ist.

## Die konkurrierende Rücktaste bei H

Bei H erhielten beim Erscheinen des Buchstabens die H-Leitung
und beim Löschen die Rücktastenleitung jeweils einen Impuls.
Die H-Motorzelle feuerte in den ersten beiden leeren Fenstern
achtmal und einmal, die Rücktaste 15-mal und siebenmal.
Die Rücktaste gewann beide Vergleiche. Bei unterbrochener
Übertragung des Löschens gewann stattdessen zweimal H.

Beim dritten leeren Bild lag der einzige Unterschied der
beiden Aufträge in den 104 verglichenen Wahlen. Beim
Kopierauftrag gewann erneut die Rücktaste mit einem Impuls,
beim Ruheauftrag blieben alle Motoren still. Nur die Pause
passt zum Auftrag. [H147](H147.md) prüft die Empfindlichkeit
dieser einzelnen Abweichung gegenüber der Textposition.

Die Rücktaste von [H145](H145.md) erreichte den Gast tatsächlich
und hemmte danach ihre eigene Leitung. In H146 blieb sie
gesperrt. Daher fehlte auch die Rückmeldung, die dort eine
anschließende H-Wahl ermöglichte.

## Kontrollen

Alle 54 Nachläufe starteten am selben Zustand wie H145. Wir
verwendeten die drei aufgezeichneten H141-Sensorbilder und
wiederholten das dritte Bild dreimal. Die vollständige
Nachrechnung und die getrennte Motorrechnung bestätigten alle
324 Fenster und die jeweiligen Motorendzustände. Die ersten
162 Fenster der 54 Nachläufe stimmten in ihren Motorimpulsen
und Wahlen mit H144 überein. Für 318 Fenster ließ sich auch
der Eingang bis vor den Motor gegen H141 bestätigen. Bei H
entfallen nach der gesperrten Rücktaste drei Fenster je
Auftrag wegen der unterschiedlichen Handlungsgeschichte.

Aus `NERVA_Modell/research` mit dem H145-Programm in DATA,
dem H141-Archiv daneben und der H144-Rechnung in MOTORS.

```bash
umask 077
export OPENBLAS_NUM_THREADS=1
python3 -B -m intrinsic.tail_delay "$DATA" "$MOTORS" "$OUT/delay.json"
```
